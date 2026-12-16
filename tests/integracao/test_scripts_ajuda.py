"""Cada script numerado responde a --help e expõe --config e --semente."""

import subprocess
import sys

import pytest

from tests.conftest import RAIZ

SCRIPTS = ["01_gerar_dados", "02_features", "03_treinar", "04_avaliar", "05_fator_propensao"]


@pytest.mark.parametrize("script", SCRIPTS)
def test_help(script: str) -> None:
    resultado = subprocess.run(
        [sys.executable, str(RAIZ / "scripts" / f"{script}.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
        cwd=RAIZ,
    )
    assert resultado.returncode == 0
    assert "--config" in resultado.stdout
    assert "--semente" in resultado.stdout


@pytest.mark.parametrize("script", SCRIPTS)
def test_etapa_nao_implementada_sai_com_erro_claro(script: str) -> None:
    resultado = subprocess.run(
        [sys.executable, str(RAIZ / "scripts" / f"{script}.py")],
        capture_output=True,
        text=True,
        check=False,
        cwd=RAIZ,
    )
    assert resultado.returncode == 2
    assert "não implementada" in resultado.stderr
    assert "Traceback" not in resultado.stderr
