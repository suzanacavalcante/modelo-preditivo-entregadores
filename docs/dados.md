# Dados: modelo, gerador, features, qualidade e plano de implementação

Versão 0.3 (alinhamento do tech lead sobre a v0.2) | Autor: engenheiro de dados | Base: `visao.md`, `requisitos.md` e `backlog-inicial.md` v0.5, `hld.md` v0.2, `seguranca-privacidade.md` v0.1, ADR 0001 a 0014 (todos aprovados). Decisões do usuário respeitadas (incluindo U1 a U6 da rodada 2: proteção de corrida 35%; limiares mantidos e `ganho_queda` 1,5, com relato de variação e teto oráculo; controle negativo com mesmas sementes e observações próprias; teste < 30 jogos erro e 30-49 alerta; compensação e pré-jogo só para quem estava no turno): dados 100% sintéticos; 300 entregadores; ~150-180 dias; 250-350 jogos fictícios (20 times reais só como rótulos; 15% de entregadores sem time); Python >= 3.12; CSV determinístico, JSON e joblib; piso do fator 0,3; calendário fictício.

Convenções: **[A]** = valor assumido por mim (premissa, não medida no projeto); **[P]** = valor medido em um protótipo descartável (seção 16), que **não** é o código do projeto. Nenhum desempenho do pipeline real foi medido.

## 0. Resumo executivo

| Tema | Decisão |
|---|---|
| Armazenamento | Sem banco, cache nem vetor (ADR 0001). "Modelo físico" = arquivos CSV com esquema em `nucleo/esquema.py`. Migração de esquema = **regenerar** (dado sintético, barato) com `versao_esquema` no manifesto |
| Tabelas | `times`, `entregadores`, `jogos`, `contexto`, `observacoes` (+ `verdade_latente`, extensão minha, ver 14) |
| Observações | Todas as horas de todos os entregadores (300 x 24 x dias = 1.080.000 a 1.296.000 linhas), inclusive fora do turno (online = 0 estrutural). **O modelo treina só em horas dentro do turno** (~32%: 418.500 linhas com 180 dias, 348.750 com 150) |
| Q-04 | **Confirmada com um ajuste (decidido pelo usuário, U1)**: encerramento = fim do turno; `em_corrida` observável = `aceitou(t-1) = 1` (é o que o fator lê); a **proteção no gerador** vale só para 35% das aceitações da hora anterior (`corrida_continua`). 0,35 é **parâmetro de desenho**, escolhido no protótipo para tornar o efeito detectável, e será congelado no ADR 0014; **não** deriva da duração das corridas. Com proteção literal, o ganho de AUC sobre C3 no protótipo ficou próximo de zero (seção 16) |
| Q-12 | **H = 3 h confirmado**, com a restrição de projeto "descanso mínimo entre jogos do mesmo time >= 2H + duração" |
| Controle negativo | Mesmas tabelas `times`, `entregadores`, `jogos`, `contexto` (mesmos hashes); só a tabela de observações muda (`efeito.escala = 0`, subsemente `controle_negativo`, ADR 0012) |
| Qualidade | Regras de bloqueio vs. alerta na seção 9; `tests/dados/` valida o CSV gerado com `teste.toml` |
| Risco principal | OBJ-02 (AUC +0,02 sobre C3 em horas de jogo) fica **no limite** com o efeito proporcional pedido (seção 16): declarado, não escondido; com proteção de 50% o efeito enfraquece e OBJ-02 provavelmente piora |

## 1. Modelo conceitual

### 1.1 Entidades e linguagem (glossário de `visao.md`)

| Entidade | Significado | Origem |
|---|---|---|
| Time | Rótulo de um dos 20 clubes (sem dado real além do nome) | referência (seção 8) |
| Entregador | Perfil sintético com time (opcional), fanatismo, turno, taxa de aceite base | gerador |
| Jogo | Evento fictício do calendário, entre dois times, com importância | gerador |
| Contexto (hora) | Chuva e demanda de uma hora, comuns a todos | gerador |
| Observação | O que aconteceu com um entregador numa hora: ficou online? aceitou corrida? | gerador (regras RN) |
| Verdade latente | Probabilidades e estados escondidos que geraram a observação (proibido ao modelo) | gerador |

### 1.2 Diagrama ER

```mermaid
erDiagram
    TIMES |o--o{ ENTREGADORES : "torce (0..1)"
    TIMES ||--o{ JOGOS : "mandante"
    TIMES ||--o{ JOGOS : "visitante"
    ENTREGADORES ||--o{ OBSERVACOES : "tem uma por hora"
    CONTEXTO ||--o{ OBSERVACOES : "vale para a hora"
    OBSERVACOES ||--o| VERDADE_LATENTE : "explicada por (so horas no turno)"
    JOGOS }o--o{ OBSERVACOES : "afeta via time e hora (derivado, sem FK)"

    TIMES {
        int time_id PK
        string nome
    }
    ENTREGADORES {
        int entregador_id PK
        int time_id FK "nulo = sem time"
        float fanatismo "0 se sem time"
        string turno
        float taxa_aceite_base "LATENTE"
    }
    JOGOS {
        int jogo_id PK
        datetime data_hora_inicio
        int mandante_id FK
        int visitante_id FK
        string campeonato
        string fase
        int classico
        float importancia
        int duracao_min
    }
    CONTEXTO {
        datetime data_hora PK
        float chuva
        float demanda
    }
    OBSERVACOES {
        datetime data_hora PK "e FK contexto"
        int entregador_id PK "e FK"
        int online
        int aceitou
    }
    VERDADE_LATENTE {
        datetime data_hora PK
        int entregador_id PK
        int corrida_continua
        float queda_liquida
        float p_online
        float p_aceitou
        float p_aceitou_sem_jogo
    }
```

Cardinalidades: um time tem 0..n entregadores (cotas); um entregador tem 0..1 time; um time tem 0..n jogos (mandante ou visitante, nunca os dois no mesmo jogo); `contexto` tem exatamente uma linha por hora do período; `observacoes` tem **exatamente** uma linha por (entregador, hora do período) (grade completa); `verdade_latente` tem uma linha por observação **dentro do turno**.

### 1.3 Invariantes de negócio (referência para os testes de dados)

| ID | Invariante | Origem |
|---|---|---|
| INV-01 | `entregador_id` sequencial 1..N, sem lacunas; `time_id` nulo => `fanatismo = 0` (só nesta direção: um entregador com time pode ter fanatismo próximo de 0) | RF-01, RNF-08 |
| INV-02 | Contagem por time = cota do maior resto (diferença <= 1 do ideal); sem time = 15% +/- 1 | RF-02 |
| INV-03 | `mandante_id != visitante_id`; jogos do mesmo time separados por >= `descanso_min_horas` (logo sem sobreposição) | RF-03 |
| INV-04 | `duracao_min` inteiro em [105, 120]; todo jogo começa e termina no mesmo dia (último início 21:30) | RF-03 [A] |
| INV-05 | Para jogos do mesmo campeonato e fase, `importancia(clássico) > importancia(comum)` (estrito) | RF-03 |
| INV-06 | `contexto` cobre todas as horas de `data_inicio` até `data_inicio + n_dias` (exclusivo), sem lacunas; `chuva`, `demanda` em [0, 1] | RF-04 |
| INV-07 | `observacoes` = produto cartesiano entregadores x horas; `aceitou <= online` | RF-05 |
| INV-08 | Fora do turno: `online = 0` e `aceitou = 0` (estrutural) | RN-06, seção 5 |
| INV-09 | Sem time ou sem jogo na hora: `queda_liquida = 0` | RN-07, RN-08 |
| INV-10 | Em `corrida_continua = 1`: `queda_liquida = 0` (zera também a **compensação positiva**) | RN-05 |
| INV-13 | `queda_liquida` de pré-jogo e compensação só é não nula se o entregador é elegível ao jogo (regra da seção 5.5) | U6 |
| INV-11 | Controle negativo: `queda_liquida = 0` em todas as linhas e `p_aceitou == p_aceitou_sem_jogo` | RF-08 |
| INV-12 | `taxa_aceite_base` em [0,5; 0,95] | RF-01 |

## 2. Modelo físico (arquivos)

Formato, ordenação e determinismo: ADR 0001 (CSV UTF-8, `,`, `.`, `\n`, sem BOM, ordem de colunas fixa, linhas ordenadas por chave, datas `AAAA-MM-DD HH:MM:SS` sem fuso, floats com casas fixas). Detalhes que eu fixo aqui:

- **Ordenação:** `observacoes` e `verdade_latente` por (`data_hora`, `entregador_id`) (ordem natural do gerador: hora a hora, entregadores em bloco). Features: mesma ordem. Demais tabelas pela PK.
- **Casas decimais na escrita** (formato fixo, ex.: `%.4f`): `fanatismo` 4, `taxa_aceite_base` 4, `chuva` 4, `demanda` 4, `importancia` 2, `fracao_sobreposicao` 6, `taxa_aceite_hist` 6, probabilidades latentes 6. **Regra do ida e volta:** o que o modelo usa é sempre o valor **lido do CSV**; as features são calculadas a partir de dados já arredondados (nada é calculado em memória com a precisão cheia e depois comparado com o arquivo).
- **Nulos:** célula vazia; leitura com `na_values=[""]`, `keep_default_na=False` e `dtype` explícito (`Int32`/`Int8` anuláveis; `float64`; texto como `string`).
- **Um arquivo por tabela** (sem particionar): o maior arquivo estimado tem ~35 MB (seção 10). Features particionadas por split (`treino`, `validacao`, `teste`), como no HLD.
- **Banco, índices, constraints SQL:** não há (ADR 0001). Os equivalentes são: chaves únicas e FKs validadas em código (seção 9), ordenação por chave e junções por vetores inteiros (índice do time e da hora como inteiros, sem `merge` por texto).
- **Versão de esquema:** `VERSAO_ESQUEMA = 1` em `nucleo/esquema.py`, gravada no manifesto; um leitor recusa arquivo com versão diferente.

