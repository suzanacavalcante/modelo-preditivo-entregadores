# HLD: Arquitetura de alto nível

Versão 0.2 (alinhamento do tech lead: ADR 0014 e fases) | Autor: arquiteto de software | Base: `visao.md`, `requisitos.md`, `backlog-inicial.md` (v0.5, aprovados)

Este documento decide **como** o projeto será construído. Cada decisão aponta para requisitos (RF, RNF, RN, US, OBJ) e para um ADR em `docs/adr/`. Segurança e privacidade: `docs/seguranca-privacidade.md`. Detalhe da camada de dados (esquema, dicionário, validações, Q-04): engenheiro de dados (seção 11).

## 1. Resumo das decisões

| Tema | Decisão | ADR |
|---|---|---|
| Estilo | **Monólito modular em forma de biblioteca Python** (`src/propensao`), com núcleo funcional (sem I/O) e casca imperativa (I/O, scripts). Contextos DDD leves viram subpacotes | 0009 |
| Scripts | Cinco scripts numerados **finos** (≤ ~30 linhas): argumentos, configuração, chamada a `propensao.pipeline.etapa_NN` | 0009, 0003 |
| Python | `>=3.12` (confirmado pelo usuário); desenvolvimento local em Windows e CI em Ubuntu, ambos em 3.12 | 0004 |
| Modelo | `HistGradientBoostingClassifier` (scikit-learn); alvo = `aceitou` (estágio único) | 0007, 0002 |
| Dados | CSV determinístico (hash), JSON para metadados e manifestos, `joblib` para o artefato do modelo | 0001 |
| Avaliação | Split por data 60/20/20, bootstrap por dia (1000), ECE com 10 bins por quantil | 0008, 0006 |
| Fator | `clip(p_com / max(p_sem, eps), piso, 1)`, com neutralidade por regra antes do modelo | 0005, 0013 |
| Qualidade | ruff (lint + formato), mypy, import-linter, pytest + cobertura; um comando local `python tools/ci_local.py`; GitHub Actions executa o mesmo comando | 0011 |
| Ambiente | venv + pip + `pyproject.toml` + `requirements.txt` com versões `==` do ambiente validado | 0010 |
| Config | Um TOML validado para dataclasses imutáveis; semente única derivada por `SeedSequence` | 0012 |

## 2. Estilo arquitetural

| Opção | Prós | Contras | Veredito |
|---|---|---|---|
| **A. Monólito modular (biblioteca) + scripts finos** | Simples, testável sem rodar scripts, um processo, um venv; mapeia direto nos contextos de domínio; permite API futura (RF-25) reaproveitando a biblioteca | Fronteiras entre módulos dependem de disciplina (mitigada por import-linter) | **Escolhida** |
| B. Quatro a cinco scripts independentes com código próprio | Mais próximo do "literal" de RF-26 | Duplicação (a regra de sobreposição de jogo seria usada no gerador e nas features), difícil de testar e de checar cobertura | Rejeitada |
| C. Serviços (gerador, treino, fator) | Fronteiras fortes | Sem requisito que exija (sem API, fila ou concorrência no MVP); custo e complexidade altos para uma pessoa e 3 meses | Rejeitada |

**Padrões internos.** Hexagonal, Clean e Onion completos (portas e adaptadores para tudo) são excessivos: o sistema só tem arquivos locais como "mundo externo". Adotamos a essência: **regra de dependência apontando para dentro** e **núcleo funcional, casca imperativa**:

```
scripts/ (casca)  ->  pipeline/ (casos de uso)  ->  dominio (entregadores, jogos, observacoes, modelagem, fator)  ->  nucleo
                                |
                                +-> infra/ (CSV, hash, log, artefato, gráficos)   [infra depende de nucleo; o domínio nunca importa infra; o esquema de dados mora em nucleo/]
```

- Funções do domínio recebem e devolvem `DataFrame`/`ndarray` e parâmetros tipados; **não leem arquivo, não leem relógio, não criam semente global**. Aleatoriedade entra como `numpy.random.Generator` passado por parâmetro.
- `pipeline/` lê configuração e arquivos (via `infra/`), chama o domínio e grava saídas, log e manifesto.
- Vertical Slice por história foi descartada: o projeto tem poucos casos de uso e muito domínio compartilhado.

Regras verificadas automaticamente (fitness functions, ADR 0011):
1. `import-linter` (um contrato curto de camadas): o domínio não importa `infra`, `pipeline` nem `scripts`; `modelagem` e `fator` **não importam o pacote `observacoes` inteiro** (o gerador escondido não pode vazar para o modelo; RK-01, RK-02). Modelagem e gerador se encontram só no **esquema** (`nucleo/esquema.py`).
2. Módulos com no máximo ~300 linhas (RNF-11), checado por `tools/ci_local.py`.
3. Nenhum número mágico de negócio no código: valores vêm da configuração (RNF-11); revisão por checklist.
4. **O anti-vazamento real é por dado, não por import:** (a) *whitelist* explícita de features em `nucleo/esquema.py`, que exclui colunas latentes do gerador, `online` do mesmo instante e `taxa_aceite_base`; o treino só aceita colunas da whitelist; (b) testes de perturbação (RNF-05). (c) A modelagem recebe da configuração somente `config.modelo`, `config.avaliacao`, `config.fator` e a seção de features; **nunca `[efeito]`**. O import-linter é apenas a rede de proteção.

