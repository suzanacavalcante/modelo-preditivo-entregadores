# Roadmap

Fonte: [`docs/plano-de-acao.md`](docs/plano-de-acao.md) (seções 2 a 6). Estado atual: **planejamento concluído; F0-01 concluída ([PR #43](https://github.com/suzanacavalcante/modelo-preditivo-entregadores/pull/43) mergeado); F0-02 concluída ([PR #44](https://github.com/suzanacavalcante/modelo-preditivo-entregadores/pull/44) mergeado); F0-03 em revisão ([PR #45](https://github.com/suzanacavalcante/modelo-preditivo-entregadores/pull/45)); demais issues não iniciadas**. Esforço estimado do MVP: 43,5 dias úteis em 41 issues (P = 0,5 dia, M = 1,5 dia), para um prazo-alvo de 3 meses; ordem de corte na seção 6 do plano.

## Fases e milestones

| Fase | Milestone | Entrega | Issues | Esforço |
|---|---|---|---|---|
| F0 | F0 Alicerce | Esqueleto instalável, configuração validada, sementes, logs, comando único de qualidade e CI; parâmetros do ADR 0014 e semente principal congelados | F0-01 a F0-05 | 4,5 d |
| F1 | F1 Dados sintéticos | Gerador `01_gerar_dados`, controle negativo, validadores, dicionário, manifesto e gráficos de inspeção | F1-01 a F1-12 | 15 d |
| F2 | F2 Split, features e baselines | Split por data, features sem vazamento, C1 e C2 avaliados no teste | F2-01 a F2-07 | 7,5 d |
| F3 | F3 Modelo e avaliação | Modelo e C3, métricas comparativas, calibração, direção do efeito, controle negativo, teto oráculo, multi-semente | F3-01 a F3-09 | 9,5 d |
| F4 | F4 Fator de propensão | `fator_em_lote`, regras de neutralidade, indicador `em_corrida`, script 05 | F4-01 a F4-04 | 3 d |
| F5 | F5 Fechamento | Execução limpa documentada, relatório final com limites e circularidade, nota de privacidade, ADRs consolidados | F5-01 a F5-04 | 4 d |
| Depois | Depois (EP-08) | API de consulta (fora do MVP; só rastreio) | BKL-01 | n/a |

## Checklist por fase

Marque ao fechar cada fase (e rode `pip-audit` manualmente, registrando o resultado no PR de fechamento).

- [ ] **F0 Alicerce**: clone limpo instala e passa em `python tools/ci_local.py`; CI verde; configuração inválida falha em português; parâmetros e semente (2026; adicionais 2027 a 2030) congelados antes de qualquer execução real
- [ ] **F1 Dados sintéticos**: duas execuções com a mesma semente dão hash idêntico; dicionário cobre 100% das colunas; regras "bloqueia" de `dados.md` passam; geração em até 2 min; controle negativo e gráficos conferidos
- [ ] **F2 Split, features e baselines**: `split.json` coerente; testes anti-vazamento passam; `neutralizar_jogo` dá r = 1 sem jogo; tabela de C1 e C2 com ICs
- [ ] **F3 Modelo e avaliação**: tabela comparativa, calibração, direção do efeito, controle negativo, teto oráculo, segmentos e k de n sementes reportados em `verificacoes.json`
- [ ] **F4 Fator de propensão**: fator em [0,3; 1] em 100% das chamadas de teste; um teste por cenário de neutralidade; script 05 gera `fator_<momento>.csv`
- [ ] **F5 Fechamento**: README reproduz 01 a 05 em máquina limpa; relatório final; nota de privacidade; ADRs consolidados

## Definition of Ready

Uma issue só entra em andamento se:

1. Requisitos referenciados e critérios de aceite verificáveis.
2. Dependências resolvidas ou planejadas.
3. Estimativa P ou M (G deve ser quebrada).
4. Dados e parâmetros de configuração definidos.
5. Sem dúvida aberta bloqueante; parâmetros `p_corrida_continua` e semente principal congelados (F0-05) antes de qualquer execução real.

## Definition of Done

Uma issue só fecha se:

1. Critérios de aceite atendidos e demonstráveis.
2. Testes escritos e passando; cobertura >= 80% nos módulos alterados.
3. Comando único passa localmente e na CI.
4. Testes anti-vazamento passam quando toca treino ou features.
5. Reprodutível: semente e configuração registradas.
6. Documentação atualizada (README, dicionário, ADR quando houver decisão).
7. Nenhum dado pessoal real no repositório.
8. Revisada e integrada à branch principal (o merge é do usuário).
9. Limiar ou ε só alterados por ADR com justificativa.

## Ordem de corte (se o prazo apertar)

1. F4-04 (motivo do fator). 2. F4-03 (meta de 5 s). 3. F3-08 e F3-09 (segmentos e multi-semente). 4. Simplificar regras de pré-jogo e compensação (só por ADR). 5. Reduzir turnos e campeonatos (só por ADR). Não cortar: F1-10, F3-05 e F5-03.
