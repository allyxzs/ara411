"""Testes do ARA 411 Cofre (unittest, só biblioteca padrão).

AVISO: todos os segredos usados aqui são FALSOS, montados em runtime por
concatenação de propósito para não disparar o secret scanning. Nenhuma
credencial real deve ser colocada neste arquivo; uma chave real vazada
deve ser revogada imediatamente no provedor.
"""

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import cli  # noqa: E402
import cofre  # noqa: E402
import grafico  # noqa: E402
import web  # noqa: E402

def _montar_falso(*partes: str) -> str:
    """Monta um segredo falso de teste (ver aviso no topo do arquivo)."""
    return "".join(partes)


SEGREDO = _montar_falso('valor-', 'super-', 'secret', 'o-411-', 'xyz')
_AWS_FALSA = _montar_falso('AKIAFA', 'KEFAKE', 'FAKEFA', 'KE')
_AWS_TEMP_FALSA = _montar_falso('ASIAFA', 'KEFAKE', 'FAKEFA', 'KE')
_CABECALHO_FALSO = _montar_falso('-----B', 'EGIN O', 'PENSSH', ' PRIVA', 'TE KEY', '-----')
_CABECALHO_FALSO_2 = _montar_falso('-----B', 'EGIN R', 'SA PRI', 'VATE K', 'EY----', '-')
_JWT_FALSO = _montar_falso('eyJhbG', 'ciOiJu', 'b25lIn', '0.eyJk', 'ZW1vIj', 'oiZmFs', 'c28ifQ', '.assin', 'atura-', 'falsa')
_BEARER_FALSO = _montar_falso('abcdef', 'gh1234', '5678')
_SENHA_FALSA_1 = _montar_falso('outra-', 'senha-', 'falsa')
_SENHA_FALSA_2 = _montar_falso('senha-', 'falsa-', '411')


def escrever(raiz: Path, rel: str, texto: str, modo: int | None = None) -> Path:
    caminho = raiz / rel
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    if modo is not None:
        os.chmod(caminho, modo)
    return caminho


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ara411-teste-")
        self.raiz = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def tipos(self, relatorio):
        return [a.tipo for a in relatorio.achados]


class TestMascara(Base):
    def test_mascara_aws(self):
        self.assertEqual(cofre.mascarar(_AWS_FALSA), "AKIA…****")

    def test_mascara_curta(self):
        self.assertEqual(cofre.mascarar("abc"), "****")
        self.assertEqual(cofre.mascarar("abcd"), "****")

    def test_mascara_chave_privada(self):
        self.assertEqual(
            cofre.mascarar(_CABECALHO_FALSO),
            "-----BEGIN…****")

    def test_mascara_nao_contem_resto(self):
        mascara = cofre.mascarar(SEGREDO)
        self.assertNotIn("super-secreto", mascara)
        self.assertTrue(mascara.endswith("****"))


class TestPadroes(Base):
    def escanear_texto(self, texto, nome="config.ini"):
        escrever(self.raiz, nome, texto)
        return cofre.escanear(self.raiz)

    def test_chave_aws(self):
        r = self.escanear_texto(f"chave = {_AWS_FALSA}\n")
        self.assertIn("chave-aws", self.tipos(r))
        achado = [a for a in r.achados if a.tipo == "chave-aws"][0]
        self.assertEqual(achado.mascara, "AKIA…****")
        self.assertEqual(achado.linha, 1)

    def test_chave_aws_temporaria_asia(self):
        r = self.escanear_texto(f"x {_AWS_TEMP_FALSA} y\n")
        self.assertIn("chave-aws", self.tipos(r))

    def test_cabecalho_chave_privada(self):
        r = self.escanear_texto(f"{_CABECALHO_FALSO_2}\nabc\n")
        self.assertIn("chave-privada", self.tipos(r))

    def test_jwt(self):
        r = self.escanear_texto(
            f"sessao: {_JWT_FALSO}\n")
        self.assertIn("jwt", self.tipos(r))

    def test_bearer(self):
        r = self.escanear_texto(f"Authorization: Bearer {_BEARER_FALSO}\n")
        self.assertIn("bearer", self.tipos(r))

    def test_token_atribuicao(self):
        r = self.escanear_texto(f"API_TOKEN={SEGREDO}\n")
        self.assertIn("token", self.tipos(r))

    def test_api_key_atribuicao(self):
        r = self.escanear_texto(f'api_key: "{SEGREDO}"\n')
        self.assertIn("token", self.tipos(r))

    def test_senha_atribuicao(self):
        r = self.escanear_texto(f"password = {_SENHA_FALSA_2}\n")
        self.assertIn("senha", self.tipos(r))

    def test_senha_em_portugues(self):
        r = self.escanear_texto(f"DB_SENHA={_SENHA_FALSA_1}\n")
        self.assertIn("senha", self.tipos(r))

    def test_placeholder_ignorado(self):
        r = self.escanear_texto("token = changeme\npassword = ${SENHA}\n")
        self.assertEqual(r.total, 0)

    def test_variavel_de_ambiente_ignorada(self):
        r = self.escanear_texto("token = os.environ['TOKEN']\n")
        self.assertNotIn("token", self.tipos(r))

    def test_texto_limpo_sem_achados(self):
        r = self.escanear_texto("host = localhost\nporta = 4110\n")
        self.assertEqual(r.total, 0)
        self.assertEqual(r.veredito, "cofre fechado")
        self.assertEqual(r.risco, 0)

    def test_sem_duplicar_mesmo_valor(self):
        # token=AKIA… casa dois padrões; deve virar um achado só.
        r = self.escanear_texto(f"token={_AWS_FALSA}\n")
        self.assertEqual(r.total, 1)
        self.assertEqual(r.achados[0].tipo, "chave-aws")

    def test_linha_correta(self):
        r = self.escanear_texto(f"a = 1\nb = 2\npassword = {_SENHA_FALSA_2}\n")
        self.assertEqual(r.achados[0].linha, 3)


