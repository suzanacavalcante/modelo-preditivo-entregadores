# Backlog Inicial

Versão 0.5 (alinhamento do tech lead). Estimativa: P (até meio dia), M (1 a 2 dias), G (3 ou mais; preferir quebrar). Termos e ε em `visao.md` seção 4. Requisitos em `requisitos.md`.

## Capacidade e prazo

Estimativa do tech lead: **25 a 39 dias úteis**, ou **2 a 4 meses** em paralelo com os estudos. O usuário definiu o prazo do projeto em **3 meses** (Q-09 decidida), compatível com a faixa; se apertar, usar a ordem de corte.

Ordem de corte sugerida, se o prazo apertar (cortar nesta ordem):
1. US-21 (motivo do fator)
2. US-20 (lote)
3. US-17 (análise por segmento) e US-33 (multi-semente) por último entre os cortes de avaliação, mantendo ao menos 3 sementes se possível
4. Simplificar RN-02 e RN-03 (pré-jogo e compensação)
5. Reduzir turnos e campeonatos

**Não cortar:** US-07 (parte do gerador), US-16 (direção do efeito), US-23 (relatório com limites).

## Ordem de entrega em fatias verticais

| Fatia | Valor entregue de ponta a ponta | Histórias |
|---|---|---|
| F0 | Alicerce: estrutura, configuração, logs, comando único de qualidade e CI | US-01 |
| F1 | Dados sintéticos completos (300 entregadores, calendário, contexto, observações com efeito, controle negativo) com dicionário e gráficos de inspeção | US-02, US-03, US-04, US-05, US-29, US-06, US-07, US-08 |
| F2 | Split por data, features sem vazamento e comparadores C1 e C2 avaliados no teste (C1 e C2 dependem das colunas `taxa_aceite_hist` e `hora_com_jogo`, por isso US-12 e US-30 entram aqui) | US-28, US-12, US-30, US-10, US-09, US-11 |
| F3 | Modelo e C3 treinados, comparados, calibrados, direção do efeito checada, controle negativo avaliado, teto oráculo, variação entre sementes | US-13, US-31, US-14, US-15, US-16, US-32, US-17, US-33 (e o teto oráculo, parte de US-23) |
| F4 | Função de fator de propensão utilizável | US-18, US-19, US-20, US-21 |
| F5 | Fechamento: execução limpa, relatório, ética, consolidação de ADRs | US-22, US-23, US-24, US-25 |
| Depois | API de consulta | US-26 (EP-08) |

## EP-01 Gerador de dados sintéticos

**US-01 Estrutura base, configuração, logs e CI** (M, Must; RNF-03, RNF-10, RNF-11, RNF-14)
Como estudante, quero esqueleto com configuração em arquivo, dependências fixadas (requirements.txt com `==`, Python >= 3.12), logging padronizado, um comando único de qualidade e a CI rodando esse mesmo comando, para trabalhar com qualidade desde o início.
- Em clone limpo, o comando único executa lint, mypy e testes, e passa.
- GitHub Actions: um único job em Ubuntu roda o mesmo comando local; sem matriz de dois SO, sem pip-audit na CI, sem hypothesis, sem lock com hashes.
- Configuração de volumes, pesos, ε, piso e parâmetros do efeito vive em arquivo.
- Utilitário de log registra semente, tamanhos, tempo e caminhos.

**US-02 Gerar entregadores** (P, Must; RF-01, RF-02)
Como estudante, quero 300 entregadores com time, fanatismo, turno e taxa_aceite_base, para ter a população do estudo.
- Dado semente fixa, há 300 linhas, fanatismo em [0,1], turnos válidos.
- Alocação por cotas (maior resto): cada time com a cota ideal (diferença <= 1); sem time = 15% +/- 1 entregador.
- Dependência: US-01.

**US-03 Gerar calendário de jogos** (M, Must; RF-03)
Como estudante, quero 250-350 jogos em ~150-180 dias nos três campeonatos com importância derivada, para ter eventos que afetam o comportamento.
- Campos válidos; mandante != visitante; sem sobreposição por time; duração 105-120.
- Importância derivada de campeonato/fase; clássicos da lista configurável têm importância maior que jogos comuns do mesmo campeonato e fase. Máximo 0,85 na final; clássico até 1,0.
- Colunas adicionais em `jogos`: `jogo_id`, `fase`, `classico`.
- Dependência: US-01.

**US-04 Gerar contexto por hora** (P, Must; RF-04, RN-09)
- Demanda média nos picos > fora dos picos; chuva em [0,1].
- Dependência: US-01.