### 2.1 Layout em disco (confirmando o HLD, com acréscimos)

```
data/
  sintetico/            times.csv entregadores.csv jogos.csv contexto.csv observacoes.csv verdade_latente.csv  + dicionario.md/.csv + 01_gerar_dados.manifesto.json
  controle_negativo/    (mesmas 4 tabelas de referencia, copias byte a byte) + observacoes.csv verdade_latente.csv
  features/             treino.csv validacao.csv teste.csv cn_treino.csv cn_validacao.csv cn_teste.csv split.json features.json
```

`times`, `entregadores`, `jogos`, `contexto` do controle negativo são **cópias idênticas** (teste: SHA-256 igual). Isso mantém cada pasta autocontida e prova que só a tabela de observações difere.

## 3. Dicionário de dados

Papéis: **K** chave; **M** metadado (não é feature nem alvo; usado em avaliação, segmentos e rastreio); **F** feature (whitelist); **A** alvo; **L** latente (verdade escondida do gerador, **proibida ao modelo**); **D** dado de domínio/perfil legítimo. O dicionário final (Markdown e CSV) é **gerado** de `nucleo/esquema.py` (RF-07, RNF-13); esta tabela é a especificação do conteúdo.

### 3.1 `times.csv` (20 linhas, rótulos)

| Coluna | Tipo | Nulo | Domínio | Papel | Descrição |
|---|---|---|---|---|---|
| `time_id` | int | não | 1..20, único | K | Identificador do time |
| `nome` | texto | não | um dos 20 rótulos de `referencia.toml` | D | Nome do clube **usado apenas como rótulo**; sem dado real associado |

### 3.2 `entregadores.csv` (N = 300 linhas, configurável)

| Coluna | Tipo | Nulo | Domínio | Papel | Descrição |
|---|---|---|---|---|---|
| `entregador_id` | int | não | 1..N, único, sem relação com o time (embaralhado) | K | Id anônimo sequencial (RNF-08) |
| `time_id` | int | **sim** | FK `times`; vazio = sem time | M (segmentos) | Time do coração (dado pessoal no mundo real). **Não é feature** |
| `fanatismo` | float | não | [0, 1]; 0 se `time_id` vazio | F | Intensidade da torcida. Enviesado à direita: Beta(2,5; 2,0) [A] |
| `turno` | texto | não | `almoco`, `jantar`, `noite`, `integral` | F | Turno de trabalho (conjunto de horas do dia, seção 5.1) |
| `taxa_aceite_base` | float | não | [0,5; 0,95] | **L** | Probabilidade de aceitar dado que está online, sem demanda/chuva/jogo. **Não é feature** (ADR, HLD seção 2). O modelo só a conhece indiretamente pela taxa histórica |

### 3.3 `jogos.csv` (J = 250..350 linhas; padrão 300)

| Coluna | Tipo | Nulo | Domínio | Papel | Descrição |
|---|---|---|---|---|---|
| `jogo_id` | int | não | 1..J, único; atribuído **depois** de ordenar por início | K | Id do jogo |
| `data_hora_inicio` | datetime (minutos) | não | dentro do período; minutos em {00, 30} nos horários padrão | D | Início (resolução de minuto; o resto do sistema usa hora cheia) |
| `mandante_id` | int | não | FK `times` | D | |
| `visitante_id` | int | não | FK `times`, != `mandante_id` | D | |
| `campeonato` | texto | não | `brasileirao`, `copa_do_brasil`, `libertadores` | M | |
| `fase` | texto | não | por campeonato (seção 5.3) | M | Necessária para derivar e verificar a importância (RF-03). **Acréscimo ao RF-03** |
| `classico` | int8 | não | 0/1 | M | 1 se o par está na lista configurável de clássicos. **Acréscimo ao RF-03** |
| `importancia` | float | não | [0, 1], 2 casas | F (via features de jogo) | Calendário e importância são informação conhecida com antecedência (ADR 0008) |
| `duracao_min` | int | não | 105..120 | D | Duração. `fim = inicio + duracao_min` (derivado, não gravado) |

### 3.4 `contexto.csv` (n_dias x 24 linhas)

| Coluna | Tipo | Nulo | Domínio | Papel | Descrição |
|---|---|---|---|---|---|
| `data_hora` | datetime (hora cheia) | não | grade horária contínua, único | K | |
| `chuva` | float | não | [0, 1]; 0 = sem chuva | F | Intensidade da chuva |
| `demanda` | float | não | [0, 1] | F | Índice de demanda (picos de almoço e jantar) |

### 3.5 `observacoes.csv` (N x n_dias x 24 linhas: 1.080.000 a 1.296.000)

| Coluna | Tipo | Nulo | Domínio | Papel | Descrição |
|---|---|---|---|---|---|
| `data_hora` | datetime (hora cheia) | não | FK `contexto` | K | Início da hora [h, h+1) |
| `entregador_id` | int | não | FK `entregadores` | K | |
| `online` | int8 | não | 0/1 | M (diagnóstico, inspeção) | Esteve online na hora. **Nunca feature do mesmo instante** (ADR 0002) |
| `aceitou` | int8 | não | 0/1; `aceitou <= online` | **A** | Aceitou ao menos uma corrida na hora. **Alvo** |

### 3.6 `verdade_latente.csv` (só linhas dentro do turno: 418.500 com 180 dias, 348.750 com 150; ~32% das observações; opcional)

Extensão minha à lista de quatro tabelas do HLD (seção 14, ponto 4): guarda a "verdade" para testar o gerador, comparar `r` estimado com `r` verdadeiro e calibrar contra a probabilidade real. **Nenhuma coluna daqui entra em features**; o carregador de features **não abre este arquivo**.

| Coluna | Tipo | Nulo | Domínio | Papel | Descrição |
|---|---|---|---|---|---|
| `data_hora`, `entregador_id` | | não | = chave de `observacoes` | K | |
| `corrida_continua` | int8 | não | 0/1 | **L** | Estado escondido: `aceitou(t-1)=1` **e** sorteio com prob. `p_corrida_continua`. Protege da queda (RN-05) |
| `queda_liquida` | float | não | [-0,15; 0,5] | **L** | Queda líquida aplicada à prob. de ficar online (negativa = compensação); 0 se protegido (inclusive a compensação), sem time, sem jogo ou não elegível ao pré-jogo/compensação |
| `p_online` | float | não | (0, 1) | **L** | Prob. verdadeira de estar online (inclui ruído) |
| `p_aceitou` | float | não | [0, 1] | **L** | Prob. verdadeira de aceitar = `p_online x p_aceita_cond` |
| `p_aceitou_sem_jogo` | float | não | [0, 1] | **L** | A mesma probabilidade com `queda_liquida = 0` e o mesmo ruído: base do `r` verdadeiro |

O **indicador observável** `em_corrida(t) = aceitou(t-1) = 1` (mesma entregadora, hora imediatamente anterior; 0 na primeira hora do período) **não é gravado**: é função de `observacoes` e é calculado onde for preciso (fator, RN-14).

### 3.7 Tabelas de features (`features/*.csv` e `cn_*.csv`; só horas **dentro do turno**)

| Coluna | Tipo | Nulo | Domínio | Papel | Cálculo (ver seção 7) |
|---|---|---|---|---|---|
| `data_hora` | datetime | não | | K | |
| `entregador_id` | int | não | | K | |
| `data` | date | não | | M | Dia (cluster do bootstrap por dia, ADR 0006) |
| `time_id` | int | sim | | M | Para segmentos por time; **não é feature** |
| `jogo_id` | int | sim | | M | Jogo do time do entregador dentro de H, se houver |
| `campeonato` | texto | sim | | M | Do jogo acima (segmentos, RF-18) |
| `hora_com_jogo` | int8 | não | 0/1 | M | `em_jogo = 1 ou janela_pre_30min = 1` (RN-12). Define "horas de jogo" nas métricas e o regime de C2 |
| `aceitou` | int8 | não | 0/1 | **A** | Alvo |
| `hora` | int8 | não | 0..23 | **F** | Hora do dia |
| `dia_semana` | int8 | não | 0 (seg) a 6 (dom) | **F** | |
| `turno` | int8 | não | 0 almoco, 1 jantar, 2 noite, 3 integral | **F** (categórica) | Código fixo no esquema |
| `demanda` | float | não | [0, 1] | **F** | Do contexto da **própria hora** |
| `chuva` | float | não | [0, 1] | **F** | Do contexto da própria hora |
| `fanatismo` | float | não | [0, 1] | **F** | Do perfil |
| `taxa_aceite_hist` | float | não | (0, 1) | **F** | Média expansiva só do passado, suavizada |
| `em_jogo` | int8 | não | 0/1 | **F (jogo)** | Fração de sobreposição > 0 |
| `fracao_sobreposicao` | float | não | [0, 1] | **F (jogo)** | Minutos do jogo na hora / 60 (RN-11) |
| `janela_pre_30min` | int8 | não | 0/1 | **F (jogo)** | Janela [início-30, início) toca a hora |
| `importancia` | float | não | 0 (neutro) ou [0,3; 1] | **F (jogo)** | Do jogo em H; 0 = sem jogo em H |
| `minutos_ate_inicio` | float | **sim** | [0, 60 H] ou NaN | **F (jogo)** | Minutos do início da hora ao início do jogo |
| `minutos_desde_fim` | float | **sim** | [0, 60 H] ou NaN | **F (jogo)** | Minutos do fim do jogo ao início da hora |