## 3. Estrutura de pacotes e relação com os scripts (RF-26)

```
modelo_preditivo/
  config/            padrao.toml (completa), teste.toml (volume reduzido), referencia.toml (tabelas de referência compartilhadas com o controle negativo)
  data/              (gitignored; raiz em [geral].raiz_dados) sintetico/ (quatro tabelas + verdade_latente.csv opcional), controle_negativo/ (observações próprias; referências idênticas), features/, manifestos
  models/            (gitignored) modelo.joblib, c3.joblib, modelo_cn.joblib, c3_cn.joblib, c2.json, metadados.json
  reports/           (gitignored; relatórios finais publicados em docs/) inspecao/, avaliacao/, fator/
  logs/              (gitignored)
  scripts/           01_gerar_dados.py ... 05_fator_propensao.py   (finos)
  src/propensao/
    config.py                carrega TOML -> dataclasses imutáveis; valida
    config_secoes.py         seções do arquivo principal e limites por campo
    config_referencia.py     validação de referencia.toml
    nucleo/                  tempo.py (hora, sobreposição), aleatorio.py (SeedSequence), esquema.py (contrato de dados, whitelist de features), erros.py, validacao.py (conversão tipada de tabelas)
    entregadores/            geracao.py, cotas.py (maior resto)                     [RF-01, RF-02]
    jogos/                   calendario.py, importancia.py, janelas.py              [RF-03, RN-11]
    observacoes/             contexto.py, efeito.py, aceite.py, gerador.py          [RF-04, RF-05, RF-08, RN-*]
    modelagem/               split.py, features.py, baselines.py, treino.py,
                             avaliacao/ (metricas.py, bootstrap.py, calibracao.py, direcao.py, segmentos.py)
    fator/                   regras.py, fator.py                                    [RF-20..24, RN-10, RN-12..14]
    infra/                   csvio.py, hashing.py, logs.py, saneamento.py, artefatos.py, graficos.py
    pipeline/                etapa_01.py ... etapa_05.py, argumentos.py (linha de comando comum e códigos de saída)
  tests/                     unit/, dados/, modelo/, antivazamento/, reprodutibilidade/, integracao/, aceitacao/
  tools/                     ci_local.py (um comando de qualidade)
  docs/
```

Scripts não podem ser importados (nome começa com dígito); por isso toda a lógica fica em `pipeline/etapa_NN.py`, que os testes de integração chamam diretamente.

### Mapeamento scripts, saídas e requisitos (Q-08, ADR 0003)

| Script | Faz | Entradas | Saídas | Requisitos |
|---|---|---|---|---|
| `01_gerar_dados` | Gera entregadores, jogos, contexto e observações; **gera também o controle negativo** (efeito = 0, tabelas de referência idênticas com os mesmos hashes, sorteio próprio só nas observações, saída separada); **inspeção** (gráficos) ao final; grava dicionário e manifesto com hashes | `config/padrao.toml`, `--semente` opcional | `data/sintetico/*.csv`, `data/controle_negativo/*.csv`, `reports/inspecao/*.png` | RF-01..09, RNF-01, RNF-14, RNF-15 |
| `02_features` | **Split por data** (grava `split.json`) e features sem vazamento para treino/validação/teste e para o controle negativo (mesmo split por data) | CSV de 01 | `data/features/{treino,validacao,teste}.csv` e `data/features/cn_{treino,validacao,teste}.csv` (controle negativo, mesmos cortes de data), `split.json`, lista de features | RF-30, RF-12, RNF-05 |
| `03_treinar` | **Estima C2** (parâmetro só no treino), seleciona hiperparâmetros na validação, treina **modelo** e **C3** (mesmos hiperparâmetros) e, **nos dados de controle negativo, `modelo_cn` e `c3_cn`** (mesmos hiperparâmetros já escolhidos, sem nova seleção); C1 não tem treino (função das observações anteriores) | features de 02 (reais e `cn_*`) | `models/modelo.joblib`, `c3.joblib`, `modelo_cn.joblib`, `c3_cn.joblib`, `c2.json`, `metadados.json` | RF-10, RF-13, RF-29 |
| `04_avaliar` | Métricas dos quatro comparadores (modelo, C1, C2, C3) com IC por bootstrap por dia, calibração, **direção do efeito**, **avaliação no controle negativo (RF-19: `modelo_cn` e `c3_cn` aplicados ao teste do controle negativo; r médio deve ficar perto de 1 porque o modelo foi treinado onde não há efeito, e o ganho de AUC sobre `c3_cn` não pode ser detectável: reprova só se o limite inferior do IC 95% for > 0, ADR 0014)**, segmentos e importância das variáveis; tabela comparativa e `verificacoes.json` com aprovado/reprovado por critério | features, modelos | `reports/avaliacao/*` | RF-11, RF-15..19, RNF-06, RNF-07 |
| `05_fator_propensao` | Calcula o fator em lote para um momento (`--momento`), com regras de neutralidade | modelo, perfil, jogos, contexto, histórico | `reports/fator/fator_<momento>.csv` | RF-20..24, RN-10, RN-12..14 |

