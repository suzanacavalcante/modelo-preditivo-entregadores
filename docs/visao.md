# Visão do Projeto: Modelo Preditivo de Disponibilidade de Entregadores em Dia de Jogo

Versão 0.5 (alinhamento do tech lead) | Status: planejamento aprovado; plano de ação em `plano-de-acao.md`

## 1. Contexto e problema

Plataformas de entrega observam que, em dia de jogo de futebol, parte dos entregadores deixa de aceitar corridas ou fica offline para assistir à partida do seu time. Isso reduz a oferta no pior momento (demanda alta) e gera corridas recusadas, atrasos e custo de redespacho.

A ideia de partida é inspirada em um relato público, atribuído ao CEO de uma grande plataforma brasileira de entregas: o app pergunta ao entregador para qual time ele torce; no dia e horário do jogo desse time, se o entregador ainda não encerrou o expediente, o app reduz a propensão de enviar corridas a ele; ao fim do jogo, o envio volta ao normal. Este projeto **não tem afiliação com nenhuma empresa, não usa dados reais e não verifica nem valida o que qualquer empresa faça de fato**; a referência é apenas motivacional (fonte exata a ser anexada pelo autor, se desejar citar).

**Natureza do projeto:** projeto de **estudo**, em menor escala, de uma pessoa concluindo pós-graduação em Arquitetura de Software. Ênfase em qualidade, testes e documentação. Todos os dados são **sintéticos**.

### Problema a resolver (no mundo do estudo)
Dado um entregador e um momento (hora), estimar a **probabilidade de aceitar corrida** e derivar um **fator de propensão (0 a 1)** que um sistema de despacho poderia usar para priorizar quem tem maior chance de aceitar.

### Como se resolve hoje (hipótese)
Despacho sem conhecimento do time do entregador. Alternativa simples: regra fixa (reduzir X% durante qualquer jogo do time). Essa regra é um dos comparadores do projeto.

## 2. Público e personas

| Persona | Papel | Necessidade |
|---|---|---|
| Estudante (principal) | Dona do projeto, em formação em Arquitetura de Software | Demonstrar pipeline de dados e ML estruturado, testado e documentado |
| Analista de despacho/operações (fictício) | Consumidor do fator de propensão | Receber um número 0-1 por (entregador, momento) simples e explicável |
| Revisor técnico | Lê a documentação e roda os scripts | Reproduzir resultados e entender decisões |
| Entregador (afetado, indireto) | Titular do dado pessoal | Não ser prejudicado pelo uso de dado de preferência pessoal |

## 3. Proposta de valor

- Pipeline reprodutível ponta a ponta: dados sintéticos, features, treino, avaliação e função de fator de propensão.
- Comparação honesta do modelo contra **três comparadores** (ver seção 4), incluindo o próprio modelo sem informação de jogo, que isola o ganho atribuível ao jogo.
- Documentação de decisões e dos limites do experimento.

## 4. Definições operacionais (usadas nos critérios de aceite)

| Termo | Definição |
|---|---|
| Hora de jogo (hora "com jogo") | Hora (janela [h, h+1)) com fração de sobreposição > 0 com o intervalo [data_hora_inicio, data_hora_inicio + duracao_min] de um jogo do time do entregador, OU em que a janela pré-jogo de 30 min (RN-02) está ativa. Fora disso a hora é "sem jogo" |
| Horizonte H | Janela (padrão 3 h, configurável) em que as features de jogo valem; fora de H elas ficam no estado neutro "sem jogo" (`CODIFICACAO_SEM_JOGO`: indicadores e importância = 0, minutos até o início e desde o fim = NaN), no treino e na previsão contrafactual. Decidido: H = 3 h (Q-12) |
| Hora com efeito | Hora de jogo dentro do turno do entregador e com entregador com time |
| Jogo comum | Jogo com importancia <= 0,4 |
| Jogo de alta importância | Jogo com importancia >= 0,7 |
| Entregador fanático / de baixo fanatismo | fanatismo >= 0,7 / fanatismo <= 0,3 |
| Previsão contrafactual sem jogo | Previsão do mesmo modelo para a mesma linha com as features de jogo neutralizadas (sem jogo) |
| Razão de efeito r | previsão com jogo / previsão contrafactual sem jogo |
| ε_ruido | Tolerância absoluta (inicial 0,02) para considerar duas taxas médias "iguais dentro do ruído" |
| ε_mono | Tolerância (inicial 0,01) para checagens de monotonia |
| Comparador C1 | Taxa média do entregador (janela expansiva, só passado) |
| Comparador C2 | Baseline por regra simples |
| Comparador C3 | O mesmo modelo treinado SEM as features de jogo |

Valores iniciais de ε e dos limiares são hipóteses; só mudam por ADR com justificativa (ver backlog).

