# ADR 0002: Alvo do modelo

Status: Aceito (aprovado pelo usuário no planejamento) | Resolve: Q-01 | Requisitos: RF-13, RF-15, RF-20, RF-22, RNF-05, OBJ-02

## Contexto
A visão define propensão como a probabilidade de aceitar corrida numa hora. Há duas variáveis observadas: `online` e `aceitou`. O fator compara p_com_jogo e p_sem_jogo (RF-22).

## Alternativas
1. **Alvo `aceitou`, estágio único** (escolhida): P(aceitou=1 | features).
2. Alvo `online`: mede só disponibilidade, não é o que o despacho precisa.
3. Dois estágios P(online) x P(aceitou | online): mais fiel ao gerador e permite diagnóstico, mas dobra modelos, hiperparâmetros, C3, avaliação e testes (caro para 3 meses) e propaga erro de calibração.

## Decisão
Modelo único com alvo `aceitou` (que já embute estar online, pois offline implica `aceitou=0`). `online` permanece nos dados para o gerador, a inspeção (RF-09) e diagnóstico, e **não é feature do mesmo instante** (seria quase o alvo e é desconhecida ao decidir). Defasagens (aceite em t-1) só entram se o engenheiro de dados e o PO decidirem por ADR; no MVP a única história do entregador é a taxa expansiva (RF-12).

## Consequências
Positivas: um modelo, um C3, um contrafactual; alinhado ao fator.
Negativas: pela regra de Q-04 (padrão adotado), `online(t)` passa a depender do passado (~~em corrida em t-1 força `online=1`~~ **SUPERADO pelo ADR 0014**: a proteção de corrida remove apenas a queda causada pelo jogo para 35% das aceitações da hora anterior e não força `online=1`), o que dilui um pouco o efeito do jogo na disponibilidade e portanto no alvo; além disso o efeito do jogo (que age em `online`) chega ao alvo diluído, reduzindo o sinal e possivelmente o AUC de OBJ-02; não separa "saiu do app" de "recusou". Mitigação: relatório mostra a queda de `online` (inspeção) e a análise por segmento. Gatilho: se OBJ-02 falhar por sinal fraco, avaliar dois estágios por ADR.
