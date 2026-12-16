"""Script 03: treinar o modelo e os comparadores. Fino: argumentos e chamada a propensao.pipeline.etapa_03."""

import sys

from propensao.pipeline import etapa_03
from propensao.pipeline.argumentos import rodar_etapa


def main(argv: list[str] | None = None) -> int:
    """Delega à linha de comando comum."""
    return rodar_etapa(3, __doc__, etapa_03.executar, argv)


if __name__ == "__main__":
    sys.exit(main())