class TestNuncaImprimeSegredo(Base):
    def test_relatorio_texto_sem_segredo(self):
        escrever(self.raiz, "config.ini",
                 f"API_TOKEN={SEGREDO}\npassword = {SEGREDO}\n")
        texto = cofre.formatar_relatorio(cofre.escanear(self.raiz))
        self.assertNotIn(SEGREDO, texto)
        self.assertNotIn("super-secreto", texto)

    def test_json_sem_segredo(self):
        escrever(self.raiz, ".env", f"TOKEN={SEGREDO}\n", 0o644)
        dados = json.dumps(cofre.escanear(self.raiz).para_dict())
        self.assertNotIn(SEGREDO, dados)

    def test_demo_sem_segredos_falsos(self):
        texto = cofre.demo_texto()
        for falso in cofre.SEGREDOS_FALSOS:
            self.assertNotIn(falso, texto)

    def test_demo_deterministica(self):
        self.assertEqual(cofre.demo_texto(), cofre.demo_texto())

    def test_demo_valores(self):
        r = cofre.relatorio_demo()
        self.assertEqual(r.total, 13)
        self.assertEqual(r.por_severidade(),
                         {"alta": 12, "media": 1, "baixa": 0})
        self.assertEqual(r.arquivos_analisados, 7)
        self.assertEqual(r.risco, 100)
        self.assertEqual(r.veredito, "cofre aberto")


