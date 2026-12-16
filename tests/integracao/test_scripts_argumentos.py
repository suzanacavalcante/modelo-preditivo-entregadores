"""Os argumentos dos scripts chegam à etapa correspondente (mutação: descartar --config/--semente)."""

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from propensao.config import Config, carregar_config
from tests.apoio_config import copiar_config
from tests.conftest import RAIZ


@pytest.fixture(autouse=True)
def _logs_fora_do_repositorio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


SCRIPTS = {
    "01_gerar_dados": 1,
    "02_features": 2,
    "03_treinar": 3,
    "04_avaliar": 4,
    "05_fator_propensao": 5,
}


def _carregar(script: str) -> ModuleType:
    caminho = RAIZ / "scripts" / f"{script}.py"
    spec = importlib.util.spec_from_file_location(f"script_{script}", caminho)
    assert spec and spec.loader
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _espiar(monkeypatch: pytest.MonkeyPatch, n: int) -> list[Config]:
    chamadas: list[Config] = []

    def falsa(config: Config) -> int:
        chamadas.append(config)
        return 0

    etapa = importlib.import_module(f"propensao.pipeline.etapa_{n:02d}")
    monkeypatch.setattr(etapa, "executar", falsa)
    return chamadas


@pytest.mark.parametrize(("script", "n"), SCRIPTS.items())
def test_valores_informados_chegam_a_etapa(
    script: str, n: int, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    chamadas = _espiar(monkeypatch, n)
    arquivo = copiar_config(tmp_path) / "teste.toml"
    assert _carregar(script).main(["--config", str(arquivo), "--semente", "7"]) == 0
    assert chamadas == [carregar_config(arquivo, semente=7)]


@pytest.mark.parametrize(("script", "n"), SCRIPTS.items())
def test_padroes_chegam_a_etapa(script: str, n: int, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    chamadas = _espiar(monkeypatch, n)
    copiar_config(tmp_path)
    assert _carregar(script).main([]) == 0
    assert chamadas == [carregar_config(RAIZ / "config" / "padrao.toml")]


@pytest.mark.parametrize("script", SCRIPTS)
@pytest.mark.parametrize(
    ("semente", "trecho"),
    [("-5", "inteiro não negativo"), ("abc", "inteiro não negativo"), ("99999999999999999999999", "entre 0 e")],
)
def test_semente_invalida_e_rejeitada(
    script: str, semente: str, trecho: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as saida:
        _carregar(script).main(["--semente", semente])
    assert saida.value.code == 2
    assert trecho in capsys.readouterr().err
