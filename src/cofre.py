"""ARA 411 Cofre — auditoria local de configuração e segredos em repouso.

Só biblioteca padrão do Python 3.12. Sem rede: lê uma pasta local e aponta
onde há segredo mal guardado (arquivo:linha, tipo e máscara). O valor do
segredo nunca entra no relatório — ele é descartado logo após a máscara.

AVISO: as strings de demonstração deste módulo são segredos FALSOS,
montados em runtime por concatenação de propósito para não disparar o
secret scanning. Nenhuma credencial real deve ser colocada aqui; uma
chave real vazada deve ser revogada imediatamente no provedor.
"""

from __future__ import annotations

import fnmatch
import os
import re
import stat
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

NOME = "ARA 411 Cofre"
SLOGAN = "Segredo em repouso, trancado de verdade."
PORTA = 4110
HOST = "127.0.0.1"

# ---------------------------------------------------------------------------
# Padrões de segredo (o grupo 1 é sempre o valor, usado só para mascarar)
# ---------------------------------------------------------------------------

PADROES: list[tuple[str, str, re.Pattern[str]]] = [
    # (tipo, severidade, regex)
    ("chave-aws", "alta", re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b")),
    ("chave-privada", "alta",
     re.compile(r"(-----BEGIN " r"(?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----)")),
    ("jwt", "alta",
     re.compile(r"\b(eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,})\b")),
    ("bearer", "alta",
     re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/=-]{12,})")),
    ("token", "alta",
     re.compile(r"(?i)[A-Za-z0-9_-]*?(?:api[_-]?key|access[_-]?token|"
                r"auth[_-]?token|client[_-]?secret|secret[_-]?key|token|"
                r"secret)[A-Za-z0-9_-]*\s*[:=]\s*"
                r"[\"']?([^\s\"',;}\]]{8,})")),
    ("senha", "alta",
     re.compile(r"(?i)[A-Za-z0-9_-]*?(?:password|passwd|pwd|senha)"
                r"[A-Za-z0-9_-]*\s*[:=]\s*"
                r"[\"']?([^\s\"',;}\]]{4,})")),
]

# Valores que são claramente marcadores, não segredos de verdade.
_PLACEHOLDERS = (
    "changeme", "change-me", "your-", "your_", "seu-", "seu_", "xxx",
    "***", "<", "${", "{{", "process.env", "os.environ", "os.getenv",
    "null", "none", "undefined", "placeholder", "redacted", "mascarado",
)

PASTAS_IGNORADAS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", ".tox",
    "dist", "build", ".mypy_cache", ".pytest_cache", ".idea",
}

EXTENSOES_BINARIAS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz",
    ".tar", ".xz", ".bz2", ".7z", ".woff", ".woff2", ".ttf", ".otf",
    ".mp3", ".mp4", ".mov", ".avi", ".exe", ".dll", ".so", ".dylib",
    ".pyc", ".class", ".jar", ".webp", ".bmp", ".db", ".sqlite",
}

TAMANHO_MAXIMO = 1_000_000  # arquivos maiores que 1 MB não são lidos

# Nomes de arquivo sensível por natureza.
_NOMES_SENSIVEIS = {
    "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials",
    ".npmrc", ".pypirc", ".netrc",
}
_EXT_SENSIVEIS = {".pem", ".key", ".p12", ".pfx", ".keystore"}
_ENV_EXEMPLO = (".env.example", ".env.sample", ".env.template", ".env.dist")

# O que um .gitignore saudável deveria cobrir.
COBERTURA_ESPERADA = (".env", "*.pem", "*.key", "id_rsa")


def mascarar(valor: str) -> str:
    """Máscara curta e irreversível: 4 primeiros caracteres + reticências."""
    valor = valor.strip().strip("\"'")
    if valor.startswith("-----BEGIN"):
        return "-----BEGIN…****"
    if len(valor) <= 4:
        return "****"
    return valor[:4] + "…****"


