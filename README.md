# ARA 411 Cofre

<p align="center"><img src="assets/logo.svg" alt="Logo do ARA 411 Cofre: porta circular de cofre antigo com volante de cinco raios e maçanetas de latão" width="180"></p>

<p align="center"><strong>Segredo em repouso, trancado de verdade.</strong></p>

<p align="center"><img src="assets/demo.gif" alt="Demonstração do ARA 411 Cofre: o volante gira, os ferrolhos recolhem, a porta circular abre e a câmara iluminada revela os achados mascarados no livro de registro" width="820"></p>

Auditoria **local** de configuração e segredos em repouso, em Python 3.12
só com a biblioteca padrão. Aponte para uma pasta e o Cofre diz onde há
segredo mal guardado: `.env` que pode ir para o repositório, chave ou
token em texto puro, permissão frouxa em arquivo sensível, backup de
configuração esquecido e `.gitignore` que não cobre o que devia.

O valor do segredo **nunca é impresso** — nem no terminal, nem no JSON,
nem na interface web. Cada achado traz só `arquivo:linha`, tipo,
severidade e uma máscara curta (por exemplo `AKIA…****`).

![Interface do Cofre com a porta circular aberta na dobradiça: câmara iluminada, prateleiras de caixas de arquivo e a folha do livro de registro com achados mascarados](assets/print.png)

## O que ele procura

| Tipo | O que é | Severidade |
|---|---|---|
| `env-versionavel` | `.env` (ou `.env.local` etc.) fora do `.gitignore` | alta |
| `sensivel-versionavel` | `id_rsa`, `credentials`, `.npmrc` etc. fora do `.gitignore` | alta |
| `permissao-frouxa` | arquivo sensível (`.env`, `*.pem`, `*.key`, `id_rsa`…) legível por grupo/outros | alta |
| `chave-aws` | padrão `AKIA…`/`ASIA…` de chave de acesso AWS | alta |
| `chave-privada` | cabeçalho `-----BEGIN … PRIVATE KEY-----` | alta |
| `jwt` | token no formato JWT (`eyJ….….…`) | alta |
| `bearer` | `Bearer <token>` em texto puro | alta |
| `token` | `token=`, `api_key=`, `client_secret=` e afins | alta |
| `senha` | `password=`, `passwd=`, `senha=` e afins | alta |
| `backup-de-config` | `*.bak`, `*.old`, `*.orig`, `*~` e cópias afins | média/alta |
| `gitignore-ausente` | não há `.gitignore` e há arquivo sensível na pasta | alta |
| `gitignore-incompleto` | `.gitignore` não cobre `.env`, `*.pem`, `*.key` e/ou `id_rsa` | média |

Detalhes que evitam alarme falso:

- `.env.example`/`.sample`/`.template` não são tratados como segredo;
- valores-marcador (`changeme`, `${VAR}`, `os.environ[...]`, `***`…)
  são ignorados;
- segredo dentro de arquivo sensível **já ignorado pelo git e com
  permissão 600** é registrado como severidade **baixa** — está onde
  deveria estar;
- `.git/`, `node_modules/`, `.venv/` e binários não são lidos;
  arquivos acima de 1 MB são pulados;
- o índice de risco vai de 0 a 100 (alta = 25, média = 10, baixa = 3,
  com teto) e o veredito é *cofre fechado*, *entreaberto* ou *aberto*.

## Demonstração (valores reais)

`bin/ara411 demo` monta uma árvore embutida com segredos **falsos e
óbvios**, audita e limpa a pasta temporária. Saída determinística:

> **⚠️ Aviso:** as strings de demonstração e de teste deste projeto são
> segredos **falsos**, montados em runtime por concatenação de propósito
> para não disparar o secret scanning. Nenhuma credencial real deve ser
> colocada neste repositório — e uma chave real vazada deve ser
> **revogada imediatamente** no provedor (apagar o arquivo não basta,
> pois ela continua no histórico).

```text
== ARA 411 Cofre — demonstração com segredos falsos ==
arquivos analisados: 7
achados: 13 (alta 12, média 1, baixa 0)
risco: 100/100 — cofre aberto

[ALTA ] .env                         env-versionavel        —                .env fora do .gitignore: pode ir para o repositório
[ALTA ] .env                         permissao-frouxa       —                permissão 644: grupo/outros podem ler; recomendado 600
[ALTA ] .env:2                       chave-aws              AKIA…****        padrão de chave-aws em texto puro
[ALTA ] .env:3                       token                  toke…****        padrão de token em texto puro
[ALTA ] .env.bak                     backup-de-config       —                cópia de backup esquecida; backups escapam do .gitignore
[ALTA ] .env.bak:2                   token                  toke…****        padrão de token em texto puro
[ALTA ] chaves/id_rsa                permissao-frouxa       —                permissão 644: grupo/outros podem ler; recomendado 600
[ALTA ] chaves/id_rsa                sensivel-versionavel   —                arquivo sensível fora do .gitignore
[ALTA ] chaves/id_rsa:1              chave-privada          -----BEGIN…****  padrão de chave-privada em texto puro
[ALTA ] config/app.json:2            jwt                    eyJh…****        padrão de jwt em texto puro
[ALTA ] config/settings.ini:3        senha                  senh…****        padrão de senha em texto puro
[ALTA ] config/settings.ini:5        bearer                 bear…****        padrão de bearer em texto puro
[MEDIA] .gitignore                   gitignore-incompleto   —                não cobre: .env, *.pem, *.key, id_rsa

Valores nunca são impressos: só arquivo:linha, tipo e máscara.
```

