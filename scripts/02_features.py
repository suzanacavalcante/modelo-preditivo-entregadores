"""Script 02: montar o split por data e as features. Fino: argumentos e chamada a propensao.pipeline.etapa_02."""

import argparse
import sys
from pathlib import Path

from propensao.pipeline import etapa_02
from propensao.pipeline.argumentos import semente_valida


def main(argv: list[str] | None = None) -> int:
    """Lê os argumentos e delega à etapa."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/padrao.toml"), help="arquivo TOML de configuração")
    parser.add_argument("--semente", type=semente_valida, default=None, help="semente-mãe (sobrescreve a do arquivo)")
    args = parser.parse_args(argv)
    try:
        return etapa_02.executar(args.config, args.semente)
    except NotImplementedError as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
