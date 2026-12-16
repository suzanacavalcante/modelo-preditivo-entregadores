"""Carga, imutabilidade, hash e visão da modelagem (F0-02)."""

import dataclasses
import datetime
import tomllib
from pathlib import Path
from typing import Any

import pytest

from propensao.config import Config, ConfigModelagem, carregar_config
from propensao.nucleo.erros import ErroConfig
from tests.apoio_config import copiar_config, definir, substituir
from tests.conftest import RAIZ

PADRAO = RAIZ / "config" / "padrao.toml"
TESTE = RAIZ / "config" / "teste.toml"


def test_padrao_toml_carrega() -> None:
    config = carregar_config(PADRAO)
    assert (config.geral.semente, config.geral.n_dias, config.jogos.n, config.entregadores.n) == (2026, 180, 300, 300)
    assert config.geral.data_inicio == datetime.date(2030, 1, 7)
    assert config.geral.raiz_dados == Path("data")
    assert len(config.referencia.times) == 20


def test_teste_toml_carrega_com_volume_reduzido() -> None:
    config = carregar_config(TESTE)
    assert (config.entregadores.n, config.geral.n_dias, config.jogos.n) == (60, 30, 40)
    assert config.jogos.descanso_min_horas == 24
    assert config.validacao.min_jogos_teste_erro == 3


def test_teste_toml_so_difere_do_padrao_no_volume() -> None:
    def plano(caminho: Path) -> dict[str, Any]:
        dados = tomllib.loads(caminho.read_text(encoding="utf-8"))
        return {f"{secao}.{chave}": valor for secao, itens in dados.items() for chave, valor in itens.items()}

    padrao, teste = plano(PADRAO), plano(TESTE)
    assert padrao.keys() == teste.keys()
    assert {chave for chave in padrao if padrao[chave] != teste[chave]} == {
        "geral.n_dias",
        "entregadores.n",
        "jogos.n",
        "jogos.descanso_min_horas",
        "validacao.n_dias_min",
        "validacao.n_jogos_min",
        "validacao.min_jogos_teste_erro",
        "validacao.permitir_limites_frouxos",
    }


def test_limites_do_perfil_padrao_sao_os_dos_requisitos() -> None:
    v = carregar_config(PADRAO).validacao
    assert (v.n_dias_min, v.n_dias_max, v.n_jogos_min, v.n_jogos_max) == (150, 180, 250, 350)
    assert (v.min_jogos_teste_erro, v.min_jogos_teste_alerta) == (30, 50)


def test_semente_da_linha_de_comando_sobrescreve_a_do_arquivo() -> None:
    assert carregar_config(PADRAO, semente=7).geral.semente == 7
    assert carregar_config(PADRAO, semente=0).geral.semente == 0


@pytest.mark.parametrize("semente", [-1, 2**32])
def test_semente_sobrescrita_tambem_e_validada(semente: int) -> None:
    with pytest.raises(ErroConfig, match="semente"):
        carregar_config(PADRAO, semente=semente)


def _folhas(valor: object) -> list[object]:
    if dataclasses.is_dataclass(valor):
        return [valor] + [f for campo in dataclasses.fields(valor) for f in _folhas(getattr(valor, campo.name))]
    if isinstance(valor, tuple):
        return [valor] + [f for item in valor for f in _folhas(item)]
    return [valor]


def test_configuracao_e_imutavel_em_profundidade() -> None:
    config = carregar_config(PADRAO)
    for item in _folhas(config):
        assert not isinstance(item, list | dict | set)
        if dataclasses.is_dataclass(item):
            campo = dataclasses.fields(item)[0].name
            with pytest.raises(dataclasses.FrozenInstanceError):
                setattr(item, campo, None)


def test_modelagem_recebe_so_as_quatro_secoes() -> None:
    visao = carregar_config(PADRAO).para_modelagem()
    assert isinstance(visao, ConfigModelagem)
    assert {campo.name for campo in dataclasses.fields(visao)} == {"modelo", "avaliacao", "fator", "features"}


def test_modelagem_nao_contem_efeito() -> None:
    config = carregar_config(PADRAO)
    chaves_efeito = {campo.name for campo in dataclasses.fields(config.efeito)}
    for item in _folhas(config.para_modelagem()):
        assert item is not config.efeito
        assert not isinstance(item, Config)
        if dataclasses.is_dataclass(item):
            nomes = {campo.name for campo in dataclasses.fields(item)}
            assert "efeito" not in nomes
            assert not nomes & chaves_efeito


def _hash(pasta: Path) -> str:
    return carregar_config(pasta / "padrao.toml").hash_config


def test_hash_e_sha256_estavel(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    assert len(_hash(pasta)) == 64
    assert _hash(pasta) == _hash(pasta) == carregar_config(PADRAO).hash_config


def test_alterar_referencia_muda_o_hash(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    antes = _hash(pasta)
    substituir(pasta / "referencia.toml", "peso = 40", "peso = 41")
    assert _hash(pasta) != antes


def test_alterar_o_arquivo_principal_muda_o_hash(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    antes = _hash(pasta)
    definir(pasta / "padrao.toml", "fator", "piso", "0.31")
    assert _hash(pasta) != antes


def test_hash_ignora_fim_de_linha(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    antes = _hash(pasta)
    for arquivo in pasta.glob("*.toml"):
        arquivo.write_bytes(arquivo.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert _hash(pasta) == antes


def test_hash_nao_depende_da_semente_sobrescrita() -> None:
    # A semente é registrada à parte no log e no manifesto.
    assert carregar_config(PADRAO, semente=7).hash_config == carregar_config(PADRAO).hash_config
