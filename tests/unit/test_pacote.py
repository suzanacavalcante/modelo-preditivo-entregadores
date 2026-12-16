"""Esqueleto do pacote: importação e subpacotes (F0-01)."""

import importlib

import pytest

import propensao
from propensao.config import carregar_config
from tests.conftest import RAIZ

SUBPACOTES = ["nucleo", "entregadores", "jogos", "observacoes", "modelagem", "fator", "infra", "pipeline"]


def test_importa_pacote() -> None:
    assert propensao.__version__


@pytest.mark.parametrize("nome", SUBPACOTES)
def test_importa_subpacote(nome: str) -> None:
    assert importlib.import_module(f"propensao.{nome}")


@pytest.mark.parametrize("n", range(1, 6))
def test_etapa_vazia_sinaliza_nao_implementada(n: int) -> None:
    etapa = importlib.import_module(f"propensao.pipeline.etapa_{n:02d}")
    with pytest.raises(NotImplementedError):
        etapa.executar(carregar_config(RAIZ / "config" / "padrao.toml"))