def _eh_placeholder(valor: str) -> bool:
    baixo = valor.strip().strip("\"'").lower()
    if not baixo:
        return True
    if set(baixo) <= {"*", "x", ".", "-"}:
        return True
    return any(marca in baixo for marca in _PLACEHOLDERS)


def eh_env_sensivel(nome: str) -> bool:
    """True para .env / .env.local etc., False para .env.example e afins."""
    baixo = nome.lower()
    if baixo in _ENV_EXEMPLO or baixo.endswith((".example", ".sample",
                                                 ".template", ".dist",
                                                 ".bak", ".backup", ".old")):
        return False
    return baixo == ".env" or baixo.startswith(".env.")


def eh_sensivel(caminho: Path) -> bool:
    nome = caminho.name
    if eh_env_sensivel(nome):
        return True
    if nome in _NOMES_SENSIVEIS:
        return True
    # id_rsa.pub é chave pública: não é segredo.
    if nome.endswith(".pub"):
        return False
    return caminho.suffix.lower() in _EXT_SENSIVEIS


def eh_backup(nome: str) -> bool:
    baixo = nome.lower()
    if baixo.endswith("~"):
        return True
    return baixo.endswith((".bak", ".backup", ".old", ".orig", ".save",
                           ".swp", ".env.bak"))


# ---------------------------------------------------------------------------
# .gitignore
# ---------------------------------------------------------------------------

def ler_gitignore(raiz: Path) -> list[str] | None:
    """Padrões do .gitignore da raiz, ou None se ele não existe."""
    arquivo = raiz / ".gitignore"
    if not arquivo.is_file():
        return None
    try:
        linhas = arquivo.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    padroes = []
    for linha in linhas:
        linha = linha.strip()
        if linha and not linha.startswith("#") and not linha.startswith("!"):
            padroes.append(linha)
    return padroes


def _casa(padrao: str, rel: str) -> bool:
    """Casa um padrão simples de .gitignore contra um caminho relativo."""
    padrao = padrao.strip()
    if not padrao:
        return False
    nome = rel.rsplit("/", 1)[-1]
    if padrao.endswith("/"):
        pasta = padrao.rstrip("/")
        return rel == pasta or rel.startswith(pasta + "/") or ("/" + pasta + "/") in ("/" + rel)
    if padrao.startswith("/"):
        padrao = padrao[1:]
        return fnmatch.fnmatch(rel, padrao) or fnmatch.fnmatch(rel, padrao + "/*")
    if "/" in padrao:
        return (fnmatch.fnmatch(rel, padrao)
                or fnmatch.fnmatch(rel, "**/" + padrao)
                or fnmatch.fnmatch(rel, padrao + "/*"))
    # Sem barra: casa o nome em qualquer nível (semântica do git).
    return fnmatch.fnmatch(nome, padrao) or fnmatch.fnmatch(rel, padrao)


def esta_ignorado(rel: str, padroes: list[str] | None) -> bool:
    if not padroes:
        return False
    return any(_casa(p, rel) for p in padroes)


def cobertura_faltante(padroes: list[str] | None) -> list[str]:
    """Quais itens esperados o .gitignore ainda não cobre."""
    if padroes is None:
        return list(COBERTURA_ESPERADA)
    faltando = []
    for item in COBERTURA_ESPERADA:
        # Testa com um caminho de exemplo daquele tipo.
        exemplo = {"*.pem": "chave.pem", "*.key": "chave.key"}.get(item, item)
        if not esta_ignorado(exemplo, padroes):
            faltando.append(item)
    return faltando


# ---------------------------------------------------------------------------
# Achados e relatório
# ---------------------------------------------------------------------------

_ORDEM_SEVERIDADE = {"alta": 0, "media": 1, "baixa": 2}


