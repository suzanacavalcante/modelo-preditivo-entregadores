"""Etapa de exemplo de ponta a ponta: o log real traz o exigido pela RNF-14 e nada individual."""

import logging
from collections.abc import Callable
from pathlib import Path

import pytest

from propensao.config import Config, carregar_config
from propensao.infra import logs
from propensao.nucleo.erros import ErroDados, ErroGeracao
from propensao.pipeline import argumentos
from propensao.pipeline.argumentos import rodar_etapa
from tests.apoio_config import copiar_config, rodar_script

_log = logging.getLogger("propensao.pipeline.exemplo")


@pytest.fixture
def projeto(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    copiar_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _exemplo(config: Config) -> int:
    logs.registrar_tabela(_log, "entregadores", linhas=config.entregadores.n, colunas=5)
    logs.registrar_saida(_log, Path.cwd() / "data" / "sintetico" / "entregadores.csv")
    return 0


def _log_da_etapa(pasta: Path) -> str:
    [arquivo] = (pasta / "logs").glob("etapa_01_*.log")
    return arquivo.read_text(encoding="utf-8")


def _rodar(executar: Callable[[Config], int], *argumentos: str) -> int:
    return rodar_etapa(1, "exemplo", executar, list(argumentos))


def test_log_tem_semente_hash_tamanhos_tempo_e_caminhos(projeto: Path) -> None:
    arquivo_config = projeto / "config" / "teste.toml"
    assert _rodar(_exemplo, "--config", str(arquivo_config), "--semente", "7") == 0
    texto = _log_da_etapa(projeto)
    config = carregar_config(arquivo_config)
    assert f"evento=inicio etapa=01 config=config/teste.toml semente=7 hash_config={config.hash_config}" in texto
    assert f"evento=tabela nome=entregadores linhas={config.entregadores.n} colunas=5" in texto
    assert "evento=saida caminho=data/sintetico/entregadores.csv" in texto
    assert "evento=fim etapa=01 codigo=0 duracao_s=" in texto
    assert "mais frouxos que os requisitos" in texto
    assert "nivel=WARNING origem=propensao.config" in texto
    for proibido in (str(projeto), projeto.as_posix(), "Users", "entregador_id", "time_id", "fanatismo"):
        assert proibido not in texto


def test_config_de_fora_do_projeto_nao_vaza_o_caminho(projeto: Path, capsys: pytest.CaptureFixture[str]) -> None:
    fora = projeto / "fora"
    fora.mkdir()
    dentro = projeto / "projeto"
    dentro.mkdir()
    with pytest.MonkeyPatch.context() as contexto:
        contexto.chdir(dentro)
        assert _rodar(_exemplo, "--config", str(fora / "nao_existe.toml")) == 3
    texto = _log_da_etapa(dentro)
    assert "nivel=ERROR" in texto
    assert "erro de configuração: arquivo de configuração não encontrado: <externo>/nao_existe.toml" in texto
    assert "evento=fim etapa=01 codigo=3" in texto
    for saida in (texto, capsys.readouterr().err):
        assert str(projeto) not in saida


@pytest.mark.parametrize(
    ("erro", "codigo", "trecho"),
    [
        (ErroGeracao("sem horário livre"), 4, "erro de geração: sem horário livre"),
        (ErroDados("coluna ausente"), 5, "erro de dados: coluna ausente"),
        (NotImplementedError("etapa 01 ainda não implementada"), 2, "erro: etapa 01 ainda não implementada"),
        (RuntimeError(r"segredo C:\Users\Fulano\x"), 1, "erro inesperado"),
    ],
)
def test_falha_da_etapa_vira_codigo_e_log(projeto: Path, erro: Exception, codigo: int, trecho: str) -> None:
    def falhar(config: Config) -> int:
        raise erro

    assert _rodar(falhar) == codigo
    texto = _log_da_etapa(projeto)
    assert trecho in texto
    assert f"evento=fim etapa=01 codigo={codigo} duracao_s=" in texto
    assert "Fulano" not in texto
    assert "segredo" not in texto
    assert str(projeto) not in texto


def test_script_real_grava_o_log(projeto: Path) -> None:
    resultado = rodar_script("01_gerar_dados", "--semente", "11", pasta=projeto)
    assert resultado.returncode == 2
    texto = _log_da_etapa(projeto)
    assert "semente=11 hash_config=" in texto
    assert "etapa 01 ainda não implementada" in texto
    assert texto == resultado.stderr


@pytest.mark.parametrize(
    ("levantar", "codigo", "trecho"),
    [
        (KeyboardInterrupt(), 130, "erro: execução interrompida"),
        (SystemExit(7), 7, ""),
        (SystemExit(None), 0, ""),
        (SystemExit("segredo"), 1, "erro: a etapa pediu para encerrar o processo"),
    ],
)
def test_interrupcao_e_saida_registram_o_fim(projeto: Path, levantar: BaseException, codigo: int, trecho: str) -> None:
    def falhar(config: Config) -> int:
        raise levantar

    assert _rodar(falhar) == codigo
    texto = _log_da_etapa(projeto)
    assert trecho in texto
    assert f"evento=fim etapa=01 codigo={codigo} duracao_s=" in texto
    assert "segredo" not in texto and "Traceback" not in texto


def test_duracao_vem_do_cronometro(projeto: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    instantes = iter([10.0, 12.5])
    real = logs.Cronometro
    monkeypatch.setattr(argumentos.logs, "Cronometro", lambda: real(relogio=lambda: next(instantes)))
    assert _rodar(_exemplo) == 0
    assert "codigo=0 duracao_s=2.500" in _log_da_etapa(projeto)


def test_falha_de_escrita_nao_muda_o_codigo_da_etapa(projeto: Path, capsys: pytest.CaptureFixture[str]) -> None:
    def encher_o_disco(config: Config) -> int:
        for handler in logging.getLogger("propensao").handlers:
            if isinstance(handler, logging.FileHandler):
                assert handler.stream
                handler.stream.close()
        return 0

    assert _rodar(encher_o_disco) == 0
    erro = capsys.readouterr().err
    assert "falha ao escrever o arquivo de log" in erro
    assert "Traceback" not in erro and str(projeto) not in erro


@pytest.mark.parametrize("pasta_fora", ["Area de trabalho/minhas coisas", "Meus Projetos ção"])
def test_config_externa_com_espacos_nao_vaza_pastas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pasta_fora: str
) -> None:
    fora = tmp_path / pasta_fora
    dentro = tmp_path / "projeto"
    dentro.mkdir()
    config = copiar_config(fora)
    monkeypatch.chdir(dentro)
    assert _rodar(_exemplo, "--config", str(config / "nao_existe.toml")) == 3
    texto = _log_da_etapa(dentro)
    assert "arquivo de configuração não encontrado: <externo>/nao_existe.toml" in texto
    assert "coisas" not in texto and "Projetos" not in texto


def test_config_relativa_com_pontos_nao_vaza_pastas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    copiar_config(tmp_path / "Maria Souza")
    dentro = tmp_path / "projeto"
    dentro.mkdir()
    monkeypatch.chdir(dentro)
    assert _rodar(_exemplo, "--config", "../Maria Souza/config/teste.toml") == 0
    assert _rodar(_exemplo, "--config", "../Maria Souza/config/nao_existe.toml") == 3
    texto = "".join(a.read_text(encoding="utf-8") for a in (dentro / "logs").glob("*.log"))
    assert "config=<externo>/teste.toml" in texto
    assert "não encontrado: <externo>/nao_existe.toml" in texto
    assert "Maria" not in texto