### 3.8 Whitelist de features e alvo (fonte única: `nucleo/esquema.py`)

- **Alvo:** `aceitou`.
- **Whitelist do modelo (13):** `hora`, `dia_semana`, `turno`, `demanda`, `chuva`, `fanatismo`, `taxa_aceite_hist`, `em_jogo`, `fracao_sobreposicao`, `janela_pre_30min`, `importancia`, `minutos_ate_inicio`, `minutos_desde_fim`.
- **Features de jogo (6):** `em_jogo`, `fracao_sobreposicao`, `janela_pre_30min`, `importancia`, `minutos_ate_inicio`, `minutos_desde_fim`. **C3 = whitelist menos estas seis (7 features)** (RF-29).
- **Proibidas** (teste: o treino rejeita qualquer coluna fora da whitelist): `online`, `taxa_aceite_base`, `time_id`, `jogo_id`, `campeonato`, `hora_com_jogo`, `data`, `entregador_id`, `data_hora`, todas as colunas de `verdade_latente`, e qualquer `aceitou` defasado ou `em_corrida` (ADR 0002, RF-12).
- **Justificativa de `fanatismo` como feature:** é atributo de perfil que o despacho conheceria (como o time); é a variável pela qual o efeito se manifesta. `taxa_aceite_base` não é conhecida; só a taxa observada (histórica).

## 4. Q-04 e Q-12: decisão final do engenheiro de dados

### 4.1 Q-04

| Ponto | Decisão | Justificativa |
|---|---|---|
| Encerramento do expediente | **Confirmado: = fim do turno.** Sem coluna ou evento de encerramento antecipado | Não há requisito que exija. RN-13 fica coberta por RN-12 (fora do turno => fator 1,0). Se o PO quiser encerramento antecipado, será nova coluna em `observacoes` (versão de esquema 2) |
| "Em corrida" observável | **Confirmado: `aceitou(t-1) = 1`**, derivado do histórico, **fora das features** | É o que o fator consegue saber (RN-14). Não grava coluna (função do histórico) |
| Proteção no gerador (RN-05) | **Ajustada e decidida pelo usuário (U1).** A queda do jogo (e a compensação positiva) não vale para quem está em `corrida_continua(t) = aceitou(t-1) = 1 E U < p_corrida_continua`, com `p_corrida_continua = 0,35` | **0,35 é parâmetro de desenho, não um fato do domínio.** Não deriva da duração das corridas (a probabilidade de uma corrida atravessar a virada da hora é ~duração/60, ~0,5 para 30 min). Foi escolhido no protótipo para tornar o efeito detectável e será **congelado no ADR 0014 antes do pipeline real**. Com proteção para **toda** aceitação da hora anterior, ~56% das linhas dentro do turno ficam imunes ao jogo [P] e o ganho de AUC sobre C3 no protótipo ficou em -0,006 a +0,012 (seção 16). **Risco declarado:** se o ADR adotasse p = 0,5 (mais realista), o efeito enfraquece e OBJ-02 provavelmente piora. Replicação independente do tech lead com os padrões: +0,014 a +0,026, uma de três sementes abaixo de 0,02. O indicador `em_corrida` do fator continua conservador (superconjunto da proteção real) |
| Alternativa descartada | Forçar `online = 1` quando em corrida (texto do ADR 0002) | Dilui ainda mais o efeito e é mais forte que o necessário para RN-05 ("não fica offline por causa do jogo"); não foi medida no protótipo final, por isso sem números. O ADR 0002 foi marcado como superado (ADR 0014): a proteção só remove a queda do jogo |
| Gerador | **Sequencial por hora, vetorizado entre entregadores** (confirmado). Todos os números aleatórios são pré-sorteados em matrizes (horas x entregadores) em ordem fixa, de modo que o consumo do `Generator` não depende do caminho tomado | Determinismo (RNF-01) e acoplamento limpo entre real e controle negativo |
| `em_corrida` nas features | **Fora** (confirmado) | Evita criar caminho de vazamento (aceite defasado) e preserva ADR 0002 |

**Consequência de `online(t)` depender do passado** (para o relatório de limites e para o time):

1. As linhas de um entregador são autocorrelacionadas além do que as features explicam (o modelo não vê `aceitou(t-1)`): ICs por **dia** (ADR 0006) continuam necessários, e ECE/AUC podem ter ruído extra.
2. O efeito chega **diluído** em `aceitou`: uma queda do jogo em t reduz `aceitou(t)`, que reduz `corrida_continua(t+1)` e portanto aumenta a exposição em t+1 (realimentação leve). O modelo aprende a média sobre esses estados.
3. A hora t não é independente da t-1 nos testes de regra: testes unitários da regra **fixam** o estado (injetam `corrida_continua`); testes estatísticos usam populações grandes e comparam probabilidades latentes (seção 9).
4. Não se pode vetorizar no tempo: 4.320 iterações (180 dias) com 300 entregadores cada. No protótipo: ~0,4 s para simulação completa [P]; RNF-02 (2 min) tem grande folga.
5. A 1a hora do período não tem passado: `corrida_continua = 0`.
6. A "hora equivalente" de comparação (RF-08, RN-06/07) não é totalmente livre do passado: a comparação usa mesma hora do dia e mesmo tipo de dia (útil/fim de semana), populações agregadas; o resíduo é pequeno e fica dentro de `epsilon_ruido` (verificado só em teste de integração).

### 4.2 Q-12 (horizonte H)

**H = 3 h (confirmado).** Cobertura do efeito do gerador, em minutos antes/depois do jogo: pré-jogo 30; jogo 105-120 (coberto por `em_jogo`/`fracao_sobreposicao`, independente de H); compensação 60 após o fim. H = 180 min cobre o efeito com folga de 150 min antes e 120 min depois, sem deixar jogos de dias distantes virarem ruído (alternativa 4 do ADR 0013). Regras e consequências:

- **Restrição de projeto:** `descanso_min_horas >= 2 x H + duracao_max/60` (padrão 48 h >= 8 h). Garante **no máximo um jogo do time dentro de H** de qualquer hora, o que torna as features de jogo bem definidas (sem escolha entre dois jogos). Validação bloqueante da configuração.
- `horizonte_horas >= 1,5` (cobre pré-jogo e compensação); config validada.
- Teste de sensibilidade **opcional** (não bloqueia): rodar com H in {2, 3, 4} em volume reduzido e registrar variação de OBJ-02/OBJ-03 (relatório de limites).
- A decisão está na configuração (`[features].horizonte_horas`); mudar H exige ADR (DoD 9) porque muda as features e portanto as métricas.

## 5. Especificação do gerador

Tudo configurável (RNF-11); chaves em `config/padrao.toml` (nome da seção entre colchetes). **A seção `[efeito]` nunca chega à modelagem** (HLD seção 2).

### 5.1 Tempo, turnos e semente

| Parâmetro | Padrão | Observação |
|---|---|---|
| `[geral].data_inicio` | `2030-01-07` (segunda-feira) [A] | Data fictícia e distante, para reforçar o caráter sintético |
| `[geral].n_dias` | 180 (válido 150..180) | |
| `[entregadores].n` | 300 | |
| Turnos (conjunto de horas do dia dentro do turno) | `almoco` {11,12,13,14}; `jantar` {18..22}; `noite` {20,21,22,23,0,1}; `integral` {11..22} [A] | Hora 0 e 1 da `noite` pertencem ao turno qualquer que seja o dia (sem "dia de trabalho") |
| `turnos[].peso` em `referencia.toml` | almoco 0,20; jantar 0,25; noite 0,15; integral 0,40 [A] | Alocação por cotas: 60/75/45/120 com N = 300 |
| Dias de folga | **Não modelados** | Simplificação declarada; dívida (seção 13) |

Sementes (ADR 0012): lista `NOMES` existente; este documento usa `entregadores`, `jogos`, `contexto`, `observacoes`, `controle_negativo`. A ordem de consumo dentro de cada componente está **congelada** (mudar = mudança incompatível de dados, registrar):
- `entregadores`: (1) permutação das etiquetas de time; (2) permutação das etiquetas de turno; (3) Beta de `fanatismo` para N entregadores (descartado para os sem time, mas **sorteado para todos** para manter o consumo fixo); (4) Beta de `taxa_aceite_base` para N.
- `jogos`: sorteio sequencial com rejeição (seção 5.3), ordem fixa dos campos.
- `contexto`: (1) vetor de ruído da demanda (H); (2) vetor de uniformes de transição de chuva (H); (3) vetor de Beta de intensidade (H).
- `observacoes` / `controle_negativo`: quatro matrizes (horas x entregadores), geradas **nesta ordem**: `ruido` (normal padrão), `u_online`, `u_aceite`, `u_corrida` (uniformes). A matriz é preenchida antes do laço por hora (~42 MB no total, estimativa [A]).

### 5.2 Entregadores (RF-01, RF-02)

