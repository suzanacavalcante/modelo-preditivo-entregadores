"""Os argumentos dos scripts chegam à etapa correspondente (mutação: descartar --config/--semente)."""

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from tests.conftest import RAIZ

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


def _espiar(monkeypatch: pytest.MonkeyPatch, n: int) -> list[tuple[Path, int | None]]:
    chamadas: list[tuple[Path, int | None]] = []

    def falsa(caminho_config: Path, semente: int | None = None) -> int:
        chamadas.append((caminho_config, semente))
        return 0

    etapa = importlib.import_module(f"propensao.pipeline.etapa_{n:02d}")
    monkeypatch.setattr(etapa, "executar", falsa)
    return chamadas


@pytest.mark.parametrize(("script", "n"), SCRIPTS.items())
def test_valores_informados_chegam_a_etapa(script: str, n: int, monkeypatch: pytest.MonkeyPatch) -> None:
    chamadas = _espiar(monkeypatch, n)
    assert _carregar(script).main(["--config", "x.toml", "--semente", "7"]) == 0
    assert chamadas == [(Path("x.toml"), 7)]


@pytest.mark.parametrize(("script", "n"), SCRIPTS.items())
def test_padroes_chegam_a_etapa(script: str, n: int, monkeypatch: pytest.MonkeyPatch) -> None:
    chamadas = _espiar(monkeypatch, n)
    assert _carregar(script).main([]) == 0
    assert chamadas == [(Path("config/padrao.toml"), None)]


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
