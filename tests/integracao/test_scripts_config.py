"""--config inexistente ou inválido: mensagem clara e código 3 (nota do QA na F0-01)."""

from pathlib import Path

import pytest

from tests.apoio_config import copiar_config, definir, rodar_script
from tests.conftest import RAIZ

SCRIPTS = ["01_gerar_dados", "02_features", "03_treinar", "04_avaliar", "05_fator_propensao"]


@pytest.mark.parametrize("script", SCRIPTS)
def test_config_inexistente(script: str, tmp_path: Path) -> None:
    resultado = rodar_script(script, "--config", str(tmp_path / "nao_existe.toml"))
    assert resultado.returncode == 3
    assert "arquivo de configuração não encontrado" in resultado.stderr
    assert "Traceback" not in resultado.stderr


@pytest.mark.parametrize("script", SCRIPTS)
def test_config_invalida(script: str, tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    definir(pasta / "padrao.toml", "fator", "piso", "2")
    resultado = rodar_script(script, "--config", str(pasta / "padrao.toml"))
    assert resultado.returncode == 3
    assert "[fator].piso deve ser no máximo 1" in resultado.stderr
    assert "Traceback" not in resultado.stderr


@pytest.mark.parametrize("caminho", ["", ".", "..", RAIZ.anchor, "config"])
def test_config_que_nao_e_arquivo(caminho: str) -> None:
    resultado = rodar_script("01_gerar_dados", "--config", caminho)
    assert resultado.returncode == 3
    assert "erro de configuração" in resultado.stderr
    assert "Traceback" not in resultado.stderr


def test_perfil_de_teste_avisa_o_que_afrouxa() -> None:
    resultado = rodar_script("01_gerar_dados", "--config", "config/teste.toml")
    assert resultado.returncode == 2
    assert "mais frouxos que os requisitos" in resultado.stderr


def test_limite_frouxo_sem_a_chave_sai_com_codigo_3(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    definir(pasta / "padrao.toml", "validacao", "min_jogos_teste_erro", "3")
    resultado = rodar_script("01_gerar_dados", "--config", str(pasta / "padrao.toml"))
    assert resultado.returncode == 3
    assert "permitir_limites_frouxos" in resultado.stderr
    assert "Traceback" not in resultado.stderr


def test_semente_gigante_responde_em_portugues() -> None:
    resultado = rodar_script("01_gerar_dados", "--semente", "9" * 5000)
    assert resultado.returncode == 2
    assert "semente deve estar entre 0 e 4294967295" in resultado.stderr
    assert "invalid" not in resultado.stderr
    assert "9" * 100 not in resultado.stderr