- **Cotas pelo método do maior resto** sobre 21 categorias: 20 times (pesos relativos normalizados a 85%) + "sem time" (15%). `ideal_k = peso_k x N`; `cota_k = floor(ideal_k)`; o restante vai às maiores partes fracionárias, desempate pelo menor índice. Com N = 300, "sem time" = 45 exatamente. Idem para os turnos (4 categorias).
- Etiquetas de time e de turno são embaralhadas **independentemente** (nenhuma relação entre `entregador_id`, time e turno).
- `fanatismo`: Beta(2,5; 2,0) [A] para quem tem time, 0 para quem não tem. Média teórica 0,556; no protótipo, 29% com fanatismo >= 0,7 e 16% <= 0,3 entre os com time [P]. Enviesado à direita de propósito (torcedor inscrito tende a ser engajado) e para garantir massa no grupo "fanático" de RF-17.
- `taxa_aceite_base = 0,5 + 0,45 x Beta(2,5; 2,0)` [A] (média teórica ~0,75).
- Pesos dos 20 times: relativos, **fictícios** [A], em `referencia.toml` (seção 8). Menor time ~4 entregadores; maior ~40 [A].

### 5.3 Calendário (RF-03, RN-11)

| Item | Regra (padrão) |
|---|---|
| Quantidade | `[jogos].n = 300` (válido 250..350) |
| Mix de campeonato | brasileirao 0,55; copa_do_brasil 0,20; libertadores 0,25 [A] |
| Fases, peso e importância **base** | brasileirao: `rodada` 1,0 -> 0,30. copa_do_brasil: oitavas 0,40 -> 0,50; quartas 0,30 -> 0,65; semifinal 0,20 -> 0,80; final 0,10 -> 0,85. libertadores: grupos 0,50 -> 0,45; oitavas 0,25 -> 0,60; quartas 0,15 -> 0,70; semifinal 0,07 -> 0,80; final 0,03 -> 0,85 |
| Clássico | Lista configurável de pares (por `time_id`); `classico = 1` se o par sorteado (sem ordem) está na lista. Com probabilidade `p_classico = 0,15` [A] o par é sorteado **da lista**; caso contrário, par aleatório (que pode ser clássico por acaso e então também recebe o acréscimo) |
| Importância | `min(1, base + acrescimo_classico x classico)`, `acrescimo_classico = 0,15` [A] |
| Calendário fictício | Sem chaveamento: fases sorteadas independentemente; times sorteados uniformemente (sem relação com resultados reais). Clássicos no sentido de rótulo |
| Horários | Brasileirão: 70% sáb/dom (16:00 0,3; 18:30 0,4; 21:00 0,3), 30% quarta (19:00 0,4; 21:30 0,6). Copa e Libertadores: ter/qua/qui (19:00 0,4; 21:30 0,6) [A]. Dia sorteado uniformemente entre os dias elegíveis do período |
| Duração | inteiro uniforme em [105, 120] |
| Sem sobreposição | Rejeição: aceita o jogo só se, para cada um dos dois times, a distância do início a todos os jogos já aceitos do time é >= `descanso_min_horas = 48` [A]; até `max_tentativas = 100.000`, senão `ErroGeracao` |
| Ordem final | Ordena por (`data_hora_inicio`, ordem de sorteio) e só então atribui `jogo_id` 1..J |

**Importância base máxima 0,85 (decidido pelo usuário, conflito 6):** a visão fala em importância crescente "até 1,0"; com acréscimo de clássico de 0,15 limitado a 1,0, uma base de 1,0 tornaria clássico = comum na final e violaria RF-03. Por isso as bases vão até 0,85 e a **importância final chega a 1,0 somente em clássicos** (base 0,85 + 0,15). Importância >= 0,7 ("alta") ocorre em ~13% dos jogos [A, estimativa do protótipo].

**Matriz calendário por time e hora** (`jogos/janelas.py`, compartilhada por gerador e features): para cada time k e hora h (janela [T, T+60) em minutos absolutos desde `data_inicio`), vetorizada a partir de `jogos`:

- `s[k,h] = sobreposicao(jogo, hora)/60` (RN-11);
- `sp[k,h] = sobreposicao([inicio-30, inicio), hora)/60` (janela pré-jogo, RN-02);
- `sc[k,h] = sobreposicao([fim, fim+60), hora)/60` (janela de compensação, RN-03; `janela_compensacao_min = 60` [A]);
- `imp[k,h]`, `ate[k,h]`, `desde[k,h]` conforme seção 7 (valem só dentro de H).

Pela restrição `descanso >= 2H+...`, cada (k,h) tem no máximo um jogo relevante, então os campos são atribuições, não somas. Testes numéricos independentes (RN-11): jogo 19:15-21:05 -> horas 19: 0,75; 20: 1,00; 21: 5/60.

### 5.4 Contexto por hora (RF-04, RN-09)

- **Demanda base** (hora do dia `h`, centro `x = h + 0,5`): `0,08 + 0,8 x exp(-0,5 ((x-12,5)/1,2)^2) + 0,9 x exp(-0,5 ((x-20)/1,5)^2)`. Picos em 11-14 e 18-22 (PR-04) [A].
- **Fim de semana** (sáb, dom): x 1,1. **Ruído**: soma N(0; 0,05). Corte em [0, 1].
- **Chuva:** cadeia de dois estados horária: seco -> chuva com prob. 0,03; chuva -> chuva com prob. 0,80 [A] (fração estacionária ~13% das horas, episódios de ~5 h). Em chuva, intensidade = Beta(2, 3) (média 0,4); seco = 0. Chuva e demanda independentes (simplificação).
- Teste (RF-04): média de `demanda` nas horas de pico (11-14 e 18-22) > fora delas.

### 5.5 Observações: probabilidade de online e de aceite (RN-01 a RN-09, RN-11)

Para cada hora `h` (laço sequencial) e todos os entregadores em vetor. Notação: `F` = fanatismo; `I` = importância do jogo do time na hora (0 se não houver jogo relevante); `s, sp, sc` da matriz da seção 5.3; `no_turno` = hora do dia no conjunto de horas do turno.

| Passo | Fórmula | Regra |
|---|---|---|
| 1. Queda potencial | `Q = min(queda_max, ganho_queda x F x I) x escala` | RN-01: proporcional a `F x I` até a queda máxima. Padrão: `queda_max = 0,5`, `ganho_queda = 1,5` [A], `escala = 1` (0 no controle negativo) |
| 2. Queda líquida na hora | `queda_liquida = Q x ( s + elegivel x ( fracao_pre x sp - fracao_comp x sc ) )` | RN-11 (`s`), RN-02 (`fracao_pre = 0,2` [A]), RN-03 (`fracao_comp = 0,3` [A]). É a média temporal da queda instantânea na hora; compensação entra com sinal negativo (domínio de `queda_liquida`: [-0,15; 0,5]). **`elegivel`** = regra abaixo (U6) |
| 3. Neutralidades | `queda_liquida = 0` se sem time (RN-07), fora do turno (RN-06) ou o time não é mandante/visitante do jogo (RN-08: `s, sp, sc` vêm do time do entregador) | |
| 4. Proteção | `corrida_continua = (aceitou(h-1) = 1) E (u_corrida < p_corrida_continua)`; se 1: `queda_liquida = 0`, **inclusive a compensação positiva** (quem está em corrida também não ganha a alta) | RN-05, Q-04 |
| 5. Prob. base de online | `p_base = 0,55 + 0,40 x taxa_aceite_base` [A] (0,75 a 0,93; média ~0,85) | Heterogeneidade individual correlacionada com engajamento |
| 6. Prob. de online | `p0 = clip(p_base x (1 - queda_liquida), 0,001; 0,995)`; `p_online = sigmoide( logit(p0) + sigma x ruido )`, `sigma = 0,25` [A]; se `not no_turno`: `p_online = 0` | RN-04 (ruído por observação, escala logit) |
| 7. Online | `online = (u_online < p_online)` | |
| 8. Aceite condicional | `p_ac = clip( taxa_aceite_base x (1 + 0,3 x (demanda - 0,5)) x (1 - 0,35 x chuva), 0,02; 0,99)` [A] | RN-09: mais demanda eleva, chuva reduz, independente de jogo |
| 9. Aceitou | `aceitou = online E (u_aceite < p_ac)` | |
| 10. Verdade | `p_aceitou = p_online x p_ac`; `p_aceitou_sem_jogo` = idem com `queda_liquida = 0` e o **mesmo** ruído | base do `r` verdadeiro |

Coerência com o piso 0,3 (PR-09, RN-10): a queda líquida máxima é 0,5 (com `s = 1` e `Q = 0,5`), então a razão verdadeira `p_aceitou / p_aceitou_sem_jogo` esperada mínima é ~0,5; o ruído logit amplia a dispersão (mínimo observado ~0,36 no protótipo, em linhas individuais, não na razão estimada pelo modelo). O piso 0,3 é folga, não limite ativo. A razão do **modelo** (que não vê a corrida em andamento) fica mais perto de 1: ~0,72-0,78 para fanático em jogo de alta importância no protótipo [P].

**Regra de elegibilidade ao pré-jogo e à compensação (U6; adotada sem alteração no ADR 0014, item 4).** Seja `Hj` o conjunto de horas cheias que intersectam `[inicio, fim)` do jogo do time do entregador. `elegivel(i, jogo) = 1` se o entregador `i` estava **no turno em pelo menos uma hora de `Hj`**; senão 0. A hora imediatamente adjacente (anterior à primeira ou posterior à última hora de `Hj`) **não** torna o entregador elegível: decisão minha, mais restritiva que a leitura "ou hora adjacente" sugerida na revisão, para que quem estava fora do turno durante todo o jogo não receba a alta de compensação nem a queda pré-jogo. O termo `s` não precisa de elegibilidade (só vale na hora em que o entregador está no turno, por `p_online = 0` fora dele).

Exemplo: jogo 16:00-17:55 (`Hj` = {16, 17}), entregador do turno `jantar` ({18..22}): não estava no turno em 16 nem 17, logo `elegivel = 0`; na hora 18 a compensação (`sc = 55/60`) **não** se aplica e `queda_liquida = 0`. Um entregador `integral` ({11..22}) é elegível e na hora 18 tem `queda_liquida = -0,3 x Q x 55/60` (se não protegido). Para o jogo 21:00-22:55 e o `jantar`, a hora 22 já é parte de `Hj` e o entregador é elegível.