Decisões do mapeamento: (a) o número de scripts permanece cinco, como exige RF-26; subetapas são funções do `pipeline` (sem flags extras; a única opção de comportamento é `--estrito` em 04); (b) C1 vive em `modelagem/baselines.py` e é avaliado em 04; (c) `04_avaliar` **sempre grava o relatório**, mesmo se um critério reprovar (reprovar é resultado científico, não erro); o código de saída é 0, salvo com `--estrito` (usado só na CI de aceitação); (d) um script `run_all` não é criado: a sequência 01 a 05 está no README (menos código, mesmo requisito).

## 4. Contextos de domínio (DDD leve)

DDD tático mínimo: sem agregados nem repositórios. Cada contexto é um subpacote com linguagem própria (glossário em `visao.md`) e funções puras. Relações como em um Context Map simples.

| Contexto | Responsabilidade | Conceitos | Depende de |
|---|---|---|---|
| **Entregadores** | População sintética: perfil e alocação de times por cotas | Entregador, time, fanatismo, turno, taxa_aceite_base | núcleo |
| **Jogos** | Calendário fictício, importância, janelas de jogo | Jogo, importância, hora de jogo, fração de sobreposição | núcleo |
| **Disponibilidade e Observações** (gerador) | Contexto por hora; mecanismo **escondido** (efeito, aceite, corrida em andamento); controle negativo | Observação (online, aceitou), efeito, compensação | Entregadores, Jogos, núcleo |
| **Modelagem** | Split, features, baselines C1/C2, modelo, C3, avaliação | Feature, split, razão de efeito r, ECE | Jogos (calendário e janelas), esquema das observações. **Proibido**: o pacote `observacoes` inteiro |
| **Fator e Despacho** | Fator de propensão e regras de neutralidade | Fator, piso, expediente, em_corrida | Modelagem (modelo e features), Jogos |

Relações: Entregadores e Jogos são *upstream* de Observações (cliente-fornecedor); Modelagem é *conformista* do **esquema** de dados (`nucleo/esquema.py`, contrato único; ver seção 11), nunca do código do gerador; Fator é cliente de Modelagem. A função de sobreposição de jogo (`jogos/janelas.py`) é compartilhada de propósito entre gerador (RN-11) e features (RF-12); como um erro nela seria invisível por circularidade, ela tem testes numéricos próprios independentes.

## 5. Diagramas C4

Usamos `flowchart` do Mermaid no estilo C4 (o tipo `C4*` do Mermaid ainda é experimental e renderiza mal em vários visualizadores).

### 5.1 Nível 1: contexto

```mermaid
flowchart LR
    est["Estudante / revisor técnico<br/>(executa scripts, lê relatórios)"]
    ana["Analista de despacho (fictício)<br/>consome o fator em CSV"]
    sis["<b>Sistema de Propensão de Aceite</b><br/>pipeline local de dados sintéticos,<br/>modelo e fator de propensão"]
    fs[("Sistema de arquivos local<br/>CSV, JSON, joblib, PNG")]
    gh["GitHub / GitHub Actions<br/>repositório e CI (opcional)"]
    pypi["PyPI<br/>dependências (instalação)"]
    est -->|"executa 01..05, lê relatórios"| sis
    sis -->|"fator por entregador"| ana
    sis <-->|"lê e grava"| fs
    est -->|"push"| gh
    gh -->|"roda ci_local.py"| sis
    sis -.->|"pip install (build time)"| pypi
```

Fora do sistema (não há integração): dados reais, APIs esportivas, plataforma de despacho (escopo, seção 7 de `visao.md`).

### 5.2 Nível 2: contêineres

```mermaid
flowchart TB
    subgraph local["Máquina local (venv Python >= 3.12)"]
        scripts["Scripts numerados 01..05<br/>(Python, finos)"]
        lib["Biblioteca <b>propensao</b><br/>(Python: domínio + pipeline + infra)"]
        ci["tools/ci_local.py<br/>(ruff, mypy, import-linter, pytest)"]
        files[("Artefatos em disco<br/>data/ models/ reports/ logs/")]
        cfg[("config/*.toml")]
    end
    gha["GitHub Actions<br/>(mesmo comando, job único em Ubuntu)"]
    scripts -->|"importa"| lib
    lib -->|"lê"| cfg
    lib -->|"lê/grava via infra"| files
    ci -->|"testa e analisa"| lib
    gha -->|"executa"| ci
```

