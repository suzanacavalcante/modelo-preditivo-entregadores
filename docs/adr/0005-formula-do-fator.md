# ADR 0005: Fórmula do fator de propensão

Status: Aceito (aprovado pelo usuário no planejamento) | Resolve: Q-11 (parte 1) | Requisitos: RF-20, RF-21, RF-22, RN-10, RN-12, RN-13, RN-14, OBJ-05

## Contexto
O fator em [piso, 1] modula o envio de corridas. RF-22 propõe `min(1, p_com / p_sem)` com piso. O arquiteto deve confirmar.

## Alternativas
1. **Razão relativa** `fator = clip(p_com / max(p_sem, eps), piso, 1)` (escolhida).
2. Diferença absoluta `1 - (p_sem - p_com)`: depende do nível base (quem tem aceite baixo parece "pouco afetado"), perde a interpretação de multiplicador.
3. Usar `p_com` diretamente: mistura demanda e chuva (que reduzem aceite sem relação com jogo) com o efeito do jogo, penalizando por motivos errados.

## Decisão
- `p_com` e `p_sem` vêm do **mesmo modelo** com a mesma linha, a segunda com features de jogo neutralizadas (ADR 0013). O efeito de demanda, chuva e perfil se cancela na razão; sobra o efeito do jogo.
- `eps` pequeno (config, inicial 1e-6) evita divisão por zero; piso vem da config (inicial 0,3, decisão do usuário; PR-09).
- **Neutralidade por regra antes do modelo:** sem time, fora do turno, sem jogo na hora (nem fração de sobreposição nem janela pré-jogo ativa; inclui a hora pós-jogo) ou expediente encerrado => fator = 1,0 e motivo registrado, sem chamar o modelo (garante 1,0 exato e economiza cálculo). Em corrida: fator calculado normalmente e `em_corrida=True` na saída (RN-14).
- Implementação única em lote (`fator_em_lote`); a função de um entregador (`fator_propensao`) é um caso de lote de tamanho 1.
- Conferência numérica em teste: p_com=0,3, p_sem=0,5 => 0,6; p_com/p_sem=0,2 => 0,3 (piso); p_com > p_sem => 1,0.

## Consequências
Positivas: interpretável como multiplicador; neutro por construção; coerente com `r` da checagem de direção (fator bruto = min(1, r)).
Negativas: razão de duas previsões amplifica ruído quando p_sem é pequena (mitigado por eps, piso e erro correlacionado entre as duas previsões); a hora pós-jogo já é neutra por RN-12 (fator 1,0 por regra), logo truncar em 1 só atua sobre ruído do modelo (razão > 1 em hora de jogo ou pré-jogo) e não descarta a compensação; o fator reflete a **correlação aprendida de dados sintéticos**, sem base causal. Mudar a fórmula ou o piso exige novo ADR.
