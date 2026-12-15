# ADR 0003: Onde ficam inspeção, baselines, split e controle negativo

Status: Aceito (aprovado pelo usuário no planejamento) | Resolve: Q-08 | Requisitos: RF-26, RF-08, RF-09, RF-10, RF-11, RF-19, RF-30

## Contexto
RF-26 exige cinco scripts numerados 01 a 05. Há responsabilidades extras: inspeção, split, C1, C2, C3, controle negativo.

Ponto crítico do controle negativo (RF-19): a razão `r` depende só das features e do modelo. Um modelo treinado em dados **com** efeito, aplicado a dados sem efeito, reproduz o efeito aprendido (r < 1) e reprovaria sempre. O controle só testa a ausência de "efeito fantasma" se o modelo for treinado **nos dados sem efeito**.

## Alternativas
1. **Manter cinco scripts e alocar subetapas; treinar modelos próprios do controle negativo** (escolhida).
2. Scripts extras (`01b_inspecionar`, `03b_baselines`): quebram o texto de RF-26.
3. Aplicar o modelo real ao controle negativo: desenho que sempre reprova (ver contexto); rejeitado.
4. Um script por história: explosão de scripts, duplicação.

## Decisão
| Subetapa | Script | Motivo |
|---|---|---|
| Geração do controle negativo | 01 (mesmo gerador, `efeito = 0`; **tabelas de referência (entregadores, jogos, contexto) idênticas às dos dados reais, com os mesmos hashes**; subsemente própria **somente** para o sorteio das observações; pasta separada) | Reaproveita o gerador |
| Inspeção (gráficos) | final de 01 | Entrega da Fase 1; só depende dos dados |
| Split por data | 02 | Define partições; o controle negativo usa os **mesmos cortes de data** |
| Features | 02, para os dados reais e para o controle negativo (`cn_*`) | Saída única |
| Estimar C2; treinar modelo e C3 | 03 | Tudo que "aprende" fica junto |
| Treinar **`modelo_cn` e `c3_cn`** | 03, no treino do controle negativo, com os **mesmos hiperparâmetros** já escolhidos para o modelo real (sem nova seleção) | Habilita RF-19 |
| C1 | função em `baselines.py` (sem treino), avaliada em 04 | Sem parâmetro aprendido |
| Avaliação de todos, direção, segmentos | 04 | Todas as medições no mesmo lugar |
| RF-19 | 04: `modelo_cn` (e `c3_cn`) avaliados no **teste do controle negativo**: `|r médio - 1| < ε_mono`, e ganho de AUC não detectável: reprova só se o limite inferior do IC 95% do ganho de `modelo_cn` sobre `c3_cn` for > 0 (ADR 0014, item 6) | Verifica que o método não inventa efeito |
Os scripts são finos; a lógica está em `pipeline/etapa_NN.py`. Não há flags adicionais; a única opção de comportamento é `--estrito` em 04.

## Consequências
Positivas: segue RF-26; RF-19 passa a ser uma checagem válida do método de ponta a ponta (gerador, features, treino, razão r).
Negativas: 03 treina 4 modelos em vez de 2 (tempo e artefatos a mais; esperado pequeno, a medir contra RNF-02); hiperparâmetros do real aplicados ao controle negativo (decisão deliberada para evitar nova seleção); 01 e 04 acumulam responsabilidades (funções separadas). 04 sempre grava o relatório e retorna 0 mesmo com critério reprovado (reprovação é resultado); `--estrito` retorna código de erro.
