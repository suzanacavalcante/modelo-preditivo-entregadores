"""Validadores de argumentos de linha de comando compartilhados pelos scripts."""

import argparse

SEMENTE_MAXIMA = 2**32 - 1


def semente_valida(texto: str) -> int:
    """Converte o texto (apenas dígitos ASCII) em semente inteira entre 0 e 2**32 - 1.

    Raises:
        argparse.ArgumentTypeError: se não for inteiro ou estiver fora da faixa.
    """
    # Só dígitos ASCII: int() aceitaria espaços, sinal, "_" e dígitos Unicode; a semente vai para log e manifesto.
    if not (texto.isascii() and texto.isdecimal()):
        raise argparse.ArgumentTypeError(
            f"semente deve ser um inteiro não negativo em dígitos ASCII, recebido {texto!r}"
        )
    valor = int(texto)
    if valor > SEMENTE_MAXIMA:  # o limite inferior (0) já é garantido pela checagem de dígitos
        raise argparse.ArgumentTypeError(f"semente deve estar entre 0 e {SEMENTE_MAXIMA}, recebido {valor}")
    return valor
