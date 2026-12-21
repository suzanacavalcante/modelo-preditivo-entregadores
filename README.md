# Modelo preditivo de disponibilidade de entregadores em dia de jogo

> **Status: planejamento concluído; F0-01 e F0-02 concluídas (PRs #43 e #44); F0-03 em revisão (PR #45).** O repositório tem a documentação (visão, requisitos, arquitetura, dados, decisões e plano de ação), o esqueleto instalável (pacote `propensao`, cinco scripts finos e testes), a configuração TOML validada, as sementes por componente e os logs padronizados. As etapas do pipeline ainda **não têm lógica** (terminam com código 2) e não existem resultados. Tudo o que está descrito como "será" é plano.

## O que é

Projeto de **estudo** (pós-graduação em Arquitetura de Software), em pequena escala, com **dados 100% sintéticos**. A ideia é inspirada em um relato público sobre plataformas de entrega: em dia de jogo, parte dos entregadores deixa de aceitar corridas para assistir à partida do seu time. O projeto **não tem afiliação com nenhuma empresa, não usa dados reais e não verifica o que qualquer empresa faça de fato**.

## Objetivo

Dado um entregador e uma hora, estimar a **probabilidade de aceitar corrida** e derivar um **fator de propensão** (entre 0,3 e 1) que um despacho fictício poderia usar para priorizar quem tem maior chance de aceitar. O fator só prioriza: o piso de 0,3 evita zerar a chance de qualquer entregador.

O que o projeto pretende demonstrar:

- pipeline reprodutível de ponta a ponta (dados sintéticos, features sem vazamento, treino, avaliação e fator);
- comparação do modelo com três comparadores (taxa média do entregador, regra simples e o mesmo modelo sem informação de jogo);
- documentação honesta dos limites. Como o efeito do jogo é **plantado** pelo gerador, o modelo só pode recuperar um efeito de força conhecida; o relatório final deve declarar essa circularidade (ver `docs/visao.md`, OBJ-02).

## Arquitetura planejada

Monólito modular em forma de biblioteca Python (`src/propensao`), com núcleo funcional sem I/O e cinco scripts numerados finos (decisão no [ADR 0009](docs/adr/0009-biblioteca-e-scripts-finos.md)). Modelo: `HistGradientBoostingClassifier` (scikit-learn), alvo `aceitou` ([ADR 0007](docs/adr/0007-gradient-boosting.md), [ADR 0002](docs/adr/0002-alvo-do-modelo.md)).

```mermaid
flowchart LR
    CFG["config/*.toml"] --> S1
    S1["01_gerar_dados"] --> S2["02_features (split e features)"]
    S2 --> S3["03_treinar"]
    S3 --> S4["04_avaliar"]
    S4 --> S5["05_fator_propensao"]
    LIB["Biblioteca src/propensao"] -.-> S1
    LIB -.-> S2
    LIB -.-> S3
    LIB -.-> S4
    LIB -.-> S5
```

As entradas, saídas e requisitos de cada script estão em [`docs/hld.md`](docs/hld.md) (seção 3, "Mapeamento scripts, saídas e requisitos"). O diagrama é um resumo.

## Como será executado (quando existir)

A execução do pipeline ainda **não é possível**: há apenas o esqueleto instalável (seção "Instalação do esqueleto" abaixo), a validação da configuração (seção "Configuração") e os logs padronizados (seção "Logs e erros"). O plano completo é: ambiente `venv` com Python 3.12 ou superior, `pip install -r requirements.txt` e `pip install -e .[dev]`, scripts numerados de 01 a 05 com `--config` e `--semente`, e um comando único de qualidade, `python tools/ci_local.py`, executado também na CI (GitHub Actions). O roteiro completo de execução (01 a 05 e o comando de qualidade) será publicado e verificado na issue F5-01; por ora, só a instalação do esqueleto, a validação da configuração e os logs, descritos abaixo, são suportados.

### Instalação do esqueleto (F0-01)

Já é possível instalar o pacote e ver a ajuda dos scripts (as etapas ainda não têm lógica e terminam com código 2 e mensagem "não implementada"):

```
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install -U pip
pip install -r requirements.txt
pip install -e .[dev]
python scripts/01_gerar_dados.py --help
pytest
```

### Configuração (F0-02)

Os scripts leem `config/padrao.toml` (ou o arquivo dado em `--config`, por exemplo `config/teste.toml`, de volume reduzido) e o `referencia.toml` **da mesma pasta** (times, clássicos, campeonatos, horários e turnos fictícios). `--semente` sobrescreve `[geral].semente`. Configuração ausente ou inválida é recusada com mensagem em português e código de saída 3 (2 continua sendo uso incorreto ou etapa não implementada). Os valores de `[efeito]`, `[avaliacao]` e `[fator]` são **provisórios** até a issue F0-05; a grade de `[modelo]` é provisória até a F3-01. `[validacao]` só pode afrouxar os limites dos requisitos com `permitir_limites_frouxos = true` (como no `teste.toml`); nesse caso a carga emite um aviso listando o que foi afrouxado. Sem a chave, a carga é recusada com código 3.

### Logs e erros (F0-03)

Cada execução de script grava `logs/etapa_NN_<carimbo>.log` na pasta atual e mostra o mesmo texto no console (stderr), em `chave=valor`: semente, hash da configuração, duração e código de saída. Tamanhos de tabelas e caminhos de saída serão registrados pelas etapas quando tiverem lógica. Os logs não registram dados individuais nem caminhos absolutos: arquivos de fora da pasta aparecem como `<externo>/nome` e, em texto livre, um caminho absoluto desconhecido vira `<caminho externo>`, junto com o que vem depois dele na mesma mensagem ou valor; os limites dessa proteção estão no ADR 0012. Códigos de saída: 0 sucesso, 1 erro inesperado, 2 uso incorreto ou etapa não implementada, 3 configuração inválida, 4 erro de geração, 5 erro de dados, 130 interrompido com Ctrl+C.

### Qualidade e CI (F0-04)

`python tools/ci_local.py` roda, nesta ordem: `ruff check` (inclui docstring em função pública, RNF-09), `ruff format --check`, `mypy`, `import-linter` (contratos de camadas e de dependência entre pacotes, em `[tool.importlinter]` do `pyproject.toml`), tamanho de módulo (até 300 linhas, RNF-11), privacidade (nenhum arquivo de dados, modelo, relatório, log ou segredo versionado, em qualquer pasta, RNF-08; `.env.example` é permitido; a checagem de colunas entra na F1-11) e `pytest` com cobertura mínima de 80% sobre `src/propensao` (sem `infra/graficos.py`). Todos os passos rodam mesmo se um falhar; o código de saída é 0 só se todos passarem. `--rapido` pula a cobertura; `--aceitacao` inclui os testes de marcador `lento` (por padrão, excluídos). Requer o ambiente do passo "Instalação do esqueleto" (extra `dev`; sem ele o comando avisa para rodar `pip install -e .[dev]`) e ser executado na raiz de um clone git. A CI (`.github/workflows/ci.yml`: um job, Ubuntu, Python 3.12) executa exatamente esse comando. Recomenda-se proteger a branch `main` exigindo o check `qualidade` (configuração do repositório, feita pelo dono).

## Roadmap

Seis fases (F0 a F5) e 42 issues (41 no MVP, 1 fora dele), com prazo-alvo de 3 meses. Veja [`ROADMAP.md`](ROADMAP.md), o [plano de ação](docs/plano-de-acao.md), as [issues](../../issues) e os [milestones](../../milestones).

## Documentação

| Documento | Conteúdo |
|---|---|
| [`docs/visao.md`](docs/visao.md) | Contexto, definições operacionais, objetivos e métricas |
| [`docs/requisitos.md`](docs/requisitos.md) | Requisitos funcionais e não funcionais, regras de negócio |
| [`docs/backlog-inicial.md`](docs/backlog-inicial.md) | Épicos, histórias, perguntas abertas e decididas |
| [`docs/hld.md`](docs/hld.md) | Arquitetura de alto nível (C4, fluxo de dados, qualidade) |
| [`docs/dados.md`](docs/dados.md) | Modelo de dados, dicionário, validações, geração sintética |
| [`docs/adr/`](docs/adr) | Decisões de arquitetura (ADR 0001 a 0014) |
| [`docs/seguranca-privacidade.md`](docs/seguranca-privacidade.md) | Segurança, privacidade e uso ético |
| [`docs/plano-de-acao.md`](docs/plano-de-acao.md) | Fases, issues, riscos, DoR e DoD |
| [`docs/das.md`](docs/das.md) | Rastreabilidade requisito, decisão, componente, issue e teste |

## Privacidade e uso ético

Nenhum dado pessoal real. O fator é apenas um estudo e não deve ser usado para penalizar pessoas (piso de 0,3). Detalhes em [`docs/seguranca-privacidade.md`](docs/seguranca-privacidade.md).

## Licença

Ainda não definida (a definir pela autora antes de aceitar contribuições externas).