### 5.3 Nível 3: componentes da biblioteca

```mermaid
flowchart TB
    subgraph pipeline["pipeline (casos de uso)"]
        e1["etapa_01"]; e2["etapa_02"]; e3["etapa_03"]; e4["etapa_04"]; e5["etapa_05"]
    end
    subgraph dom["Domínio"]
        ent["entregadores"]
        jog["jogos"]
        obs["observacoes<br/>(gerador escondido)"]
        mod["modelagem<br/>split, features, baselines,<br/>treino, avaliacao"]
        fat["fator"]
    end
    subgraph nuc["nucleo"]
        tmp["tempo / aleatorio / erros<br/>esquema (contrato de dados)"]
    end
    subgraph inf["infra"]
        io["csvio, hashing, artefatos,<br/>logs, graficos"]
    end
    cfgm["config"]
    e1 --> ent & jog & obs
    e2 --> mod
    e3 --> mod
    e4 --> mod
    e5 --> fat
    pipeline --> io
    pipeline --> cfgm
    obs --> ent & jog
    mod --> jog
    fat --> jog
    fat --> mod
    obs -->|"produz conforme"| tmp
    mod -->|"conforma ao esquema"| tmp
    dom --> tmp
    io --> tmp
    mod -. "PROIBIDO: pacote observacoes (import-linter)" .-> obs
```

## 6. Fluxo de dados

```mermaid
flowchart LR
    c[("padrao.toml")] --> g["01 gerar<br/>+ controle negativo<br/>+ inspeção"]
    g --> d[("CSV: entregadores, jogos,<br/>contexto, observacoes<br/>+ dicionário + manifesto")]
    d --> s["02 split + features"]
    s --> f[("features treino / validação / teste<br/>+ controle negativo")]
    f --> t["03 treinar<br/>C2, modelo, C3<br/>e modelo_cn, c3_cn"]
    t --> m[("modelo, c3, modelo_cn, c3_cn (.joblib),<br/>c2.json, metadados.json")]
    f --> a["04 avaliar"]
    m --> a
    d --> a
    a --> r[("relatório: tabela, ICs, calibração,<br/>direção, controle negativo, verificacoes.json")]
    m --> p["05 fator"]
    d --> p
    p --> o[("fator_momento.csv")]
```

Fluxo da chamada principal do fator (RF-20 a RF-22, RN-12 a RN-14):

```mermaid
sequenceDiagram
    participant S as 05_fator_propensao
    participant P as pipeline.etapa_05
    participant R as fator.regras
    participant F as modelagem.features
    participant M as modelo (HistGradientBoosting)
    S->>P: executar(config, momento)
    P->>P: carrega modelo, perfil, jogos, contexto, histórico (infra)
    P->>R: classificar(entregador, momento)  # sem time? fora do turno? sem jogo? expediente?
    R-->>P: neutros (fator = 1,0, motivo) e candidatos
    P->>F: features(candidatos, momento) e versão contrafactual (jogo neutralizado)
    F-->>P: X_com, X_sem
    P->>M: predict_proba(X_com), predict_proba(X_sem)
    M-->>P: p_com, p_sem
    P->>P: fator = clip(p_com / max(p_sem, eps), piso, 1); em_corrida; motivo
    P-->>S: tabela (entregador, fator, em_corrida, motivo) -> CSV
```

## 7. Atributos de qualidade priorizados

Prioridade do primeiro ao último; em conflito, o de maior prioridade vence.

