"""O pyproject.toml e o requirements.txt cumprem a tarefa 2 e 3 da F0-01 (ADR 0010)."""

import re
import tomllib
from typing import Any

from tests.conftest import RAIZ


def _nomes(itens: list[str]) -> set[str]:
    return {re.split(r"[<>=!~\[ ]", item, maxsplit=1)[0].lower() for item in itens}


def _pyproject() -> dict[str, Any]:
    with (RAIZ / "pyproject.toml").open("rb") as arquivo:
        return tomllib.load(arquivo)


def test_requires_python() -> None:
    assert _pyproject()["project"]["requires-python"] == ">=3.12"


def test_dependencias_de_execucao() -> None:
    assert _nomes(_pyproject()["project"]["dependencies"]) == {"pandas", "numpy", "scikit-learn", "matplotlib"}


def test_extra_dev() -> None:
    dev = _pyproject()["project"]["optional-dependencies"]["dev"]
    esperado = {"pytest", "pytest-cov", "ruff", "mypy", "pandas-stubs", "import-linter", "pip-audit"}
    assert _nomes(dev) == esperado


def test_requirements_so_com_versao_exata() -> None:
    linhas = (RAIZ / "requirements.txt").read_text(encoding="utf-8").splitlines()
    itens = [linha for linha in linhas if linha.strip() and not linha.startswith("#")]
    assert itens
    for item in itens:
        assert re.fullmatch(r"[A-Za-z0-9_.\-]+==[0-9][^\s=]*", item), item


def test_requirements_cobre_dependencias_de_execucao() -> None:
    linhas = (RAIZ / "requirements.txt").read_text(encoding="utf-8").splitlines()
    fixados = _nomes([linha for linha in linhas if linha.strip() and not linha.startswith("#")])
    assert _nomes(_pyproject()["project"]["dependencies"]) <= fixados