**Efeito pré e pós-jogo:** a hora pré-jogo (`sp > 0`, `s = 0`) tem queda líquida = `0,2 x Q x sp x elegivel` (pequena); a hora pós-jogo (`sc > 0`) tem queda líquida **negativa** (alta de compensação até `0,3 x Q`), só para elegíveis e não protegidos. Pela RN-12 o fator nessas horas pós-jogo é neutro por regra (ADR 0005). A elegibilidade é do gerador (latente); as features de jogo continuam sendo funções só do calendário (seção 7).

**Parâmetros de desenho do efeito (importante):** `ganho_queda = 1,5` e `p_corrida_continua = 0,35` são **parâmetros de desenho** escolhidos no protótipo (seção 16) por tornarem o efeito detectável pelo modelo; **não** derivam de medidas do domínio nem da duração das corridas. Serão **congelados no ADR 0014 antes de qualquer execução do pipeline real** e só mudam por novo ADR (DoD 9). Foram escolhidos olhando o ganho de AUC do modelo no conjunto de teste **do protótipo**, o que é uma sintonia reconhecida (não é validação). **Teto oráculo** (definição): ΔAUC_oráculo = AUC(`p_aceitou`) - AUC(`p_aceitou_sem_jogo`) em horas de jogo do teste, calculado de `verdade_latente`; é um relato (o que o jogo poderia render com a verdade na mão), nunca critério de aprovação. **Sementes 1 a 4 foram usadas na calibração do protótipo e não podem ser reutilizadas como sementes de aceitação** (RF-31).

### 5.6 Controle negativo (RF-08, RF-19)

- Mesma configuração com `[efeito].escala = 0`, mesma semente-mãe e **mesmos** `entregadores`, `jogos` e `contexto` (mesmas subsementes, logo CSV idênticos: teste por hash). Só o componente `controle_negativo` (subsemente própria, ADR 0012) substitui `observacoes` no sorteio das quatro matrizes.
- Em consequência: `queda_liquida = 0` em todas as linhas, `p_aceitou == p_aceitou_sem_jogo`, `p_online` sem jogo, e a diferença de disponibilidade entre horas de jogo e equivalentes é só ruído amostral.
- Decidido pelo usuário (U3, opção A): mesmas sementes e mesmos CSV para `times`, `entregadores`, `jogos` e `contexto`; sorteio próprio só nas observações (ADR 0012). Ver seção 14, ponto 3.
- Definição de **hora equivalente** (RF-08, RN-06, RN-07): mesmo entregador, mesma hora do dia e mesmo tipo de dia (útil ou fim de semana), com a hora **sem jogo dentro de H**. A comparação usa a média de `online` sobre a população agregada; o teste exato usa as colunas latentes (igualdade) e o empírico só a população inteira (grupos pequenos têm erro padrão maior que `epsilon_ruido`: ~0,026 para ~700 linhas).

## 6. Hora com jogo e codificação "sem jogo"

- **Hora com jogo** (RN-12, ADR 0006, ADR 0013): `fracao_sobreposicao > 0` **ou** `janela_pre_30min = 1`. A hora pós-jogo **não** é "com jogo" (fator 1,0 por regra), mas seus valores de `minutos_desde_fim` são válidos (dentro de H) para o modelo aprender a compensação.
- **Codificação neutra ("sem jogo")**, idêntica no treino e em `neutralizar_jogo`: `em_jogo = 0`, `fracao_sobreposicao = 0`, `janela_pre_30min = 0`, `importancia = 0`, `minutos_ate_inicio = NaN`, `minutos_desde_fim = NaN`. Vale (a) para toda linha cujo time não tem jogo em H, (b) para entregadores sem time, (c) após `neutralizar_jogo`. Uma única constante no esquema (`CODIFICACAO_SEM_JOGO`) é usada pelas duas funções; teste: `neutralizar_jogo(x) == x` para linhas sem jogo em H (r = 1 exato), com comparação **que trata NaN como igual** (`equal_nan=True`; sem isso `NaN != NaN` faria o teste falhar).
- `importancia = 0` é livre de ambiguidade (jogos reais têm importância >= 0,3).

## 7. Features: nomes, janelas e definições exatas

Unidade: linha = (entregador, hora cheia `T`, instante de decisão = início da hora). Só horas **dentro do turno**. Para um momento arbitrário o fator trunca para a hora cheia.

| Feature | Definição | Fonte de informação |
|---|---|---|
| `hora`, `dia_semana`, `turno` | Do relógio e do perfil | disponível em T |
| `demanda`, `chuva` | Valor do `contexto` da **própria hora T** (a hora corrente é considerada conhecida ao despachar; **limite a registrar no relatório (RF-27):** a chuva e a demanda da própria hora podem não estar disponíveis no instante exato da decisão; ver ponto 7 da seção 14) | contexto em T |
| `fanatismo` | Do perfil | perfil |
| `taxa_aceite_hist` | `(S + m x p0) / (n + m)`, com `S` = soma de `aceitou` e `n` = contagem de observações **dentro do turno** do mesmo entregador com `data_hora < T` (estritamente anteriores), `m = 5`, `p0 = 0,5` [A] (`[features].peso_prior`, `prior_taxa`) | passado do entregador (expansiva; toda a história, inclusive de partições anteriores) |
| `em_jogo` | `fracao_sobreposicao > 0` | calendário |
| `fracao_sobreposicao` | `min(60, minutos do jogo em [T, T+60)) / 60` | calendário (futuro declarado, ADR 0008) |
| `janela_pre_30min` | 1 se `[inicio-30, inicio)` intersecta `[T, T+60)` e o jogo está em H | calendário |
| `minutos_ate_inicio` | `inicio - T` se `inicio >= T` e `inicio - T <= 60 H`; senão NaN | calendário |
| `minutos_desde_fim` | `T - fim` se `fim <= T` e `T - fim <= 60 H`; senão NaN | calendário |
| `importancia` | `importancia` do jogo se **em H** (`minutos_ate_inicio` ou `minutos_desde_fim` definidos, ou `fracao_sobreposicao > 0`); senão 0 | calendário |

Regras de implementação (dados):

1. **Taxa expansiva** por `cumsum` por entregador sobre as linhas dentro do turno ordenadas por tempo, **deslocada de uma linha** (`shift`), nunca incluindo a própria. Para o controle negativo, usa o próprio histórico do controle negativo.
2. **Primeiras horas:** sem histórico, `n = 0` e a taxa vale `p0` (a suavização evita NaN e vazamento). As primeiras `[features].dias_aquecimento` (padrão 0 [A]) dias não são descartados; o split por data decide.
3. **Contrafactual e C1:** C1 = coluna `taxa_aceite_hist`; C2 usa `taxa_aceite_hist` e `hora_com_jogo`. A previsão contrafactual altera só as 6 features de jogo; `fanatismo`, `taxa_aceite_hist` etc. ficam intactas (ADR 0013).
4. **Anti-vazamento (RNF-05):** teste de perturbação: alterar `observacoes` com `data_hora >= T` e `contexto` com `data_hora > T` não muda nenhuma feature da linha em T. Alterações em `jogos` **podem** mudar features de jogo (calendário é informação futura permitida e declarada) e há teste que prova que isso é a única dependência futura.
5. **Whitelist:** `features.json` lista as colunas (13 do modelo e 7 de C3) e é conferido contra `nucleo/esquema.py`.
6. **Categórica:** `turno` é marcado como categórica para o `HistGradientBoostingClassifier` (códigos 0..3, bem abaixo do limite de 255 categorias; a conferir na versão fixada).

Tamanho: 13 features + 8 colunas de metadado/alvo; ~110 bytes por linha (estimativa [A]).

## 8. Dados iniciais (seed) e referência

"Seed" aqui são os **dados de referência versionados**, não dados de produção. Recomendo `config/referencia.toml` (único arquivo lido por `padrao.toml` e `teste.toml`; ver seção 14, ponto 5):

| Conteúdo | Formato | Regras |
|---|---|---|
| 20 times: `time_id`, `nome`, `peso` | `[[times]]` | Nomes reais **apenas como rótulos** (sem logos, resultados ou dados do clube); pesos fictícios relativos; ids estáveis 1..20; nunca reordenar (mudaria os dados) |
| Pares de clássicos (por `time_id`) | `[[classicos]]` | Qualquer par; configurável; validação: ids existentes, sem repetição, sem par consigo mesmo |
| Campeonatos, fases, pesos, base | `[[campeonatos]]` | Seção 5.3; validação: soma dos pesos de fase = 1; base em [0, 0,85] |
| Slots de horário | `[[slots]]` | Seção 5.3; validação: horário e duração máxima terminam no mesmo dia |
| Pesos de turno e conjuntos de horas | `[[turnos]]` | Soma dos pesos = 1 |

- **Idempotência:** carregar a referência não tem efeito colateral; mesma referência + semente + configuração = mesmos CSV (hash).
- **Validação:** na carga da configuração (domínios, somas, ids); erros em português, que impedem o início da etapa 01.
- **Como mudar:** são exatamente 20 times, com ids 1..20 em ordem (RF-02; o validador recusa outra quantidade). Trocar nome, peso ou ordem altera todos os dados e exige registrar mudança incompatível (como `NOMES` de sementes, ADR 0012).
- **Dados originais e licenciamento:** todo conteúdo é original do projeto (valores [A] meus); os nomes de clubes são marcas de terceiros usadas só descritivamente como rótulos, em projeto sem fins comerciais; **não verifiquei juridicamente** (seção 17).

