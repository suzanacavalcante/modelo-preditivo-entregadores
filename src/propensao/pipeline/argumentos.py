"""Linha de comando comum aos scripts: argumentos, carga da configuração e códigos de saída."""

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from propensao.config import Config, carregar_config
from propensao.nucleo.aleatorio import SEMENTE_MAXIMA
from propensao.nucleo.erros import ErroConfig

# O argparse já usa 2 para uso incorreto; a configuração inválida tem código próprio.
CODIGO_NAO_IMPLEMENTADA = 2
CODIGO_CONFIG_INVALIDA = 3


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
    digitos = texto.lstrip("0") or "0"
    # int() recusa mais de 4300 dígitos, e o argparse responderia em inglês ecoando o valor inteiro.
    if len(digitos) > len(str(SEMENTE_MAXIMA)):
        raise argparse.ArgumentTypeError(f"semente deve estar entre 0 e {SEMENTE_MAXIMA}")
    valor = int(digitos)
    if valor > SEMENTE_MAXIMA:  # o limite inferior (0) já é garantido pela checagem de dígitos
        raise argparse.ArgumentTypeError(f"semente deve estar entre 0 e {SEMENTE_MAXIMA}, recebido {valor}")
    return valor


def rodar_etapa(descricao: str | None, executar: Callable[[Config], int], argv: list[str] | None = None) -> int:
    """Lê os argumentos, carrega a configuração e executa a etapa.

    Args:
        descricao: texto da ajuda do script.
        executar: função da etapa.
        argv: argumentos; None usa os do processo.

    Returns:
        O código de saída do script.
    """
    parser = argparse.ArgumentParser(description=descricao)
    parser.add_argument("--config", type=Path, default=Path("config/padrao.toml"), help="arquivo TOML de configuração")
    parser.add_argument("--semente", type=semente_valida, default=None, help="semente-mãe (sobrescreve a do arquivo)")
    args = parser.parse_args(argv)
    try:
        return executar(carregar_config(args.config, args.semente))
    except ErroConfig as erro:
        print(f"erro de configuração: {erro}", file=sys.stderr)
        return CODIGO_CONFIG_INVALIDA
    except NotImplementedError as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return CODIGO_NAO_IMPLEMENTADA
