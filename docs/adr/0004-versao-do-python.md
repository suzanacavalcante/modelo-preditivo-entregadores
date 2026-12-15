# ADR 0004: Versão mínima do Python

Status: Aceito (confirmado pelo usuário) | Resolve: Q-10 | Requisitos: RNF-10, RNF-12, restrição de stack (visão seção 6)

## Contexto
O usuário aprovou "Python 3.10 ou superior". Verificado em 2026-12-15 (devguide.python.org): 3.10 está em fim de vida desde 2026-10-01; 3.11 recebe só segurança até 2027-10; 3.12 até 2028-10; 3.13 até 2029-10. Também verificado (pypi.org/project/scikit-learn, 2026-12): scikit-learn 1.10.0 exige Python >= 3.12. `tomllib` (leitura de TOML) só existe na biblioteca padrão a partir de 3.11.

## Alternativas
1. **`>=3.12`, desenvolvimento e CI em 3.12** (escolhida): um único conjunto de versões fixadas, versões atuais de scikit-learn/pandas/numpy, suporte até 2028-10 (cobre o projeto), `tomllib` padrão.
2. `>=3.11`: acomoda mais máquinas, mas as versões fixadas precisariam valer em 3.11 e 3.12 (resolução diferente; scikit-learn mais antigo em 3.11; versões que não pude verificar) ou uma matriz de CI maior.
3. `>=3.10` (aprovado antes): sem suporte de segurança, exige dependência extra (`tomli`), trava em versões antigas das bibliotecas, ainda mais matriz de testes.

## Decisão
`requires-python = ">=3.12"`. "3.12 ou superior" continua dentro de "3.10 ou superior", mas **estreita** o que o usuário aprovou; o usuário confirmou. CI em 3.12; testar 3.13 é opcional.

## Consequências
Positivas: um ambiente, um conjunto de versões, menos matriz; sem pacotes de compatibilidade.
Negativas: quem tem só 3.10 ou 3.11 precisa instalar 3.12 (instalação paralela, gratuita); revisor em máquina antiga tem atrito. Revisão: ao sair de suporte (2028-10) ou se o usuário exigir 3.11.
