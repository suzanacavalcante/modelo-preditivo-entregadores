# ADR 0014: Mecanismo de corrida e calibração do efeito do gerador

Status: Proposto (decisões do usuário U1 a U6 incorporadas) | Requisitos: RN-01 a RN-03, RN-05, RF-05, RF-17, RF-19, RF-30, OBJ-02, RNF-01 | Relacionados: ADR 0002 (superado em parte), 0003, 0006, 0008, 0012, 0013

## Contexto
O gerador esconde o mecanismo que o modelo deve reaprender. Duas escolhas de desenho afetam diretamente se OBJ-02 (AUC do modelo - AUC de C3 em horas de jogo >= +0,02, IC pareado com limite inferior > 0) é detectável: a **proteção de quem está em corrida** (RN-05) e a **intensidade do efeito** (`ganho_queda`). Nenhuma delas é derivada de dado real; ambas são parâmetros de desenho.

Evidência (relatada pelo data-engineer e pelo tech lead; **não repliquei, cito como recebida**): protótipo do data-engineer e replicação independente do tech lead mostraram que a proteção "literal" (em corrida em t-1 força `online=1`) dá ganho de AUC de apenas +0,002 a +0,006 e que a proteção parcial de 35% dá +0,014 a +0,026, com **uma de três sementes abaixo de 0,02**.

## Alternativas
1. **Proteção parcial: `p_corrida_continua = 0,35`, remove só a queda do jogo** (escolhida). Das aceitações da hora anterior, 35% seguem em corrida e, para elas, desaparece apenas a queda de disponibilidade causada pelo jogo; o entregador continua sujeito ao ruído normal e às demais regras; `online` **não** é forçado a 1.
2. Proteção literal (em corrida força `online=1`): fiel ao texto de RN-05, mas dilui demais o sinal (+0,002 a +0,006); OBJ-02 seria inalcançável.
3. Sem proteção: viola RN-05.
4. Derivar a fração da duração média das corridas: seria mais "realista", mas o gerador não modela duração de corrida; falsa precisão.
5. Ajustar `ganho_queda` e o limiar de OBJ-02 após ver o resultado do pipeline real: rejeitado (circular).

## Decisão
1. **Congelar** `ganho_queda = 1,5` e `p_corrida_continua = 0,35` em `config/padrao.toml` (seção `[efeito]`), antes da primeira execução do pipeline real. Mudar só por novo ADR.
2. **Honestidade:** os valores foram escolhidos **para detectabilidade**, com base em protótipos, antes do pipeline real. Não representam comportamento real, e **OBJ-02 pode reprovar em algumas sementes**. O relatório final (RF-27) deve dizer isso. A meta de +0,02 permanece (U2).
3. **Semente principal:** a semente de `[geral].semente` é fixada antes da primeira execução real e **não pode ser escolhida entre as sementes 1 a 4** usadas na calibração, nem depois de ver resultados. **O critério passa se a semente principal cumpre**; as sementes adicionais (3 a 5, `gravar_verdade_latente = false`) são reportadas como **k de n** cumprem (variação, não aprovação), conforme ADR 0006.
4. **Regra de turno da compensação e do pré-jogo (U6):** o efeito pré-jogo (RN-02) e a compensação pós-jogo (RN-03) só se aplicam ao entregador **no turno na hora t** e que também cumpra uma condição de relevância: o turno contém ao menos uma hora do jogo (`Hjogo` = horas que intersectam o jogo) **ou** t é adjacente a `Hjogo` (a hora imediatamente anterior à primeira ou posterior à última). Quem está fora do turno em t não sofre pré-jogo nem compensação (RN-06). *Proposta de redação exata do arquiteto; **a confirmar com o engenheiro de dados** em `dados.md`.*
5. **Teto oráculo:** o relatório de 04 reporta, para a semente principal, o ganho máximo alcançável (AUC com a probabilidade verdadeira do gerador, lida de `verdade_latente.csv`, menos AUC de C3), para separar "o modelo não aprendeu" de "o sinal que o gerador deixa é pequeno". A verdade latente é lida **somente em 04, somente para esse relatório**; nunca em 02, 03 nem em seleção de hiperparâmetros (ver condições no HLD, seção 11).
6. **Teste RF-19 (controle negativo), procedimento:**
   - População: **horas com jogo** (definição do ADR 0013) do **teste do controle negativo**, avaliadas por `modelo_cn` (e `c3_cn`).
   - Critério A: `|r médio - 1| < ε_mono` (0,01), sem mover ε.
   - Critério B (ganho, **unilateral**): AUC(`modelo_cn`) - AUC(`c3_cn`) nessas horas, IC 95% por bootstrap por dia (ADR 0006); **reprova somente se o limite inferior do IC for > 0** (ganho detectável onde não há efeito); ganho negativo não reprova.
   - Relatar o n de linhas e de dias da população. *Valores exatos a alinhar com o texto reescrito de RF-19 (PO).*
7. **Teste RF-17(c) (monotonia), procedimento:**
   - **Faixas largas, um eixo por vez**: fanatismo em baixo (<= 0,3), médio, alto (>= 0,7); importância em comum (<= 0,4), média, alta (>= 0,7). Para cada eixo, r médio por faixa em horas com jogo.
   - Violação se r médio de uma faixa maior supera o da faixa menor em mais de `ε_mono`.
   - **n mínimo** por faixa (parâmetro `[avaliacao].n_min_faixa`, proposta 500 linhas em pelo menos 5 dias); abaixo disso o resultado da faixa é **"inconclusivo"**: reportado, não aprova nem reprova.

## Consequências
Positivas: efeito detectável sem forjar o limiar; critérios de aceitação com procedimento claro e sem graus de liberdade escondidos; transparência sobre o teto do sinal.
Negativas: os parâmetros são arbitrários e foram **escolhidos olhando o ganho de protótipos**, o que é um leve ajuste ao teste (declarado); OBJ-02 pode reprovar em sementes não principais e até na principal; resultado positivo prova apenas que o método reaprende um efeito embutido (RK-01); proteção parcial de 35% não corresponde à literalidade de RN-05, que o PO deve refletir; o teto oráculo exige gravar a verdade latente (arquivo extra, ver HLD); a regra de turno de U6 tem texto ainda a fechar com o engenheiro de dados; faixas largas diminuem a sensibilidade de RF-17(c) e podem gerar "inconclusivo".
