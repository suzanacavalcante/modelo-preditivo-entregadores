"""Script 05: calcular o fator de propensão. Fino: argumentos e chamada a propensao.pipeline.etapa_05."""

import sys

from propensao.pipeline import etapa_05
from propensao.pipeline.argumentos import rodar_etapa


def main(argv: list[str] | None = None) -> int:
    """Delega à linha de comando comum."""
    return rodar_etapa(5, __doc__, etapa_05.executar, argv)


if __name__ == "__main__":
    sys.exit(main())