**US-05 Efeito do jogo na disponibilidade online** (M, Must; RF-05 parcial, RN-01 a RN-04, RN-06 a RN-08, RN-11)
Como estudante, quero a variável online gerada com o efeito do jogo, para ter padrão conhecido.
- Dado fanático em jogo importante dentro do turno, a disponibilidade média cai em relação a horas equivalentes sem jogo (queda > ε_ruido).
- Dado jogo fora do turno, ou entregador sem time, \|diferença\| < ε_ruido (ε_ruido = 0,02).
- Queda pequena nos 30 min antes e leve alta após o fim, conforme parâmetros.
- Um teste unitário por regra.
- Gerador sequencial por hora: online(t) depende do estado em t-1; `em_corrida` não vira feature.
- Pré-jogo (RN-02) e compensação (RN-03) valem só para quem estava no turno durante o jogo em pelo menos uma hora que intersecta o jogo (hora adjacente não conta); regra no ADR 0014, item 4.
- **DoR específico:** Q-04 resolvida (decidida: estado `corrida_continua`, ver US-29; encerramento = fim do turno).
- Dependências: US-02, US-03, US-04.

**US-29 Aceite de corrida e corrida em andamento** (M, Must; RF-05 parcial, RN-05, RN-09)
Como estudante, quero a variável aceitou corrida gerada a partir de taxa_aceite_base, demanda, chuva e disponibilidade, e a regra de corrida em andamento, para completar as observações.
- Estado `corrida_continua` (latente, probabilístico) com p = 0,35 dado aceitou(t-1): parâmetro de desenho, não derivado da duração das corridas.
- Dado aceitou(t-1) = 1 em hora com efeito, a proporção de protegidos fica em ~35% (tolerância configurável). O protegido perde só a queda do jogo (online não é forçado a 1) e tem a compensação positiva zerada (RN-05).
- Mais demanda eleva e chuva reduz o aceite (teste direcional).
- DoR: Q-04 decidida (cumprido).
- Dependência: US-05.

**US-06 Determinismo, persistência e dicionário** (M, Must; RF-06, RF-07, RNF-01)
Como estudante, quero salvar os dados em CSV com dicionário e obter o mesmo resultado com a mesma semente.
- Duas execuções no mesmo ambiente: hash idêntico dos CSV.
- Dicionário de dados cobre 100% das colunas (item de DoD aqui, não na F5).
- `verdade_latente.csv` (só com `gravar_verdade_latente=true`; falso no multi-semente) e `config/referencia.toml` aceitos; a etapa 02 nunca abre `verdade_latente` junto com dados de teste (teste automatizado); privacidade (RNF-08) permite essas colunas.
- Dependências: US-02, US-03, US-04, US-05, US-29.

**US-07 Gerar dados de controle negativo** (P, Must; RF-08)
Como estudante, quero gerar dados com efeito de jogo = 0, para usá-los como controle.
- Em horas de jogo vs. horas equivalentes sem jogo, \|diferença da disponibilidade média\| < ε_ruido.
- Gera conjunto completo (treino/validação/teste) com a mesma estrutura, para que o modelo do RF-19 possa ser treinado e avaliado nele (US-32).
- Dependências: US-05, US-29, US-06 (escrita determinística e manifesto).

## EP-02 Inspeção dos dados

**US-08 Relatório de inspeção** (M, Must; RF-09, RNF-15)
- Gráficos de disponibilidade por hora, fanatismo, importância e janelas antes/durante/depois; queda e retorno visíveis; séries distinguíveis sem depender só de cor.
- Dependência: US-06.

## EP-03 Split e baselines (Fase 2)

**US-28 Split cronológico por data** (P, Must; RF-30, RNF-05c)
Como estudante, quero dividir os dias em treino 60%, validação 20%, teste 20%, para avaliar sem vazamento.
- máx(treino) < mín(validação) < mín(teste), verificado por teste; teste de ~30-36 dias.
- Contagem de jogos no teste: erro (bloqueia o pipeline) se < 30; alerta de 30 a 49; esperado ~50-70.
- Dependência: US-06.

**US-09 Baseline C2 por regra simples** (M, Must; RF-10)
- Parâmetro de redução estimado só no treino; sem jogo devolve taxa base.
- Dependência: US-28.

**US-10 Baseline C1 taxa média do entregador** (P, Must; RF-11, RNF-05b)
- Janela expansiva; valor em t não muda se dados de t em diante forem alterados.
- Dependência: US-28.

