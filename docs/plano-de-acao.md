# Plano de ação

Versão 1.0 | Autor: tech lead | Base: `visao.md`, `requisitos.md`, `backlog-inicial.md` (v0.5), `hld.md` (v0.2), `dados.md` (v0.3), ADR 0001 a 0014 (todos aprovados pelo usuário), `seguranca-privacidade.md`. Rastreabilidade completa em `das.md`.

Este documento consolida os documentos de planejamento em **seis fases (F0 a F5)** e **42 issues** (41 no MVP e 1 fora do MVP), em fatias verticais pequenas e testáveis. Nenhuma história nova foi criada: cada issue aponta para histórias (US), requisitos, ADRs e tarefas de dados (D-xx) já aprovados. As 42 issues já foram **publicadas** no GitHub (#1 a #42, na ordem do plano; F0-01 é a #1) e o `README.md` e o `ROADMAP.md` estão na branch principal (seção 9). A F0-01 e a F0-02 foram concluídas (PRs #43 e #44 mergeados) e a F0-03 está em revisão no PR #45.

## 1. Divergências entre documentos e como foram resolvidas

Todos os textos citados foram editados para ficarem iguais (versões: `requisitos.md`, `backlog-inicial.md` e `visao.md` v0.5; `dados.md` v0.3; `hld.md` v0.2; ADR 0001 a 0014 com status "Aceito").

| # | Divergência | Decisão | Por que | Arquivos alinhados |
|---|---|---|---|---|
| 1 | Critério unilateral do controle negativo (RF-19). ADR 0014: reprova se o **limite inferior** do IC do ganho de AUC > 0. Requisitos v0.4 e backlog: passa se o **limite superior** < 0,02 | **Vale o do ADR 0014**: o controle negativo reprova somente se o limite inferior do IC 95% (bootstrap por dia) do ganho de AUC de `modelo_cn` sobre `c3_cn` for > 0. O limite superior é reportado, não é critério | A intenção é provar que o método não inventa efeito. O teste espelha o do OBJ-02 (lá exige-se limite inferior > 0). Com teste de ~30-36 dias o IC é largo; "limite superior < 0,02" reprovaria por falta de precisão (e não por efeito fantasma) e empurraria alguém a afrouxar limiar. Custo aceito: menos poder para ganhos pequenos; o ponto e o IC completo continuam no relatório | requisitos (RF-19), backlog (US-32), ADR 0014 (item 6), ADR 0003, hld.md (04) |
| 2 | Regra de turno da compensação e do pré-jogo (U6). ADR 0014: elegível se o turno contém hora do jogo **ou hora adjacente**. dados.md: só horas que intersectam `[início, fim)`; adjacência não vale | **Vale a de dados.md**: elegível se estava no turno em pelo menos uma hora de `Hj` (horas que intersectam o jogo); adjacência não conta | Com adjacência, o jantar ({18..22}) num jogo 16:00-17:55 receberia a alta de compensação na hora 18 sem ter estado no turno durante o jogo: efeito sem causa no mundo do gerador (exemplo conferido em `dados.md` 5.5) | ADR 0014 (item 4), requisitos (RN-02, RN-03), backlog (US-05, Q-18), visao (PR-10), dados.md |
| 3 | `n_min_faixa`: ADR 0014 propunha 500 linhas e 5 dias; requisitos RF-17 mandava o item (a) usar "o mesmo critério"; dados.md usa n < 25 como "inconclusivo" em (a) | Dois parâmetros: `n_min_faixa` = 200 linhas e `n_min_dias` = 3 para (c); `n_min_grupo_a` = 25 linhas e `n_min_dias` = 3 para (a). Valores [A], congelados na issue F0-05 antes da primeira execução real | Com ~3.000-3.400 linhas de hora de jogo no teste (dados.md, seção 16), fanatismo baixo (~16% dos com time) e importância alta (~13% dos jogos) têm ~400-500 linhas e ~5-7 dias: 500 e 5 tornaria metade das faixas inconclusiva. O grupo de (a) é pequeno por natureza (25-155 linhas, RD-02) e com o mesmo critério (a) seria quase sempre inconclusivo | requisitos (RF-17), backlog (US-16), ADR 0014 (item 7) |
| 4 | Fase das features. Backlog punha US-12 e US-30 (features) na F3, mas US-09 e US-10 (baselines, F2) precisam de `taxa_aceite_hist` e `hora_com_jogo` (dados.md D-15 depende de D-14) | US-12 e US-30 passam para a **F2**; F3 fica com treino e avaliação | Elimina uma dependência de F2 em F3 sem criar história nova | backlog (tabela de fatias, EP-04), visao (seção 6, escopo) |
| 5 | "Fora de H as features são NaN" (visão, requisitos, backlog) vs. ADR 0013 e dados.md: estado neutro (indicadores e importância = 0; só os minutos são NaN) | Vale o ADR 0013 (`CODIFICACAO_SEM_JOGO`) | É o que o treino e `neutralizar_jogo` realmente usam; "tudo NaN" não reproduziria r = 1 | visao (seção 4), requisitos (RF-12, RN-12), backlog (US-30, Q-12) |
| 6 | Visão: importância "até 1,0" por fase vs. "máximo 0,85 na final, 1,0 só em clássico" na mesma seção | Máximo 0,85 por fase; 1,0 só com clássico (decisão 6 do usuário) | Evita clássico = comum na final (RF-03) | visao (seção 4) |
| 7 | OBJ-05 dizia "neutro nos casos de RN-12 a RN-14", mas RN-14 manda calcular o fator normalmente | Neutro nos casos de RN-12 (RN-13 está coberta por ela); em corrida o fator é normal e `em_corrida` é informado | RN-14 e ADR 0005 | visao (OBJ-05) |
| 8 | Teto oráculo: dados.md D-17 o descreve como "ferramenta fora do pipeline" que "escreve o ADR 0014"; ADR 0014 e HLD dizem que é calculado em 04 só para a semente principal, e o ADR já existe | Função chamada **só em 04** para a semente principal (única com `gravar_verdade_latente = true`); D-17 vira: congelar parâmetros em config (F0-05) e implementar a função (F3-07) | Mantém a condição de HLD seção 11 (02 e 03 nunca abrem `verdade_latente`) | dados.md (D-17) |
| 9 | Estimativa de US-33 (P) não comporta `raiz_dados` por semente nem o driver | US-33 reestimada para **M**; driver em `tools/` (não é um sexto script) | dados.md ponto 10; HLD descartou `run_all` para o pipeline, mas multi-semente precisa orquestrar | backlog (US-33) |
| 10 | Q-01, Q-08, Q-11, Q-18 constavam "Aberta" no backlog embora respondidas por ADR; Q-19 sem valor | Q-01, Q-08, Q-11 e Q-18 marcadas "Decidida" (ADR 0002, 0003, 0005/0006, 0014). Q-19: **decidida pelo usuário**: semente principal 2026 e adicionais 2027 a 2030 (registro no ADR 0014 e congelamento na F0-05) | Consistência de rastreio | backlog (tabela de perguntas), ADR 0014 |
| 11 | Referências soltas: `dados.md` citava "limite R5" (ID inexistente) e "U5" (não consta no backlog; a regra de turno é U6); cabeçalhos de `dados.md` e `hld.md` apontavam para versões antigas; ADR 0002 "deve ser reescrito" (já está marcado como superado); ADRs com status "Proposto" apesar de aprovados | Corrigidos (RD-09 aponta RF-27; U6; versões; ADR 0002 superado; status "Aceito") | Higiene de IDs | dados.md, hld.md, ADRs |
| 12 | Backlog não ligava US-07 a US-06 (escrita determinística) e US-18 a US-30 (`neutralizar_jogo`) | Dependências adicionadas | A tarefa D-10 depende de D-09; o fator depende de `neutralizar_jogo` | backlog (US-07, US-18) |

Sem divergência: RF-14 não existe (ID reservado, não reutilizado; nota no cabeçalho de `requisitos.md`).

## 2. Fases: o que cada uma entrega

Estimativa por issue: P = 0,5 dia, M = 1,5 dia (ponto médio das faixas do backlog). Detalhe por issue na seção 8.

| Fase | Milestone | Entrega (valor de ponta a ponta) | Issues | Esforço |
|---|---|---|---|---|
| F0 | `F0 Alicerce` | Esqueleto instalável em clone limpo, configuração validada e sementes, logs, comando único de qualidade (`python tools/ci_local.py`) e CI verde, parâmetros do ADR 0014 e semente principal congeladas | F0-01 a F0-05 | 4,5 d |
| F1 | `F1 Dados sintéticos` | `01_gerar_dados`: 300 entregadores, calendário, contexto, observações com efeito, `verdade_latente` opcional, controle negativo, dicionário, manifesto com hashes e gráficos de inspeção; validadores de dados | F1-01 a F1-12 | 15 d |
| F2 | `F2 Split, features e baselines` | Split por data, features sem vazamento (contexto, perfil e jogo) com contrafactual, C1 e C2 avaliados no teste com métricas e ICs | F2-01 a F2-07 | 7,5 d |
| F3 | `F3 Modelo e avaliação` | Modelo e C3 (e `modelo_cn`, `c3_cn`), tabela comparativa, calibração, direção do efeito, controle negativo, teto oráculo, segmentos, variação entre sementes; `verificacoes.json` | F3-01 a F3-09 | 9,5 d |
| F4 | `F4 Fator de propensão` | `fator_em_lote` com regras de neutralidade, indicador `em_corrida`, script 05 e (se houver prazo) meta de 5 s e motivo | F4-01 a F4-04 | 3 d |
| F5 | `F5 Fechamento` | Execução limpa documentada, relatório final com limites e circularidade, nota de privacidade, ADRs consolidados | F5-01 a F5-04 | 4 d |
| Depois | `Depois (EP-08)` | API de consulta (Won't, fora do MVP; só para rastreio) | BKL-01 | n/a |

Total do MVP: **43,5 dias úteis** (bottom-up, 41 issues). O backlog estimava 25 a 39 dias úteis (2 a 4 meses em paralelo com os estudos). A diferença vem de trabalho que as US não enumeravam e que `dados.md` e o HLD tornaram explícito (validadores e testes de dados, função do teto oráculo, comando único e CI separados, métricas separadas da avaliação). O prazo de 3 meses (Q-09) continua viável se a dedicação média for de ~3,4 dias úteis por semana (13 semanas x 3,4 = ~44 d); com a ordem de corte (seção 6) o plano cai para ~39 dias. Ver o risco R-01.

```mermaid
flowchart LR
    F0["F0 Alicerce<br/>CI verde, config, sementes"] --> F1["F1 Dados<br/>01 + controle negativo + inspeção"]
    F1 --> F2["F2 Split, features, baselines<br/>C1 e C2 avaliados"]
    F2 --> F3["F3 Modelo e avaliação<br/>OBJ-02 a OBJ-04"]
    F3 --> F4["F4 Fator<br/>fator_em_lote + 05"]
    F4 --> F5["F5 Fechamento<br/>relatório e README do zero"]
    F5 -.-> D["Depois: API (EP-08)"]
```

### Critério de saída por fase (todos exigem: DoD das issues, comando único e CI verdes, `pip-audit` manual executado e o resultado registrado no PR de fechamento)

| Fase | Critério de saída verificável |
|---|---|
| F0 | Clone limpo: `pip install -r requirements.txt`, `pip install -e .[dev]` e `python tools/ci_local.py` passam; CI verde no GitHub (um job, Ubuntu, Python 3.12); config inválida falha com mensagem em português; `ganho_queda`, `p_corrida_continua`, `n_min_*`, `epsilon_*` e a semente principal estão congelados em `config/padrao.toml` e no ADR 0014, **antes** de qualquer execução do pipeline real; teste falha se a semente principal estiver em 1 a 4 |
| F1 | Duas execuções de 01 com a mesma semente dão hash idêntico dos CSV; dicionário cobre 100% das colunas; todas as regras "bloqueia" de `dados.md` seção 9 passam; no volume real a geração leva <= 2 min (RNF-02); controle negativo com SHA-256 igual nas 4 tabelas de referência e \|diferença\| < 0,02; gráficos mostram queda, pré-jogo e retorno (RNF-15); teste de integração de 01 em < 60 s |
| F2 | `split.json` com máx(treino) < mín(validação) < mín(teste) e teste com >= 30 jogos (erro abaixo; alerta de 30 a 49 registrado); testes de perturbação passam para todas as features; `neutralizar_jogo` dá r = 1 exato sem jogo em H; 02 roda sem `verdade_latente.csv`; tabela de C1 e C2 no teste (AUC, log loss, ECE com IC 95%, geral e em horas de jogo) |
| F3 | Tabela única modelo vs. C1, C2 e C3; `verificacoes.json` com aprovado/reprovado por critério (OBJ-02 a OBJ-04), **reprovar é resultado, não erro**; C3 = modelo menos as 6 features de jogo (teste); controle negativo avaliado (RF-19); teto oráculo reportado; k de n sementes; execução de aceitação (`--aceitacao`, volume real) feita e registrada; 04 não toca `verdade_latente` fora do teto oráculo |
| F4 | Fator em [0,3; 1] em 100% das chamadas de teste; um teste por cenário de neutralidade (sem time, fora do turno, sem jogo, bordas da janela pré-jogo e de H, em corrida); `05_fator_propensao` gera `fator_<momento>.csv`; se US-20 foi mantida, 300 entregadores em < 5 s |
| F5 | Em máquina limpa, README do zero reproduz 01 a 05 em <= 10 min por semente; relatório final com circularidade, teto oráculo, limites [A] e advertência de que reprovar OBJ-02 em sementes é resultado; nota de privacidade referenciada no README; ADRs consolidados; todos os requisitos M com teste verde |

## 3. Ordem e dependências

Ordem linear sugerida (uma pessoa). Cada issue só começa quando as dependências listadas estão integradas.

| Fase | Sequência |
|---|---|
| F0 | F0-01 -> F0-02 -> F0-03 -> F0-04 -> F0-05 |
| F1 | F1-01 -> F1-02 -> F1-03 -> F1-04 -> F1-05 -> F1-06 -> F1-07 -> F1-08 -> F1-09 -> F1-10 -> F1-11 -> F1-12 |
| F2 | F2-01 -> F2-02 -> F2-03 -> F2-04 -> F2-05 -> F2-06 -> F2-07 |
| F3 | F3-01 -> F3-02 -> F3-03 -> F3-04 -> F3-05 -> F3-06 -> F3-07 -> F3-08 -> F3-09 |
| F4 | F4-01 -> F4-02 -> F4-03 -> F4-04 |
| F5 | F5-01 -> F5-02 -> F5-03 -> F5-04 |

**Caminho crítico:** F0-02 -> F1-01 -> F1-03 -> F1-04 -> F1-06 -> F1-07 -> F1-08 -> F1-09 -> F2-01 -> F2-02 -> F2-03 -> F2-05 -> F2-07 -> F3-01 -> F3-05 -> F4-01 -> F4-02 -> F5-01 -> F5-04 (o ramo F3-01 -> F3-02 -> F3-03 também alimenta F5-01 e é quase tão longo). Itens fora do caminho crítico e adiáveis sem atrasar o MVP: F1-12 (após F1-09), F2-06 (após F2-01; pode andar em paralelo), F3-08, F3-09, F4-03, F4-04, F5-02 (pode ser escrita desde a F1).

**Riscos de sequência:** F1-04 (testes numéricos independentes de sobreposição, erro invisível por circularidade), F1-08 (laço sequencial por hora, RN-05), F2-02 (vazamento por `shift`/`cumsum`) e F3-01 (comportamento do `HistGradientBoostingClassifier` com `turno` categórico e NaN na versão fixada; ainda **não verificado**).

Dependências por issue estão na seção 8; a tabela de dependências é conferida por script (sem ciclos e sem referências inexistentes).

## 4. Definition of Ready e Definition of Done (iguais às do backlog)

**DoR** (uma issue só entra em andamento se):
1. Requisitos referenciados e critérios de aceite verificáveis, com termos definidos em `visao.md` seção 4.
2. Dependências resolvidas ou planejadas.
3. Estimativa P ou M (G deve ser quebrada).
4. Dados e parâmetros de configuração definidos.
5. Sem dúvida aberta bloqueante. Q-04 (pré-requisito de US-05, US-29 e US-19) está decidida (U1). O parâmetro `p_corrida_continua` e a semente principal precisam estar congelados (F0-05) antes de qualquer execução real.

**DoD** (uma issue só fecha se):
1. Critérios de aceite atendidos e demonstráveis.
2. Testes escritos e passando (RNF-04: unitários e, quando tocar o pipeline, o de integração); cobertura >= 80% nos módulos alterados.
3. Comando único passa localmente (ruff, formato, mypy nas funções públicas, import-linter) e o mesmo comando passa na CI (GitHub Actions, um job em Ubuntu).
4. Testes anti-vazamento passam quando a issue toca treino ou features.
5. Reprodutível: semente e configuração registradas.
6. Documentação atualizada (README, dicionário, ADR quando houver decisão); docstrings nas funções públicas.
7. Nenhum dado pessoal real no repositório.
8. Revisada e integrada à branch principal (o merge é do usuário).
9. Alterar limiar ou ε só por ADR com justificativa.

**Acréscimos do plano (não mudam o backlog):** ao fechar cada fase, `pip-audit` manual (RNF-10) e atualização do `ROADMAP.md`; o PR de uma issue cita a(s) US/RF e marca no corpo os critérios de aceite atendidos.

## 5. Riscos e dívidas aceitas

| ID | Risco | Prob. | Impacto | Mitigação e gatilho |
|---|---|---|---|---|
| R-01 | Esforço (43,5 d) acima da capacidade (RK-06, RK-08) | Média | Médio | Ordem de corte (seção 6); revisar na saída da F1 e da F2 contra o realizado |
| R-02 | OBJ-02 (+0,02 de AUC sobre C3) pode reprovar, inclusive na semente principal (RD-01: protótipo +0,014 a +0,035, uma de três sementes < 0,02) | Alta | Médio | Aceito e declarado (U2): meta e `ganho_queda` não mudam; reportar k de n e teto oráculo; gatilho: dois estágios (ADR 0002) por novo ADR |
| R-03 | Amostra de RF-17(a) (fanático em jogo de alta importância) de 25 a 155 linhas (RD-02): (a) "inconclusivo" e OBJ-03 não cumprido | Média | Médio | `n_min_grupo_a`; reportar n; mais sementes; nunca afrouxar ε_mono |
| R-04 | Circularidade (RK-01): modelo só reaprende o efeito plantado | Certa | Alto | Relatório final (F5-03), C3, controle negativo, teto oráculo |
| R-05 | Vazamento (RK-02) | Média | Alto | Whitelist, testes de perturbação, split cronológico; import-linter só como rede |
| R-06 | `HistGradientBoostingClassifier` com `turno` categórico e NaN não verificado na versão fixada (scikit-learn 1.10); thread único alonga o treino | Média | Médio | Verificação na F3-01 antes de treinar; se falhar, `turno` numérico por ADR |
| R-07 | Hash do CSV difere entre Windows e Ubuntu (RA-03) | Média | Baixo | Testar duas execuções no mesmo SO; não versionar hash |
| R-08 | Geração sequencial por hora ou escrita de CSV estoura 2 min (RNF-02) | Baixa | Médio | Medir na F1-08 e F1-09; ADR (Parquet só em intermediários, RA-04) |
| R-09 | Problemas só do Windows (dev) ou só do Linux (CI) | Média | Baixo | Dívida aceita: um SO na CI; `pathlib`; checar a CI a cada PR |
| R-10 | Parâmetros [A] do gerador sem lastro (RD-08); sintonia olhando protótipo (ADR 0014) | Certa | Médio | Declarar no relatório; congelar antes da execução real |
| R-11 | Uso indevido do conceito (renda, discriminação; RK-03, RK-04) | Baixa no estudo | Alto | F5-02; piso 0,3; fator só prioriza |

**Dívidas aceitas** (herdadas do HLD seção 12 e de `dados.md` seção 13): sem Parquet, MLflow, calibração pós-treino (só se o ECE reprovar, por ADR), CD, matriz de SO ou de Python na CI, Docker, lock com hashes, Dependabot, `pip-audit` automatizado ou workflow de aceitação na CI; dias de folga, sazonalidade e correlação chuva x demanda não modelados (RD-05); `demanda` e `chuva` da própria hora como feature (RD-09, declarado no relatório); US-26 (API) fora do MVP.

## 6. Ordem de corte (se o prazo apertar)

Cortar nesta ordem (como em `backlog-inicial.md`), com o ganho aproximado:
1. F4-04 (motivo do fator, US-21): -0,5 d.
2. F4-03 (meta de 5 s e lote como script, US-20): -0,5 d. O script 05 em si é exigido por RF-26; se a issue for cortada, mantém-se a versão mínima dentro de F4-01 e a meta de 5 s vira dívida.
3. F3-08 (segmentos, US-17) e F3-09 (multi-semente, US-33; manter ao menos 3 sementes se possível): -3 d.
4. Simplificar RN-02 e RN-03 (pré-jogo e compensação): mexe em F1-06 e dados.md; só por ADR.
5. Reduzir turnos e campeonatos (RD-05): só por ADR.

**Não cortar:** US-07 (parte do gerador), US-16 (F3-05, direção do efeito), US-23 (F5-03, relatório com limites).

## 7. Convenções para a publicação

- **Título:** `[Fn-nn] Descrição` (código estável; `BKL-01` para a fora do MVP).
- **Labels:** `tipo:feature`, `tipo:teste`, `tipo:docs`, `tipo:chore`; `fase:F0` a `fase:F5` e `fase:depois`; `prio:must`, `prio:should`, `prio:could`, `prio:wont`; `area:infra`, `area:gerador`, `area:dados`, `area:modelagem`, `area:avaliacao`, `area:fator`, `area:docs`; `est:P`, `est:M`, `est:G`.
- **Milestones:** `F0 Alicerce`, `F1 Dados sintéticos`, `F2 Split, features e baselines`, `F3 Modelo e avaliação`, `F4 Fator de propensão`, `F5 Fechamento`, `Depois (EP-08)`.
- **GitHub Project v2:** campos `Status` (Backlog, Pronta, Em andamento, Em revisão, Concluída), `Fase` (F0 a F5, Depois), `Prioridade` (Must, Should, Could, Won't), mais `Estimativa` (P, M, G) como campo opcional. Views (quadro, tabela, roadmap) não se criam por CLI: o usuário as cria na interface.
- **Corpo de cada issue:** contexto e relacionados, objetivo, tarefas em checklist, critérios de aceite, dependências, fora do escopo, labels e milestone (os campos abaixo). Texto em UTF-8 por `--body-file`.
- **Arquivos do repositório a publicar com o plano:** `README.md` v1, `ROADMAP.md` (fases, entregáveis, checklist, DoR e DoD), este plano e `das.md`.

## 8. Lista de issues propostas

Legenda de campos: **Tipo**, **Fase** (milestone), **Prio** (MoSCoW), **Est.**, **Relacionados** (US, RF, RNF, RN, ADR, D-xx, INV), **Depende de**. Os critérios de aceite são verificáveis; "Fora do escopo" aponta onde o assunto é tratado.

### Fase F0: Alicerce

### [F0-01] Esqueleto do projeto, pacote instalável e dependências fixadas
- **Tipo:** chore | **Fase:** F0 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-01; RF-26 (parcial), RNF-03, RNF-04 (esqueleto de testes), RNF-10, RNF-11, RNF-12; ADR 0004, 0009, 0010
- **Depende de:** nenhuma
- **Tarefas:** (1) layout `src/propensao/` com subpacotes `nucleo`, `entregadores`, `jogos`, `observacoes`, `modelagem`, `fator`, `infra`, `pipeline` (HLD seção 3); (2) `pyproject.toml` com `requires-python = ">=3.12"`, dependências de execução (pandas, numpy, scikit-learn, matplotlib) e extra `dev` (pytest, pytest-cov, ruff, mypy, pandas-stubs, import-linter, pip-audit); (3) `requirements.txt` com `==` gerado do ambiente validado; (4) conferir `.gitignore` (`data/`, `models/`, `reports/`, `logs/`, `.env`, `.venv`); (5) scripts `scripts/01..05` como esqueletos finos (`argparse`, `--config`, `--semente`) chamando `pipeline/etapa_NN` ainda vazias; (6) esqueleto de `tests/` por categoria (unit, dados, modelo, antivazamento, reprodutibilidade, integracao, aceitacao).
- **Critérios de aceite:** em clone limpo, `python -m venv .venv`, `pip install -r requirements.txt` e `pip install -e .[dev]` funcionam no Windows; `import propensao` funciona; cada script responde a `--help`; só pacotes de código aberto na lista de dependências (RNF-12).
- **Fora do escopo:** lógica de negócio; CI (F0-04).

### [F0-02] Configuração TOML validada e sementes por componente
- **Tipo:** feature | **Fase:** F0 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-01; RF-06, RF-02, RNF-01, RNF-11; ADR 0012; D-02
- **Depende de:** F0-01
- **Tarefas:** (1) `config.py` com `tomllib` para dataclasses imutáveis; (2) `config/padrao.toml`, `config/teste.toml` (60 entregadores, 30 dias, 40 jogos, `descanso_min_horas = 24`, `min_jogos_teste_erro = 3`) e `config/referencia.toml` (20 times com pesos fictícios, clássicos, campeonatos/fases, slots, turnos; `dados.md` seção 8); (3) validadores em português (somas de pesos = 1, ids, `n_dias` em 150..180, jogos em 250..350, `descanso_min_horas >= 2H + duração máxima`, `horizonte_horas >= 1,5`); (4) `nucleo/aleatorio.py` com `NOMES` fixo e `SeedSequence(semente).spawn`; (5) `hash_config` cobrindo `padrao`/`teste` e `referencia.toml`; (6) a modelagem recebe só `modelo`, `avaliacao`, `fator`, `features`, nunca `[efeito]`.
- **Critérios de aceite:** configuração inválida falha com mensagem em português (um teste por regra); alterar `referencia.toml` muda o `hash_config` (teste); mesma semente gera os mesmos `Generator`s (teste); a ordem de `NOMES` é congelada por teste; a configuração entregue à modelagem não contém `efeito` (teste); `teste.toml` carrega.
- **Fora do escopo:** valores finais de `[efeito]` e `[avaliacao]` (F0-05).

### [F0-03] Logging padronizado e erros do domínio
- **Tipo:** feature | **Fase:** F0 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-01; RNF-14; ADR 0012
- **Depende de:** F0-01
- **Tarefas:** `infra/logs.py` (português, `chave=valor`, console e `logs/etapa_NN_<carimbo>.log`; registra semente, hash da config, tamanhos, duração, caminhos relativos); `nucleo/erros.py` (`ErroConfig`, `ErroGeracao`, `ErroDados`); cronômetro reutilizável; sem linhas individuais nem caminhos pessoais nos logs.
- **Critérios de aceite:** teste lê o log de uma etapa de exemplo e encontra semente, hash da config, tamanhos, tempo e caminhos; nenhum campo individual em log; carimbos nunca entram nos arquivos hasheados (documentado).
- **Fora do escopo:** manifesto com hashes (F1-09).

### [F0-04] Comando único de qualidade e CI no GitHub Actions
- **Tipo:** chore | **Fase:** F0 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-01; RNF-03, RNF-04, RNF-08, RNF-09, RNF-10, RNF-11; OBJ-06; ADR 0011
- **Depende de:** F0-01
- **Tarefas:** (1) `tools/ci_local.py` (somente biblioteca padrão): `ruff check`, `ruff format --check`, `mypy` (`disallow_untyped_defs` em `src/`), `import-linter` (um contrato curto), tamanho de módulo <= ~300 linhas, checagem de privacidade (nesta issue: nenhum arquivo de dados versionado; a checagem de colunas é completada em F1-11), `pytest --cov-fail-under=80` sobre `src/propensao` (sem `infra/graficos.py`); opções `--rapido` e `--aceitacao`; (2) `.github/workflows/ci.yml`: um job em `ubuntu-latest`, Python 3.12, `permissions: contents: read`, executa `python tools/ci_local.py`; sem matriz de SO, sem `pip-audit`, sem `hypothesis`, sem lock com hashes; (3) recomendar ao usuário proteção da branch principal (check obrigatório da CI).
- **Critérios de aceite:** o comando passa em clone limpo no Windows; a CI fica verde no GitHub; um teste vermelho de propósito faz o comando e a CI falharem (evidência no PR); docstring faltando em função pública falha no lint (RNF-09).
- **Fora do escopo:** Dependabot, auditoria na CI, workflow de aceitação.

### [F0-05] Congelar parâmetros do ADR 0014, limiares e semente principal
- **Tipo:** docs | **Fase:** F0 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-05 (DoR), US-33; RF-17, RF-19, RF-31; OBJ-02; ADR 0014, 0012; D-17 (parte de configuração); Q-19
- **Depende de:** F0-02
- **Tarefas:** (1) gravar em `config/padrao.toml`: `[efeito]` (`ganho_queda = 1.5`, `p_corrida_continua = 0.35`, `queda_max = 0.5`, `fracao_pre = 0.2`, `fracao_comp = 0.3`, `janela_compensacao_min = 60`), `[avaliacao]` (`epsilon_ruido = 0.02`, `epsilon_mono = 0.01`, `n_min_faixa = 200`, `n_min_grupo_a = 25`, `n_min_dias = 3`, bins 10, reamostras 1000) e `[fator]` (`piso = 0.3`); (2) registrar no ADR 0014 a semente principal (2026, decidida pelo usuário) e as adicionais (2027 a 2030), que não podem ser 1 a 4; (3) registrar no ADR 0014 o commit do congelamento, que precisa ser anterior a qualquer execução do pipeline real; (4) teste de configuração que falha se `[geral].semente` estiver em {1, 2, 3, 4}.
- **Critérios de aceite:** valores no TOML iguais aos do ADR 0014 (teste de leitura); ADR 0014 cita data, commit e sementes; o teste da semente existe e passa.
- **Fora do escopo:** calibrar ou ajustar qualquer valor olhando resultados (só por novo ADR).

### Fase F1: Dados sintéticos

### [F1-01] Contrato de dados (`nucleo/esquema.py`) e gerador do dicionário
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-06 (dicionário), US-01; RF-07, RNF-08, RNF-09, RNF-13; ADR 0001, 0013; D-01; INV-01, INV-12
- **Depende de:** F0-02
- **Tarefas:** colunas, tipos, domínios e papéis (K, M, F, A, L, D) das tabelas `times`, `entregadores`, `jogos`, `contexto`, `observacoes`, `verdade_latente` e das features (`dados.md` seção 3); whitelist de 13 features, 6 de jogo e C3 de 7; lista de colunas proibidas; `CODIFICACAO_SEM_JOGO`; `VERSAO_ESQUEMA = 1`; gerador do dicionário (Markdown e CSV) com rótulo "sintético"; função que rejeita coluna fora da whitelist.
- **Critérios de aceite:** teste: dicionário cobre 100% das colunas; whitelist = 13, jogo = 6, C3 = 7; coluna proibida é rejeitada; dicionário e mensagens em português sem acento nas colunas (RNF-13).
- **Fora do escopo:** escrita dos CSV (F1-09).

### [F1-02] Entregadores com alocação por cotas
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-02; RF-01, RF-02; ADR 0012; D-03; INV-01, INV-02, INV-12
- **Depende de:** F1-01
- **Tarefas:** `entregadores/cotas.py` (maior resto sobre 20 times + "sem time" = 15%, e sobre 4 turnos) e `geracao.py` (etiquetas de time e turno embaralhadas independentemente; `fanatismo` Beta(2,5; 2,0) com 0 sem time; `taxa_aceite_base` em [0,5; 0,95]); ordem de consumo do `Generator` congelada.
- **Critérios de aceite:** com semente fixa há 300 linhas, fanatismo em [0,1], turnos válidos; contagem por time = cota ideal (diferença <= 1) e sem time = 15% +/- 1, com pesos dados (teste parametrizado); determinismo (mesma semente, mesmo resultado).
- **Fora do escopo:** persistência (F1-09).

### [F1-03] Calendário fictício de jogos e importância
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-03; RF-03; ADR 0012; D-04; INV-03, INV-04, INV-05
- **Depende de:** F1-01, F0-02
- **Tarefas:** `jogos/calendario.py` e `importancia.py`: mix de campeonatos, fases, clássicos por lista de pares, horários por slot, duração 105-120, rejeição por descanso mínimo (até `max_tentativas`, depois `ErroGeracao`), ordenação por início e só então `jogo_id`; colunas `jogo_id`, `fase`, `classico`; importância máxima 0,85 na final e 1,0 só em clássico.
- **Critérios de aceite:** J em [250, 350]; mandante != visitante; sem sobreposição por time e descanso >= `descanso_min_horas`; duração em [105, 120]; término no mesmo dia; clássico estritamente maior que comum no mesmo campeonato e fase; medição do tempo do sorteio com 300 jogos registrada (risco de D-04).
- **Fora do escopo:** janelas por hora (F1-04).

### [F1-04] Janelas de jogo por time e hora (sobreposição, pré-jogo, compensação)
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-03 (RN-11), US-30 (base); RN-08, RN-11, RN-02, RN-03, RN-12; ADR 0009, 0013, 0014; D-05
- **Depende de:** F1-03
- **Tarefas:** `jogos/janelas.py`: matrizes time x hora `s`, `sp`, `sc`, `imp`, `ate`, `desde` vetorizadas (valem só dentro de H); função de elegibilidade ao pré-jogo e à compensação (ADR 0014, item 4: turno em pelo menos uma hora de `Hj`, sem adjacência); testes numéricos independentes do código (jogo 19:15-21:05 => horas 19: 0,75; 20: 1,00; 21: 5/60).
- **Critérios de aceite:** testes numéricos de RN-11 e das bordas de H e da janela pré-jogo; exemplo do jantar com jogo 16:00-17:55 não é elegível e o `integral` é; exemplo 21:00-22:55 com `jantar` é elegível; no máximo um jogo do time dentro de H em qualquer hora (por construção).
- **Fora do escopo:** features de modelagem (F2-03).

### [F1-05] Contexto por hora (chuva e demanda)
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-04; RF-04, RN-09; D-06; INV-06
- **Depende de:** F0-02, F1-01
- **Tarefas:** `observacoes/contexto.py`: demanda com picos 11-14 e 18-22, fim de semana x 1,1, ruído; chuva por cadeia de dois estados com intensidade Beta(2,3); grade horária contínua.
- **Critérios de aceite:** demanda média nos picos > fora dos picos; `chuva` e `demanda` em [0,1]; sem lacunas na grade; determinismo.
- **Fora do escopo:** efeito de demanda e chuva no aceite (F1-07).

### [F1-06] Efeito do jogo na disponibilidade online (funções puras)
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-05; RF-05 (parcial); RN-01, RN-02, RN-03, RN-04, RN-06, RN-07, RN-08, RN-11; ADR 0014; D-07 (efeito); INV-09, INV-13
- **Depende de:** F1-02, F1-04, F1-05
- **Tarefas:** `observacoes/efeito.py`: queda potencial `Q = min(queda_max, ganho_queda x F x I) x escala`; queda líquida com `s`, pré-jogo, compensação e elegibilidade; neutralidades (sem time, fora do turno, jogo de outro time); probabilidade de online com ruído logit. Um teste unitário com valores conhecidos por regra.
- **Critérios de aceite:** um teste por RN-01, 02, 03, 04, 06, 07, 08 e 11; fanático em jogo importante no turno tem queda > ε_ruido; jogo fora do turno ou sem time: \|diferença\| < ε_ruido; compensação só para elegível; `queda_liquida` no domínio [-0,15; 0,5].
- **Fora do escopo:** `corrida_continua` e aceite (F1-07); laço por hora (F1-08).

### [F1-07] Aceite de corrida e corrida em andamento (funções puras)
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-29; RF-05 (parcial); RN-05, RN-09; ADR 0014; D-07 (aceite); INV-10
- **Depende de:** F1-06
- **Tarefas:** `observacoes/aceite.py`: aceite condicional com demanda e chuva; estado `corrida_continua` (aceitou(t-1) = 1 e sorteio com `p_corrida_continua`); protegido tem `queda_liquida = 0` (queda e compensação zeradas) sem forçar `online = 1`.
- **Critérios de aceite:** teste direcional: mais demanda eleva e chuva reduz o aceite (RN-09); teste unitário com `corrida_continua` injetado: sem a proteção o resultado difere (RN-05); entre as aceitações da hora anterior em hora com efeito, a proporção protegida fica em ~35% dentro da tolerância configurável; `online` não é forçado a 1.
- **Fora do escopo:** laço sequencial (F1-08).

### [F1-08] Gerador sequencial por hora e verdade latente
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-05, US-29; RF-05, RN-05, RNF-02; ADR 0012, 0014; D-08; INV-07, INV-08, INV-09, INV-10, INV-13
- **Depende de:** F1-06, F1-07
- **Tarefas:** `observacoes/gerador.py`: laço sequencial por hora vetorizado entre entregadores, quatro matrizes pré-sorteadas na ordem congelada (`ruido`, `u_online`, `u_aceite`, `u_corrida`), saída das observações e da `verdade_latente` (só horas no turno); primeira hora sem passado (`corrida_continua = 0`).
- **Critérios de aceite:** queda de `online` visível em horas com efeito vs. equivalentes (fanático, importância >= 0,7) > ε_ruido; INV-07 a INV-10 e INV-13 verificadas; simulação sem E/S abaixo de 2 min no volume real (cronometrada no log); `em_corrida` e `online` não aparecem como feature.
- **Fora do escopo:** escrita em CSV (F1-09).

### [F1-09] Persistência determinística, manifesto e script `01_gerar_dados`
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-06; RF-06, RF-07; RNF-01, RNF-02, RNF-14; OBJ-01; ADR 0001, 0012; D-09
- **Depende de:** F1-01, F1-02, F1-03, F1-05, F1-08
- **Tarefas:** `infra/csvio.py` (UTF-8, `\n`, floats com casas fixas, ordem de colunas e linhas, `dtype` explícito na leitura), `infra/hashing.py`, manifesto JSON por etapa (`hash_config` cobrindo `referencia.toml`, versões, SHA-256, `duracao_s`); `pipeline/etapa_01` e `scripts/01_gerar_dados.py`; `config` `raiz_dados` e `gravar_verdade_latente`; dicionário gravado ao lado dos dados.
- **Critérios de aceite:** duas execuções no mesmo ambiente dão hash idêntico dos CSV (teste); o manifesto não entra na reprodutibilidade; `verdade_latente.csv` só com `gravar_verdade_latente = true`; leitor recusa `versao_esquema` diferente; log com semente, tamanhos, tempo e caminhos; geração + escrita <= 2 min no volume real (RNF-02).
- **Fora do escopo:** controle negativo (F1-10), gráficos (F1-12).

### [F1-10] Controle negativo: geração de dados
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-07; RF-08, RF-19 (dados para o controle); ADR 0003, 0012; D-10; INV-11
- **Depende de:** F1-08, F1-09
- **Tarefas:** `efeito.escala = 0` com a subsemente `controle_negativo` só para as quatro matrizes de observações; cópias byte a byte de `times`, `entregadores`, `jogos`, `contexto` em `data/controle_negativo/`; definição de "hora equivalente" (`dados.md` 5.6) no teste.
- **Critérios de aceite:** SHA-256 das quatro tabelas de referência iguais às dos dados normais (teste); `observacoes` diferem; `queda_liquida = 0` e `p_aceitou == p_aceitou_sem_jogo` em todas as linhas; em horas de jogo vs. equivalentes, \|diferença da disponibilidade média\| < ε_ruido (população inteira); conjunto completo permite treino, validação e teste (US-32).
- **Fora do escopo:** treino e avaliação do controle negativo (F3-06).

### [F1-11] Validadores de dados e testes de dados
- **Tipo:** teste | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-06 (DoD), US-22 (parcial); RF-07, RF-08, RF-09 (alerta numérico de queda); RNF-04, RNF-08; OBJ-01; D-11
- **Depende de:** F1-09, F1-10
- **Tarefas:** validadores de produção (`ErroDados` em "bloqueia", `WARNING` e `verificacoes_dados.json` em "alerta") conforme `dados.md` seção 9; `tests/dados/` com `teste.toml`; checagem de privacidade completa em `ci_local.py` (colunas e arquivos permitidos, incluindo `verdade_latente`); teste de que 02 e 03 rodam sem `verdade_latente.csv`.
- **Critérios de aceite:** todas as regras "bloqueia" da seção 9 têm teste que falha com dado corrompido de propósito; alertas aparecem no log e no JSON; CSV com coluna fora do esquema faz o comando único falhar; dicionário cobre 100% das colunas de todos os CSV.
- **Fora do escopo:** verificação no volume real completo (F5-01).

### [F1-12] Inspeção dos dados: gráficos e relatório
- **Tipo:** feature | **Fase:** F1 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-08; RF-09, RNF-15; ADR 0003; D-12
- **Depende de:** F1-09
- **Tarefas:** `infra/graficos.py` e funções de agregação (disponibilidade por hora relativa ao jogo, por fanatismo e por importância; janelas antes, durante e depois); título e eixos com unidade; séries distinguidas por marcador ou estilo; chamada no final de 01; smoke test.
- **Critérios de aceite:** PNG gerados em `reports/inspecao/`; queda, pré-jogo e retorno com compensação visíveis; checklist RNF-15 aplicada (título, unidades, não só cor); smoke test verifica a criação dos arquivos.
- **Fora do escopo:** gráficos de avaliação (F3).

### Fase F2: Split, features e baselines

### [F2-01] Split cronológico por data
- **Tipo:** feature | **Fase:** F2 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-28; RF-30; RNF-05; ADR 0008; D-13
- **Depende de:** F1-09
- **Tarefas:** `modelagem/split.py` (60/20/20 dos dias, arredondamento documentado), `split.json`, validação de datas e da contagem de jogos no teste (erro < 30, alerta de 30 a 49, esperado ~50-70); mesmos cortes para o controle negativo.
- **Critérios de aceite:** teste: máx(treino) < mín(validação) < mín(teste); teste com ~30-36 dias; < 30 jogos bloqueia com mensagem em português; 30 a 49 gera alerta no log e no relatório; `split.json` lido pelas etapas seguintes.
- **Fora do escopo:** features (F2-02).

### [F2-02] Features de contexto e perfil sem vazamento
- **Tipo:** feature | **Fase:** F2 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-12; RF-12 (parcial), RF-07, RNF-05; ADR 0002, 0008; D-14a
- **Depende de:** F2-01, F1-10
- **Tarefas:** `modelagem/features.py` (parte 1): `hora`, `dia_semana`, `turno`, `demanda`, `chuva`, `fanatismo`, `taxa_aceite_hist` (`cumsum` por entregador, deslocada de uma linha, prior suavizado); só horas dentro do turno; saída por split e `cn_*`; `features.json`; `pipeline/etapa_02` e script 02 (parcial).
- **Critérios de aceite:** teste de perturbação: alterar `observacoes` com `data_hora >= T` e `contexto` com `data_hora > T` não muda nenhuma feature de T; sem colunas proibidas; 02 roda sem `verdade_latente.csv` presente (teste); contagem de linhas = linhas dentro do turno.
- **Fora do escopo:** features de jogo (F2-03).

### [F2-03] Features de jogo, `hora_com_jogo` e `neutralizar_jogo`
- **Tipo:** feature | **Fase:** F2 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-30; RF-12, RN-12; RNF-05; ADR 0013, 0008; D-14b
- **Depende de:** F2-02, F1-04
- **Tarefas:** features `em_jogo`, `fracao_sobreposicao`, `janela_pre_30min`, `importancia`, `minutos_ate_inicio`, `minutos_desde_fim`, válidas só dentro de H e neutras fora; coluna `hora_com_jogo`; `neutralizar_jogo` e `CODIFICACAO_SEM_JOGO` como única fonte; teste de que alterações em `jogos` são a única dependência futura permitida.
- **Critérios de aceite:** mesmo teste de perturbação; `neutralizar_jogo` é idempotente e dá r = 1 exato em linhas sem jogo em H (comparação com `equal_nan`); C3 = whitelist menos as 6 de jogo; bordas de H e da janela pré-jogo testadas; hora pós-jogo não é "hora com jogo" mas tem `minutos_desde_fim` válido.
- **Fora do escopo:** treino (F3-01).

### [F2-04] Baseline C1: taxa média expansiva do entregador
- **Tipo:** feature | **Fase:** F2 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-10; RF-11; RNF-05; ADR 0003; D-15
- **Depende de:** F2-02
- **Tarefas:** C1 em `modelagem/baselines.py` como função da coluna `taxa_aceite_hist` (sem treino).
- **Critérios de aceite:** o valor de C1 em t não muda se dados de t em diante forem alterados (teste anti-vazamento); primeira hora devolve o prior.
- **Fora do escopo:** avaliação (F2-07).

### [F2-05] Baseline C2: regra simples de redução em hora de jogo
- **Tipo:** feature | **Fase:** F2 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-09; RF-10; ADR 0003; D-15
- **Depende de:** F2-01, F2-03
- **Tarefas:** C2 em `modelagem/baselines.py`: parâmetro de redução estimado só no treino por razão entre taxas em horas de jogo e fora, gravado em `c2.json`; usa `hora_com_jogo` e `taxa_aceite_hist`; `pipeline/etapa_03` (parcial: só C2).
- **Critérios de aceite:** sem jogo devolve a taxa base; com jogo devolve valor reduzido (teste); o parâmetro não muda se validação e teste forem alterados; `c2.json` carregável.
- **Fora do escopo:** modelo (F3-01).

### [F2-06] Módulo de métricas e bootstrap por dia
- **Tipo:** feature | **Fase:** F2 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-11 (parcial); RF-15; RNF-06, RNF-07; ADR 0006
- **Depende de:** F2-01
- **Tarefas:** `modelagem/avaliacao/metricas.py`, `bootstrap.py`, `calibracao.py`: AUC e log loss (scikit-learn), ECE próprio com 10 bins por quantil (registra o número real de bins), bootstrap em blocos por dia (1000 reamostras, subsemente `bootstrap`), diferença pareada, descarte e contagem de reamostras sem uma das classes, filtro "horas de jogo".
- **Critérios de aceite:** ECE e bootstrap conferidos com casos de resultado conhecido; a diferença pareada usa as mesmas linhas; reamostras descartadas são contadas; mesmo seed dá o mesmo IC (RNF-01).
- **Fora do escopo:** tabela comparativa (F3-03).

### [F2-07] Avaliação de C1 e C2 no teste
- **Tipo:** feature | **Fase:** F2 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-11; RF-15 (parcial), RF-10, RF-11; ADR 0003, 0006
- **Depende de:** F2-04, F2-05, F2-06
- **Tarefas:** `pipeline/etapa_04` (parcial): AUC, log loss e calibração de C1 e C2 no teste, geral e em horas de jogo, com IC 95%; relata nº de dias e de jogos do teste; grava a tabela.
- **Critérios de aceite:** tabela gerada com IC por métrica; n de dias e jogos no relatório; o código de saída é 0 mesmo se um critério reprovar (reprovar é resultado); fixa o piso a ser superado por modelo e C3.
- **Fora do escopo:** comparação com o modelo (F3-03).

### Fase F3: Modelo e avaliação

### [F3-01] Treino do gradient boosting e seleção de hiperparâmetros
- **Tipo:** feature | **Fase:** F3 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-13; RF-13; RNF-01, RNF-05; ADR 0007, 0012
- **Depende de:** F2-03, F2-07, F0-05
- **Tarefas:** (1) **verificar na versão fixada** do scikit-learn o comportamento de `HistGradientBoostingClassifier` com `turno` categórico e NaN nativo (ainda não verificado; se falhar, ADR); (2) `modelagem/treino.py`: grade <= 6 combinações na validação cronológica, `early_stopping=False`, sem `monotonic_cst`, `random_state` fixo, `threadpool_limits(1)`; (3) artefato `.joblib` e `metadados.json` (semente, versão dos dados, data, hiperparâmetros); (4) conferência do SHA-256 do manifesto antes de `joblib.load`; (5) script 03 (modelo).
- **Critérios de aceite:** artefato carregável; metadados com semente, versão dos dados e data; duas execuções dão métricas idênticas com tolerância 1e-9 (mesma máquina); o treino rejeita coluna fora da whitelist; 03 roda sem `verdade_latente.csv`; seleção usa só validação, teste intocado.
- **Fora do escopo:** C3 (F3-02); calibração pós-treino (só por ADR se o ECE reprovar).

### [F3-02] Comparador C3 (modelo sem features de jogo)
- **Tipo:** feature | **Fase:** F3 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-31; RF-29; ADR 0007
- **Depende de:** F3-01
- **Tarefas:** treinar C3 com os mesmos dados e hiperparâmetros (escolhidos minimizando a soma da log loss de validação de modelo e C3); `c3.joblib`.
- **Critérios de aceite:** teste: lista de features de C3 = lista do modelo menos as 6 de jogo; mesmos hiperparâmetros registrados nos metadados.
- **Fora do escopo:** comparação (F3-03).

### [F3-03] Métricas comparativas e `verificacoes.json`
- **Tipo:** feature | **Fase:** F3 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-14; RF-15, RF-16; RNF-06; OBJ-02; ADR 0006, 0003
- **Depende de:** F3-02, F2-07
- **Tarefas:** tabela única modelo vs. C1, C2 e C3, geral e em horas de jogo, com ICs; diferença pareada de AUC vs. C3 em horas de jogo; log loss; `verificacoes.json` com aprovado/reprovado/inconclusivo por critério e valores; `--estrito` retorna código de erro; 04 sempre grava o relatório.
- **Critérios de aceite:** a tabela é gerada automaticamente; o critério OBJ-02 é avaliado como definido (limite inferior do IC > 0 e ponto >= 0,02, log loss menor que C3, AUC maior que C1 e C2); reprovação é gravada como resultado, código de saída 0 sem `--estrito`.
- **Fora do escopo:** teto oráculo (F3-07); variação entre sementes (F3-09).

### [F3-04] Calibração em horas de jogo
- **Tipo:** feature | **Fase:** F3 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-15; RF-15; RNF-07, RNF-15; OBJ-04; ADR 0006
- **Depende de:** F3-01, F2-06
- **Tarefas:** curva de calibração (PNG, RNF-15) e ECE com 10 bins por quantil e IC por bootstrap por dia, em horas de jogo; registro do número real de bins.
- **Critérios de aceite:** ECE e IC reportados; critério ECE <= 0,05 avaliado em `verificacoes.json`; gráfico com título, eixos e unidades.
- **Fora do escopo:** calibração pós-treino (contingência por ADR se o ECE reprovar).

### [F3-05] Checagem de direção do efeito (razão r)
- **Tipo:** teste | **Fase:** F3 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-16; RF-17; OBJ-03; ADR 0013, 0014
- **Depende de:** F3-01, F2-03
- **Tarefas:** `modelagem/avaliacao/direcao.py`: r = previsão com jogo / previsão contrafactual (`neutralizar_jogo`); (a) r médio de fanático em jogo de alta importância < 1 - ε_mono; (b) menor que o r médio de baixo fanatismo em jogo comum; (c) r não cresce com fanatismo nem importância (faixas largas, um eixo por vez, marginalizando o outro, ADR 0014 item 7); n mínimo por faixa e em (a); "inconclusivo" abaixo dele.
- **Critérios de aceite:** teste automatizado com asserções sobre dados sintéticos pequenos de resultado conhecido; relatório lista n de linhas e de dias por faixa e as faixas inconclusivas; (a) inconclusivo não conta como aprovado.
- **Fora do escopo:** controle negativo (F3-06).

### [F3-06] Controle negativo: treinar e avaliar `modelo_cn` e `c3_cn`
- **Tipo:** teste | **Fase:** F3 | **Prio:** Should | **Est.:** P
- **Relacionados:** US-32; RF-19; ADR 0003, 0014 (item 6), 0007
- **Depende de:** F1-10, F3-02, F3-03, F3-05
- **Tarefas:** em 03, treinar `modelo_cn` e `c3_cn` com os dados `cn_*` e os mesmos hiperparâmetros (sem nova seleção); em 04, avaliar no teste do controle negativo, população = todas as horas com `hora_com_jogo = 1`.
- **Critérios de aceite:** critério A: \|r médio - 1\| < ε_mono; critério B unilateral: reprova somente se o limite inferior do IC 95% do ganho de AUC de `modelo_cn` sobre `c3_cn` for > 0; limite superior, ponto, n de linhas e de dias reportados; teste automatizado dentro da Fase 3.
- **Fora do escopo:** mover ε ou o limiar (só por ADR).

### [F3-07] Teto oráculo em 04 (semente principal)
- **Tipo:** feature | **Fase:** F3 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-23 (parte), RF-27, RF-07 (única leitura de `verdade_latente`); OBJ-02; ADR 0014 (item 5); D-17
- **Depende de:** F3-03, F1-09
- **Tarefas:** função de 04 que lê `verdade_latente.csv` apenas para o relatório: ΔAUC = AUC(`p_aceitou`) - AUC(`p_aceitou_sem_jogo`) em horas de jogo do teste e `r` verdadeiro por faixas de fanatismo e importância; roda só se `gravar_verdade_latente = true` (semente principal).
- **Critérios de aceite:** teste: 02 e 03 passam sem o arquivo e nunca o abrem; o teto oráculo aparece no relatório e nunca em critério de aprovação; cálculo conferido em caso pequeno de resultado conhecido; sem o arquivo, o relatório diz "não calculado" em vez de falhar.
- **Fora do escopo:** usar a verdade latente em seleção de hiperparâmetros (proibido).

### [F3-08] Análise por segmento e importância das variáveis
- **Tipo:** feature | **Fase:** F3 | **Prio:** Should | **Est.:** M
- **Relacionados:** US-17; RF-18; RNF-15; ADR 0006
- **Depende de:** F3-03
- **Tarefas:** métricas por turno, campeonato e faixa de fanatismo (inclui grupos por time como checagem de risco, `seguranca-privacidade.md`) e importância das variáveis; tabela, gráfico e uma observação registrada no relatório.
- **Critérios de aceite:** tabela e gráfico gerados (RNF-15); observação escrita; segmentos pequenos sinalizados.
- **Fora do escopo:** análise causal.

### [F3-09] Repetição multi-semente
- **Tipo:** feature | **Fase:** F3 | **Prio:** Should | **Est.:** M
- **Relacionados:** US-33; RF-31; OBJ-02; ADR 0014, 0012, 0006; D-16 (apoio)
- **Depende de:** F3-03, F3-04, F3-05, F3-06
- **Tarefas:** driver em `tools/` (não é um sexto script) que roda 01 a 04 em 3 a 5 sementes com `raiz_dados = data/semente_<n>`, `gravar_verdade_latente = false` nas adicionais; tabela com média, desvio, mínimo e máximo de AUC, log loss e ECE; "k de n sementes cumprem" por critério; limpeza das pastas intermediárias.
- **Critérios de aceite:** semente principal (ADR 0014) fora de 1 a 4; OBJ-02 passa se a principal cumpre, e o relatório mostra "k de n"; reprovar em algumas sementes é registrado como resultado, não erro; fora do limite de 10 min do RNF-02 (vale por semente).
- **Fora do escopo:** mudar `ganho_queda` ou a meta de OBJ-02.

### Fase F4: Fator de propensão

### [F4-01] Função do fator de propensão (em lote)
- **Tipo:** feature | **Fase:** F4 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-18; RF-20, RF-22; RN-10; OBJ-05; ADR 0005, 0013
- **Depende de:** F3-01, F3-05, F2-03
- **Tarefas:** `fator/fator.py`: `fator_em_lote` (implementação única; `fator_propensao` é lote de tamanho 1), `fator = clip(p_com / max(p_sem, eps), piso, 1)` com `p_sem` do mesmo modelo e linha neutralizada; piso e `eps` da config; `pipeline/etapa_05` mínima (saída tabular).
- **Critérios de aceite:** teste de propriedade com entradas variadas: fator em [piso, 1]; conferência numérica: p_com = 0,3 e p_sem = 0,5 => 0,6; razão 0,2 => 0,3 (piso); p_com > p_sem => 1,0; sem jogo => 1,0 exato.
- **Fora do escopo:** regras de neutralidade antes do modelo (F4-02).

### [F4-02] Regras de neutralidade e indicador `em_corrida`
- **Tipo:** feature | **Fase:** F4 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-19; RF-21; RN-12, RN-13, RN-14; OBJ-05; ADR 0005
- **Depende de:** F4-01
- **Tarefas:** `fator/regras.py`: fator 1,0 sem chamar o modelo para sem time, fora do turno e hora "sem jogo"; em corrida (`aceitou(t-1) = 1`): fator calculado normalmente e coluna `em_corrida` na saída (fora das features); RN-13 coberta por RN-12.
- **Critérios de aceite:** um teste por cenário (sem time, fora do turno, sem jogo, bordas da janela pré-jogo e de H, hora pós-jogo, em corrida); em corrida o fator é igual ao de quem não está em corrida e o indicador está presente; teste próprio de RN-13 só se surgir sinal explícito de encerramento (registrado como não aplicável).
- **Fora do escopo:** encerramento antecipado de expediente.

### [F4-03] Script 05 e meta de desempenho do lote
- **Tipo:** feature | **Fase:** F4 | **Prio:** Should | **Est.:** P
- **Relacionados:** US-20; RF-23; RF-26 (parcial); RNF-02
- **Depende de:** F4-01
- **Tarefas:** `scripts/05_fator_propensao.py` com `--momento`; saída `reports/fator/fator_<momento>.csv`; medir o lote de 300 entregadores.
- **Critérios de aceite:** teste de volume e tempo: 300 entregadores em < 5 s, saída tabular; log com tamanhos e tempo.
- **Fora do escopo:** API (BKL-01). Se a issue for cortada, mantém-se o script mínimo de F4-01.

### [F4-04] Motivo textual do fator
- **Tipo:** feature | **Fase:** F4 | **Prio:** Could | **Est.:** P
- **Relacionados:** US-21; RF-24
- **Depende de:** F4-01
- **Tarefas:** campo `motivo` curto em português (neutro por regra: qual; reduzido por jogo: horas até o início ou desde o fim).
- **Critérios de aceite:** campo preenchido sempre que fator < 1 (teste).
- **Fora do escopo:** explicabilidade do modelo.

### Fase F5: Fechamento

### [F5-01] Execução completa, desempenho e README do zero
- **Tipo:** teste | **Fase:** F5 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-22; RF-26; RNF-02, RNF-04, RNF-10, RNF-12, RNF-14; OBJ-01, OBJ-06; D-16
- **Depende de:** F4-02, F3-03, F1-11
- **Tarefas:** teste de integração de 01 a 05 com `teste.toml` (< 60 s, logs inspecionados); execução em máquina limpa seguindo o README (sem atalhos); medir tempos no volume real (<= 10 min por semente; geração <= 2 min); verificação final dos dados (alertas dentro das faixas, tamanhos) e registro; `pip-audit` manual e resultado registrado; README com instalação, execução e resultados.
- **Critérios de aceite:** a sequência 01 a 05 do README funciona do zero; tempos no log; CI verde com o mesmo comando local; qualquer divergência entre README e código é corrigida; se o limite de 10 min estourar, abrir ADR (Parquet em intermediários).
- **Fora do escopo:** multi-semente (F3-09).

### [F5-02] Nota de privacidade e uso ético
- **Tipo:** docs | **Fase:** F5 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-24; RF-28; RNF-08; RK-03, RK-04, RK-05
- **Depende de:** nenhuma (pode ser escrita desde a F1)
- **Tarefas:** consolidar `seguranca-privacidade.md` em nota referenciada no README: time como dado pessoal no mundo real, base legal (orientação, não parecer jurídico), risco de impacto em renda, mitigações (piso, só quem não encerrou expediente, fator só prioriza).
- **Critérios de aceite:** nota referenciada no README; revisão do repositório contra a lista de campos permitidos feita (sem dado pessoal real); linguagem deixa claro que é orientação de engenharia.
- **Fora do escopo:** parecer jurídico.

### [F5-03] Relatório final com resultados, limites e circularidade
- **Tipo:** docs | **Fase:** F5 | **Prio:** Must | **Est.:** M
- **Relacionados:** US-23; RF-27; OBJ-01 a OBJ-06; RK-01; ADR 0014
- **Depende de:** F3-03, F3-04, F3-05, F3-06, F3-07, F3-09
- **Tarefas:** resultados dos três comparadores, calibração, direção, controle negativo, teto oráculo, k de n sementes; seção explícita de circularidade e "o que isso não prova"; limites: chuva e demanda da hora como feature (RD-09), parâmetros [A], proteção de corrida de 35% como parâmetro de desenho, OBJ-02 pode reprovar, ICs com poucos clusters (RA-01).
- **Critérios de aceite:** relatório em `docs/` com todas as seções; cada número vem de `verificacoes.json` ou de saída registrada; texto não afirma validade no mundo real.
- **Fora do escopo:** novos experimentos.

### [F5-04] Consolidação de ADRs e fechamento do MVP
- **Tipo:** docs | **Fase:** F5 | **Prio:** Must | **Est.:** P
- **Relacionados:** US-25; RNF-09, RNF-12, RNF-13; OBJ-06
- **Depende de:** F5-01, F5-03
- **Tarefas:** revisar e consolidar os ADRs escritos ao longo do projeto (formato, métrica, fórmula do fator, mudanças de limiar ou de H) e o índice em `hld.md`; checar os links; atualizar `ROADMAP.md` e a lista de dívidas; sugerir ao usuário a tag de versão.
- **Critérios de aceite:** todo ADR com status e links corretos; nenhuma decisão sem ADR; `ROADMAP.md` com as fases marcadas; checklist de README (RNF-09) cumprido.
- **Fora do escopo:** criar logs ou dicionário (já entregues).

### Fora do MVP

### [BKL-01] API de consulta do fator (EP-08)
- **Tipo:** feature | **Fase:** Depois | **Prio:** Won't | **Est.:** G
- **Relacionados:** US-26; RF-25; ADR 0009
- **Depende de:** F5-04
- **Tarefas:** definir contrato e escopo com o arquiteto antes de qualquer trabalho; reavaliar segurança (OWASP) e remover a restrição de "sem serviço".
- **Critérios de aceite:** a decisão do arquiteto (RF-25) está registrada em ADR e a issue é quebrada em issues P ou M antes de entrar em F-n.
- **Fora do escopo:** tudo no MVP. Estimativa G só para rastreio; não entra no esforço de 43,5 d.

## 9. Cobertura e publicação

**US -> issues** (conferido por script, ver `das.md` seção 6):

| US | Issues | US | Issues | US | Issues |
|---|---|---|---|---|---|
| US-01 | F0-01 a F0-04 | US-12 | F2-02 | US-24 | F5-02 |
| US-02 | F1-02 | US-13 | F3-01 | US-25 | F5-04 |
| US-03 | F1-03, F1-04 | US-14 | F3-03 | US-26 | BKL-01 |
| US-04 | F1-05 | US-15 | F3-04 | US-28 | F2-01 |
| US-05 | F1-06, F1-08 | US-16 | F3-05 | US-29 | F1-07, F1-08 |
| US-06 | F1-01, F1-09, F1-11 | US-17 | F3-08 | US-30 | F1-04, F2-03 |
| US-07 | F1-10 | US-18 | F4-01 | US-31 | F3-02 |
| US-08 | F1-12 | US-19 | F4-02 | US-32 | F3-06 |
| US-09 | F2-05 | US-20 | F4-03 | US-33 | F3-09 |
| US-10 | F2-04 | US-21 | F4-04 | US-27 | removida (sem requisito) |
| US-11 | F2-06, F2-07 | US-22 | F5-01, F1-11 | US-23 | F3-07, F5-03 |

**Tarefas de dados -> issues:** D-01 F1-01 | D-02 F0-02 | D-03 F1-02 | D-04 F1-03 | D-05 F1-04 | D-06 F1-05 | D-07 F1-06, F1-07 | D-08 F1-08 | D-09 F1-09 | D-10 F1-10 | D-11 F1-11 | D-12 F1-12 | D-13 F2-01 | D-14a F2-02 | D-14b F2-03 | D-15 F2-04, F2-05 | D-16 F5-01 (e F3-09) | D-17 F0-05, F3-07.

**O que foi publicado após o aval do usuário (repositório PÚBLICO):** `README.md` v1 (o que é, objetivo, status, diagrama de arquitetura, como será executado, links para `docs/`), `ROADMAP.md`, labels, 7 milestones, GitHub Project v2 (campos Status, Fase, Prioridade, Estimativa) preenchido com as 42 issues, e as 42 issues em português (UTF-8, `--body-file`). A publicação foi feita depois da versão 1.0 deste plano, fora dele: o plano em si não executou `gh`, não fez push e não criou issues.

## 10. Em aberto (dependem do usuário)

1. **Semente principal e adicionais** (Q-19): **decidida** pelo usuário: 2026 (principal) e 2027 a 2030. Resta registrá-las no ADR 0014 na F0-05.
2. **Valores de `n_min_faixa` = 200, `n_min_grupo_a` = 25 e `n_min_dias` = 3** (divergência 3): são decisão do tech lead, marcados [A]; o usuário pode ajustá-los até a F0-05 (depois, só por ADR).
3. **Critério do controle negativo** (divergência 1) e **regra sem adjacência** (divergência 2): decisões do tech lead que alteram texto aprovado; confirmar.
4. **"U5"**: citada em `dados.md` v0.2 mas ausente de requisitos e backlog (tratei como a regra de turno, U6). Confirmar a que decisão U5 se refere, se for outra.
5. **Esforço** (43,5 d contra 25 a 39 do backlog): aceitar o prazo de 3 meses com ~3 dias úteis por semana ou antecipar cortes.
6. **Sugestões fora do plano:** proteção da branch principal com a CI como checagem obrigatória; confirmar se o secret scanning do GitHub está ativo (`seguranca-privacidade.md` seção 5).