@dataclass
class Achado:
    arquivo: str
    linha: int | None
    tipo: str
    severidade: str
    mascara: str
    detalhe: str

    def para_dict(self) -> dict:
        return {
            "arquivo": self.arquivo,
            "linha": self.linha,
            "tipo": self.tipo,
            "severidade": self.severidade,
            "mascara": self.mascara,
            "detalhe": self.detalhe,
        }

    def local(self) -> str:
        return f"{self.arquivo}:{self.linha}" if self.linha else self.arquivo


@dataclass
class Relatorio:
    pasta: str
    arquivos_analisados: int = 0
    achados: list[Achado] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.achados)

    def por_severidade(self) -> dict[str, int]:
        conta = {"alta": 0, "media": 0, "baixa": 0}
        for achado in self.achados:
            conta[achado.severidade] += 1
        return conta

    def por_tipo(self) -> dict[str, int]:
        conta: dict[str, int] = {}
        for achado in self.achados:
            conta[achado.tipo] = conta.get(achado.tipo, 0) + 1
        return dict(sorted(conta.items()))

    @property
    def risco(self) -> int:
        """Índice de risco 0–100 (alta=25, média=10, baixa=3, com teto)."""
        sev = self.por_severidade()
        return min(100, sev["alta"] * 25 + sev["media"] * 10 + sev["baixa"] * 3)

    @property
    def veredito(self) -> str:
        if self.total == 0:
            return "cofre fechado"
        if self.por_severidade()["alta"]:
            return "cofre aberto"
        return "cofre entreaberto"

    def para_dict(self) -> dict:
        return {
            "pasta": self.pasta,
            "arquivos_analisados": self.arquivos_analisados,
            "total": self.total,
            "risco": self.risco,
            "veredito": self.veredito,
            "por_severidade": self.por_severidade(),
            "por_tipo": self.por_tipo(),
            "achados": [a.para_dict() for a in self.achados],
        }


# ---------------------------------------------------------------------------
# Varredura
# ---------------------------------------------------------------------------

def _ler_texto(caminho: Path) -> str | None:
    try:
        if caminho.stat().st_size > TAMANHO_MAXIMO:
            return None
        dados = caminho.read_bytes()
    except OSError:
        return None
    if b"\x00" in dados:
        return None
    return dados.decode("utf-8", errors="replace")


def _achados_de_conteudo(rel: str, texto: str, protegido: bool) -> list[Achado]:
    """Procura padrões linha a linha; o valor nunca sai daqui."""
    achados: list[Achado] = []
    vistos: set[tuple[int, str]] = set()
    for numero, linha in enumerate(texto.splitlines(), start=1):
        for tipo, severidade, regex in PADROES:
            for encontro in regex.finditer(linha):
                valor = encontro.group(1)
                if _eh_placeholder(valor):
                    continue
                chave = (numero, valor)
                if chave in vistos:
                    continue  # ex.: token=AKIA… casa dois padrões; vale o 1º
                vistos.add(chave)
                sev = severidade
                detalhe = f"padrão de {tipo} em texto puro"
                if protegido and sev == "alta":
                    # Dentro de arquivo sensível já ignorado e fechado (600),
                    # o segredo está onde deveria: registra, sem alarme.
                    sev = "baixa"
                    detalhe += " (arquivo ignorado pelo git e com permissão 600)"
                achados.append(Achado(rel, numero, tipo, sev,
                                      mascarar(valor), detalhe))
                # valor sai de cena aqui: só a máscara segue adiante.
    return achados