**US-11 Avaliação dos baselines** (M, Must; RF-15 parcial)
Como estudante, quero AUC, log loss e calibração de C1 e C2 no teste, para fixar os pisos.
- Métricas geral e em horas de jogo, com IC 95% (bootstrap por dia, 1000 reamostras, 10 bins por quantil).
- Dependências: US-09, US-10.

## EP-04 Features e treino (US-12 e US-30 na Fase 2; US-13 e US-31 na Fase 3)

**US-12 Features de contexto e perfil sem vazamento** (M, Must; RF-12 parcial, RNF-05)
- Hora, dia da semana, turno, demanda, chuva, fanatismo, taxa histórica expansiva; lista documentada.
- Teste de perturbação: alterar dados posteriores a t não muda as features de t.
- Dependências: US-06, US-28.

**US-30 Features de jogo** (M, Must; RF-12 parcial)
- Jogo em andamento, minutos até início e desde o fim, janela de 30 min, importância, fração de sobreposição; mesmo teste de perturbação.
- Válidas só dentro do horizonte H (padrão 3 h, configurável; Q-12); fora de H ficam no estado neutro "sem jogo" (`CODIFICACAO_SEM_JOGO`: indicadores e importância = 0; minutos até o início e desde o fim = NaN), no treino e na previsão contrafactual; produz também a coluna `hora_com_jogo` usada por C2 e pelas métricas.
- Dependências: US-12, US-03 (janelas de jogo).

**US-13 Treino do gradient boosting** (M, Must; RF-13)
- Artefato carregável e metadados (semente, versão dos dados, data); random_state fixo e thread único.
- Dependências: US-11, US-12, US-30.

**US-31 Comparador C3 (modelo sem features de jogo)** (P, Must; RF-29)
- Mesmos dados e hiperparâmetros; features = modelo menos as de jogo (teste).
- Dependência: US-13.

## EP-05 Avaliação (Fase 3)

**US-14 Métricas comparativas** (M, Must; RF-15, RF-16, RNF-06)
- Tabela única: modelo vs. C1, C2 e C3, geral e em horas de jogo.
- Sucesso: AUC do modelo vs. C3 em horas de jogo >= +0,02 (limite inferior do IC 95% da diferença pareada > 0); log loss menor; AUC maior que C1 e C2.
- Dependências: US-11, US-13, US-31.

**US-15 Calibração em horas de jogo** (M, Must; RF-15, RNF-07)
- Curva e ECE <= 0,05, 10 bins por quantil, IC 95% reportado.
- Dependência: US-13.

**US-16 Checagem de direção do efeito** (P, Must; RF-17)
- Checagens (c) em faixas largas de um eixo por vez, marginalizando o outro; n mínimo por faixa (`n_min_faixa` = 200 linhas e `n_min_dias` = 3) e em (a) (`n_min_grupo_a` = 25 linhas e `n_min_dias` = 3); abaixo dele, "inconclusivo" (ADR 0014, item 7).
- Com r = previsão com jogo / previsão contrafactual sem jogo: (a) r médio de fanático em jogo de alta importância < 1 - ε_mono; (b) menor que r médio de baixo fanatismo em jogo comum (importância <= 0,4); (c) r não cresce com fanatismo nem importância, tolerância ε_mono = 0,01.
- Dependência: US-13.

**US-32 Controle negativo: treinar e avaliar** (P, Should; RF-19)
- Treinar `modelo_cn` e `c3_cn` com os dados de controle negativo (mesmos hiperparâmetros; tabelas de referência idênticas, sorteio próprio só nas observações) e avaliar no teste do controle negativo.
- População: todas as horas com hora_com_jogo = 1 do teste do controle negativo.
- Critérios: \|r médio - 1\| < ε_mono; e, unilateral, **reprova somente se o limite inferior do IC 95% do ganho de AUC de `modelo_cn` sobre `c3_cn` for > 0** (limite superior reportado, não é critério; ε não muda; ADR 0014, item 6).
- Dependências: US-07, US-13, US-31, US-14 (bootstrap pareado). Dentro da F3.

**US-33 Repetição multi-semente** (M, Should; RF-31; reestimada de P para M: exige `raiz_dados` por semente e um driver em `tools/`)
Como estudante, quero repetir o pipeline em 3 a 5 sementes e reportar a variação das métricas, além do bootstrap por dia, para saber se os resultados dependem da semente.
- Tabela com média, desvio e mínimo/máximo de AUC, log loss e ECE por semente, no relatório; `gravar_verdade_latente=false`.
- Semente principal definida em ADR antes de rodar, fora de 1 a 4 (usadas na calibração do protótipo). OBJ-02 passa se a semente principal cumpre; reportar "k de n sementes". Reprovar em algumas é resultado, não erro; OBJ-02 mede a recuperação de um efeito plantado de força conhecida (ganho_queda 1,5).
- Fora do limite de 10 min do RNF-02 (que vale por semente).
- Dependências: US-14, US-15.