| # | Atributo | Por que nesta posição | Táticas | Verificação (fitness function / teste) |
|---|---|---|---|---|
| 1 | **Validade experimental** (anti-vazamento, honestidade) | Um modelo com vazamento invalida o estudo (RK-01, RK-02) | Split cronológico; taxa histórica expansiva com `shift`; whitelist de features no esquema e config sem `[efeito]` para a modelagem (import-linter como rede de proteção); C3 e controle negativo; calendário é a única informação "futura" permitida e é declarada | Testes de perturbação (RNF-05), teste de split, RF-19, RF-17 |
| 2 | **Reprodutibilidade** (RNF-01, OBJ-01) | Critério de aceite de dados e métricas | Semente única + `SeedSequence.spawn` por componente; CSV determinístico; versões fixadas (`==`); `threadpool_limits(1)`; `random_state` fixo; manifesto com hashes | Teste de duas execuções comparando hashes (mesmo SO) e métricas (1e-9) |
| 3 | **Testabilidade** (RNF-04) | Ênfase do estudo | Núcleo funcional, aleatoriedade injetada, regra por função, perfis de config reduzidos | Cobertura >= 80%, integração < 60 s |
| 4 | **Manutenibilidade e simplicidade** (RNF-11) | Uma pessoa, 3 meses | Biblioteca única, sem frameworks, módulos curtos, config externa | import-linter, tamanho de módulo, ruff |
| 5 | **Documentação** (RNF-09, RNF-13) | Ênfase do estudo | ADRs, docstrings (regras `D` do ruff), dicionário gerado a partir do esquema | CI local, checklist DoD |
| 6 | **Portabilidade** (RNF-10) | Windows e Linux | `pathlib`, newline fixo, sem dependência de shell | Dev em Windows, CI em Ubuntu |
| 7 | **Observabilidade** (RNF-14) | Diagnóstico e rastreio | `logging` padrão, `key=value`, manifesto por etapa | Teste de integração inspeciona o log |
| 8 | **Desempenho** (RNF-02, RF-23) | Folga grande para o volume (ordem de 10^5 a 10^6 linhas, estimativa minha, a medir) | Vetorização por hora (300 entregadores por passo), features por `cumsum`/`merge` | Cronometragem no log; teste do lote < 5 s |
| 9 | **Custo** (RNF-12) | Zero | Só pacotes de código aberto, ferramentas gratuitas | Lista de dependências revisada |

Conflitos resolvidos: reprodutibilidade vs. desempenho => thread único (aceito mais lentidão); simplicidade vs. extensibilidade (API futura) => simplicidade, mas a biblioteca pura já permite EP-08 sem reescrever.

## 8. Estratégia de testes

Ferramentas: `pytest`, `pytest-cov`; casos de propriedade via `pytest.mark.parametrize` com sementes fixas; marcadores por categoria. Estatística nos testes usa **semente fixa e margens folgadas** para não ser instável (o teste é determinístico; a margem protege contra mudança inocente de versão).

| Camada | O que cobre | Exemplos | Quando roda |
|---|---|---|---|
| Unitário | Uma regra por teste: RN-01..09, RN-11, cotas, importância, sobreposição, fórmulas do fator, ECE, bootstrap com dados conhecidos | cada RN do gerador com valores conhecidos | sempre (CI local) |
| Dados | Contrato do dataset gerado: esquema, domínios, chaves, invariantes (sem sobreposição por time, mandante != visitante, demanda pico > fora), dicionário cobre 100% das colunas, sem dados pessoais (RNF-08) | `tests/dados/` valida o CSV gerado com `teste.toml` | sempre |
| Modelo | Artefato carrega; metadados completos; lista de features C3 = modelo menos jogo; previsão em [0,1]; contrafactual exato em linhas **sem jogo dentro do horizonte H** => `r = 1` (ADR 0013; comparação com NaN igual a NaN, `equal_nan`); `modelo_cn`/`c3_cn` carregam | `tests/modelo/` com dataset pequeno | sempre |
| Anti-vazamento | Perturbação posterior a t não muda features de t; C1 em t independe de t em diante; split cronológico; modelagem não importa o gerador | RNF-05, RF-11, RF-30 | sempre |
| Reprodutibilidade | Duas execuções (01, e 02 a 04 em volume reduzido): hashes e métricas idênticos | RNF-01 | sempre (volume reduzido) |
| Propriedade | Fator em [piso,1] para entradas variadas (`parametrize`, sementes fixas); neutralidade | RF-20, RN-10 | sempre |
| Integração | 01 a 05 em volume reduzido: arquivos criados, logs com semente/tamanhos/tempo, < 60 s. **Não** afirma limiares estatísticos | RF-26, RNF-04, RNF-14 | sempre |
| Aceitação (marcador `lento`) | Pipeline completo, volume real: limiares de OBJ-02 a OBJ-05, direção (RF-17), controle negativo (RF-19), tempo < 10 min, **repetição em 3 a 5 sementes** (relatar variação das métricas e dos critérios) | RNF-02, RNF-06, RNF-07 | manual e antes de fechar F3/F5 |

**TDD** onde o requisito é regra com valor esperado conhecido: gerador (RN), cotas, sobreposição, split, features e fator. **Sem TDD rígido** para gráficos (apenas *smoke test* que o arquivo é criado e RNF-15 por checklist) e para a calibração do modelo (é resultado, não regra).

Análise estática: ruff (inclui regras de docstring), mypy (`disallow_untyped_defs` em `src/`), import-linter. Auditoria de dependências: `pip-audit` **manual** antes de fechar cada fase (ADR 0010). Os limiares de aceitação nunca são ajustados para "fazer passar": mudança só por ADR (DoD 9).