## 9. Qualidade e validação de dados

Duas camadas: (1) **validadores de produção** em `nucleo/esquema.py` + `pipeline`, executados ao gerar/ler (levantam `ErroDados` e **bloqueiam**); (2) **testes de dados** em `tests/dados/` sobre o CSV gerado com `teste.toml` (CI) e sobre o volume real (aceitação). **Alerta** = `WARNING` no log + item em `verificacoes_dados.json` (não bloqueia; entra no relatório).

### 9.1 Por tabela

| Tabela | Regra | Severidade |
|---|---|---|
| todas | Colunas = esquema, **na ordem**; `dtype` esperado; sem linhas duplicadas na PK; CSV ordenado pela chave; `versao_esquema` do manifesto = a do código; hash do arquivo = manifesto | **Bloqueia** |
| `times` | 20 linhas; ids 1..20; nomes únicos | **Bloqueia** |
| `entregadores` | N linhas; ids 1..N; `time_id` FK válida ou nulo; `fanatismo` em [0,1] e = 0 sem time; `turno` no domínio; `taxa_aceite_base` em [0,5; 0,95] | **Bloqueia** |
| `entregadores` | Contagem por time = cota ideal +/- 1 (INV-02); sem time = 15% +/- 1; turnos = cotas; ids sem correlação com time (qui-quadrado de independência com p > 0,001) | **Bloqueia** (cotas) / alerta (correlação) |
| `entregadores` | `fanatismo` médio (com time) em [0,50; 0,61]; fração >= 0,7 em [0,20; 0,40]; fração <= 0,3 em [0,08; 0,25]; `taxa_aceite_base` média em [0,72; 0,78] | Alerta |
| `jogos` | J em [250, 350]; `n_dias` em [150, 180]; FKs válidas; mandante != visitante; `duracao_min` em [105,120]; `importancia` em [0,1]; campeonato/fase no domínio; término no mesmo dia | **Bloqueia** |
| `jogos` | Sem sobreposição por time e descanso >= `descanso_min_horas`; clássico > comum no mesmo campeonato/fase (INV-05); cada jogo dentro do período | **Bloqueia** |
| `jogos` | Participação por time entre 0,5x e 2x da média; proporção por campeonato dentro de +/- 0,10 do configurado; >= 20 jogos de importância >= 0,7 (amostra mínima de RF-17) | Alerta |
| `contexto` | Cobertura contínua da grade horária; `chuva`, `demanda` em [0,1]; média de `demanda` nos picos > fora (RF-04) | **Bloqueia** |
| `contexto` | Fração de horas com chuva em [0,08; 0,20]; razão demanda pico/fora >= 2 | Alerta |
| `observacoes` | Grade completa (linhas = N x horas); FKs; `online`, `aceitou` em {0,1}; `aceitou <= online` | **Bloqueia** |
| `observacoes` | Fora do turno: `online = 0` e `aceitou = 0` (INV-08) | **Bloqueia** |
| `observacoes` | Dentro do turno: `online` médio em [0,78; 0,90]; `aceitou` médio em [0,55; 0,72] | Alerta |
| `observacoes` (real) | Inspeção positiva: queda de `online` em horas com efeito (fanático, importância >= 0,7) vs. equivalentes > `epsilon_ruido` | Alerta (bloqueia só em `tests/dados` com semente fixa) |
| `observacoes` (CN) | Disponibilidade em horas de jogo vs. equivalentes: \|diferença\| < `epsilon_ruido` (RF-08); tabelas de referência com SHA-256 igual ao real | **Bloqueia** (a verificação de RF-08 é do requisito) |
| `verdade_latente` | Mesmas chaves que as linhas dentro do turno; INV-09, INV-10, INV-11; probabilidades em [0,1] | **Bloqueia** |
| `features` | Colunas = whitelist + metadados; sem NaN exceto `minutos_ate_inicio`/`minutos_desde_fim`; sem colunas proibidas; `neutralizar_jogo` idempotente; r = 1 exato sem jogo em H; C3 = whitelist menos jogo; contagem de linhas = linhas dentro do turno | **Bloqueia** |
| `split` | max(treino) < min(val) < min(teste); teste com >= `min_jogos_teste_erro` jogos (ADR 0008: 30) | **Bloqueia** |
| `split` | Teste com >= 50 jogos (RF-30; decidido: 30-49 = alerta, < 30 = erro) | Alerta |
| `split` | Amostra de RF-17: linhas de fanático (>= 0,7) em jogo de importância >= 0,7 no teste. **n < 25 = RF-17(a) "inconclusivo"** (relatado como tal, não como aprovado nem reprovado); n < 100 = alerta (a estimativa de n é incerta, seção 13, RD-02, e o alerta **provavelmente dispara**) | Alerta / inconclusivo |

### 9.2 Testes de dados (`tests/dados/`, `teste.toml`) e monitoramento

- Esquema/dicionário: 100% das colunas de todos os CSV aparecem no dicionário (RF-07); sem colunas fora do esquema (RNF-08).
- Unidade das regras: um teste por RN (RN-01 a RN-09, RN-11) com valores conhecidos; para RN-05 injeta-se `corrida_continua`; para RN-06/RN-07 comparam-se `queda_liquida == 0` e probabilidades latentes (determinístico).
- Cotas e calendário: parametrizados com pesos dados (RF-02), conflito de horários, importância (INV-05).
- Reprodutibilidade: duas execuções, hashes iguais (RNF-01); real e CN: hashes das 4 tabelas de referência iguais entre si; `observacoes` diferentes entre real e CN.
- Perturbação: seção 7, ponto 4.
- Monitoramento: não há produção; `verificacoes_dados.json` (por etapa) guarda contagens, estatísticas de resumo, alertas e hashes; o log registra tamanhos e tempos (RNF-14).

## 10. Volumes e desempenho (estimativas; nada disso foi medido no projeto real)

| Item | Estimativa | Base |
|---|---|---|
| `observacoes` | 1.080.000 (150 d) a 1.296.000 (180 d) linhas, ~28 B/linha: **~30-36 MB** | aritmética [A] |
| `verdade_latente` | 418.500 (180 d) ou 348.750 (150 d) linhas, ~65 B/linha: **~23-27 MB** | contagem exata = 300 x 7,75 h x dias (média ponderada dos turnos); bytes [A] |
| Features (treino+val+teste) | 348.750 (150 d) a 418.500 (180 d) linhas, ~110 B: **~38-46 MB** | contagem exata; bytes [A] |
| Real + controle negativo | ~**300 MB** por semente (inclui duplicatas de 4 tabelas pequenas); **~1,5 GB** para 5 sementes (RF-31) se tudo for mantido | [A] |
| Memória da geração | Matrizes (horas x N) em float64: quatro sorteios + ~10 de trabalho = ~100-150 MB | [A] |
| Simulação por hora (4.320 passos x 300) | ~0,4 s (somente cálculo, sem E/S) | [P], protótipo em Python 3.10 |
| Escrita CSV + hash (todas as tabelas) | segundos a dezenas de segundos | [A], a medir (RA-04) |
| 01 completa (real + CN + inspeção) | bem abaixo do limite de 2 min do RNF-02, **a medir** | [A] |
| Perfil `teste.toml` (implementado na F0-02) | 60 entregadores, 30 dias, 40 jogos, `descanso_min_horas = 24`, `min_jogos_teste_erro = 3`; ~43.200 linhas de observação | [A], atende RNF-04 (< 60 s) |

**Formato/particionamento:** um CSV por tabela; features particionadas por split; sem Parquet (ADR 0001; gatilho RA-04). Consequência de `teste.toml`: algumas regras numéricas de qualidade dependem de parâmetros de configuração (`[validacao]`), nunca de constantes no código. Chaves: `n_dias_min`, `n_dias_max`, `n_jogos_min`, `n_jogos_max`, `min_jogos_teste_erro`, `min_jogos_teste_alerta` e `permitir_limites_frouxos`. Os valores dos requisitos são 150, 180, 250, 350, 30 e 50; afrouxá-los exige `permitir_limites_frouxos = true` (só perfil de teste, que não serve para avaliar resultados).

## 11. Manifesto, hashes e reprodutibilidade

`data/sintetico/01_gerar_dados.manifesto.json` (JSON, chaves ordenadas): `etapa`, `versao_esquema`, `semente`, `hash_config` (**cobre `config/padrao.toml` ou `teste.toml` e também `config/referencia.toml`**), `versoes` (Python, numpy, pandas), `entradas`, `saidas` (`caminho` relativo -> `sha256`, `linhas`), `duracao_s`. Hash SHA-256 por arquivo; **o manifesto não entra na reprodutibilidade** (tem duração). Hashes só são comparáveis no mesmo SO e ambiente (RA-03). Logs e carimbos nunca entram em CSV.

## 12. Retenção, backup, privacidade

