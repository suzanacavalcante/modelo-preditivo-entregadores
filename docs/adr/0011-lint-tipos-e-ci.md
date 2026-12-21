# ADR 0011: Lint, tipos, fitness functions e CI

Status: Aceito (aprovado pelo usuário no planejamento) | Requisitos: RNF-03, RNF-04, RNF-09, RNF-11, RNF-10, US-01, DoD itens 2 a 4

## Contexto
RNF-03: um único comando local executa lint, formatação, mypy nas funções públicas e testes, com cobertura >= 80%. RNF-09: docstring em função pública. O desenvolvedor usa Windows; a CI será no Ubuntu.

## Alternativas
- Lint/format: **ruff** vs. flake8 + black + isort vs. pylint. Escolhida: ruff.
- Tipos: **mypy** (exigido por RNF-03).
- Comando único: **`tools/ci_local.py`** (Python) vs. Makefile (inviável no Windows), nox/tox (dependência a mais).
- CI remota: **GitHub Actions, um único job em Ubuntu** vs. matriz Ubuntu + Windows (custo e complexidade sem requisito além de RNF-10, coberto por `pathlib` e pela execução local) vs. nenhuma.

## Decisão
- `ruff`: seleção `E,F,I,B,UP,N,D,SIM` (`D` para docstrings públicas, convenção Google em português); `ruff format`.
- `mypy`: `disallow_untyped_defs`, `warn_return_any` em `src/propensao`; testes e scripts com regras leves; `pandas-stubs`.
- `import-linter`: **um contrato curto**: camadas (scripts -> pipeline -> domínio -> núcleo; domínio não importa `infra`) e `modelagem`/`fator` não importam o pacote `observacoes`. É rede de proteção. O anti-vazamento real é **por dado**: whitelist de features em `nucleo/esquema.py` (exclui colunas latentes, `online` do mesmo instante e `taxa_aceite_base`), a modelagem receber da config só `modelo`, `avaliacao`, `fator` e `features` (nunca `[efeito]`) e os testes de perturbação (RNF-05).
- `tools/ci_local.py`: ruff check, ruff format --check, mypy, import-linter, tamanho de módulos (<= ~300 linhas), checagem de privacidade (RNF-08), pytest com `--cov-fail-under=80`; opções `--rapido` e `--aceitacao`. Só biblioteca padrão.
- GitHub Actions: um workflow, **um job em ubuntu-latest, Python 3.12**, executando `python tools/ci_local.py`; ações oficiais por tag; `permissions: contents: read`. Fora por ora: matriz de SO, job de auditoria, Dependabot e workflow manual de aceitação (a aceitação roda localmente, `--aceitacao`).
- Cobertura mede `src/propensao`; `infra/graficos.py` fica fora do gate, com *smoke test*.

## Detalhes da implementação (F0-04)
- O "contrato curto" do import-linter ficou em quatro contratos de poucas linhas em `[tool.importlinter]` (`pyproject.toml`), um `layers` e três `forbidden`: camadas `pipeline -> infra -> nucleo`; os cinco pacotes de domínio não importam `infra` nem `pipeline`; `nucleo` e `infra` não importam os cinco pacotes de domínio; `modelagem` e `fator` não importam `observacoes`. O HLD (seção 2) mostra o domínio como uma camada só; não se usou um contrato de camadas com o domínio no meio porque as irmãs do domínio podem depender entre si (o contrato de camadas as trataria como independentes).
- Todos os passos de `ci_local.py` rodam mesmo quando um falha, para mostrar o conjunto completo de problemas; o código de saída é 1 se algum falhar. Ferramentas são chamadas por `sys.executable -m`, usando o ambiente ativo.
- Tamanho de módulo vale para `src`, `scripts` e `tools` (não `tests`). A privacidade usa `git ls-files` (exige clone git) e recusa arquivos com extensão de dados ou em `data/`, `models/`, `reports/`, `logs/`.
- O marcador `lento` foi registrado em `[tool.pytest.ini_options]`; sem `--aceitacao`, `-m "not lento"`. A exclusão de `infra/graficos.py` da cobertura está em `[tool.coverage.run]`.
- As ferramentas de lint do extra `dev` (ruff, mypy, import-linter, pytest, pytest-cov) usam `~=` a partir das versões validadas (ruff 0.17.8, mypy 2.5.0, import-linter 2.18, pytest 9.2, pytest-cov 7.1): uma versão nova de formatação ou de regra não deixa a CI vermelha sem mudança de código; subir a faixa é decisão explícita. Não há lock com hashes (ADR 0010).
- A privacidade falha, e não passa em branco, se o comando não rodar na raiz de um clone git ou se o git não listar arquivos; também recusa segredos (`.env*` exceto `.env.example`, `.pem`, `.key`). Um passo que levanta exceção vira `FALHOU` e os demais seguem; a saída usa `errors="replace"` para nomes fora da codificação do console.
- Avisos (`warnings`) de bibliotecas continuam fora do saneamento (limite da F0-03; avaliar `logging.captureWarnings` na F1).

## Consequências
Positivas: um comando local = CI; regras arquiteturais executáveis; poucas ferramentas.
Negativas: um só SO na CI: problemas de Windows aparecem só localmente; ações por tag (não por SHA) aceitam o risco de tag móvel (ações oficiais, mitigado por `contents: read`); `mypy` com pandas deixa `Any` residual; import-linter é uma dependência de dev; manter `ci_local.py` é código extra; ruff `D` pode irritar em funções triviais; a CI exige repositório no GitHub (criação é do tech lead).
