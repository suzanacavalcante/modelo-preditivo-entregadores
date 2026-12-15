"""Validadores de argumentos de linha de comando compartilhados pelos scripts."""

import argparse

SEMENTE_MAXIMA = 2**32 - 1


def semente_valida(texto: str) -> int:
    """Converte o texto em semente inteira entre 0 e 2**32 - 1.

    Raises:
        argparse.ArgumentTypeError: se não for inteiro ou estiver fora da faixa.
    """
    try:
        valor = int(texto)
    except ValueError:
        raise argparse.ArgumentTypeError(f"semente deve ser um inteiro, recebido {texto!r}") from None
    if not 0 <= valor <= SEMENTE_MAXIMA:
        raise argparse.ArgumentTypeError(f"semente deve estar entre 0 e {SEMENTE_MAXIMA}, recebido {valor}")
    return valor
