"""Sementes por componente (ADR 0012)."""

import numpy as np
import pytest

from propensao.nucleo.aleatorio import NOMES, SEMENTE_MAXIMA, criar_geradores


def test_ordem_de_nomes_congelada() -> None:
    # spawn é posicional: mudar esta lista muda todos os dados. Só se acrescenta no fim.
    assert NOMES == ("entregadores", "jogos", "contexto", "observacoes", "controle_negativo", "bootstrap", "modelo")


def _sorteios(semente: int) -> dict[str, list[float]]:
    return {nome: list(g.random(5)) for nome, g in criar_geradores(semente).items()}


def test_mesma_semente_gera_os_mesmos_generators() -> None:
    assert _sorteios(2026) == _sorteios(2026)


def test_sementes_diferentes_geram_fluxos_diferentes() -> None:
    assert _sorteios(2026)["jogos"] != _sorteios(2027)["jogos"]


def test_componentes_tem_fluxos_independentes() -> None:
    assert len({tuple(valores) for valores in _sorteios(2026).values()}) == len(NOMES)


def test_subsemente_vem_do_indice_do_nome() -> None:
    filhas = np.random.SeedSequence(2026).spawn(len(NOMES))
    for indice, nome in enumerate(NOMES):
        esperado = np.random.Generator(np.random.PCG64(filhas[indice])).random(3)
        assert list(criar_geradores(2026)[nome].random(3)) == list(esperado)


def test_nao_usa_estado_global() -> None:
    np.random.seed(1)
    antes = _sorteios(2026)
    np.random.seed(2)
    assert _sorteios(2026) == antes


def test_teto_da_semente() -> None:
    assert SEMENTE_MAXIMA == 2**32 - 1


@pytest.mark.parametrize("semente", [-1, SEMENTE_MAXIMA + 1])
def test_rejeita_semente_fora_da_faixa(semente: int) -> None:
    with pytest.raises(ValueError, match="semente"):
        criar_geradores(semente)