Importância do jogo (derivação, valores configuráveis): base por campeonato e fase (Brasileirão rodada comum 0,3; Copa do Brasil e Libertadores crescendo por fase até 0,85 na final), com acréscimo para "clássico" definido por **lista configurável de pares de times**. A importância máxima é 0,85 na final; um clássico pode chegar a 1,0. A tabela de jogos ganha as colunas `jogo_id`, `fase` e `classico`.

## 5. Objetivos e métricas de sucesso

| ID | Objetivo | Métrica de sucesso (verificável) |
|---|---|---|
| OBJ-01 | Gerar conjunto sintético realista e reprodutível | Mesma semente e ambiente geram CSVs com hash idêntico; volumes: 300 entregadores, ~150-180 dias, 250-350 jogos, cerca de 1,1 a 1,3 milhão de linhas de observação (300 x 24 h x dias, no máximo) |
| OBJ-02 | O modelo agrega valor atribuível ao jogo | No teste, em horas de jogo: AUC do modelo supera C3 em >= 0,02 (diferença pareada, limite inferior do IC 95% > 0) e log loss do modelo < log loss de C3; e supera C1 e C2 em AUC; além do IC por bootstrap por dia, a variação das métricas é reportada em 3 a 5 sementes (RF-31). Interpretação: OBJ-02 mede se o pipeline **recupera um efeito plantado de força conhecida** (ganho_queda 1,5), coerente com RK-01, e não se o efeito existe no mundo. Passa se a semente principal (definida em ADR antes de rodar, fora de 1 a 4) cumpre; reporta-se "k de n sementes". Reprovar em algumas sementes é resultado, não erro. O relatório mostra o teto oráculo (ΔAUC das probabilidades latentes sobre C3) |
| OBJ-03 | Modelo aprende o efeito na direção certa | Razão de efeito r média < 1 - ε_mono para fanático em jogo de alta importância; r média desse grupo < r média de baixo fanatismo em jogo comum; r decresce com fanatismo e importância (tolerância ε_mono) |
| OBJ-04 | Probabilidades confiáveis | ECE <= 0,05 em horas de jogo no teste (10 bins por quantil, IC 95% reportado) |
| OBJ-05 | Fator de propensão utilizável | Fator em [piso,1] em 100% das chamadas de teste; neutro (1,0) nos casos de RN-12 (RN-13 está coberta por ela); em corrida (RN-14) o fator é calculado normalmente e o indicador `em_corrida` é informado |
| OBJ-06 | Qualidade de engenharia | Cobertura >= 80% nos módulos de lógica; decisões em ADR; README executável do zero |

## 6. Escopo do MVP

1. **Fase 1:** gerar dados sintéticos e inspecioná-los (EP-01, EP-02).
2. **Fase 2:** split por data, features sem vazamento (US-12 e US-30, necessárias aos baselines) e baselines C1 e C2 (EP-03 e EP-04 parcial).
3. **Fase 3:** modelo com e sem features de jogo (C3), avaliação com AUC, log loss, calibração e checagem de direção (EP-04, EP-05).
4. **Fase 4:** função final de fator de propensão (EP-06).
5. Transversal: qualidade, testes, documentação, privacidade (EP-07).

Estrutura de dados do MVP:
- **Observação entregador x hora:** online (0/1), aceitou corrida (0/1).
- **Perfil do entregador:** time, fanatismo (0-1), turno (almoço/jantar/noite/integral), taxa_aceite_base.
- **Jogo:** data_hora_inicio, mandante, visitante, campeonato (Brasileirão, Copa do Brasil, Libertadores), importancia (0-1), duracao_min (~105-120).
- **Contexto por hora:** chuva, demanda (picos de almoço e jantar).

Mecanismo escondido (gerador): queda de disponibilidade durante o jogo do time proporcional a fanatismo x importancia (queda máxima configurável, inicial 50%); pequena queda 30 min antes; volta ao normal depois com leve alta de compensação; ruído; quem já está em corrida não sai; jogos fora do turno não afetam.

Restrição de stack (decisão do usuário): Python >= 3.12, pandas, numpy, scikit-learn (gradient boosting), matplotlib; scripts numerados `01_gerar_dados`, `02_features`, `03_treinar`, `04_avaliar`, `05_fator_propensao`. A localização da inspeção, dos baselines e do controle negativo dentro dessa numeração é decisão do arquiteto (Q-08).

## 7. Fora do escopo (MVP)

- Dados reais; qualquer dado de empresa ou de entregadores reais.
- Serviço/API, filas, streaming e painel (fase futura, EP-08).
- Integração com calendários ou APIs esportivas reais.
- Otimização de despacho completa (roteamento, preço, distância).
- Prova causal de efeito real: o modelo apenas reaprende o efeito embutido.
- Tuning exaustivo, MLOps, monitoramento de drift.
- Interface de coleta do time do entregador.

