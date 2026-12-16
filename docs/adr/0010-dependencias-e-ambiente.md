# ADR 0010: Gerenciamento de dependências e ambiente

Status: Aceito (aprovado pelo usuário no planejamento) | Requisitos: RNF-01, RNF-10, RNF-12, RNF-08, OBJ-06, riscos de supply chain

## Contexto
Versões devem ser fixadas (RNF-01, RNF-10), tudo gratuito (RNF-12), repositório público, projeto individual. O desenvolvimento é em Windows; a CI roda em Ubuntu.

## Alternativas
1. **venv + pip + `pyproject.toml` + `requirements.txt` com `==`** (escolhida).
2. pip-tools com lock e hashes: mais rigor de supply chain, mas lock por plataforma e passo manual; excessivo para um estudo individual (rejeitado agora).
3. Poetry ou uv: ferramenta extra; uv pode ser adotado depois sem mudar o `pyproject.toml`.
4. conda: pesado, fora da stack. Docker: sem serviços a isolar.

## Decisão
- `pyproject.toml`: dependências de execução (pandas, numpy, scikit-learn, matplotlib; joblib vem com scikit-learn) com faixas, e extra `dev` (pytest, pytest-cov, ruff, mypy, pandas-stubs, import-linter, pip-audit).
- `requirements.txt`: versões `==` **do ambiente validado** (gerado por `pip freeze` após a suíte passar), instalado no README com `pip install -r requirements.txt` e `pip install -e .[dev]`.
- Auditoria: `pip-audit` **manual** antes de fechar cada fase; sem job de CI nem Dependabot.
- Novas dependências de execução exigem justificativa neste ADR. Sem `hypothesis`: testes de propriedade com `pytest.mark.parametrize` e sementes fixas.
- Python: ADR 0004. Ambiente `.venv` fora do Git.

## Consequências
Positivas: instalação simples, poucas ferramentas, reprodutível no ambiente validado.
Negativas: sem hashes: não protege contra pacote adulterado no índice (mitigado por poucas dependências, `pip-audit` manual e conferência de nomes); dependências transitivas fixadas só no `freeze` (pode divergir entre Windows e Ubuntu: diferenças nas wheels são um risco aceito, ver RA-03); atualização é manual. Gatilho de revisão: publicar como pacote, EP-08, ou incidente de dependência.

## Nota de implementação (F0-01, PR #43)
`requirements.txt` contém **só as dependências de execução** (e as transitivas), com `==`, geradas por `pip freeze` em venv limpo (Python 3.12.10, Windows) sem as ferramentas de desenvolvimento, que vêm do extra `dev` (`pip install -e .[dev]`) e ficam com faixas. `tests/unit/test_empacotamento.py` confere que o `requirements.txt` só tem versões exatas (`==`) e que cobre as dependências de execução do `pyproject.toml`; ele não confere a consistência das versões fixadas com as faixas.
