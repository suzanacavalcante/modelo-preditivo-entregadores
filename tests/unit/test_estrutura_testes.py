"""A estrutura de testes por categoria existe (RNF-04)."""

import pytest

from tests.conftest import RAIZ

CATEGORIAS = ["unit", "dados", "modelo", "antivazamento", "reprodutibilidade", "integracao", "aceitacao"]


@pytest.mark.parametrize("categoria", CATEGORIAS)
def test_categoria_existe(categoria: str) -> None:
    assert (RAIZ / "tests" / categoria).is_dir()