def escanear(pasta: str | Path) -> Relatorio:
    raiz = Path(pasta).expanduser()
    if not raiz.exists():
        raise FileNotFoundError(f"pasta não encontrada: {pasta}")
    if not raiz.is_dir():
        raise NotADirectoryError(f"não é uma pasta: {pasta}")

    padroes_ignore = ler_gitignore(raiz)
    relatorio = Relatorio(pasta=str(raiz))
    tem_sensivel = False

    for dirpath, dirnames, filenames in os.walk(raiz):
        dirnames[:] = sorted(d for d in dirnames if d not in PASTAS_IGNORADAS)
        for nome in sorted(filenames):
            caminho = Path(dirpath) / nome
            rel = caminho.relative_to(raiz).as_posix()
            sensivel = eh_sensivel(caminho)
            ignorado = esta_ignorado(rel, padroes_ignore)
            try:
                modo = stat.S_IMODE(caminho.stat().st_mode)
            except OSError:
                continue
            frouxo = bool(modo & 0o044)

            if sensivel:
                tem_sensivel = True
                if eh_env_sensivel(nome) and not ignorado:
                    relatorio.achados.append(Achado(
                        rel, None, "env-versionavel", "alta", "—",
                        ".env fora do .gitignore: pode ir para o repositório"))
                elif sensivel and not ignorado and nome in _NOMES_SENSIVEIS:
                    relatorio.achados.append(Achado(
                        rel, None, "sensivel-versionavel", "alta", "—",
                        "arquivo sensível fora do .gitignore"))
                if frouxo:
                    relatorio.achados.append(Achado(
                        rel, None, "permissao-frouxa", "alta", "—",
                        f"permissão {modo:03o}: grupo/outros podem ler; "
                        "recomendado 600"))

            if eh_backup(nome):
                base_sensivel = eh_sensivel(Path(nome.split(".bak")[0])) \
                    or "env" in nome.lower() or "config" in nome.lower()
                relatorio.achados.append(Achado(
                    rel, None, "backup-de-config",
                    "alta" if base_sensivel else "media", "—",
                    "cópia de backup esquecida; backups escapam do .gitignore"))

            if caminho.suffix.lower() in EXTENSOES_BINARIAS:
                continue
            texto = _ler_texto(caminho)
            if texto is None:
                continue
            relatorio.arquivos_analisados += 1
            protegido = sensivel and ignorado and not frouxo
            relatorio.achados.extend(
                _achados_de_conteudo(rel, texto, protegido))

    if tem_sensivel:
        if padroes_ignore is None:
            relatorio.achados.append(Achado(
                ".gitignore", None, "gitignore-ausente", "alta", "—",
                "não há .gitignore e há arquivo sensível na pasta"))
        else:
            faltando = cobertura_faltante(padroes_ignore)
            if faltando:
                relatorio.achados.append(Achado(
                    ".gitignore", None, "gitignore-incompleto", "media", "—",
                    "não cobre: " + ", ".join(faltando)))

    relatorio.achados.sort(key=lambda a: (_ORDEM_SEVERIDADE[a.severidade],
                                          a.arquivo, a.linha or 0, a.tipo))
    return relatorio


def formatar_relatorio(relatorio: Relatorio, titulo: str | None = None) -> str:
    sev = relatorio.por_severidade()
    linhas = [
        f"== {NOME} — {titulo or relatorio.pasta} ==",
        f"arquivos analisados: {relatorio.arquivos_analisados}",
        f"achados: {relatorio.total} "
        f"(alta {sev['alta']}, média {sev['media']}, baixa {sev['baixa']})",
        f"risco: {relatorio.risco}/100 — {relatorio.veredito}",
        "",
    ]
    if not relatorio.achados:
        linhas.append("Nenhum segredo mal guardado. Cofre fechado.")
    for achado in relatorio.achados:
        linhas.append(
            f"[{achado.severidade.upper():5}] {achado.local():28} "
            f"{achado.tipo:22} {achado.mascara:16} {achado.detalhe}")
    linhas.append("")
    linhas.append("Valores nunca são impressos: só arquivo:linha, tipo e máscara.")
    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# Exemplo embutido — AVISO: segredos FALSOS, só para demonstração
# ---------------------------------------------------------------------------
# As strings abaixo são segredos FALSOS e óbvios, montados em runtime por
# concatenação de pedaços de propósito, para não disparar o secret
# scanning do GitHub com literais em formato de credencial no código-fonte.
# NENHUMA credencial real deve ser colocada aqui ou em qualquer arquivo
# deste repositório. Se uma chave real vazar, revogue-a imediatamente no
# provedor (apagar o arquivo não basta: ela continua no histórico).


