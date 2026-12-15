# Requisitos

Versão 0.5 (alinhamento do tech lead sobre a v0.4: RF-17, RF-19, RN-02, RN-03 e RF-12/RN-12 alinhados ao ADR 0014 e ao ADR 0013). IDs estáveis: RF, RNF, RN, US, EP; o RF-14 não existe (ID não reutilizado). Prioridade MoSCoW: M, S, C, W. Termos como "hora de jogo", "jogo comum", ε, r, C1/C2/C3 estão definidos em `visao.md`, seção 4. Histórias em `backlog-inicial.md`.

## 1. Requisitos funcionais

### Geração de dados (Fase 1)

| ID | Requisito | Prio | Verificação |
|---|---|---|---|
| RF-01 | Gerar 300 entregadores (configurável) com id, time, fanatismo 0-1, turno, taxa_aceite_base | M | Teste: contagem, campos, domínios |
| RF-02 | Atribuir times a partir de 20 times reais com pesos configuráveis por **alocação por cotas (método do maior resto)**, ~15% sem time | M | Teste: com pesos dados, contagem de cada time igual à cota (diferença <= 1 do valor ideal); sem time = 15% +/- 1 entregador |
| RF-03 | Gerar 250-350 jogos em ~150-180 dias (Brasileirão, Copa do Brasil, Libertadores) com data_hora_inicio, mandante, visitante, campeonato, importancia, duracao_min 105-120. Importância derivada por campeonato/fase com acréscimo para clássicos de **lista configurável de pares** (importância máxima 0,85 na final; clássico pode chegar a 1,0). Colunas adicionais em `jogos`: `jogo_id`, `fase`, `classico` | M | Teste: contagem, campos válidos, mandante != visitante, sem sobreposição para o mesmo time; clássicos da lista com importância maior que jogos comuns do mesmo campeonato/fase |
| RF-04 | Gerar contexto por hora (chuva, demanda) com picos de almoço e jantar, cobrindo todo o período de ~150-180 dias | M | Teste: demanda média nos picos > fora dos picos |
| RF-05 | Gerar observações entregador x hora (online, aceitou) com a regra escondida (RN-01 a RN-09, RN-11), de forma **sequencial por hora**: online(t) depende do estado em t-1 (ex.: corrida em andamento). Volume esperado: até 300 x 24 x 180 = ~1,3 milhão de linhas (Q-04 decidida). O estado do gerador é `corrida_continua` (latente, probabilístico dado aceitou(t-1), p = 0,35; ver RN-05) | M | Testes unitários por regra; inspeção mostra queda em horas com efeito |
| RF-06 | Geração determinística por semente e configuração em arquivo | M | Duas execuções, mesmo ambiente: hash idêntico dos CSV |
| RF-07 | Persistir dados em CSV com dicionário de dados. Aceitos: `verdade_latente.csv` (probabilidades latentes, gravado só se `gravar_verdade_latente=true`; falso no multi-semente) e `config/referencia.toml` (tabelas de referência). Condições: a etapa 02 nunca abre `verdade_latente` junto com dados de teste; a política de privacidade (RNF-08) permite essas colunas | M | Arquivos criados; dicionário cobre 100% das colunas; teste de que a etapa 02 não lê `verdade_latente` |
| RF-08 | Modo controle negativo: gerar dados com efeito de jogo = 0 | **M** | Teste: em horas de jogo vs. horas equivalentes sem jogo, \|diferença da disponibilidade média\| < ε_ruido |
| RF-09 | Relatório de inspeção (disponibilidade por hora, fanatismo, importância, janelas antes/durante/depois) | M | Gráficos salvos; mostram a queda esperada |

### Split, baselines, features e modelo (Fases 2 e 3)