**CI local = `python tools/ci_local.py`** (stdlib apenas; roda em Windows e Linux; é o que o desenvolvedor usa no Windows e o que a CI usa no Ubuntu): ruff check, ruff format --check, mypy, import-linter, checagem de tamanho de módulo, checagem de privacidade (RNF-08: colunas e arquivos permitidos), pytest com cobertura (`--cov-fail-under=80` sobre `src/propensao`, excluindo `infra/graficos.py`, coberto por *smoke test*). Opções: `--rapido` (sem cobertura) e `--aceitacao` (inclui o marcador `lento`).

## 9. Configuração, sementes e logs (ADR 0012)

- **Configuração:** `config/padrao.toml` (leitura por `tomllib`, biblioteca padrão) convertida em dataclasses imutáveis e validadas (domínios, somas de pesos). Seções: `[geral]` (semente, caminhos), `[entregadores]`, `[jogos]`, `[contexto]`, `[efeito]` (queda máxima 0,5, fração pré-jogo, compensação), `[modelo]`, `[avaliacao]` (ε_ruido 0,02, ε_mono 0,01, bins 10, reamostras 1000, limiares dos OBJ), `[fator]` (piso 0,3). `config/teste.toml` reduz volumes. A modelagem recebe só as seções `modelo`, `avaliacao`, `fator` e `features`, nunca `efeito`. Sobrescritas por argumento `--config` e `--semente`; **sem variáveis de ambiente** (não há segredos).
- **Sementes:** uma semente-mãe na configuração; `SeedSequence(semente).spawn(len(NOMES))` com uma **lista fixa e ordenada** de nomes de componente (entregadores, jogos, contexto, observações, controle negativo, bootstrap, modelo); `spawn` é posicional, então a ordem **não pode mudar** (ADR 0012). Mudar um componente não altera o fluxo aleatório dos outros. Registrada em log, manifesto e `metadados.json`.
- **Logs:** `logging` da biblioteca padrão, português, formato `chave=valor`, console e `logs/etapa_NN_<carimbo>.log`. Cada etapa registra: semente, versão da configuração (hash do arquivo), tamanho das tabelas, tempo, caminhos de saída (RNF-14). Logs e carimbos de tempo **nunca** entram nos arquivos hasheados.
- **Manifesto** por etapa (`*.manifesto.json`): hashes SHA-256 das entradas e saídas, versões de Python/pandas/numpy/scikit-learn, semente. É a base do teste de reprodutibilidade e dos metadados de RF-13.

## 10. Infraestrutura em alto nível (ADR 0010, 0011)

- **Local:** Python 3.12, `python -m venv .venv`, `pip install -r requirements.txt` (versões `==` do ambiente validado) e `pip install -e .[dev]`. Sem Docker (um processo, sem serviços; contêiner só adicionaria complexidade). Roteiro "do zero" no README (RF-26, US-22).
- **Ambientes:** apenas "local" e "CI". Sem staging/produção (não há implantação no MVP).
- **CI/CD (GitHub Actions, recomendado):** **um único job em Ubuntu** (Python 3.12) em `push`/`pull_request` rodando `python tools/ci_local.py`; o desenvolvedor usa Windows localmente (portabilidade RNF-10 por `pathlib` e execução local). Ações oficiais por tag e `permissions: contents: read`. Sem Dependabot, sem job de auditoria e sem workflow de aceitação por ora (adiados; `pip-audit` é manual por fase). Gratuito para repositório público. Não há CD (nada a implantar). A criação do repositório e do workflow é com o tech lead.
- **Segredos:** nenhum necessário; `.gitignore` bloqueia `data/`, `models/`, `logs/`, `.env`, `.venv`.

## 11. Camada de dados: acionar o engenheiro de dados

**Há camada de dados relevante: acionar o data-engineer.** Escopo dele: esquema das quatro tabelas (e do controle negativo), dicionário, regras de validação, geração das observações com as regras RN, **Q-04**, volumes e retenção. Já fechado por mim (não reabrir sem ADR):

