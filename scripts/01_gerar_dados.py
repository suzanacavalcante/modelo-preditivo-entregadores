"""Script 01: gerar os dados sintéticos. Fino: argumentos e chamada a propensao.pipeline.etapa_01."""

import sys

from propensao.pipeline import etapa_01
from propensao.pipeline.argumentos import rodar_etapa


def main(argv: list[str] | None = None) -> int:
    """Delega à linha de comando comum."""
    return rodar_etapa(1, __doc__, etapa_01.executar, argv)


if __name__ == "__main__":
    sys.exit(main())