| ID | Requisito | Prio | Verificação |
|---|---|---|---|
| RF-30 | Split cronológico por data: treino 60%, validação 20%, teste 20% dos dias (teste ~30-36 dias); contagem de jogos no teste: **erro (bloqueia o pipeline) se < 30**, **alerta de 30 a 49**, esperado ~50-70 com 250-350 jogos em 150-180 dias; sem sobreposição de datas | M | Teste: máx(treino) < mín(validação) < mín(teste) |
| RF-10 | Baseline C2: reduzir a propensão em horas de jogo do time por parâmetro estimado só no treino | M | Teste: sem jogo devolve taxa base; com jogo devolve valor reduzido |
| RF-11 | Baseline C1: taxa média do entregador em **janela expansiva** (só observações anteriores ao momento) | M | Teste: valor em t não muda se dados de t em diante forem alterados |
| RF-12 | Features por (entregador, hora) usando só informação disponível no momento: hora, dia da semana, turno, demanda, chuva, fanatismo, taxa histórica expansiva, e features de jogo (jogo do time em andamento, minutos até início, minutos desde fim, janela dos 30 min antes, importância, fração de sobreposição), válidas apenas dentro do horizonte H (padrão 3 h, configurável; fora de H as features de jogo ficam no estado neutro "sem jogo" (`CODIFICACAO_SEM_JOGO`: `em_jogo`, `fracao_sobreposicao`, `janela_pre_30min` e `importancia` = 0; `minutos_ate_inicio` e `minutos_desde_fim` = NaN), no treino e na previsão contrafactual); `em_corrida` não entra nas features | M | Lista documentada; teste de perturbação (RNF-05) |
| RF-13 | Treinar gradient boosting para prever aceite, com split de RF-30; salvar artefato e metadados | M | Artefato carregável; metadados com semente, versão dos dados e data |
| RF-29 | Treinar o comparador C3: mesmo modelo, mesmos hiperparâmetros e dados, **sem** as features de jogo | M | Teste: lista de features de C3 = lista do modelo menos as de jogo |
| RF-15 | Avaliar AUC, log loss e calibração (10 bins por quantil, ECE) no teste, geral e em horas de jogo, com IC 95% (bootstrap por dia, 1000 reamostras) | M | Relatório com métricas e ICs |
| RF-16 | Tabela comparativa modelo vs. C1, C2 e C3 | M | Tabela gerada automaticamente |
| RF-17 | Checagem de direção usando r = previsão com jogo / previsão contrafactual sem jogo: (a) r médio de fanático em jogo de alta importância < 1 - ε_mono; (b) esse r médio < r médio de baixo fanatismo em jogo comum; (c) r não cresce com fanatismo nem com importância (tolerância ε_mono), verificado em **faixas largas de um eixo por vez**, marginalizando o outro. Cada faixa tem n mínimo de linhas e de dias (`[avaliacao].n_min_faixa` = 200 linhas e `n_min_dias` = 3, ADR 0014); abaixo dele o resultado é "inconclusivo" (não aprova nem reprova). O item (a) tem n mínimo próprio (`n_min_grupo_a` = 25 linhas e `n_min_dias` = 3), porque o grupo é pequeno (n esperado de dezenas a poucas centenas de linhas; dados.md RD-02) | M | Teste automatizado com asserções; relatório lista n por faixa e as faixas inconclusivas |
| RF-18 | Análise por segmento (turno, campeonato, faixa de fanatismo) e importância das variáveis | S | Tabela/gráfico gerado |
| RF-19 | Controle negativo: treinar `modelo_cn` e `c3_cn` com os dados de controle negativo (mesmos hiperparâmetros) e avaliar no teste do controle negativo. Controle negativo = **tabelas de referência idênticas** às dos dados normais e sorteio próprio apenas nas observações. População: todas as horas com hora_com_jogo = 1 do teste do controle negativo. Critérios: (1) \|r médio - 1\| < ε_mono; (2) unilateral: o critério **reprova somente se o limite inferior do IC 95% (bootstrap por dia, ADR 0006) do ganho de AUC de `modelo_cn` sobre `c3_cn` for > 0** (ganho detectável onde não há efeito); ganho negativo ou IC que inclui 0 não reprova; o limite superior é reportado, não é critério (sem mover ε) | S | Teste automatizado (dentro da Fase 3) |

