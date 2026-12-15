# ADR 0009: Biblioteca testável com scripts finos (monólito modular)

Status: Aceito (aprovado pelo usuário no planejamento) | Requisitos: RF-26, RNF-03, RNF-04, RNF-11, RF-25 (futuro), US-01, US-22

## Contexto
RF-26 pede cinco scripts numerados. RNF-03/04 pedem cobertura >= 80%, testes unitários e integração. Nomes de script iniciados por dígito não são importáveis.

## Alternativas
1. **Biblioteca `propensao` (layout `src/`) + scripts finos** (escolhida).
2. Scripts autônomos com a lógica dentro: difícil testar e duplica código (sobreposição de jogo usada em dois lugares).
3. Microsserviços ou pacote por contexto instalável separadamente: sem requisito que exija.
4. Notebooks: pouco testáveis, resultados não reproduzíveis por padrão.

## Decisão
- `src/propensao/` com subpacotes por contexto (entregadores, jogos, observacoes, modelagem, fator), `nucleo` (tempo, aleatoriedade, erros e `esquema.py`, o contrato de dados que modelagem e gerador conformam), `infra` (I/O) e `pipeline` (casos de uso `etapa_NN.executar(config)`); estrutura em `hld.md`, seção 3.
- Scripts em `scripts/NN_nome.py`: `argparse`, carregar config, chamar `executar`, devolver código de saída; sem regra de negócio, ~30 linhas.
- Regra de dependência (import-linter): scripts -> pipeline -> domínio -> núcleo; `infra` nunca importada pelo domínio; `modelagem` e `fator` não importam o pacote `observacoes` inteiro (contrato curto); o anti-vazamento real é por dado (whitelist de features no esquema, testes de perturbação) e a modelagem nunca recebe `[efeito]` da configuração.
- Domínio: funções puras sobre DataFrames/arrays, aleatoriedade injetada.
- Sem classes de serviço, sem injeção de dependência, sem repositórios; dataclasses imutáveis para configuração e resultados.

## Consequências
Positivas: tudo testável sem subprocessos; base reutilizável para API futura (EP-08); contratos entre contextos verificáveis.
Negativas: mais arquivos e uma camada `pipeline` que parece "cerimônia" para um estudo; instalação editável (`pip install -e .`) necessária; fronteiras dependem da manutenção das regras do import-linter.

## Nota de implementação (F0-01, PR #43)
- A assinatura de `executar` é **provisória**: no esqueleto é `executar(caminho_config: Path, semente: int | None = None) -> int` e levanta `NotImplementedError`; o script traduz isso em mensagem e código de saída 2. Quando a F0-02 criar o validador de configuração, a assinatura passa a receber a configuração validada, como acima, sem novo ADR.
- `--semente` é validada em `propensao.pipeline.argumentos.semente_valida`: só dígitos ASCII, de 0 a 2**32 - 1 (limite de 32 bits aceito por `random_state` do scikit-learn e `numpy.random.RandomState`; a semente-mãe do ADR 0012 alimenta `SeedSequence`, que aceita qualquer inteiro não negativo, então o teto é uma escolha conservadora); sinal, espaços, `_` e dígitos Unicode são rejeitados.
