# Segurança e privacidade (threat model resumido)

Versão 0.1 | Requisitos: RF-28, RNF-08, RNF-12, RK-03, RK-04, RK-05 | Aviso: não sou jurista; as referências à LGPD são orientação de engenharia e **não foram validadas juridicamente**.

## 1. Superfície e fronteiras de confiança

Sistema local, sem rede, sem serviço, sem login, sem segredos. Entradas: arquivos TOML de configuração, CSV e JSON gerados localmente, artefato `joblib`. Fronteiras: (1) internet -> instalação de pacotes (PyPI); (2) repositório público -> máquina do revisor (código e arquivos baixados); (3) arquivos em disco -> processo Python (especialmente o `joblib`, que é pickle).

## 2. Privacidade e LGPD

| Tema | Análise | Controle |
|---|---|---|
| Time do coração como dado pessoal | No mundo real, a preferência por time vinculada a um entregador identificado é dado pessoal (LGPD art. 5, I). Não está na lista de dado sensível (art. 5, II), mas combinada com comportamento (disponibilidade, aceite) forma perfil | Neste estudo os dados são sintéticos, mas **tratados como se fossem reais**: ids anônimos sequenciais, só campos do dicionário, rótulo "sintético" nos CSV e docs, nenhum nome, documento, localização ou contato (RNF-08) |
| Minimização e finalidade | Coletar só o necessário para o fim declarado (princípios art. 6, I a III) | Esquema fechado em `nucleo/esquema.py`; checagem automática de colunas permitidas no `ci_local.py` (inclui as colunas de `verdade_latente.csv`, arquivo opcional, sintético e sem dado pessoal) |
| Decisão automatizada sobre renda | O fator reduz corridas a quem torce por time em jogo: afeta renda. No mundo real caberia transparência e direito de revisão (art. 20) e base legal analisada (art. 7); consentimento em relação de dependência econômica é frágil | Fora do MVP; registrado como condição para qualquer uso real; relatório final (RF-27) diz isso |
| Uso discriminatório ou punitivo (RK-04) | Penalizar quem tem preferência pessoal pode ser visto como discriminação; efeito desigual por time | Piso do fator (inicial 0,3), aplicar só a quem está no turno e não encerrou expediente (RN-12, RN-13), fator só **prioriza** ofertas, nunca bloqueia nem pune; análise por segmento (RF-18) inclui grupos de time |
| Reidentificação | Dados sintéticos não identificam ninguém; times reais são rótulos | Calendário e resultados fictícios (PR-05); sem dados de empresa real; sem afirmação sobre prática de qualquer empresa |

## 3. STRIDE resumido (aplicável)

| Ameaça | Cenário | Controle / risco aceito |
|---|---|---|
| Tampering | Artefato `joblib` adulterado executa código ao carregar | Carregar só artefatos gerados localmente; conferir SHA-256 do manifesto antes de `joblib.load` (protege contra corrupção ou arquivo antigo, **não** contra um atacante que altere artefato e manifesto juntos); documentar no README; **risco aceito** para uso local |
| Tampering | CSV ou config alterados alteram resultados sem aviso | Manifestos com hashes; teste de reprodutibilidade |
| Information disclosure | Dados ou logs com dado pessoal real no repositório público | `.gitignore` para `data/`, `models/`, `logs/`, `.env`; checagem de privacidade na CI; revisão no DoD (item 7) |
| Elevation / execução | Dependência maliciosa (supply chain) | Seção 4 |
| Repúdio, DoS, spoofing | Sem serviço, sem usuários | Não aplicável no MVP; reavaliar em EP-08 (API) com OWASP Top 10 (autenticação, validação de entrada, limites) |

## 4. Supply chain das dependências

- Poucas dependências, só código aberto (RNF-12); novas exigem justificativa em ADR.
- Versões fixadas em `requirements.txt` (ADR 0010; sem hashes, risco aceito); atenção a *typosquatting* ao adicionar pacotes (conferir nome e página no PyPI).
- `pip-audit` **manual** antes de fechar cada fase; sem Dependabot nem job de auditoria na CI (decisão de simplicidade).
- GitHub Actions oficiais por tag (tag móvel é risco aceito), `permissions: contents: read`, sem `pull_request_target`; não há segredos para vazar.
- Nunca `curl | sh` nem instalar de URL arbitrária na documentação.

## 5. Segredos e repositório público

Não há segredo previsto. Mesmo assim: `.gitignore` para `.env`, chaves e `data/`; *secret scanning* do GitHub (a confirmar nas configurações do repositório; não assumir que está ativo); revisar o histórico antes de tornar público; nada de caminhos pessoais ou nome de usuário nos logs e manifestos (usar caminhos relativos).

## 6. Riscos aceitos

Pickle em artefato local (RA-05); dado sintético usado como se fosse real (efeito pedagógico); ausência de avaliação jurídica; ausência de autenticação (não há serviço). Reabrir tudo isso ao iniciar EP-08 ou ao pensar em dados reais.