### Fator de propensão (Fase 4)

| ID | Requisito | Prio | Verificação |
|---|---|---|---|
| RF-20 | `fator_propensao(entregador, momento)` devolve valor em [piso,1] | M | Teste de propriedade |
| RF-21 | Aplicar as regras de neutralidade RN-12 a RN-14 (fator = 1,0 quando sem time, fora do turno ou sem jogo, o que cobre o expediente encerrado enquanto o encerramento for o fim do turno; comportamento para quem está em corrida em RN-14) | M | Um teste por cenário |
| RF-22 | Fator = min(1, p_com_jogo / p_sem_jogo), limitado a [piso, 1]; p_sem_jogo é a previsão contrafactual do mesmo modelo para o mesmo entregador. Registrar em ADR (arquiteto confirma) | M | Teste: sem jogo => 1,0; piso respeitado; fórmula conferida em caso numérico |
| RF-23 | Execução em lote para todos os entregadores e um momento, com saída tabular em < 5 s para 300 entregadores | S | Teste de volume e tempo |
| RF-24 | Motivo textual curto do fator | C | Campo preenchido quando fator < 1 |
| RF-25 | Serviço/API de consulta do fator (EP-08) | W | Fora do MVP |

### Transversais

| ID | Requisito | Prio | Verificação |
|---|---|---|---|
| RF-31 | Repetir o pipeline (01 a 04) em 3 a 5 sementes e reportar média e variação (desvio e mínimo/máximo) das métricas principais, além do bootstrap por dia, com `gravar_verdade_latente=false`. Regra do OBJ-02 multi-semente: a **semente principal** é definida em ADR **antes** de rodar e não pode ser 1 a 4 (usadas na calibração do protótipo); o OBJ-02 passa se a semente principal cumpre; reportar "k de n sementes cumprem". Reprovar em algumas sementes é resultado, não erro; o OBJ-02 mede se o pipeline recupera um efeito plantado de força conhecida (ganho_queda 1,5) | S | Tabela por semente; ADR da semente principal anterior à execução |
| RF-26 | Scripts numerados 01 a 05 executáveis em sequência, entradas e saídas documentadas | M | README; execução em máquina limpa |
| RF-27 | Relatório final com resultados, limites e advertência de circularidade. Reporta o **teto oráculo** (ΔAUC das probabilidades latentes sobre o C3) e declara os limites: chuva/demanda da hora entram como feature; parâmetros do gerador marcados [A] (de desenho) | M | Documento com seção de limites e teto oráculo |
| RF-28 | Notas de privacidade e uso ético (dado pessoal, LGPD, risco discriminatório) | M | Documento referenciado no README |

## 2. Requisitos não funcionais

