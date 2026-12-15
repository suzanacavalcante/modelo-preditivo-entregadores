# ADR 0006: Bootstrap por dia e definição das métricas

Status: Aceito (aprovado pelo usuário no planejamento) | Resolve: Q-11 (parte 2) | Requisitos: RF-15, RF-16, RNF-06, RNF-07, OBJ-02, OBJ-04

## Contexto
Linhas do mesmo dia são correlacionadas (um jogo afeta muitos entregadores, chuva e demanda são compartilhadas). Reamostrar linhas daria ICs estreitos demais. RF-15 pede bootstrap por dia, 1000 reamostras.

## Alternativas
1. **Bootstrap em blocos por dia (cluster bootstrap)** (escolhida).
2. Bootstrap por linha: ignora a dependência, ICs otimistas.
3. Bootstrap por jogo: mais fino, mas um dia tem vários jogos e linhas sem jogo ficariam sem cluster.
4. Teste estatístico paramétrico (DeLong): só AUC, não serve para ECE/log loss.

## Decisão
- Reamostrar **dias do conjunto de teste** com reposição (1000 vezes, `Generator` da subsemente "bootstrap"); toda métrica é recalculada sobre as linhas dos dias sorteados, depois filtrada para "horas de jogo" quando for o caso.
- **Diferença pareada** (OBJ-02): em cada reamostra calcula AUC(modelo) - AUC(C3) nas mesmas linhas; IC 95% pelos percentis 2,5 e 97,5; critério: limite inferior > 0 e ponto >= 0,02.
- Reamostras em que uma classe some são descartadas e **contadas** no relatório.
- ECE: 10 bins por quantil (frequência igual; se empates reduzirem o número de bins, registrar o número real); `ECE = soma(n_b/N * |media(y) - media(p)|)`; IC por bootstrap por dia; ponto e IC reportados.
- Métricas pontuais: `roc_auc_score`, `log_loss` do scikit-learn; o cálculo do ECE e do bootstrap é código próprio testado com casos conhecidos.
- **Horas de jogo** = horas com fração de sobreposição > 0 do time do entregador **ou** com janela pré-jogo (RN-02, 30 min antes) ativa. A mesma definição vale para ECE, AUC e demais métricas "em horas de jogo"; o PO atualiza `visao.md` seção 4 em paralelo.

## Consequências
Positivas: ICs honestos sob dependência; critérios de OBJ-02/04 verificáveis automaticamente.
Negativas: com 150-180 dias (decisão do usuário) o teste tem ~30-36 dias; ainda são poucos clusters e o percentil-bootstrap tende a cobertura real < 95% (IC mais estreito do que deveria), além de percentis instáveis (risco RA-01). Mitigação: **repetir o pipeline em 3 a 5 sementes** e reportar a variação das métricas e dos critérios (item de backlog a cargo do PO); 1000 reamostras multiplicam o custo (esperado de segundos a minutos, a medir); quantis com empates tornam bins desiguais. Se RA-01 se confirmar, o remédio é aumentar a janela de dados por ADR, nunca afrouxar o limiar.