def _montar_falso(*partes: str) -> str:
    """Monta um segredo falso de demonstração a partir de pedaços.

    Existe só para os valores fictícios não aparecerem como literal em
    formato de credencial no código-fonte (ver aviso acima).
    """
    return "".join(partes)


SEGREDOS_FALSOS = [
    _montar_falso('AKIAFA', 'KEFAKE', 'FAKEFA', 'KE'),
    _montar_falso('token-', 'falso-', 'de-exe', 'mplo-4', '110'),
    _montar_falso('senha-', 'falsa-', 'de-exe', 'mplo-4', '11'),
    _montar_falso('bearer', '-falso', '-de-ex', 'emplo-', '4110'),
    _montar_falso('eyJhbG', 'ciOiJu', 'b25lIn', '0.eyJk', 'ZW1vIj', 'oiZmFs', 'c28ifQ', '.assin', 'atura-', 'falsa-', '411'),
]

_CABECALHO_CHAVE_FALSA = _montar_falso('-----B', 'EGIN O', 'PENSSH', ' PRIVA', 'TE KEY', '-----')
_RODAPE_CHAVE_FALSA = _montar_falso('-----E', 'ND OPE', 'NSSH P', 'RIVATE', ' KEY--', '---')


def montar_exemplo(raiz: Path) -> Path:
    """Cria a árvore de exemplo com segredos falsos óbvios."""
    projeto = raiz / "projeto-exemplo"
    (projeto / "config").mkdir(parents=True)
    (projeto / "chaves").mkdir()

    (projeto / ".env").write_text(
        "# exemplo FALSO do ARA 411 — nenhum valor real aqui\n"
        f"AWS_ACCESS_KEY_ID={SEGREDOS_FALSOS[0]}\n"
        f"API_TOKEN={SEGREDOS_FALSOS[1]}\n", encoding="utf-8")
    (projeto / ".env.bak").write_text(
        "# backup esquecido (falso)\n"
        f"API_TOKEN={SEGREDOS_FALSOS[1]}\n",
        encoding="utf-8")
    (projeto / ".gitignore").write_text(
        "node_modules/\n__pycache__/\n", encoding="utf-8")
    (projeto / "config" / "settings.ini").write_text(
        "[banco]\nhost = localhost\n"
        f"password = {SEGREDOS_FALSOS[2]}\n"
        f"[api]\nauthorization = Bearer {SEGREDOS_FALSOS[3]}\n",
        encoding="utf-8")
    (projeto / "config" / "app.json").write_text(
        '{\n  "sessao": "' + SEGREDOS_FALSOS[4] + '"\n}\n',
        encoding="utf-8")
    (projeto / "chaves" / "id_rsa").write_text(
        _CABECALHO_CHAVE_FALSA + "\n"
        "material-falso-de-exemplo-sem-valor-nenhum\n"
        + _RODAPE_CHAVE_FALSA + "\n", encoding="utf-8")
    (projeto / "README.md").write_text(
        "# projeto-exemplo\n\nÁrvore falsa do ARA 411 Cofre.\n",
        encoding="utf-8")
    for sensivel in (".env", ".env.bak", "chaves/id_rsa"):
        os.chmod(projeto / sensivel, 0o644)  # frouxo de propósito
    return projeto


def relatorio_demo() -> Relatorio:
    """Escaneia o exemplo embutido numa pasta temporária e limpa depois."""
    with tempfile.TemporaryDirectory(prefix="ara411-demo-") as tmp:
        projeto = montar_exemplo(Path(tmp))
        relatorio = escanear(projeto)
        relatorio.pasta = "projeto-exemplo (embutido, segredos falsos)"
        return relatorio


def demo_texto() -> str:
    return formatar_relatorio(relatorio_demo(),
                              titulo="demonstração com segredos falsos")