## 8. Premissas

| ID | Premissa | Impacto se falsa |
|---|---|---|
| PR-01 | Distribuição de torcida aproximada e configurável; ~15% sem time; alocação por cotas (maior resto) | Baixo |
| PR-02 | Granularidade de uma hora (decidida, Q-06); jogo projetado nas horas que intersecta, com fração de sobreposição | Médio |
| PR-03 | 250-350 jogos em ~150-180 dias (decisão do usuário), horários típicos de tarde e noite; teste cobre ~30-36 dias | Baixo |
| PR-04 | Demanda com picos 11h-14h e 18h-22h; chuva em [0,1] | Baixo |
| PR-05 | Times reais só como rótulos; datas e resultados inventados | Baixo |
| PR-06 | Estado do gerador `corrida_continua`: latente e probabilístico, p = 0,35 dado aceitou(t-1) (parâmetro de desenho para o efeito ser detectável, não derivado da duração das corridas); protege só da queda do jogo e zera a compensação. Indicador observável do fator `em_corrida` = aceitou(t-1), fora das features. Encerramento de expediente = fim do turno. Gerador sequencial por hora, logo online(t) depende do passado (Q-04 decidida) | Médio |
| PR-10 | Compensação e pré-jogo valem só para quem estava no turno durante o jogo (em pelo menos uma hora que intersecta o jogo; hora adjacente não conta); regra no ADR 0014, item 4 | Baixo |
| PR-11 | Controle negativo usa tabelas de referência idênticas às dos dados normais e sorteio próprio apenas nas observações | Baixo |
| PR-07 | Limiares são hipóteses; mudam só por ADR | Baixo |
| PR-08 | Execução em CPU comum, sem GPU | Baixo |
| PR-09 | Piso do fator 0,3, coerente com queda máxima do gerador (~50%, logo fator esperado mínimo ~0,5): o piso é folga de segurança, não limite ativo | Médio |

## 9. Restrições

- Projeto individual, tempo limitado, orçamento zero.
- Stack e scripts numerados (seção 6); calendário de jogos fictício; piso do fator 0,3 (decisões do usuário).
- CI: GitHub Actions, um único job em Ubuntu rodando o mesmo comando local; sem matriz de dois sistemas, sem pip-audit na CI (manual antes de fechar cada fase), sem hypothesis, sem lock com hashes (requirements.txt com == gerado do ambiente validado).
- Prazo do projeto: 3 meses (decisão do usuário).
- Dados exclusivamente sintéticos, sem dado pessoal real.
- Documentação em português.
- Capacidade: ver estimativa e ordem de corte no backlog (Q-09 decidida: 3 meses).

## 10. Riscos

| ID | Risco | Prob. | Impacto | Mitigação |
|---|---|---|---|---|
| RK-01 | Circularidade: o modelo só reaprende o efeito embutido | Certa | Alto | Declarar nos docs; comparador C3 e controle negativo; seção "o que isso não prova" |
| RK-02 | Vazamento de dados | Média | Alto | Split por data, features só do passado, teste de perturbação |
| RK-03 | Time do coração é dado pessoal (LGPD no mundo real) | Baixa no estudo, alta no real | Alto | Nota de privacidade, minimização, dados rotulados como sintéticos |
| RK-04 | Uso discriminatório ou punitivo; impacto em renda | Média (real) | Alto | Piso do fator, aplicar só a quem não encerrou expediente, documentar |
| RK-05 | Aplicar fator a quem encerrou expediente ou está em corrida | Média | Médio | RN-13, RN-14 e testes |
| RK-06 | Escopo crescer e comprometer qualidade | Média | Médio | Ordem de corte definida |
| RK-07 | Gerador pouco realista gera conclusões triviais | Média | Médio | Ruído, heterogeneidade, inspeção na Fase 1 |
| RK-08 | Estimativa de esforço (25-39 dias úteis) acima da capacidade | Média | Médio | Ordem de corte; Q-09 |

## 11. Glossário

- **Entregador, Corrida, Disponibilidade, Propensão de aceite:** como no uso comum do domínio de entregas; propensão é a probabilidade de aceitar corrida em dada hora.
- **Fator de propensão:** número em [piso,1] derivado de min(1, p_com_jogo / p_sem_jogo), usado para modular o envio.
- **Fanatismo, Importância, Turno:** ver seção 6 e 4.
- **Comparadores C1, C2, C3:** ver seção 4.
- **Calibração, ECE:** concordância entre probabilidade prevista e frequência observada; ECE é o erro de calibração esperado.
- **Split por data:** divisão cronológica em treino, validação e teste.
- **Data leakage:** uso de informação indisponível na hora de prever.
- **Controle negativo:** dados gerados com efeito de jogo zero.
