# Matriz de rastreabilidade (DAS)

Versão 1.0 | Autor: tech lead | Liga **requisito -> ADR -> componente (módulo) -> issue -> teste**. Fontes: `requisitos.md` v0.5, `hld.md` v0.2 (seções 3, 8 e 14), `dados.md` v0.3, `plano-de-acao.md`. Os nomes de testes são **previstos**, exceto os da F0-01 (esqueleto, PR #43), da F0-02 (configuração e sementes, PR #44) e da F0-03 (logs, PR #45), que já existem e estão marcados como "existe" nas linhas de RF-02, RF-06, RF-26, RNF-01, RNF-04, RNF-10, RNF-11, RNF-12 e RNF-14; a coluna indica a categoria em `tests/` (HLD seção 8) e o que a verificação prova. Lacunas estão marcadas em **LACUNA** e resumidas na seção 5.

Convenções: "unit" = `tests/unit/`; "dados" = `tests/dados/`; "modelo" = `tests/modelo/`; "antivazamento" = `tests/antivazamento/`; "repro" = `tests/reprodutibilidade/`; "integração" = `tests/integracao/`; "aceitação" = `tests/aceitacao/` (marcador `lento`, execução manual por fase); "CI" = `tools/ci_local.py`.

## 1. Requisitos funcionais

| Req. | ADR | Componente / módulo | Issues | Teste (categoria: o que prova) |
|---|---|---|---|---|
| RF-01 | 0012 | `entregadores/geracao.py` | F1-02 | unit: contagem 300, campos e domínios; dados: INV-01 e INV-12 |
| RF-02 | 0012 | `entregadores/cotas.py` | F1-02 | unit (parametrizado): cota = ideal +/- 1 e sem time = 15% +/- 1 com pesos dados; dados: INV-02. Existe (F0-02), só a validação da referência (20 times com ids em ordem, somas de pesos): `tests/unit/test_config_referencia.py`, `test_config_robustez.py`; cotas previstas |
| RF-03 | 0012 | `jogos/calendario.py`, `jogos/importancia.py` | F1-03 | unit e dados: contagem, campos, mandante != visitante, sem sobreposição, clássico > comum (INV-03 a INV-05) |
| RF-04 | n/a | `observacoes/contexto.py` | F1-05 | unit: demanda média nos picos > fora; dados: grade contínua (INV-06) |
| RF-05 | 0012, 0014, 0002 | `observacoes/efeito.py`, `aceite.py`, `gerador.py` | F1-06, F1-07, F1-08 | unit: um teste por regra (RN-01 a RN-09, RN-11); dados: INV-07 a INV-10, INV-13; estatístico: proporção protegida ~35% |
| RF-06 | 0012, 0001 | `nucleo/aleatorio.py`, `infra/csvio.py`, `infra/hashing.py` | F0-02, F1-09 | repro: duas execuções, hash idêntico dos CSV; unit: ordem de `NOMES` congelada. Existe (F0-02): `tests/unit/test_aleatorio.py` (ordem de `NOMES` congelada, mesma semente gera os mesmos `Generator`s); hash dos CSV previsto |
| RF-07 | 0001, 0014 | `nucleo/esquema.py` (dicionário), `infra/csvio.py`, `config/referencia.toml` | F1-01, F1-09, F1-11, F2-02, F3-07 | dados: dicionário cobre 100% das colunas; antivazamento: 02 e 03 rodam sem `verdade_latente.csv` e nunca o abrem |
| RF-08 | 0003 | `observacoes/gerador.py` (`escala = 0`), `pipeline/etapa_01` | F1-10 | dados: \|diferença da disponibilidade\| < ε_ruido em horas de jogo vs. equivalentes; SHA-256 igual das 4 tabelas de referência |
| RF-09 | 0003 | `infra/graficos.py`, agregações em `observacoes` ou `pipeline` | F1-12 | smoke: PNG criados; **LACUNA parcial**: "mostra a queda esperada" é inspeção visual (checklist RNF-15); o alerta numérico de queda em `dados.md` seção 9 cobre a parte automatizável (F1-11) |
| RF-10 | 0003 | `modelagem/baselines.py` (C2) | F2-05 | unit: sem jogo devolve a taxa base, com jogo devolve valor reduzido; parâmetro só do treino |
| RF-11 | 0003 | `modelagem/baselines.py` (C1) | F2-04 | antivazamento: valor em t não muda se dados de t em diante mudam |
| RF-12 | 0002, 0013, 0008 | `modelagem/features.py`, `nucleo/esquema.py` (whitelist) | F2-02, F2-03 | antivazamento: perturbação em `observacoes` (>= T) e `contexto` (> T) não muda features de T; modelo: whitelist de 13, `em_corrida` ausente; unit: bordas de H |
| RF-13 | 0007, 0012 | `modelagem/treino.py` | F3-01 | modelo: artefato carrega, metadados completos; repro: métricas idênticas (1e-9) |
| RF-15 | 0006 | `modelagem/avaliacao/metricas.py`, `bootstrap.py`, `calibracao.py` | F2-06, F2-07, F3-03, F3-04 | unit: ECE, AUC e bootstrap com casos de resultado conhecido; integração: relatório com ICs |
| RF-16 | 0006, 0003 | `pipeline/etapa_04` (tabela comparativa) | F3-03 | integração: tabela gerada com modelo, C1, C2 e C3 |
| RF-17 | 0013, 0014 | `modelagem/avaliacao/direcao.py` | F3-05 | modelo: asserções (a), (b), (c) em dados pequenos de resultado conhecido, inclusive "inconclusivo" por n mínimo; aceitação: n por faixa no relatório |
| RF-18 | 0006 | `modelagem/avaliacao/segmentos.py` | F3-08 | smoke: tabela e gráfico gerados; **LACUNA**: a "observação registrada" é revisão de texto |
| RF-19 | 0003, 0014 | `pipeline/etapa_03` e `etapa_04` (modelos `_cn`) | F1-10, F3-06 | aceitação: critério A (\|r médio - 1\| < ε_mono) e critério B (reprova só com limite inferior do IC > 0); modelo: `modelo_cn` e `c3_cn` carregam |
| RF-20 | 0005 | `fator/fator.py` | F4-01 | propriedade (parametrizada, sementes fixas): fator em [piso, 1] |
| RF-21 | 0005 | `fator/regras.py` | F4-02 | unit: um teste por cenário (sem time, fora do turno, sem jogo, bordas) |
| RF-22 | 0005, 0013 | `fator/fator.py`, `modelagem/features.py` (`neutralizar_jogo`) | F4-01 | unit: p_com = 0,3 e p_sem = 0,5 => 0,6; razão 0,2 => piso; sem jogo => 1,0 exato |
| RF-23 | 0005 | `pipeline/etapa_05`, `scripts/05_fator_propensao.py` | F4-03 | integração: 300 entregadores em < 5 s |
| RF-24 | 0005 | `fator/fator.py` (campo `motivo`) | F4-04 | unit: campo preenchido sempre que fator < 1 |
| RF-25 | 0009 | nenhum (fora do MVP) | BKL-01 | **LACUNA intencional**: Won't; sem teste |
| RF-26 | 0009, 0003 | `scripts/01..05`, `pipeline/etapa_01..05` | F0-01, F4-03, F5-01 | integração: 01 a 05 em volume reduzido (< 60 s); aceitação manual: README do zero. Existe (F0-01): `tests/integracao/test_scripts_ajuda.py` e `test_scripts_argumentos.py` (`--help`, `--config`/`--semente` chegam à etapa, semente inválida rejeitada, etapa vazia sai com código 2); `tests/unit/test_argumentos.py` |
| RF-27 | 0014 | relatório em `docs/`; `pipeline/etapa_04` (teto oráculo) | F3-07, F5-03 | unit: teto oráculo em caso pequeno conhecido; **LACUNA**: o texto do relatório (limites, circularidade) é revisão no PR (DoD) |
| RF-28 | n/a | `docs/seguranca-privacidade.md` e nota | F5-02 | **LACUNA**: documento; verificação por checklist de revisão (sem teste automatizado) |
| RF-29 | 0007 | `modelagem/treino.py` (C3) | F3-02 | modelo: features de C3 = modelo menos as 6 de jogo; mesmos hiperparâmetros |
| RF-30 | 0008 | `modelagem/split.py` | F2-01 | unit: máx(treino) < mín(validação) < mín(teste); contagem de jogos (erro < 30, alerta de 30 a 49) |
| RF-31 | 0014, 0006, 0012 | `tools/` (driver multi-semente), `pipeline/etapa_04` | F3-09 | integração: tabela por semente e "k de n" gerados; **LACUNA parcial**: o resultado só é exercitado em aceitação manual (3 a 5 sementes em volume real) |

RF-14 não existe (ID não reutilizado).

## 2. Requisitos não funcionais

| Req. | ADR | Componente / módulo | Issues | Teste (categoria: o que prova) |
|---|---|---|---|---|
| RNF-01 | 0001, 0012 | `nucleo/aleatorio.py`, `infra/hashing.py`, `treino.py` (`random_state`, thread único) | F0-02, F1-09, F3-01 | repro: dois runs, hash idêntico dos CSV e métricas a 1e-9 (mesmo SO). Existe (F0-02): `tests/unit/test_aleatorio.py` (sementes) e `test_config.py` (`hash_config` estável e sensível a `referencia.toml`); hash dos CSV e métricas previstos |
| RNF-02 | 0001 (gatilho Parquet) | `pipeline/`, `observacoes/gerador.py` | F1-08, F1-09, F5-01 | aceitação: cronometragem no log (geração <= 2 min, pipeline <= 10 min por semente); **LACUNA**: não roda na CI (volume real), só manual por fase |
| RNF-03 | 0011 | `tools/ci_local.py` | F0-04 | CI: comando único e job único; prova com teste vermelho de propósito; cobertura >= 80%. Existe (F0-04): `tests/unit/test_ci_local.py`, `tests/unit/test_ci_local_reprova.py`, `tests/unit/test_workflow_ci.py`; a evidência do teste vermelho na CI está no PR da F0-04 |
| RNF-04 | 0011, 0009 | `tests/` (todas as categorias) | F0-01, F1-11, F5-01 | integração < 60 s; suíte no DoD. Existe (F0-01): as 7 categorias de `tests/` e `tests/unit/test_estrutura_testes.py`; o tempo < 60 s ainda não se aplica (etapas sem lógica) |
| RNF-05 | 0002, 0008, 0013 | `modelagem/features.py`, `split.py`, `baselines.py` | F2-01, F2-02, F2-03, F2-04 | antivazamento: perturbação, janela expansiva, split cronológico |
| RNF-06 | 0006 | `pipeline/etapa_04` | F3-03 | aceitação: AUC vs. C3 (limite inferior > 0, ponto >= 0,02), log loss, vs. C1 e C2; **o resultado pode reprovar** (é resultado, não erro) |
| RNF-07 | 0006, 0007 | `avaliacao/calibracao.py` | F3-04 | aceitação: ECE <= 0,05 com IC; **o resultado pode reprovar**; contingência de calibração só por ADR |
| RNF-08 | 0001 | `tools/ci_local.py` (privacidade), `nucleo/esquema.py` | F0-04, F1-11, F5-02 | CI: coluna ou arquivo fora do esquema falha. Existe (F0-04): arquivo de dados versionado falha (`test_ci_local.py`); previsto (F1-11): colunas fora do esquema. **LACUNA parcial**: ausência de dado pessoal em docs é revisão manual (DoD item 7) |
| RNF-09 | 0011 | ruff (regras `D`), README, ADRs | F0-04, F5-04 | CI: docstring em função pública. Existe (F0-04): `test_ci_local_reprova.py` prova que a falta de docstring reprova no ruff. **LACUNA parcial**: checklist de README e de ADRs é manual |
| RNF-10 | 0004, 0010, 0011 | `pyproject.toml`, `requirements.txt`, CI | F0-01, F0-04, F5-01 | Existe (F0-01): `tests/unit/test_empacotamento.py` (`requires-python`, dependências e extra `dev` do `pyproject.toml`, `requirements.txt` só com `==`, cobertura das dependências de execução; instalação manual verificada no Windows). Existe (F0-04): CI em Ubuntu com Python 3.12 (`.github/workflows/ci.yml`); **LACUNA**: sem Windows na CI (dívida aceita) e `pip-audit` manual por fase |
| RNF-11 | 0012, 0011 | `config.py`, `tools/ci_local.py` (tamanho de módulo) | F0-02, F0-04 | CI: módulos <= ~300 linhas; **LACUNA parcial**: "sem número mágico" é revisão (checklist). Existe (F0-02): parâmetros em TOML validado (`tests/unit/test_config*.py`); o limite de linhas por módulo existe (F0-04): `test_ci_local.py` prova que 301 linhas reprovam |
| RNF-12 | 0010 | `pyproject.toml` | F0-01, F5-04 | **LACUNA**: revisão da lista de dependências (manual); a lista de execução e do extra `dev` é fixada por `tests/unit/test_empacotamento.py` (F0-01), mas a licença de cada pacote segue sem verificação automática |
| RNF-13 | 0001 | `nucleo/esquema.py` (dicionário), mensagens em `config.py` e `erros.py` | F1-01, F5-04 | dados: colunas em português sem acento; **LACUNA parcial**: mensagens em português só por revisão |
| RNF-14 | 0012 | `infra/logs.py`, manifesto | F0-03, F1-09 | integração: log inspecionado (semente, tamanhos, tempo, caminhos). Existe (F0-03): `tests/integracao/test_log_etapa.py` (etapa de exemplo, sem caminho pessoal), `tests/unit/test_logs.py` e `tests/unit/test_saneamento.py`; manifesto previsto (F1-09) |
| RNF-15 | 0003 | `infra/graficos.py` | F1-12, F3-04, F3-08 | smoke (arquivo criado); **LACUNA**: título, eixos e estilo por checklist visual |

## 3. Regras de negócio

| Regra | ADR | Componente / módulo | Issues | Teste (categoria: o que prova) |
|---|---|---|---|---|
| RN-01 | 0014 | `observacoes/efeito.py` | F1-06 | unit: queda proporcional a F x I até `queda_max`, valores conhecidos |
| RN-02 | 0014 (item 4) | `observacoes/efeito.py`, `jogos/janelas.py` | F1-04, F1-06 | unit: pré-jogo só para elegível (turno em pelo menos uma hora de `Hj`); jantar com jogo 16:00-17:55 não elegível |
| RN-03 | 0014 (item 4) | `observacoes/efeito.py`, `jogos/janelas.py` | F1-04, F1-06 | unit: compensação só para elegível e não protegido; mesmo exemplo |
| RN-04 | 0012 | `observacoes/efeito.py` (ruído logit) | F1-06 | unit: dois perfis iguais divergem em parte das observações |
| RN-05 | 0014 | `observacoes/aceite.py`, `gerador.py` | F1-07, F1-08 | unit: `corrida_continua` injetado zera queda e compensação; estatístico: ~35% protegidos; `online` não forçado a 1 |
| RN-06 | 0014 | `observacoes/efeito.py` | F1-06 | unit: `queda_liquida = 0` fora do turno; dados: \|diferença\| < ε_ruido |
| RN-07 | n/a | `observacoes/efeito.py` | F1-06 | unit: `queda_liquida = 0` sem time; dados: \|diferença\| < ε_ruido |
| RN-08 | n/a | `jogos/janelas.py`, `observacoes/efeito.py` | F1-04, F1-06 | unit: só afeta quem tem o mandante ou o visitante |
| RN-09 | n/a | `observacoes/contexto.py`, `aceite.py` | F1-05, F1-07 | unit direcional: mais demanda eleva e chuva reduz o aceite |
| RN-10 | 0005 | `fator/fator.py` | F4-01 | propriedade: fator >= piso em entradas variadas |
| RN-11 | 0009, 0013 | `jogos/janelas.py` | F1-04, F1-06 | unit numérico independente: jogo 19:15-21:05 => 0,75; 1,00; 5/60 |
| RN-12 | 0013, 0005 | `fator/regras.py`, `modelagem/features.py` | F2-03, F4-02 | unit: um teste por cenário, incluindo bordas da janela pré-jogo e de H |
| RN-13 | 0005 | coberta por `fator/regras.py` (RN-12) | F4-02 | **LACUNA intencional**: sem teste próprio enquanto encerramento = fim do turno (coberta pelo teste de "fora do turno"); teste novo só se houver sinal explícito |
| RN-14 | 0005 | `fator/regras.py`, `pipeline/etapa_05` (`em_corrida`) | F4-02 | unit: fator igual ao de quem não está em corrida e indicador presente |

## 4. Objetivos

| Obj. | ADR | Componente / módulo | Issues | Verificação |
|---|---|---|---|---|
| OBJ-01 | 0001, 0012 | `pipeline/etapa_01`, manifesto | F1-09, F1-11, F5-01 | repro: hash idêntico; dados: volumes (300 entregadores, 150-180 dias, 250-350 jogos, ~1,1 a 1,3 milhão de linhas) |
| OBJ-02 | 0006, 0014 | `pipeline/etapa_04`, `tools/` multi-semente | F3-03, F3-07, F3-09 | aceitação: `verificacoes.json` (semente principal) e "k de n"; teto oráculo reportado; **pode reprovar** |
| OBJ-03 | 0013, 0014 | `avaliacao/direcao.py` | F3-05 | aceitação: (a), (b), (c) com n por faixa; "inconclusivo" não conta como cumprido |
| OBJ-04 | 0006 | `avaliacao/calibracao.py` | F3-04 | aceitação: ECE <= 0,05 em horas de jogo, IC reportado |
| OBJ-05 | 0005 | `fator/` | F4-01, F4-02 | propriedade e cenários: fator em [piso, 1] em 100% das chamadas; neutro nos casos de RN-12 |
| OBJ-06 | 0011 | `tools/ci_local.py`, README, ADRs | F0-04, F5-01, F5-04 | CI: cobertura >= 80% (existe desde F0-04, ver RNF-03); README do zero em F5-01 |

## 5. Lacunas e como serão tratadas

| # | Lacuna | Tratamento |
|---|---|---|
| L-01 | RF-25 e BKL-01 sem teste (Won't) | Intencional; reavaliar ao abrir EP-08 |
| L-02 | RN-13 sem teste próprio | Intencional (coberta por RN-12); teste novo só se o PO definir sinal explícito de encerramento (Q-04) |
| L-03 | RF-09, RNF-15 e a observação de RF-18 dependem de inspeção visual | Checklist na revisão do PR (DoD); parte automatizável coberta por alertas numéricos e smoke tests |
| L-04 | RF-27, RF-28, RNF-09 (README, ADR), RNF-12, RNF-13 (mensagens) e RNF-08 (docs) são verificados por revisão, não por teste | Checklist do DoD, revisão no PR e F5-04 |
| L-05 | RNF-02 (tempos) só roda manualmente, no volume real | Cronometragem no log e execução de aceitação por fase (F1, F3, F5) |
| L-06 | RNF-10: sem Windows na CI e `pip-audit` manual | Dívida aceita (HLD seção 12); `pip-audit` no critério de saída de cada fase |
| L-07 | RNF-06, RNF-07, OBJ-02 a OBJ-04 dependem de resultados (podem reprovar) | Reprovar é resultado: registrar em `verificacoes.json` e no relatório (F5-03); contingências só por ADR (dois estágios, calibração pós-treino) |
| L-08 | RF-31 só é exercitado no volume real | Aceitação manual em F3-09; teste de integração só checa a estrutura da tabela |
| L-09 | RNF-11 ("sem número mágico") sem verificação automática | Revisão de checklist; o validador de config reduz o risco |

Nenhum requisito M ficou sem issue. Os requisitos sem teste automatizado completo são os listados em L-01 a L-09.

## 6. Conferência executada

A cobertura desta matriz foi conferida por script (IDs citados existem, todo RF/RNF/RN/OBJ tem linha e issue, toda US tem issue). O resultado está no relatório de entrega do tech lead e deve ser reexecutado quando issues forem renumeradas.
