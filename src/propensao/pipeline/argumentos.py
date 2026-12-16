"""Linha de comando comum aos scripts: argumentos, carga da configuração e códigos de saída."""

import argparse
import logging
from collections.abc import Callable
from pathlib import Path

from propensao.config import Config, carregar_config
from propensao.infra import logs
from propensao.nucleo.aleatorio import SEMENTE_MAXIMA
from propensao.nucleo.erros import ErroConfig, ErroDados, ErroGeracao

# O argparse já usa 2 para uso incorreto; a configuração inválida tem código próprio.
CODIGO_NAO_IMPLEMENTADA = 2
CODIGO_CONFIG_INVALIDA = 3
CODIGO_ERRO_GERACAO = 4
CODIGO_ERRO_DADOS = 5
CODIGO_ERRO_INESPERADO = 1
# Convenção de shell para encerramento por Ctrl+C.
CODIGO_INTERROMPIDO = 130

_log = logging.getLogger(__name__)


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


def rodar_etapa(
    etapa: int, descricao: str | None, executar: Callable[[Config], int], argv: list[str] | None = None
) -> int:
    """Lê os argumentos, carrega a configuração e executa a etapa, registrando tudo no log.

    Args:
        etapa: número do script, usado no nome do arquivo de log.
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
    # Relativo com ".." pode passar por pastas pessoais; absoluto, a pasta vira base conhecida do log.
    if ".." in args.config.parts:
        args.config = args.config.absolute()
    with logs.configurar(etapa, pastas_da_config=[args.config.parent]):
        cronometro = logs.Cronometro()
        codigo = _executar(etapa, executar, args.config, args.semente)
        duracao = f"{cronometro.segundos():.3f}"
        logs.registrar(_log, "fim", etapa=f"{etapa:02d}", codigo=codigo, duracao_s=duracao)
    return codigo


def _executar(etapa: int, executar: Callable[[Config], int], caminho: Path, semente: int | None) -> int:
    try:
        config = carregar_config(caminho, semente)
        logs.registrar(
            _log,
            "inicio",
            etapa=f"{etapa:02d}",
            config=caminho,
            semente=config.geral.semente,
            hash_config=config.hash_config,
        )
        return executar(config)
    except ErroConfig as erro:
        _log.error("erro de configuração: %s", erro)
        return CODIGO_CONFIG_INVALIDA
    except ErroGeracao as erro:
        _log.error("erro de geração: %s", erro)
        return CODIGO_ERRO_GERACAO
    except ErroDados as erro:
        _log.error("erro de dados: %s", erro)
        return CODIGO_ERRO_DADOS
    except NotImplementedError as erro:
        _log.error("erro: %s", erro)
        return CODIGO_NAO_IMPLEMENTADA
    except KeyboardInterrupt:
        _log.error("erro: execução interrompida")
        return CODIGO_INTERROMPIDO
    except SystemExit as saida:
        if saida.code is None or isinstance(saida.code, int):
            return saida.code or 0
        _log.error("erro: a etapa pediu para encerrar o processo")
        return CODIGO_ERRO_INESPERADO
    except Exception:
        # Última barreira: sem ela o Python imprimiria a pilha com caminhos absolutos.
        _log.exception("erro inesperado")
        return CODIGO_ERRO_INESPERADO
