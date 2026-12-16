"""Script 02: montar o split por data e as features. Fino: argumentos e chamada a propensao.pipeline.etapa_02."""

import sys

from propensao.pipeline import etapa_02
from propensao.pipeline.argumentos import rodar_etapa


def main(argv: list[str] | None = None) -> int:
    """Delega à linha de comando comum."""
    return rodar_etapa(2, __doc__, etapa_02.executar, argv)


if __name__ == "__main__":
    sys.exit(main())
