# ADR 0007: Biblioteca de gradient boosting

Status: Aceito (aprovado pelo usuário no planejamento) | Requisitos: RF-13, RF-29, RNF-01, RNF-10, RNF-12, restrição de stack

## Contexto
Restrição aprovada: scikit-learn com gradient boosting. Volume provável: 10^5 a 10^6 linhas (estimativa), ~15 a 20 features, CPU comum.

## Alternativas
| Opção | Prós | Contras |
|---|---|---|
| **sklearn `HistGradientBoostingClassifier`** | Já na stack; rápido (histogramas); aceita NaN nativamente (útil para features de jogo ausentes); sem dependência nova; reproduzível com `random_state` e thread único | Menos recursos que XGBoost/LightGBM |
| sklearn `GradientBoostingClassifier` | Simples | Lento em 10^5+ linhas; sem tratamento nativo equivalente de NaN |
| XGBoost / LightGBM | Maduros e rápidos | Dependência extra com binários, mais supply chain, reprodutibilidade com threads mais delicada, sem ganho exigido por requisito |

## Decisão
`HistGradientBoostingClassifier`, sem `monotonic_cst` (impor monotonia faria a checagem de direção RF-17 virar tautologia). `early_stopping=False`: o early stopping interno separa validação **aleatória** do treino, o que viola a ordem temporal; o número de iterações e a taxa de aprendizado são escolhidos numa grade pequena (<= 6 combinações, em config) avaliada na **validação cronológica**. Para RF-29, os hiperparâmetros são os mesmos para modelo e C3, escolhidos minimizando a **soma** das log loss de validação de ambos, para não favorecer o modelo completo (risco RA-02). `random_state` fixo e `threadpool_limits(1)`. Os mesmos hiperparâmetros são reutilizados, sem nova seleção, em `modelo_cn` e `c3_cn` (controle negativo, ADR 0003). Treina só no treino; o teste só é tocado em 04.

## Consequências
Positivas: zero dependência nova; NaN nativo; reprodutível.
Negativas: sem tuning amplo (aceito: fora do escopo, `visao.md` seção 7); sem recursos avançados de XGBoost; thread único alonga o treino (esperado pequeno, a medir). Se ECE falhar, calibração pós-treino é contingência, por ADR.
