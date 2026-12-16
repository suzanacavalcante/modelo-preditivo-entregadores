# ADR 0012: Estrutura de configuração, sementes e logs

Status: Aceito (aprovado pelo usuário no planejamento) | Requisitos: RF-06, RF-02, RNF-01, RNF-11, RNF-14, US-01, Q-05 (ε e limiares)

## Contexto
Todos os parâmetros (volumes, pesos, queda máxima, ε, piso, bins, limiares) devem estar em arquivo; cada script registra semente, tamanhos, tempo e saídas.

## Alternativas
- Formato: **TOML** (`tomllib` padrão, comentários) vs. YAML (PyYAML extra), JSON (sem comentários), módulo Python (executa código), pydantic/hydra (excessivo).
- Semente: uma por componente no arquivo (verboso, fácil errar) vs. **uma semente-mãe com `SeedSequence.spawn` por chave nomeada** vs. semente global (`np.random.seed`, acoplamento).
- Logs: **`logging` padrão** vs. loguru/structlog (dependência sem requisito).

## Decisão
- `config/padrao.toml` + `config/teste.toml` (volumes reduzidos); carregados para dataclasses `frozen` com validação (domínios, pesos, soma de cotas). A modelagem recebe só `config.modelo`, `config.avaliacao`, `config.fator` e `config.features`, nunca `[efeito]`. Config não altera código: mudar limiar de ε ou piso exige ADR (DoD 9) e commit do TOML.
- Parâmetros sensíveis ao experimento ficam em seções nomeadas (`[efeito]`, `[avaliacao]`, `[fator]`), sem números mágicos no código.
- Semente-mãe em `[geral]`, sobrescrita por `--semente`; subsementes via `SeedSequence(semente).spawn(len(NOMES))`, com `NOMES` uma **lista fixa e ordenada** (entregadores, jogos, contexto, observacoes, controle_negativo, bootstrap, modelo) e a subsemente de cada componente obtida pelo índice do nome. `spawn` é posicional: **a ordem da lista não pode mudar**, e novos componentes entram só no fim; mudar a ordem altera todos os dados. Funções recebem `numpy.random.Generator`; nunca usam estado global.
- Dados e controle negativo compartilham **as mesmas tabelas de referência** (entregadores, jogos, contexto; mesmos hashes, decisão U3); a subsemente `controle_negativo` vale **só para o sorteio das observações**, para o controle não ser uma cópia do original com o efeito removido. Configuração nova: `[geral].raiz_dados`, `config/referencia.toml` (tabelas de referência) e `[geral].gravar_verdade_latente` (falso nas execuções multi-semente).
- Logs: português, `chave=valor`, console + `logs/etapa_NN_<carimbo>.log`; obrigatório: semente, hash da config, tamanhos, duração, caminhos de saída. Sem dados individuais nos logs. Manifesto JSON por etapa com SHA-256 e versões.
- Sem variáveis de ambiente de configuração (não há segredos nem ambientes).

## Consequências
Positivas: reprodutível, rastreável, revisável em diff; um componente pode mudar sem alterar os demais.
Negativas: validação de config é código próprio a manter; `SeedSequence` torna a ligação "semente -> número" menos óbvia para leigos; mudar a ordem/nome das subsementes muda todos os dados (documentar como mudança incompatível).

## Nota de implementação (F0-02, PR #44)
- `hash_config` é o SHA-256 dos SHA-256 do arquivo principal e do `referencia.toml`, ignorando BOM e CRLF; comentários contam. A semente de `--semente` não entra no hash.
- `nucleo/aleatorio.py` cria um `Generator` PCG64 explícito por nome de `NOMES`.
- Os limites dos requisitos ficam em `[validacao]` e só são afrouxáveis com `permitir_limites_frouxos = true` (perfil de teste); sem a chave é `ErroConfig`.

## Nota de implementação (F0-03)
- `infra/logs.py`: uma linha por registro, `momento= nivel= origem=` seguidos de `evento=` e pares, ou de `mensagem="..."`. Os níveis são os do `logging` (`WARNING`, `ERROR`). Console é o stderr, com o mesmo texto do arquivo.
- `rodar_etapa` liga o log antes de carregar a configuração (o aviso de limites frouxos entra no arquivo) e registra `inicio` (config, semente, hash) e `fim` (código, `duracao_s`). Tamanhos e caminhos de saída são registrados por cada etapa com `registrar_tabela` e `registrar_saida`. Erros de argumento (`argparse`) e `--help` não criam log.
- Caminhos (`infra/saneamento.py`): o que está sob a pasta de execução (onde também fica `logs/`) fica relativo; o que está sob a pasta da `--config` vira `<externo>/...`; qualquer outro caminho absoluto em texto apaga o restante daquele texto (`<caminho externo>`): perder prosa é aceitável, vazar um nome não é. Objetos `Path` viram relativos ou `<externo>/nome`; mensagens novas que precisem do nome do arquivo passam um `Path` em `registrar`. Vale para mensagens, `evento`, valores e pilha de registros de `propensao`; não cobre bibliotecas de terceiros nem `print`. "Aquele texto" é a mensagem ou o valor em que o caminho aparece: os demais pares `chave=valor` da linha permanecem.
- Limites conhecidos, fixados em `tests/unit/test_saneamento.py`: passam inteiros caminhos relativos com nomes de pasta, caminhos colados após `.` ou `-`, caminhos sem letra de disco com uma só parte (`/dia`) e caminhos sem letra de disco cuja primeira pasta tem espaço (`/minha pasta/a.csv`). Além disso (sem teste próprio), neste último caso as pastas seguintes em geral também passam, e escapes de regex como `\d+\s` são lidos como caminho.
- `--config` relativa que contém `..` é tornada absoluta antes de ligar o log e aparece como `<externo>/...`, mesmo quando aponta para dentro da pasta de execução.
- Dado individual: `registrar` só aceita valores simples e recusa as colunas por entregador, observação e verdade latente (`CAMPOS_INDIVIDUAIS`, sem diferenciar caixa) e variações do identificador. Agregados (`fanatismo_medio`, `entregadores`) são aceitos. Não é inspecionado o conteúdo de texto, inclusive um `str(dict)` passado como valor ou em `log.info`: distinguir linha de dados de prosa exigiria adivinhar, e a regra fica para a revisão de cada etapa.
- Exceção inesperada: vão os tipos (e os da cadeia de causas), a pilha e, para `OSError`, `errno` e o arquivo. A mensagem não vai, pois pode trazer linhas de dados. Ctrl+C e `sys.exit` dentro da etapa também registram `fim` (130 para Ctrl+C).
- Se o arquivo não puder ser criado ou escrito, a etapa segue no console, com um `WARNING`, e mantém o seu código de saída. O nome tem o carimbo até o segundo e ganha sufixo `_2`, `_3`... em vez de sobrescrever.
- Caracteres de controle são escapados; chaves reservadas (`nivel`, `evento` etc.) são recusadas em `registrar`.
- Carimbos existem só nos logs, que ficam fora do git, dos manifestos e de qualquer arquivo com hash conferido (RNF-01).