| Fechado | Detalhe |
|---|---|
| Formato | CSV UTF-8, separador `,`, ponto decimal, `\n`, sem BOM, colunas em ordem fixa, linhas ordenadas por chave, datas ISO sem fuso (`AAAA-MM-DD HH:MM:SS`), floats arredondados na origem (sem perda no ida e volta); ADR 0001 |
| Layout e verdade latente | Quatro tabelas + **`verdade_latente.csv` opcional** (probabilidade verdadeira do gerador, só para o teto oráculo de 04; ADR 0014). `config/referencia.toml`, `[geral].raiz_dados`, `[geral].gravar_verdade_latente` (**falso nas execuções multi-semente**). **Condições:** (a) 02 e 03 **nunca abrem** `verdade_latente.csv`, com teste que roda 02 e 03 sem o arquivo presente; (b) o checador de privacidade (`ci_local.py`) permite as colunas dele; (c) 04 só o lê para o relatório do teto oráculo |
| Mecanismo de corrida e efeito | `ganho_queda = 1,5`, `p_corrida_continua = 0,35`, regra de turno da compensação (ADR 0014); substitui "em corrida força online=1" |
| Grão e tempo | Hora cheia; fração de sobreposição = minutos do jogo na hora / 60 (Q-06) |
| Alvo | `aceitou` (estágio único); `online` fica na tabela para diagnóstico e gerador, **não é feature** do mesmo instante (ADR 0002) |
| Contrato de esquema | `nucleo/esquema.py` é a fonte única (nome, tipo, domínio, descrição, **whitelist de features**) e dele se gera o dicionário; teste garante 100% de cobertura (RF-07) |
| Horizonte H e "hora com jogo" | **Hora com jogo** = fração de sobreposição > 0 **ou** janela pré-jogo (RN-02, 30 min antes) ativa. **Horizonte H** (padrão 3 h, `[features].horizonte_horas`): as features de jogo só têm valor dentro de H (jogo começando em até H horas, em andamento, ou terminado há até H horas); **fora de H ficam NaN/0 no treino e em `neutralizar_jogo`** (ADR 0013). O engenheiro de dados detalha as features |
| Controle negativo | Gerado em 01, com features `cn_*` em 02 e **modelos próprios `modelo_cn`/`c3_cn` treinados em 03** (ADR 0003) |
| Armazenamento | Sem banco, vetor ou cache (não há requisito). Ver ADR 0001 |

Ficam com o engenheiro de dados: nomes e tipos finais de colunas, chaves, se há linhas para horas fora do turno (RN-06 precisa de comparação com horas equivalentes), a **Q-04** (posição abaixo), parâmetros numéricos do gerador e sua validação estatística, e o dicionário.

## 12. Riscos e dívida técnica deliberada

| ID | Risco | Mitigação | Responsável |
|---|---|---|---|
| RK-01/RK-07 (visão) | Circularidade; gerador trivial | C3, controle negativo, ruído, seção de limites; modelo sem restrições monotônicas (não usar `monotonic_cst`, senão RF-17 vira tautologia) | arquiteto, dados |
| RA-01 | Período de 150-180 dias dá teste de ~30-36 dias: ainda poucos clusters; o bootstrap por percentil tende a cobertura real < 95% com poucos clusters | Reportar nº de dias; ressalvar ICs; **repetir o pipeline em 3 a 5 sementes** e reportar a variação (item no backlog, a cargo do PO); não afrouxar limiares | arquiteto |
| RA-02 | Comparação viesada: hiperparâmetros escolhidos favorecendo o modelo completo | Escolher a configuração que minimiza a soma da log loss de validação de modelo + C3 (ADR 0007) | dev |
| RA-03 | Hash do CSV diferir entre SO ou versões de numpy/pandas | Reprodutibilidade garantida só dentro do mesmo ambiente (como RNF-01); versões `==` em `requirements.txt`; o dev (Windows) e a CI (Ubuntu) podem gerar hashes diferentes: o teste compara duas execuções no mesmo SO, não um hash versionado | dev |
| RA-04 | Features em CSV lentas ou grandes (> RNF-02) | Medir na F1/F2; se necessário, ADR para adotar Parquet apenas nos intermediários | arquiteto |
| RA-05 | `joblib` carrega pickle: executar artefato adulterado | Carregar só artefatos locais, verificar SHA-256 do manifesto antes (`seguranca-privacidade.md`) | dev |
| RA-06 | Escopo estourar (RK-06, RK-08) | Ordem de corte do backlog; arquitetura não impede corte (fator em lote e motivo são módulos isolados) | tech lead |
| RA-07 | Dependências sem suporte ao Python mínimo (scikit-learn 1.10 exige >= 3.12, PyPI, 2026-12) | Decisão 0004; um conjunto único de versões fixadas | arquiteto |

**Dívida deliberada:** sem Parquet, sem tracking de experimentos (MLflow), sem calibração pós-treino (só se ECE reprovar, contingência prevista), sem CD, sem matriz de múltiplas versões de Python ou de SO na CI, sem Docker, sem lock com hashes, sem Dependabot, sem `pip-audit` automatizado, sem workflow de aceitação na CI (gatilhos: publicação como pacote, EP-08 ou incidente de dependência). Cada item tem gatilho de revisão (RA-04, ECE > 0,05, EP-08, mudança de requisito).

## 13. Respostas às perguntas abertas

