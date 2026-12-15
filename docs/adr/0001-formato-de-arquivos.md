# ADR 0001: Formato de arquivos

Status: Aceito (aprovado pelo usuário no planejamento) | Resolve: Q-02 | Requisitos: RF-06, RF-07, RNF-01, RNF-08, RNF-10, OBJ-01

## Contexto
RNF-01 exige hash idêntico dos CSV com mesma semente e ambiente; RF-07 exige CSV com dicionário. É preciso também decidir o formato de intermediários (features), metadados e artefato do modelo.

## Alternativas
1. **CSV para tabelas, JSON para metadados, joblib para modelo** (escolhida).
2. Parquet para tudo exceto os CSV de RF-07: mais rápido e tipado, mas exige `pyarrow` (dependência grande, mais superfície de supply chain), e o hash de Parquet não é estável entre versões da biblioteca.
3. SQLite: consulta fácil, mas fora do requisito, hash do arquivo instável e mais complexidade.
4. Modelo em formato seguro (skops/ONNX): mais seguro que pickle, porém dependência extra e conversões; excessivo para estudo local.

## Decisão
- Tabelas (dados, features, métricas): **CSV** UTF-8, sem BOM, separador `,`, decimal `.`, fim de linha `\n` (escrita com `newline=""`), ordem de colunas fixa, linhas ordenadas por chave, datas ISO sem fuso, floats arredondados na origem (casas fixas) para o ida e volta ser exato. Hash SHA-256 por arquivo gravado no manifesto.
- Metadados, manifestos, split, config de C2: **JSON** (chaves ordenadas, indentado).
- Modelos: **joblib** (`.joblib`), carregados só após conferir o SHA-256 do manifesto (protege contra corrupção ou arquivo antigo, **não** contra um atacante que também altere o manifesto).
- Gráficos: PNG. Dicionário: gerado de `nucleo/esquema.py` (Markdown e CSV).
- Fonte única de colunas, tipos, domínios e whitelist de features: `nucleo/esquema.py` (no núcleo, para que modelagem e gerador o conformem sem o domínio importar `infra`); arquivos lidos com `dtype` explícito.

## Consequências
Positivas: hash simples e auditável; legível; zero dependência extra; portátil (RNF-10).
Negativas: CSV é maior e mais lento (features com ~10^5 a 10^6 linhas; estimativa a medir, risco RA-04); sem tipos no arquivo (mitigado por `dtype` explícito); pickle do joblib é perigoso com arquivo não confiável (risco RA-05); hash idêntico garantido só no mesmo ambiente, não entre SO.
Gatilho de revisão: se RNF-02 for violado por I/O, adotar Parquet só nos intermediários, por novo ADR.