| Tema | Decisão |
|---|---|
| Retenção | `data/`, `models/`, `reports/`, `logs/` são **regeneráveis** (código + `referencia.toml` + `padrao.toml` + semente) e ficam fora do git. Sem prazo legal: dados sintéticos. Sugestão: apagar `data/semente_*` intermediárias de multi-semente depois de gerar as tabelas de variação (RF-31) |
| Backup | **Git é suficiente para o que importa** (código, configuração, referência, ADRs, resultados publicados em `docs/`). **DVC não é necessário**: os dados são reproduzíveis em minutos e versioná-los (> 300 MB por semente) não agrega. O que se preserva para auditoria: `hash_config`, semente, manifesto e tabela de métricas (em `docs/`). Restore = clonar, instalar, rodar 01..05 |
| Privacidade (RNF-08, `seguranca-privacidade.md`) | Dados sintéticos tratados **como se fossem reais**: `entregador_id` sequencial **sem relação** com time, turno ou ordem de cadastro (etiquetas embaralhadas); sem nome, documento, localização ou contato; `time_id` é **dado pessoal no mundo real** (RK-03): fica só como metadado de segmentação, **fora das features**, e é o único campo desse tipo; rótulo "sintético" no dicionário e no README; logs sem linhas individuais (só agregados e caminhos relativos) |
| Anonimização | Id sequencial sem hash reversível; não há chave de reidentificação; combinação time x turno x fanatismo em N = 300 não identifica ninguém (dado sintético); no mundo real exigiria análise de k-anonimato, **não avaliada** aqui |
| LGPD | Orientação de engenharia, não validada juridicamente (como no documento de segurança) |
| Lista de campos permitidos | Todos os do dicionário (seção 3); `tools/ci_local.py` falha se algum CSV de `data/` tiver coluna fora do esquema |

Não há cache, dados efêmeros ou armazenamento vetorial neste projeto (ADR 0001, HLD seção 11); seções correspondentes não se aplicam. Pipeline/ETL: o encadeamento 01 -> 05 em arquivos é o único "pipeline"; reprocessar = reexecutar a etapa (idempotente por semente).

## 13. Riscos e dívida de dados

| ID | Risco / dívida | Mitigação / gatilho |
|---|---|---|
| RD-01 | **OBJ-02 no limite**: protótipo dá +0,014 a +0,035 de AUC sobre C3 em horas de jogo com os padrões (3 de 4 sementes >= 0,02); replicação independente do tech lead: +0,014 a +0,026, uma de três sementes < 0,02; com `p_corrida_continua` = 0,5 o efeito enfraquece e OBJ-02 provavelmente piora; IC pode incluir 0 | Declarar; não afrouxar limiar (U2); repetição multi-semente (RF-31) com sementes **diferentes das 1-4**; relatar o teto oráculo; gatilho: dois estágios (ADR 0002) ou mais dias/jogos por ADR |
| RD-02 | Teste com ~3.000-3.400 linhas de hora de jogo no protótipo; **amostra de fanático em jogo de alta importância no teste incerta**: minha estimativa 130-155 linhas vs. 25-57 numa replicação independente (calendário simplificado e times iguais). O alerta de >= 100 provavelmente dispara; n < 25 = RF-17(a) inconclusivo | Reportar n; regra de "inconclusivo" (seção 9); alertas; mais sementes |
| RD-03 | Plateau do efeito: a queda satura em `F x I >= 1/3` (`ganho_queda = 1,5`, `queda_max = 0,5`); `r` fica plano e RF-17(c) (`epsilon_mono = 0,01`) pode falhar por ruído do modelo | Medir `r` médio em faixas, não por ponto; revisar `epsilon_mono` só por ADR (seção 14, ponto 8) |
| RD-09 | `demanda` e `chuva` da própria hora como features (limite a declarar em RF-27) | Registrar no relatório final (RF-27) como limite; se necessário trocar pela hora anterior por ADR |
| RD-04 | Circularidade (RK-01): o gerador é simples e conhecido | Relatório de limites; C3, controle negativo |
| RD-05 | Gerador sem dias de folga, sem sazonalidade além do dia da semana, chuva independente da demanda, importância sem tabela | Dívida deliberada; revisar se o modelo parecer "bom demais" |
| RD-06 | Mudar ordem de `NOMES`, de pesos de times ou de sorteios altera todos os dados | Registrar mudança incompatível e `VERSAO_ESQUEMA`/`hash_config` |
| RD-07 | Disco: ~300 MB por semente, ~1,5 GB em 5 sementes | `gravar_verdade_latente = false` em multi-semente; limpeza |
| RD-08 | Valores [A] sem lastro externo (pesos de times, horários, fases) | São suposições declaradas de calendário fictício |

## 14. Pontos para o arquiteto/PO (decididos pelo usuário e ainda abertos)

**Decididos pelo usuário (rodada 2):**

1. **Q-04, `p_corrida_continua = 0,35` (U1, opção B).** A proteção da corrida só **remove a queda do jogo** (e a compensação positiva); não força `online`. O ADR 0002 (consequência "em corrida força `online = 1`") já foi marcado como superado pelo ADR 0014, e o valor 0,35 é congelado no ADR 0014 como parâmetro de desenho (seção 4.1).
2. **RF-30 x ADR 0008 (U4, opção A).** Teste com < 30 jogos = erro; 30-49 = alerta; >= 50 atende RF-30. Com 250 jogos em 150 dias o teste pode ter ~42-50 jogos [A].
3. **Controle negativo (U3, opção A).** Mesmas subsementes para `entregadores`, `jogos`, `contexto` (CSV idênticos) e subsemente própria só para as observações.
4. **Quinta tabela `verdade_latente`.** Extensão do "esquema das quatro tabelas" (HLD seção 11), para testar o gerador e comparar `r` com a verdade; risco de vazamento mitigado (a etapa 02 não abre o arquivo; fora da whitelist); desligável por `gravar_verdade_latente = false`.
5. **`config/referencia.toml`.** Arquivo extra para times, clássicos, fases e slots, em vez de duplicar em `padrao.toml` e `teste.toml`. Seu conteúdo entra no `hash_config`.
6. **Importância base máxima 0,85 (aceito).** A importância final chega a 1,0 somente em clássicos (seção 5.3).
8. **`epsilon_mono = 0,01` (aceito, sem mudar o valor).** No protótipo, o `r` médio de fanáticos em alta importância no controle negativo variou 0,98 a 1,02 (n pequeno e incerto, RD-02). Recomendação mantida: medir `r` médio sobre **todas** as horas de jogo do teste para RF-19 e em faixas para RF-17(c); mudar o limite só por ADR.
12. **U2 e U6.** Limiares e `ganho_queda = 1,5` mantidos, com relato da variação entre sementes e do teto oráculo (seção 5.5); compensação e pré-jogo só para quem estava no turno (regra de elegibilidade, seção 5.5, adotada no ADR 0014, item 4: hora adjacente não torna elegível).

**Ainda para o arquiteto/PO:**

7. **`demanda` e `chuva` da própria hora como feature.** RF-12 as lista; o despacho conhece a demanda corrente, mas talvez não a chuva da hora inteira. Adotei o valor da hora corrente (padrão de RF-12) e **registro como limite no relatório final** (RD-09); trocar pela hora anterior só por ADR.
9. **Horas equivalentes.** Não estão definidas em RF-08/RN-06/RN-07; definição proposta na seção 5.6.
10. **Organização multi-semente.** A estrutura `data/sintetico/...` do HLD supõe uma semente; para RF-31 proponho `[geral].raiz_dados` configurável (a orquestração de US-33 define `data/semente_<n>/`). As sementes de aceitação devem ser diferentes de 1 a 4.
11. **Colunas acrescidas ao RF-03:** `jogo_id`, `fase`, `classico` em `jogos`.

## 15. Planejamento de implementação dos dados

Ordem, dependências e critérios de aceite; **todas mapeadas a US existentes** (nenhuma US nova; D-xx são tarefas dentro delas, para o tech lead transformar em issues). Estimativa: P (até meio dia), M (1 a 2 dias).

