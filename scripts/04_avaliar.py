"""Script 04: avaliar o modelo. Fino: argumentos e chamada a propensao.pipeline.etapa_04."""

import sys

from propensao.pipeline import etapa_04
from propensao.pipeline.argumentos import rodar_etapa


def main(argv: list[str] | None = None) -> int:
    """Delega à linha de comando comum."""
    return rodar_etapa(4, __doc__, etapa_04.executar, argv)


if __name__ == "__main__":
    sys.exit(main())
