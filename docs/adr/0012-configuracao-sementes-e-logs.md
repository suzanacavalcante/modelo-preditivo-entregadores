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
