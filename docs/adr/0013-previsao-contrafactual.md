# ADR 0013: Previsão contrafactual (neutralização das features de jogo) e horizonte H

Status: Aceito (aprovado pelo usuário no planejamento) | Requisitos: RF-12, RF-17, RF-19, RF-22, RN-02, RN-12, RNF-05, OBJ-03

## Contexto
`r = p_com / p_sem` (RF-17) e o fator (RF-22) exigem "a mesma linha sem jogo". O modelo só entende essa linha se a **codificação neutra** for idêntica à usada no treino para linhas sem jogo. Além disso, "sem jogo" precisa ter definição única: há efeito antes (janela pré-jogo, RN-02), durante e depois (compensação, RN-03).

## Alternativas
1. **Neutralizar as features de jogo com a mesma codificação de "sem jogo" do treino, com horizonte H** (escolhida).
2. Treinar dois modelos e usar C3 como p_sem: confunde diferença de modelo com efeito do jogo.
3. Valores arbitrários (zeros em tudo): inconsistentes com o treino, geram efeito artificial.
4. Features de jogo sempre numéricas (sem horizonte): jogos distantes (dias) viram ruído e a linha "sem jogo" nunca existe de fato.

## Decisão
- **Hora com jogo** (para métricas, RN-12 e fator) = fração de sobreposição > 0 **ou** janela pré-jogo (30 min antes) ativa.
- **Horizonte H** (padrão 3 h, `[features].horizonte_horas`): as features de jogo só assumem valor quando há jogo do time em até H horas à frente, em andamento, ou terminado há até H horas. **Fora de H**, ficam no estado neutro **no treino e em `neutralizar_jogo`**: `em_jogo=0`, `fracao_sobreposicao=0`, `janela_pre_30min=0`, `importancia=0`, `minutos_ate_inicio=NaN`, `minutos_desde_fim=NaN` (NaN nativo do HistGradientBoosting, ADR 0007). O engenheiro de dados detalha as features.
- `neutralizar_jogo(X)` é função única; a criação de features (02) usa a mesma codificação para linhas sem jogo no horizonte, garantindo coerência.
- **Invariante testável:** em linhas **sem jogo dentro de H**, `neutralizar_jogo` não altera a linha, logo `r = 1` exato; **a comparação trata NaN como igual** (`equal_nan=True`/`DataFrame.equals`), senão o teste falharia por `NaN != NaN`. Em linhas com jogo em H (inclusive pós-jogo com `minutos_desde_fim` válido), `r` pode diferir de 1 (é o efeito aprendido, inclusive compensação); a neutralidade do fator nessas horas pós-jogo vem da **regra RN-12**, não do modelo.
- RF-19: o contrafactual é aplicado por `modelo_cn` nos dados de controle negativo (ADR 0003).
- `fanatismo` e demais features ficam inalteradas.

## Consequências
Positivas: contrafactual sem modelos extras; `r = 1` exato fora de H; um único conceito de "sem jogo".
Negativas: H é hiperparâmetro de desenho (valores muito curtos escondem efeito; muito longos poluem); NaN para "sem jogo próximo" é convenção a documentar e testar; extrapolação em combinações raras (fanático, alta importância, poucos exemplos); não é prova causal (RK-01).