class TestArquivos(Base):
    def test_env_versionavel(self):
        escrever(self.raiz, ".env", "A=1\n", 0o600)
        r = cofre.escanear(self.raiz)
        self.assertIn("env-versionavel", self.tipos(r))

    def test_env_ignorado_nao_e_versionavel(self):
        escrever(self.raiz, ".gitignore", ".env\n*.pem\n*.key\nid_rsa\n")
        escrever(self.raiz, ".env", "A=1\n", 0o600)
        r = cofre.escanear(self.raiz)
        self.assertNotIn("env-versionavel", self.tipos(r))
        self.assertEqual(r.total, 0)

    def test_env_example_nao_e_sensivel(self):
        escrever(self.raiz, ".env.example", "TOKEN=changeme\n", 0o644)
        r = cofre.escanear(self.raiz)
        self.assertEqual(r.total, 0)

    def test_permissao_frouxa_env(self):
        escrever(self.raiz, ".gitignore", ".env\n")
        escrever(self.raiz, ".env", "A=1\n", 0o644)
        r = cofre.escanear(self.raiz)
        self.assertIn("permissao-frouxa", self.tipos(r))

    def test_permissao_600_ok(self):
        escrever(self.raiz, ".gitignore", ".env\n*.pem\n*.key\nid_rsa\n")
        escrever(self.raiz, ".env", "A=1\n", 0o600)
        r = cofre.escanear(self.raiz)
        self.assertNotIn("permissao-frouxa", self.tipos(r))

    def test_permissao_grupo_pem(self):
        escrever(self.raiz, "chave.pem", "nada\n", 0o640)
        r = cofre.escanear(self.raiz)
        self.assertIn("permissao-frouxa", self.tipos(r))

    def test_id_rsa_versionavel(self):
        escrever(self.raiz, "id_rsa", "nada\n", 0o600)
        r = cofre.escanear(self.raiz)
        self.assertIn("sensivel-versionavel", self.tipos(r))

    def test_chave_publica_nao_e_sensivel(self):
        escrever(self.raiz, "id_rsa.pub", "ssh-rsa AAAA exemplo\n", 0o644)
        r = cofre.escanear(self.raiz)
        self.assertEqual(r.total, 0)

    def test_backup_de_config(self):
        escrever(self.raiz, "config.ini.bak", "host = localhost\n")
        r = cofre.escanear(self.raiz)
        self.assertIn("backup-de-config", self.tipos(r))

    def test_backup_env_severidade_alta(self):
        escrever(self.raiz, ".env.bak", "A=1\n", 0o600)
        r = cofre.escanear(self.raiz)
        achado = [a for a in r.achados if a.tipo == "backup-de-config"][0]
        self.assertEqual(achado.severidade, "alta")

    def test_gitignore_ausente_com_sensivel(self):
        escrever(self.raiz, ".env", "A=1\n", 0o600)
        r = cofre.escanear(self.raiz)
        self.assertIn("gitignore-ausente", self.tipos(r))

    def test_gitignore_ausente_sem_sensivel_nao_alarma(self):
        escrever(self.raiz, "README.md", "# oi\n")
        r = cofre.escanear(self.raiz)
        self.assertEqual(r.total, 0)

    def test_gitignore_incompleto(self):
        escrever(self.raiz, ".gitignore", "node_modules/\n")
        escrever(self.raiz, ".env", "A=1\n", 0o600)
        r = cofre.escanear(self.raiz)
        achado = [a for a in r.achados
                  if a.tipo == "gitignore-incompleto"][0]
        self.assertIn(".env", achado.detalhe)
        self.assertIn("*.pem", achado.detalhe)

    def test_gitignore_completo(self):
        escrever(self.raiz, ".gitignore", ".env\n*.pem\n*.key\nid_rsa\n")
        escrever(self.raiz, ".env", "A=1\n", 0o600)
        r = cofre.escanear(self.raiz)
        self.assertNotIn("gitignore-incompleto", self.tipos(r))

    def test_segredo_protegido_vira_baixa(self):
        escrever(self.raiz, ".gitignore", ".env\n*.pem\n*.key\nid_rsa\n")
        escrever(self.raiz, ".env", f"TOKEN={SEGREDO}\n", 0o600)
        r = cofre.escanear(self.raiz)
        self.assertEqual(r.total, 1)
        self.assertEqual(r.achados[0].severidade, "baixa")

    def test_pasta_git_ignorada(self):
        escrever(self.raiz, ".git/config", f"token={SEGREDO}\n")
        r = cofre.escanear(self.raiz)
        self.assertEqual(r.total, 0)
        self.assertEqual(r.arquivos_analisados, 0)

    def test_binario_ignorado(self):
        (self.raiz / "foto.png").write_bytes(b"\x89PNG\x00" + SEGREDO.encode())
        r = cofre.escanear(self.raiz)
        self.assertEqual(r.total, 0)

    def test_subpasta(self):
        escrever(self.raiz, "a/b/config.ini", f"password = {_SENHA_FALSA_2}\n")
        r = cofre.escanear(self.raiz)
        self.assertEqual(r.achados[0].arquivo, "a/b/config.ini")

    def test_pasta_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            cofre.escanear(self.raiz / "nao-existe")

    def test_arquivo_no_lugar_de_pasta(self):
        caminho = escrever(self.raiz, "x.txt", "oi\n")
        with self.assertRaises(NotADirectoryError):
            cofre.escanear(caminho)


class TestGitignore(Base):
    def test_casa_nome_em_qualquer_nivel(self):
        self.assertTrue(cofre.esta_ignorado("a/b/.env", [".env"]))

    def test_casa_glob(self):
        self.assertTrue(cofre.esta_ignorado("chaves/x.pem", ["*.pem"]))
        self.assertFalse(cofre.esta_ignorado("chaves/x.txt", ["*.pem"]))

    def test_casa_pasta(self):
        self.assertTrue(cofre.esta_ignorado("node_modules/x.js",
                                            ["node_modules/"]))

    def test_sem_padroes(self):
        self.assertFalse(cofre.esta_ignorado(".env", None))
        self.assertFalse(cofre.esta_ignorado(".env", []))

    def test_cobertura_faltante_sem_gitignore(self):
        self.assertEqual(cofre.cobertura_faltante(None),
                         list(cofre.COBERTURA_ESPERADA))

    def test_cobertura_env_glob(self):
        faltando = cofre.cobertura_faltante([".env*", "*.pem", "*.key",
                                             "id_rsa*"])
        self.assertEqual(faltando, [])