![Gráfico dos achados da demonstração por tipo](assets/grafico.svg)

## Como rodar

Requer Python 3.12+. Nenhuma dependência para instalar.

```sh
chmod +x bin/ara411        # se o bit executável se perder no caminho
./bin/ara411 demo          # demonstração com segredos falsos
./bin/ara411 scan ~/meu-projeto
./bin/ara411 scan ~/meu-projeto --json
./bin/ara411 serve         # interface em http://127.0.0.1:4110
./bin/ara411 grafico       # regenera assets/grafico.svg
./bin/ara411 help
```

Também há atalhos no `Makefile`: `make demo`, `make scan PASTA=...`,
`make serve`, `make grafico`, `make testes`.

Códigos de saída do `scan`: **0** sem achado de severidade alta,
**1** com achado alto (útil em script/CI local), **2** erro de uso ou
pasta inválida.

## Interface web e API

`./bin/ara411 serve` sobe a interface do cofre: uma **porta circular de
banco antigo** na parede de pedra, com rebites, ferrolhos, placa gravada
em arco, mostrador de combinação e um **volante de cinco raios** no
centro. Arraste o volante (ou clique nele, ou foque e aperte Enter) e ele
gira, os ferrolhos recolhem e a porta abre na dobradiça, revelando a
câmara iluminada com a folha do livro de registro — achados mascarados,
carimbo com o veredito e o risco. Os botões do console de latão sob o vão
fazem o mesmo sem arrasto, e há botão para fechar a porta de novo.
**somente em `127.0.0.1:4110`** (`--port N` muda a porta, nunca o host).

| Rota | Método | Resposta |
|---|---|---|
| `/` | GET | página do cofre (HTML) |
| `/api/saude` | GET | `{"ok": true, "servico": "ARA 411 Cofre", ...}` |
| `/api/demo` | GET | relatório da demonstração, mascarado |
| `/api/scan` | POST `{"pasta": "/caminho/local"}` | relatório da pasta, mascarado |

Erros em JSON: **400** para corpo inválido, campo `pasta` ausente ou
pasta inexistente; **404** para rota desconhecida; **405** para método
não permitido (inclusive `GET /api/scan`).

## Privacidade

- **Sem rede**: nada sai da máquina; o servidor escuta só no
  `127.0.0.1` e não faz requisição externa alguma.
- **Valor nunca aparece**: o segredo encontrado é mascarado na hora e
  descartado; relatório, JSON, gráfico e página só carregam a máscara.
  Há testes que garantem que a saída não contém o segredo.
- **Somente leitura**: a auditoria não altera, move nem apaga arquivo
  algum da pasta analisada; a demonstração usa pasta temporária própria
  e a remove ao terminar.
- Sem telemetria, sem cadastro, sem chave de API. É uma ferramenta da
  família 4xx: dev local e privado.

## Testes

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

São **73 testes** (`unittest`, só biblioteca padrão) cobrindo cada
padrão de detecção, máscaras, permissões, `.gitignore`, backups,
códigos de saída da CLI, gráfico determinístico, a API web
(200/400/404/405) e — o mais importante — a garantia de que nenhuma
saída contém o valor do segredo.

O CI (`.github/workflows/ci.yml`, `ubuntu-24.04`, Python 3.12) roda os
testes, a demonstração e confere `assets/grafico.svg` byte a byte
contra o gráfico regenerado.

## Estrutura

```text
ara411/
├── bin/ara411            lançador (demo, scan, serve, grafico, help)
├── src/
│   ├── cofre.py          varredura, padrões, máscaras, exemplo embutido
│   ├── cli.py            linha de comando
│   ├── web.py            servidor 127.0.0.1:4110 + página do cofre
│   └── grafico.py        gráfico SVG determinístico da demonstração
├── tests/test_cofre.py   73 testes unittest
├── tools/make_assets.py  gera print.png e demo.gif (Pillow, manutenção)
├── assets/               logo.svg, demo.gif, print.png, grafico.svg
├── Makefile              atalhos demo/scan/serve/grafico/testes
└── .github/workflows/    CI ubuntu-24.04
```

## Limitações

- É heurística por padrão (regex), não prova: pode haver falso positivo
  (um `token=` de mentira num documento) e falso negativo (segredo com
  formato incomum, codificado, ou partido em várias linhas). Não faz
  análise de entropia.
- Lê só o `.gitignore` da raiz da pasta auditada e entende um subconjunto
  dos padrões do git (nome, glob simples, pasta com `/`, caminho com `/`);
  negações com `!` são ignoradas.
- Não vasculha histórico do git, arquivos binários, arquivos acima de
  1 MB nem pastas como `.git/` e `node_modules/`.
- Permissões são as do POSIX (modo do arquivo); em sistemas sem esse
  conceito, esse achado pode não fazer sentido.
- Ele aponta o problema, mas não corrige: não edita `.gitignore`, não
  muda permissão e não revoga credencial. Achou segredo de verdade?
  Revogue/rotacione a credencial — apagar a linha não basta.
- Ao auditar a própria pasta do ARA 411, os segredos **falsos** da
  demonstração (em `src/cofre.py` e nos testes) são detectados, como
  devem ser: são óbvios de propósito e não valem nada.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
