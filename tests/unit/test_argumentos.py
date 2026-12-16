"""Limites e formato aceitos por semente_valida."""

import argparse

import pytest

from propensao.pipeline.argumentos import semente_valida


@pytest.mark.parametrize(("texto", "esperado"), [("0", 0), ("7", 7), ("4294967295", 4294967295)])
def test_aceita_semente_na_faixa(texto: str, esperado: int) -> None:
    assert semente_valida(texto) == esperado


@pytest.mark.parametrize("texto", ["-1", "4294967296"])
def test_rejeita_fora_da_faixa(texto: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        semente_valida(texto)


@pytest.mark.parametrize("texto", ["", "abc", "1.5", " 7 ", "+3", "1_0", "\u0663", "\uff17"])
def test_rejeita_formas_nao_canonicas(texto: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError, match="inteiro"):
        semente_valida(texto)


def test_semente_com_milhares_de_digitos() -> None:
    with pytest.raises(argparse.ArgumentTypeError, match="^semente deve estar entre 0 e 4294967295$"):
        semente_valida("9" * 5000)


@pytest.mark.parametrize(("texto", "esperado"), [("0" * 5000, 0), ("0" * 5000 + "7", 7), ("04294967295", 4294967295)])
def test_zeros_a_esquerda_nao_contam_como_digitos(texto: str, esperado: int) -> None:
    assert semente_valida(texto) == esperado