| Tarefa | Conteúdo | US | Depende de | Critério de aceite | Est. |
|---|---|---|---|---|---|
| D-01 | `nucleo/esquema.py`: colunas, tipos, domínios, papéis (K/M/F/A/L/D), whitelist, `CODIFICACAO_SEM_JOGO`, `VERSAO_ESQUEMA`; gerador do dicionário (Markdown e CSV) | US-06 (dicionário), US-01 | US-01 | Dicionário cobre 100% das colunas; teste de whitelist = 13/7; sem colunas proibidas | M |
| D-02 | Configuração: seções `[geral]`, `[entregadores]`, `[jogos]`, `[contexto]`, `[efeito]`, `[features]`, `[validacao]`; `referencia.toml`; validadores (somas, ids, `descanso >= 2H+...`) | US-01 | US-01 | Config inválida falha com mensagem em português; `teste.toml` sobe volume reduzido; `hash_config` cobre também `config/referencia.toml` (teste: alterar a referência muda o hash) | P |
| D-03 | `entregadores/cotas.py` (maior resto) e `geracao.py` | US-02 | D-01, D-02 | RF-02: cotas +/- 1; sem time 15% +/- 1; determinismo | P |
| D-04 | `jogos/calendario.py`, `importancia.py`: mix, fases, clássicos, slots, rejeição por descanso | US-03 | D-01, D-02 | Contagem, FKs, sem sobreposição, INV-05, duração 105-120 | M |
| D-05 | `jogos/janelas.py`: matriz time x hora (`s`, `sp`, `sc`, `imp`, `ate`, `desde`) + testes numéricos independentes | US-03 (RN-11), US-30 | D-04 | Testes numéricos RN-11 e bordas de H e da janela pré | M |
| D-06 | `observacoes/contexto.py` | US-04 | D-02 | Pico > fora; chuva [0,1]; grade contínua | P |
| D-07 | `observacoes/efeito.py` e `aceite.py`: fórmulas da seção 5.5 como funções puras | US-05, US-29 | D-03, D-05, D-06 | Um teste unitário por RN, com valores conhecidos; sem o fator `corrida_continua` o resultado é diferente (RN-05) | M |
| D-08 | `observacoes/gerador.py`: laço sequencial por hora vetorizado, matrizes pré-sorteadas, `verdade_latente` | US-05, US-29 | D-07 | Queda visível em horas com efeito; INV-08 a INV-10; simulação < 2 min | M |
| D-09 | `infra/csvio.py`, `hashing.py`, manifesto; escrita determinística | US-06 | D-01, D-08 | Duas execuções: hash idêntico (RNF-01) | M |
| D-10 | Controle negativo (`escala = 0`, `controle_negativo`), cópias das tabelas de referência | US-07 | D-08, D-09 | INV-11; hashes das 4 tabelas iguais; \|dif\| < `epsilon_ruido` | P |
| D-11 | Validadores de produção e `tests/dados/` (tabela da seção 9); `verificacoes_dados.json` | US-06 (DoD), US-22 | D-09, D-10 | Todas as regras "bloqueia" implementadas; alertas no log | M |
| D-12 | Dados para a inspeção (séries por hora relativa ao jogo, por fanatismo e importância; RF-09); gráficos são do dev | US-08 | D-09 | Queda e compensação visíveis nos gráficos | (dev) |
| D-13 | `modelagem/split.py` e `split.json` (consumidor de dados) | US-28 | D-09 | RF-30 e ADR 0008 conforme seção 9 | P |
| D-14a | `modelagem/features.py` (parte 1): features de contexto e perfil (`hora`, `dia_semana`, `turno`, `demanda`, `chuva`, `fanatismo`, `taxa_aceite_hist` expansiva com `shift`), restrição às horas no turno, saída particionada e `cn_*` | US-12 | D-09, D-13 | Teste de perturbação (RNF-05) nas features de contexto e perfil; sem colunas proibidas | M |
| D-14b | `modelagem/features.py` (parte 2): features de jogo (seção 7), `neutralizar_jogo` e `CODIFICACAO_SEM_JOGO` | US-30 | D-05, D-14a | Mesmo teste de perturbação; `neutralizar_jogo` idempotente e r = 1 exato sem jogo em H (comparação com `equal_nan`); C3 = modelo menos jogo; bordas de H | M |
| D-15 | Colunas de apoio a C1/C2 (`taxa_aceite_hist`, `hora_com_jogo`) e estimação de C2 só no treino | US-09, US-10 | D-14 | Valor de C1 em t não muda com dados >= t | P |
| D-16 | Verificação final de dados do pipeline completo em volume real (alertas dentro das faixas, tamanhos, tempo) | US-22 | D-11 a D-15 | Tempo e volumes registrados no log; relatório de variação em sementes (apoio a US-33) | P |
| D-17 | Relato (não critério), **função chamada só em 04** para a semente principal (HLD seção 11): calcula o **teto oráculo** (ΔAUC de `p_aceitou` sobre `p_aceitou_sem_jogo` em horas de jogo do teste, a partir de `verdade_latente`) e a razão `r` verdadeira por faixa de fanatismo e importância. O **ADR 0014 já está escrito e aceito**: a tarefa congela `ganho_queda`, `p_corrida_continua`, `n_min_*` e a semente principal em `config/padrao.toml` antes da avaliação real | US-05 (DoR), US-23 | D-08, D-09 | Valores congelados em config e ADR 0014 **antes** da avaliação real; 02 e 03 nunca abrem `verdade_latente` (teste); sementes usadas nesta função diferentes de 1 a 4 | P |

Fase em que cada tarefa entra: ver `plano-de-acao.md` (D-13, D-14a, D-14b e D-15 são da F2, porque C1 e C2 dependem de `taxa_aceite_hist` e `hora_com_jogo`; D-17 é dividida entre a congelagem de config na F0 e a função de 04 na F3).

Caminho crítico: D-01/D-02 -> D-03..D-06 -> D-07 -> D-08 -> D-09 -> D-10/D-11 -> D-13 -> D-14a -> D-14b. **Q-04 está decidida pelo usuário (U1)**; US-05, US-29 e US-19 podem ser marcadas como Ready, com o ADR 0014 (D-17) como pré-requisito da avaliação real. Riscos principais: D-04 (rejeição pode ficar lenta se a restrição de descanso for apertada com muitos jogos: medir), D-08 (RN-05 sequencial), D-14a (vazamento por `shift`/`cumsum`).

## 16. Evidência do protótipo (descartável, não é código do projeto)

Feito para escolher parâmetros de desenho do gerador e medir a viabilidade (**sintonia reconhecida:** os parâmetros foram escolhidos olhando o ΔAUC do modelo no teste do próprio protótipo, que não é validação); Python 3.10, numpy 2.1, pandas 2.2, scikit-learn 1.6.1 (o projeto usa >= 3.12 e versões a fixar), em área temporária, fora do repositório. Implementa as fórmulas da seção 5 (versão simplificada do calendário) e treina `HistGradientBoostingClassifier` (150 iterações, taxa 0,08, `random_state` fixo) com o mesmo conjunto de features da seção 7, split 108/36/36 dias, sementes 1 a 4. Todos os números abaixo são [P] e **não substituem a verificação no projeto real**.

| Quantidade (180 dias, 300 entregadores) | Valor |
|---|---|
| Linhas de observação / dentro do turno | 1.296.000 / 418.500 pelas cotas de turno (o protótipo sorteou turnos e deu ~413.000-414.000); 150 dias: 348.750 |
| `aceitou` médio dentro do turno | ~0,64 |
| Horas de jogo dentro do turno (todo o período) / no teste | ~15.000 / ~3.000-3.400 |
| Fanático (>= 0,7) em jogo de importância >= 0,7 no teste | ~130-155 linhas no protótipo; **25-57 numa replicação independente** (calendário simplificado e times iguais): estimativa **incerta** (RD-02) |
| Share de linhas "em corrida" (`aceitou(t-1)=1`) dentro do turno | ~56% |

| Variante (ganho = `ganho_queda`; pcont = `p_corrida_continua`) | Delta AUC (modelo - C3) em horas de jogo no teste, por semente | r médio do modelo, fanático em alta importância |
|---|---|---|
| Literal (pcont 1,0), ganho 0,75 | -0,006; -0,001; +0,002 | 0,86 a 0,94 |
| Literal (pcont 1,0), ganho 2,0 | +0,006; +0,003; +0,012; +0,005 | 0,83 a 0,89 |
| pcont 0,35, ganho 0,75 | +0,006; -0,001; +0,014 | 0,77 a 0,84 |
| pcont 0,35, ganho 1,0 | +0,013; +0,006; +0,018 | 0,72 a 0,78 |
| **pcont 0,35, ganho 1,5 (padrão decidido)** | **+0,027; +0,014; +0,035; +0,030** (sementes 1-4); replicação independente do tech lead: **+0,014 a +0,026, uma de três sementes < 0,02** | 0,72 a 0,77 |
| pcont 0,35, ganho 2,0 | +0,033; +0,016; +0,039; +0,037 | 0,71 a 0,78 |
| **Controle negativo** (efeito = 0), pcont 0,35, ganho 1,5 | -0,005; -0,003; -0,002 | 0,98 a 1,02 |

Leitura: (i) com a proteção literal o ganho do jogo sobre C3 é praticamente nulo, mesmo com ganho alto (dilui por ~56% de linhas imunes); (ii) o padrão decidido fica na faixa do critério de OBJ-02 (+0,02), com **variação grande entre sementes** (RA-01 confirmado como relevante) e, na replicação independente, uma de três sementes abaixo de 0,02; com `p_corrida_continua = 0,5` (mais próximo da duração real das corridas) o efeito enfraquece e OBJ-02 provavelmente piora (não medido); (iii) o controle negativo comporta-se como esperado (ganho ~0, r ~1) mas o ruído de `r` em subgrupos pequenos é comparável ao `epsilon_mono` (ponto 8). Não sintonizei nada contra o conjunto de teste do projeto real (ainda inexistente). `ganho_queda = 1,5` foi o menor valor "redondo" que tornou o efeito detectável no protótipo. **Sementes 1 a 4 foram usadas aqui e não podem ser sementes de aceitação.**

## 17. Limites do que foi verificado

- **Verificado executando:** apenas o protótipo da seção 16 (ordem de grandeza de volumes, fração dentro do turno, tempo de simulação, ganho de AUC e `r` por variante). Não houve nenhum código do projeto, nenhum CSV real, nenhuma medida de E/S ou de tempo de pipeline.
- **Não verificado:** comportamento do `HistGradientBoostingClassifier` com `turno` categórico e NaN nas versões fixadas (scikit-learn 1.10 no HLD; o protótipo usou 1.6.1 e tratou `turno` como numérico); desempenho com Python 3.12 e pandas fixado; tamanho real dos arquivos; ganho de AUC no projeto real (os números do protótipo têm só 3-4 sementes e um calendário simplificado, sem fases, clássicos e janelas completos); estabilidade das faixas de alerta da seção 9 (derivadas de aritmética e do protótipo, a recalibrar após as primeiras execuções reais); licenciamento e uso de nomes de clubes como rótulos (não validado juridicamente); LGPD (orientação de engenharia).
- **Premissas [A]:** todos os parâmetros numéricos do gerador (turnos, pesos, horários, fases, `p_corrida_continua`, `ganho_queda`, ruído, coeficientes de demanda e chuva, prior da taxa histórica) são escolhas minhas para um mundo fictício, sem lastro em dados reais; devem ficar na configuração e só mudar por ADR depois da primeira avaliação.
- O "ganho oráculo" não foi calculado para o gerador final (só o ΔAUC do modelo no protótipo); o teto oráculo da seção 5.5 será calculado em D-17.
- Nenhum documento aprovado foi alterado; decisões e pontos abertos estão na seção 14.
