"""Sementes por componente, derivadas de uma semente-mãe (ADR 0012)."""

import numpy as np

# `spawn` é posicional: mudar a ordem altera todos os dados. Novos componentes entram só no fim.
NOMES = ("entregadores", "jogos", "contexto", "observacoes", "controle_negativo", "bootstrap", "modelo")

# Teto de 32 bits: é o que `random_state` do scikit-learn aceita.
SEMENTE_MAXIMA = 2**32 - 1


def criar_geradores(semente: int) -> dict[str, np.random.Generator]:
    """Cria um `Generator` novo e independente para cada componente de `NOMES`.

    Args:
        semente: semente-mãe, entre 0 e 2**32 - 1.

    Raises:
        ValueError: se a semente estiver fora da faixa.
    """
    if not 0 <= semente <= SEMENTE_MAXIMA:
        raise ValueError(f"semente deve estar entre 0 e {SEMENTE_MAXIMA}, recebido {semente}")
    filhas = np.random.SeedSequence(semente).spawn(len(NOMES))
    # PCG64 explícito: o padrão de `default_rng` pode mudar entre versões do numpy.
    return {nome: np.random.Generator(np.random.PCG64(filha)) for nome, filha in zip(NOMES, filhas, strict=True)}