**US-17 Análise por segmento e importância das variáveis** (M, Should; RF-18)
- Tabela e gráfico por turno, campeonato e faixa de fanatismo; uma observação registrada no relatório.
- Dependência: US-14.

## EP-06 Fator de propensão (Fase 4)

**US-18 Função de fator** (M, Must; RF-20, RF-22, RN-10)
- Fator = min(1, p_com_jogo / p_sem_jogo) limitado a [piso, 1]; sem jogo = 1,0; caso numérico conferido; decisão em ADR (arquiteto confirma).
- Dependências: US-13, US-16, US-30 (`neutralizar_jogo`).

**US-19 Regras de neutralidade e corrida em andamento** (P, Must; RF-21, RN-12 a RN-14)
- Cenários: sem time, fora do turno, sem jogo (hora "sem jogo": sobreposição = 0 e fora da janela pré-jogo; bordas testadas), em corrida (fator igual ao normal, indicador `em_corrida` na saída, que não é feature).
- RN-13 (expediente encerrado) é coberta por RN-12 enquanto encerramento = fim do turno; teste próprio só se surgir sinal explícito de encerramento.
- Dependências: US-18; Q-04.

**US-20 Execução em lote** (P, Should; RF-23)
- 300 entregadores em menos de 5 segundos, saída tabular.
- Dependência: US-18.

**US-21 Motivo do fator** (P, Could; RF-24)
- Campo de motivo preenchido sempre que fator < 1.
- Dependência: US-18.

## EP-07 Qualidade, documentação e ética

**US-22 Execução completa e testes de integração** (M, Must; RF-26, RNF-02, RNF-04)
- Em máquina limpa, a sequência 01 a 05 funciona seguindo o README, em até 10 min por semente (~1,1 a 1,3 milhão de linhas); teste de integração com volume reduzido em < 60 s.
- A CI (GitHub Actions, um job em Ubuntu) passa rodando o mesmo comando local; pip-audit executado manualmente antes de fechar a fase.
- Dependências: US-18, US-14.

**US-23 Relatório final com limites** (M, Must; RF-27)
- Seção explícita de circularidade; resultados dos três comparadores e do controle negativo.
- Reporta o teto oráculo (ΔAUC das probabilidades latentes sobre o C3) e declara os limites: chuva/demanda da hora como feature; parâmetros do gerador marcados [A].
- Dependências: US-14, US-15, US-16.

**US-24 Nota de privacidade e uso ético** (P, Must; RF-28, RNF-08)
- Time como dado pessoal, base legal no mundo real, risco de impacto em renda, mitigações (piso, só quem não encerrou expediente). Pode ser escrita desde F1.

**US-25 Consolidação de ADRs** (P, Must; RNF-09)
- Apenas consolida e revisa os ADRs escritos ao longo do projeto (split, formato, métrica principal, fórmula do fator, mudança de limiares). Não é o lugar de criar logs nem dicionário.
- Dependência: todas as US de decisão.

## EP-08 Evolução futura

