# ADR 0008: Split por data

Status: Aceito (aprovado pelo usuário no planejamento) | Requisitos: RF-30, RNF-05c, RK-02, US-28

## Contexto
Observações têm ordem temporal e correlação por dia. Split aleatório vazaria informação do futuro e do mesmo dia.

## Alternativas
1. **Cronológico por dia, 60/20/20** (escolhida).
2. Aleatório por linha: vazamento; rejeitado.
3. Validação cruzada temporal (expanding window): estatisticamente melhor, mas triplica custo e complexidade; exigência de teste único (RF-30).
4. Bloco com intervalo de segurança (purge) entre partições: útil com janelas longas; as features só usam passado, então o ganho é pequeno.

## Decisão
- Ordenar os dias distintos e cortar em 60%/20%/20% (arredondamento determinístico documentado; ~90/30/30 a 108/36/36 dias em 150-180). Verificar `max(treino) < min(validação) < min(teste)` e **teste com >= 30 jogos**: abaixo de 30 é erro explícito; de 30 a 49 é alerta no log e no relatório (RF-30 reescrito; decisão U4).
- Persistir `split.json` (datas de corte); o split é calculado uma vez em 02 e lido pelas demais etapas.
- Features de uma linha de teste usam todo o histórico anterior (inclusive de treino, validação e dias de teste anteriores): é legítimo, pois está no passado de t.
- Calendário de jogos é conhecido com antecedência: minutos até o início podem usar jogos futuros. É a **única** informação futura permitida e fica declarada em RF-12.
- Validação serve para hiperparâmetros (ADR 0007); teste só em 04.

## Consequências
Positivas: sem vazamento temporal; simples.
Negativas: uma só janela de teste (~30-36 dias): estimativas ruidosas e sensíveis à época (risco RA-01); distribuição do teste pode diferir (jogos mais importantes no fim); sem retreino final em treino+validação (perde 20% de dados, mantém o teste intocado e o fluxo simples).