| Q | Resposta | ADR |
|---|---|---|
| Q-01 | Alvo `aceitou` em estágio único; `online` secundário só para diagnóstico | 0002 |
| Q-02 | CSV para tabelas (hash de RNF-01); JSON para metadados; `joblib` para modelo | 0001 |
| Q-06 | Confirmo a decisão: hora cheia com fração de sobreposição | (este HLD, seção 11) |
| Q-08 | Inspeção e controle negativo em 01; split e features em 02; C2/C3/modelo em 03; todos os comparadores e C1 em 04 | 0003 |
| Q-10 | `>=3.12` (confirmado pelo usuário) | 0004 |
| Q-11 | `fator = clip(p_com / max(p_sem, eps), piso, 1)` e bootstrap por dia confirmados, com detalhes de implementação | 0005, 0006 |
| Q-04 (do engenheiro de dados) | Posição do arquiteto: concordo com o padrão (encerramento = fim do turno; em corrida = aceite na hora anterior), com três observações: (1) com esse padrão **RN-13 coincide com a parte "fora do turno" de RN-12**; os testes continuam separados (motivos diferentes), ou o PO define um sinal explícito de encerramento antecipado; (2) o estado "em corrida" na hora t precisa do `aceitou` de t-1, então o gerador deve ser **sequencial por hora** (vetorizado entre entregadores) e a função do fator recebe o histórico; (3) o indicador vem do histórico, **não** é feature do modelo no MVP (evita criar caminho de vazamento). Decisão final é do engenheiro de dados | n/a |

## 14. Rastreabilidade requisito -> decisão

| Requisito | Decisão / módulo | ADR |
|---|---|---|
| RF-01, RF-02 | `entregadores/cotas.py` (maior resto), config de pesos | 0012 |
| RF-03, RN-11 | `jogos/calendario.py`, `importancia.py`, `janelas.py` | 0009 |
| RF-04, RF-05, RN-01..09 | `observacoes/*`, gerador sequencial por hora | 0009, 0012 |
| RF-06, RNF-01 | SeedSequence, CSV determinístico, manifesto | 0001, 0012 |
| RF-07, RNF-13 | `nucleo/esquema.py` gera dicionário | 0001 |
| RF-08, RF-19 | Controle negativo gerado em 01 e avaliado em 04 | 0003 |
| RF-09, RNF-15 | Inspeção ao fim de 01 (`infra/graficos.py`) | 0003 |
| RF-30 | `modelagem/split.py` (erro < 30 jogos, alerta 30-49) | 0008 |
| RF-10, RF-11 | `modelagem/baselines.py` (C2 em 03, C1 em 04) | 0003 |
| RF-12, RNF-05 | `modelagem/features.py`, testes de perturbação | 0002, 0013 |
| RN-02, RN-03, RN-05, OBJ-02 | Mecanismo de corrida, `ganho_queda`, regra de turno, teto oráculo, semente principal | 0014 |
| RF-17(c), RF-19 | Procedimentos de teste (faixas largas, população do controle negativo, critério unilateral) | 0014, 0003 |
| RF-13, RF-29 | `modelagem/treino.py`, HistGradientBoosting, mesmos hiperparâmetros | 0007 |
| RF-15, RF-16, RNF-06, RNF-07 | `modelagem/avaliacao/*`, bootstrap por dia | 0006 |
| RF-17, RF-18 | `avaliacao/direcao.py`, `segmentos.py`; contrafactual | 0013 |
| RF-20..24, RN-10, RN-12..14 | `fator/*` | 0005, 0013 |
| RF-25 (W) | Fora do MVP; biblioteca pura facilita | 0009 |
| RF-26, RNF-02, RNF-04 | `pipeline/` e scripts finos; teste de integração | 0009, 0003 |
| RF-27, RF-28, RNF-08 | Relatório final e `seguranca-privacidade.md` | n/a |
| RNF-03, RNF-09, RNF-11 | ruff, mypy, import-linter, `ci_local.py` | 0011 |
| RNF-10, RNF-12 | `pyproject.toml`, `requirements.txt` (==), pip, dev em Windows e CI em Ubuntu | 0004, 0010 |
| RNF-14 | `infra/logs.py`, manifesto | 0012 |
| OBJ-01..06 | `verificacoes.json` em 04, aceitação `lento` | 0006, 0011 |

## 15. Índice de ADRs

0001 formato de arquivos | 0002 alvo do modelo | 0003 inspeção, baselines e controle negativo nos scripts | 0004 versão do Python | 0005 fórmula do fator | 0006 bootstrap por dia e métricas | 0007 gradient boosting | 0008 split por data | 0009 biblioteca e scripts finos | 0010 dependências e ambiente | 0011 lint, tipos e CI | 0012 configuração, sementes e logs | 0013 previsão contrafactual (neutralização das features de jogo) e horizonte H | 0014 mecanismo de corrida e calibração do efeito

## 16. Verificações feitas e não feitas

Verificado hoje (2026-12-15): Python 3.10 está em fim de vida desde 2026-10-01 e 3.11 recebe só correções de segurança até 2027-10 (devguide.python.org/versions); scikit-learn 1.10.0 (2026-12-09) exige Python >= 3.12 (pypi.org/project/scikit-learn). **Não verificado:** quais versões antigas do scikit-learn suportam 3.11 (irrelevante se adotarmos 3.12); disponibilidade de wheels de todas as dependências para as versões finais fixadas (conferir ao gerar o `requirements.txt`); nenhum desempenho foi medido.
