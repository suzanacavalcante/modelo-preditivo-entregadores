"""Cada script numerado responde a --help e expõe --config e --semente."""

import pytest

from tests.apoio_config import rodar_script

SCRIPTS = ["01_gerar_dados", "02_features", "03_treinar", "04_avaliar", "05_fator_propensao"]


@pytest.mark.parametrize("script", SCRIPTS)
def test_help(script: str) -> None:
    resultado = rodar_script(script, "--help")
    assert resultado.returncode == 0
    assert "--config" in resultado.stdout
    assert "--semente" in resultado.stdout


@pytest.mark.parametrize("script", SCRIPTS)
def test_etapa_nao_implementada_sai_com_erro_claro(script: str) -> None:
    resultado = rodar_script(script)
    assert resultado.returncode == 2
    assert "não implementada" in resultado.stderr
    assert "Traceback" not in resultado.stderr