| ID | Atributo | Requisito e métrica | Verificação |
|---|---|---|---|
| RNF-01 | Reprodutibilidade | Mesma semente, configuração, versões fixadas e ambiente: CSV de dados com hash idêntico; modelo com random_state fixo e execução de thread único: métricas idênticas com tolerância 1e-9 (mesma máquina e sistema operacional) | Script compara hashes e métricas em duas execuções |
| RNF-02 | Desempenho | Com ~1,1 a 1,3 milhão de linhas de observação, pipeline 01 a 05 em até 10 min em CPU comum, 8 GB RAM, para uma semente; geração em até 2 min (se a geração sequencial por hora estourar, revisar por ADR). A repetição multi-semente (RF-31) fica fora desse limite | Cronometragem no log (RNF-14) |
| RNF-03 | Qualidade de código | Cobertura >= 80% nos módulos de lógica; linter, formatador e **mypy nas funções públicas** sem erros; um único comando local executa lint, tipos e testes; a CI (GitHub Actions, um job em Ubuntu) roda esse mesmo comando | Saída do comando |
| RNF-04 | Testabilidade | Testes unitários da regra de geração, das features e do fator; teste de integração do pipeline com volume reduzido em < 60 s | Suíte executada; incluído no DoD |
| RNF-05 | Anti-vazamento | (a) Teste de perturbação: alterar contexto e observações posteriores ao instante t não altera nenhuma feature de t; (b) taxa histórica em janela expansiva; (c) split cronológico | Testes automatizados |
| RNF-06 | Qualidade do modelo | Ver OBJ-02: AUC do modelo vs. C3 em horas de jogo >= +0,02 (diferença pareada, limite inferior do IC 95% > 0), log loss menor que C3, e AUC maior que C1 e C2 | Relatório de avaliação |
| RNF-07 | Calibração | ECE <= 0,05 em horas de jogo; 10 bins por quantil; IC 95% reportado | Relatório |
| RNF-08 | Privacidade | Nenhum dado pessoal real; ids anônimos sequenciais; dados rotulados como sintéticos; nota LGPD | Revisão do repositório (checagem de arquivos de dados e docs contra a lista de campos permitidos) |
| RNF-09 | Documentação | Docstring em toda função pública; README com instalação, execução e resultados; ADR por decisão relevante | Checagem do linter para docstrings; checklist de README e existência de ADRs listados no DoD |
| RNF-10 | Portabilidade | Python >= 3.12; requirements.txt com `==` gerado do ambiente validado (sem lock com hashes); suíte verde na CI em Ubuntu (um job, sem matriz de SO); caminhos via `pathlib` para não quebrar no Windows local; pip-audit manual antes de fechar cada fase (não na CI); sem hypothesis | CI verde; checklist de fase com pip-audit executado |
| RNF-11 | Manutenibilidade | Parâmetros em arquivo de configuração, sem números mágicos; módulos de até ~300 linhas | Revisão e checagem de tamanho por script |
| RNF-12 | Custo | Zero: somente ferramentas gratuitas e locais | Lista de dependências do repositório contém apenas pacotes de código aberto |
| RNF-13 | Idioma | Documentação e mensagens em português; colunas em português sem acento conforme dicionário | Conferência do dicionário e revisão de mensagens |
| RNF-14 | Observabilidade | Cada script registra semente, tamanho das tabelas, tempo e caminhos de saída | Inspeção do log em teste de integração |
| RNF-15 | Acessibilidade dos gráficos | Título, eixos com unidade; séries distinguidas também por marcador ou estilo de linha, não só cor | Revisão de checklist nos gráficos gerados |

## 3. Regras de negócio

Separadas em **regras do gerador** (comportamento sintético) e **regras do fator** (uso do modelo).

### Regras do gerador

| ID | Regra | Verificação |
|---|---|---|
| RN-01 | Em horas com efeito, a probabilidade de estar online cai proporcionalmente a fanatismo x importancia, até a queda máxima configurável (inicial 50%) | Teste unitário com valores conhecidos |
| RN-02 | Nos 30 min antes do início há queda pequena (fração configurável da queda do jogo), só para quem estava no turno em pelo menos uma hora que intersecta o jogo (hora adjacente não conta; ADR 0014, item 4) | Teste unitário |
| RN-03 | Após o fim há retorno ao normal, com leve alta de compensação por período curto e configurável, só para quem estava no turno em pelo menos uma hora que intersecta o jogo (hora adjacente não conta; ADR 0014, item 4) | Teste unitário |
| RN-04 | Ruído aleatório por observação | Teste: dois entregadores com mesmo perfil divergem em parte das observações |
| RN-05 | O estado do gerador é `corrida_continua`: latente e probabilístico, com p = 0,35 dado aceitou(t-1) (parâmetro de desenho, escolhido para o efeito ser detectável; **não** derivado da duração das corridas). Quem está nesse estado fica protegido: só a **queda do jogo** é removida, sem forçar online = 1, e a **compensação positiva (RN-03) é zerada**. Consequência: o gerador é sequencial por hora e online(t) depende do passado (Q-04 decidida) | Teste (US-29): entre as horas com aceitou(t-1) = 1 em hora com efeito, a proporção protegida fica em ~35% (tolerância configurável); protegido não sofre queda do jogo nem compensação, e online não é forçado a 1 |
| RN-06 | Jogo fora do turno do entregador não o afeta | Teste: \|diferença\| < ε_ruido |
| RN-07 | Entregador sem time não sofre efeito de jogo | Teste: \|diferença\| < ε_ruido |
| RN-08 | Um jogo afeta o entregador somente se o time dele é mandante ou visitante | Teste unitário |
| RN-09 | Demanda e chuva alteram a base de aceite (mais demanda eleva; chuva reduz), independente de jogo | Teste direcional |
| RN-11 | Hora afetada proporcionalmente à sobreposição: minutos do jogo na hora / 60 | Teste numérico |

