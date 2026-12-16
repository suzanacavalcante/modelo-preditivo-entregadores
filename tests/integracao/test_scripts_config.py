"""--config inexistente ou inválido: mensagem clara e código 3 (nota do QA na F0-01)."""

import subprocess
import sys
from pathlib import Path

import pytest

from tests.apoio_config import copiar_config, definir
from tests.conftest import RAIZ

SCRIPTS = ["01_gerar_dados", "02_features", "03_treinar", "04_avaliar", "05_fator_propensao"]


def _rodar(script: str, config: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(RAIZ / "scripts" / f"{script}.py"), "--config", str(config)],
        capture_output=True,
        text=True,
        check=False,
        cwd=RAIZ,
    )


@pytest.mark.parametrize("script", SCRIPTS)
def test_config_inexistente(script: str, tmp_path: Path) -> None:
    resultado = _rodar(script, tmp_path / "nao_existe.toml")
    assert resultado.returncode == 3
    assert "arquivo de configuração não encontrado" in resultado.stderr
    assert "Traceback" not in resultado.stderr


@pytest.mark.parametrize("script", SCRIPTS)
def test_config_invalida(script: str, tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    definir(pasta / "padrao.toml", "fator", "piso", "2")
    resultado = _rodar(script, pasta / "padrao.toml")
    assert resultado.returncode == 3
    assert "[fator].piso deve ser no máximo 1" in resultado.stderr
    assert "Traceback" not in resultado.stderr