class TestCli(Base):
    def test_help(self):
        self.assertEqual(cli.main(["help"]), 0)

    def test_demo(self):
        self.assertEqual(cli.main(["demo"]), 0)

    def test_scan_limpo_exit_0(self):
        escrever(self.raiz, "README.md", "# oi\n")
        self.assertEqual(cli.main(["scan", str(self.raiz)]), 0)

    def test_scan_com_alta_exit_1(self):
        escrever(self.raiz, ".env", "A=1\n", 0o644)
        self.assertEqual(cli.main(["scan", str(self.raiz)]), 1)

    def test_scan_json_exit(self):
        escrever(self.raiz, "README.md", "# oi\n")
        self.assertEqual(cli.main(["scan", str(self.raiz), "--json"]), 0)

    def test_scan_pasta_invalida_exit_2(self):
        self.assertEqual(cli.main(["scan", str(self.raiz / "nada")]), 2)

    def test_comando_desconhecido_exit_2(self):
        self.assertEqual(cli.main(["abracadabra"]), 2)

    def test_grafico_gera_arquivo(self):
        destino = self.raiz / "g.svg"
        self.assertEqual(cli.main(["grafico", str(destino)]), 0)
        self.assertIn("<svg", destino.read_text(encoding="utf-8"))


class TestGrafico(Base):
    def test_svg_deterministico(self):
        self.assertEqual(grafico.gerar_svg(), grafico.gerar_svg())

    def test_svg_contem_valores_da_demo(self):
        svg = grafico.gerar_svg()
        self.assertIn("total 13 achados", svg)
        self.assertIn("permissao-frouxa", svg)

    def test_svg_sem_segredo(self):
        svg = grafico.gerar_svg()
        for falso in cofre.SEGREDOS_FALSOS:
            self.assertNotIn(falso, svg)

    def test_grafico_do_repo_igual_ao_gerado(self):
        arquivo = RAIZ / "assets" / "grafico.svg"
        if arquivo.exists():
            self.assertEqual(arquivo.read_text(encoding="utf-8"),
                             grafico.gerar_svg())


class TestWeb(Base):
    @classmethod
    def setUpClass(cls):
        cls.servidor = web.criar_servidor(porta=0)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, rota, metodo="GET", corpo=None):
        dados = None
        cabecalhos = {}
        if corpo is not None:
            dados = corpo if isinstance(corpo, bytes) else \
                json.dumps(corpo).encode("utf-8")
            cabecalhos["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{rota}", data=dados,
            headers=cabecalhos, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8")

    def test_pagina_inicial(self):
        codigo, corpo = self.pedir("/")
        self.assertEqual(codigo, 200)
        self.assertIn("ARA 411", corpo)
        self.assertIn("mostrador", corpo)

    def test_saude(self):
        codigo, corpo = self.pedir("/api/saude")
        self.assertEqual(codigo, 200)
        self.assertTrue(json.loads(corpo)["ok"])

    def test_demo_api(self):
        codigo, corpo = self.pedir("/api/demo")
        self.assertEqual(codigo, 200)
        dados = json.loads(corpo)
        self.assertEqual(dados["total"], 13)
        for falso in cofre.SEGREDOS_FALSOS:
            self.assertNotIn(falso, corpo)

    def test_scan_api(self):
        escrever(self.raiz, ".env", f"TOKEN={SEGREDO}\n", 0o644)
        codigo, corpo = self.pedir("/api/scan", "POST",
                                   {"pasta": str(self.raiz)})
        self.assertEqual(codigo, 200)
        self.assertGreater(json.loads(corpo)["total"], 0)
        self.assertNotIn(SEGREDO, corpo)

    def test_scan_sem_pasta_400(self):
        codigo, _ = self.pedir("/api/scan", "POST", {})
        self.assertEqual(codigo, 400)

    def test_scan_json_invalido_400(self):
        codigo, _ = self.pedir("/api/scan", "POST", b"{quebrado")
        self.assertEqual(codigo, 400)

    def test_scan_pasta_inexistente_400(self):
        codigo, _ = self.pedir("/api/scan", "POST",
                               {"pasta": str(self.raiz / "nada")})
        self.assertEqual(codigo, 400)

    def test_rota_desconhecida_404(self):
        codigo, _ = self.pedir("/api/abracadabra")
        self.assertEqual(codigo, 404)

    def test_get_scan_405(self):
        codigo, _ = self.pedir("/api/scan")
        self.assertEqual(codigo, 405)

    def test_put_405(self):
        codigo, _ = self.pedir("/api/scan", "PUT", {"pasta": "."})
        self.assertEqual(codigo, 405)

    def test_delete_405(self):
        codigo, _ = self.pedir("/", "DELETE")
        self.assertEqual(codigo, 405)

    def test_servidor_so_localhost(self):
        self.assertEqual(self.servidor.server_address[0], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