### Regras do fator

| ID | Regra | Verificação |
|---|---|---|
| RN-10 | O fator nunca fica abaixo do piso configurado (inicial 0,3; coerente com a queda máxima do gerador, fator esperado mínimo ~0,5) | Teste de propriedade |
| RN-12 | Fator neutro (1,0) se o entregador não tem time, a hora está fora do seu turno, ou a hora é "sem jogo". "Hora com jogo" = fração de sobreposição > 0 OU janela pré-jogo (RN-02) ativa; fora disso é "sem jogo". As features de jogo valem apenas dentro do horizonte H (3 h, configurável; Q-12 decidida); fora de H as features de jogo ficam no estado neutro "sem jogo" (`CODIFICACAO_SEM_JOGO`: `em_jogo`, `fracao_sobreposicao`, `janela_pre_30min` e `importancia` = 0; `minutos_ate_inicio` e `minutos_desde_fim` = NaN), no treino e na previsão contrafactual | Teste por cenário, incluindo bordas da janela pré-jogo e de H |
| RN-13 | Coberta por RN-12 enquanto o encerramento do expediente for o fim do turno; reativar como regra própria se houver sinal explícito de encerramento (ver Q-04) | Teste de RN-12 cobre o fim do turno; teste novo só se houver sinal explícito |
| RN-14 | Entregador em corrida: a corrida em andamento nunca é afetada; o fator é calculado normalmente (RF-22) e aplicado apenas a novas ofertas; a saída inclui o indicador `em_corrida` (Q-04 decidida). O indicador observável `em_corrida` = aceitou(t-1) (não é o estado latente `corrida_continua`); é saída do fator, não feature do modelo | Teste: fator igual ao de quem não está em corrida; indicador presente |

## 4. Restrições e dependências

- Stack: Python >= 3.12, pandas, numpy, scikit-learn, matplotlib; scripts numerados 01 a 05; sem API no MVP.
- CI: GitHub Actions, um job em Ubuntu rodando o comando local único; sem matriz de SO, sem pip-audit na CI, sem hypothesis, sem lock com hashes.
- Decisões do usuário: piso do fator 0,3; calendário fictício; prazo do projeto 3 meses.
- Dados 100% sintéticos; times reais só como rótulos.
- Sem dependência externa de serviços.
- Repositório e issues ficam com o tech lead.

## 5. Rastreabilidade (resumo)

| Épico | Requisitos |
|---|---|
| EP-01 Gerador | RF-01 a RF-08, RN-01 a RN-09, RN-11, RNF-01, RNF-11 |
| EP-02 Inspeção | RF-09 |
| EP-03 Split e baselines | RF-30, RF-10, RF-11 |
| EP-04 Features e treino | RF-12, RF-13, RF-29, RNF-05 |
| EP-05 Avaliação | RF-15 a RF-19, RF-31, RNF-06, RNF-07 |
| EP-06 Fator | RF-20 a RF-24, RN-10, RN-12 a RN-14 |
| EP-07 Qualidade, docs, ética | RF-26 a RF-28, RNF-02 a RNF-04, RNF-08 a RNF-15 |
| EP-08 Evolução futura | RF-25 |