**US-26 API de consulta do fator** (G, Won't; RF-25). Pendente de decisão do arquiteto.

(US-27, dashboard, removida: não tinha requisito associado. Pode ser reaberta se surgir RF.)

## Definition of Ready (DoR)

1. Requisitos referenciados e critérios de aceite verificáveis, com termos definidos em `visao.md` seção 4.
2. Dependências resolvidas ou planejadas.
3. Estimativa P ou M (G deve ser quebrada).
4. Dados e parâmetros de configuração definidos.
5. Sem dúvida aberta bloqueante. Em particular, **Q-04 é pré-requisito de US-05, US-29 e US-19** (cumprido: decidida, U1).

## Definition of Done (DoD)

1. Critérios de aceite atendidos e demonstráveis.
2. Testes escritos e passando (incluindo RNF-04: unitários e, quando tocar o pipeline, o de integração); cobertura >= 80% nos módulos alterados.
3. Comando único passa localmente (linter, formatador e mypy nas funções públicas) e o mesmo comando passa na CI (GitHub Actions, um job em Ubuntu).
4. Testes anti-vazamento passam quando a história toca em treino ou features.
5. Reprodutível: semente e configuração registradas.
6. Documentação atualizada (README, dicionário, ADR quando houver decisão); docstrings nas funções públicas.
7. Nenhum dado pessoal real no repositório.
8. Revisada e integrada à branch principal.
9. Alterar limiar ou ε só por ADR com justificativa.

## Perguntas em aberto e premissas

| ID | Pergunta / premissa | Dono | Impacto | Padrão assumido | Estado |
|---|---|---|---|---|---|
| Q-01 | Alvo principal: aceitou corrida ou online (ou dois estágios)? | Arquiteto / dados | Médio | Aceitou corrida; online como secundário | **Decidida (ADR 0002)** |
| Q-02 | Formato de armazenamento | Arquiteto | Baixo | CSV (necessário para o hash de RNF-01) | Assumida |
| Q-03 | Piso do fator | Usuário | Médio (ético) | 0,3 (folga sobre queda máxima de ~50%) | **Decidida: 0,3** |
| Q-04 | Como inferir "em corrida" e "encerrou expediente" nos dados sintéticos | Engenheiro de dados (decisão final) | Alto (pré-requisito de US-05, US-29, US-19) | Padrão do arquiteto, aceito pelo tech lead: encerramento = fim do turno; em corrida = aceite na hora anterior; gerador sequencial por hora; `em_corrida` fora das features. Consequência: online(t) depende do passado | **Decidida (U1):** estado `corrida_continua` latente, p = 0,35 dado aceitou(t-1), parâmetro de desenho; `em_corrida` observável = aceitou(t-1) (RN-14) |
| Q-05 | Limiares (AUC +0,02, ECE 0,05, ε) | PO | Baixo | Valores iniciais; alteração só via ADR | Assumida |
| Q-06 | Granularidade temporal | Arquiteto | Médio | Hora, com fração de sobreposição | **Decidida** |
| Q-07 | Calendário fictício ou inspirado em datas reais | Usuário | Baixo | Fictício | **Decidida: fictício** |
| Q-08 | Em quais scripts ficam inspeção, baselines e controle negativo (além de 01 a 05)? | Arquiteto | Médio | Inspeção e controle negativo em 01 e 04; baselines em 03 e 04 | **Decidida (ADR 0003)** |
| Q-09 | Capacidade e prazo (estimativa 25-39 dias úteis, 2-4 meses em paralelo com estudos) | Usuário | Médio | 3 meses; usar ordem de corte | **Decidida: 3 meses** |
| Q-10 | Versão do Python | Arquiteto | Baixo | Python >= 3.12 | **Decidida: >= 3.12** |
| Q-12 | Valor do horizonte H em que as features de jogo valem (fora de H as features de jogo ficam no estado neutro, no treino e na previsão contrafactual) | Engenheiro de dados | Médio | 3 h, configurável | **Decidida: 3 h** |
| Q-13 | Período e volume | Usuário | Médio | 150-180 dias, 250-350 jogos, ~1,1 a 1,3 milhão de linhas | **Decidida** |
| Q-14 | CI | Usuário | Baixo | GitHub Actions, um job em Ubuntu, mesmo comando local; sem matriz de SO, sem pip-audit na CI (manual por fase), sem hypothesis, sem lock com hashes | **Decidida** |
| Q-15 | Meta OBJ-02 (+0,02), limiares e ganho_queda 1,5 mantidos; relatar variação entre sementes e teto oráculo; pode reprovar em algumas sementes (resultado, não erro) (U2) | Usuário | Médio | Como descrito | **Decidida** |
| Q-16 | Controle negativo: tabelas de referência idênticas, sorteio próprio só nas observações (U3) | Usuário | Baixo | Como descrito | **Decidida** |
| Q-17 | Contagem de jogos no teste: erro se < 30, alerta de 30 a 49, esperado ~50-70 (U4) | Usuário | Baixo | Como descrito | **Decidida** |
| Q-18 | Regra exata de compensação e pré-jogo para quem estava no turno durante o jogo (U6) | Engenheiro de dados e arquiteto | Médio | Elegível se estava no turno em pelo menos uma hora que intersecta o jogo; hora adjacente não conta (exemplo: jantar às 18h, jogo 16:00-17:55) | **Decidida (ADR 0014, item 4)** |
| Q-19 | Semente principal do OBJ-02 multi-semente | Arquiteto | Baixo | Definida em ADR antes de rodar; fora de 1 a 4. Decidido pelo usuário: principal 2026; adicionais 2027 a 2030 | **Decidida** (usuário); registrar no ADR 0014 e congelar na issue [F0-05] |
| Q-11 | Fórmula do fator min(1, p_com/p_sem) e bootstrap por dia: confirmar em ADR | Arquiteto | Médio | Como descrito em RF-22 e RF-15 | **Decidida (ADR 0005 e ADR 0006)** |
