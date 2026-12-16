"""Configuração do projeto: TOML para dataclasses imutáveis e validadas (ADR 0012).

O significado de cada parâmetro do gerador está em docs/dados.md, seção 5.
"""

import dataclasses
import hashlib
import logging
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from propensao.config_referencia import Referencia, validar_referencia
from propensao.config_secoes import (
    Avaliacao,
    Contexto,
    Efeito,
    Entregadores,
    Fator,
    Features,
    Geral,
    Jogos,
    Modelo,
    Validacao,
)
from propensao.nucleo.aleatorio import SEMENTE_MAXIMA
from propensao.nucleo.erros import ErroConfig
from propensao.nucleo.validacao import construir

NOME_REFERENCIA = "referencia.toml"

# Limites dos requisitos (RF-03 e RF-30, decisão U4). [validacao] só pode afrouxá-los com
# permitir_limites_frouxos = true (o perfil de teste precisa), e a carga avisa o que foi afrouxado.
# O segundo item diz o sentido que afrouxa: -1 é valor menor, +1 é valor maior.
LIMITES_DOS_REQUISITOS = {
    "n_dias_min": (150, -1),
    "n_dias_max": (180, 1),
    "n_jogos_min": (250, -1),
    "n_jogos_max": (350, 1),
    "min_jogos_teste_erro": (30, -1),
    "min_jogos_teste_alerta": (50, -1),
}

# Folga para o erro de ponto flutuante na borda do descanso mínimo.
TOLERANCIA_MIN = 1e-6

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class _Arquivo:
    """Seções do arquivo principal (padrao.toml ou teste.toml)."""

    geral: Geral
    entregadores: Entregadores
    jogos: Jogos
    contexto: Contexto
    efeito: Efeito
    features: Features
    modelo: Modelo
    avaliacao: Avaliacao
    fator: Fator
    validacao: Validacao


@dataclass(frozen=True)
class ConfigModelagem:
    """A única parte da configuração que a modelagem recebe (HLD, seção 2: nunca [efeito])."""

    modelo: Modelo
    avaliacao: Avaliacao
    fator: Fator
    features: Features


@dataclass(frozen=True)
class Config(_Arquivo):
    """Configuração completa e validada."""

    referencia: Referencia
    hash_config: str

    def para_modelagem(self) -> ConfigModelagem:
        """Devolve a visão sem os parâmetros do gerador."""
        return ConfigModelagem(self.modelo, self.avaliacao, self.fator, self.features)


def carregar_config(caminho: Path, semente: int | None = None) -> Config:
    """Carrega e valida o arquivo principal e o referencia.toml da mesma pasta.

    Args:
        caminho: arquivo TOML principal.
        semente: semente-mãe que sobrescreve a do arquivo, se informada.

    Raises:
        ErroConfig: arquivo ausente, ilegível ou com valor inválido.
    """
    if not caminho.name:
        raise ErroConfig(f"'{caminho.as_posix()}' não é um arquivo de configuração")
    caminho_referencia = caminho.with_name(NOME_REFERENCIA)
    dados, conteudo = _ler(caminho)
    dados_referencia, conteudo_referencia = _ler(caminho_referencia)
    try:
        arquivo = construir(_Arquivo, dados)
        _validar_cruzadas(arquivo)
    except ErroConfig as erro:
        raise ErroConfig(f"{caminho.as_posix()}: {erro}") from erro
    try:
        referencia = construir(Referencia, dados_referencia)
        validar_referencia(referencia, arquivo.jogos.duracao_maxima_min)
    except ErroConfig as erro:
        raise ErroConfig(f"{caminho_referencia.as_posix()}: {erro}") from erro

    secoes = {campo.name: getattr(arquivo, campo.name) for campo in dataclasses.fields(arquivo)}
    if semente is not None:
        if not 0 <= semente <= SEMENTE_MAXIMA:
            raise ErroConfig(f"a semente deve estar entre 0 e {SEMENTE_MAXIMA}, recebido {semente}")
        secoes["geral"] = dataclasses.replace(arquivo.geral, semente=semente)
    _verificar_limites_afrouxados(arquivo.validacao, caminho)
    return Config(**secoes, referencia=referencia, hash_config=_hash(conteudo, conteudo_referencia))


def _ler(caminho: Path) -> tuple[dict[str, Any], bytes]:
    try:
        conteudo = caminho.read_bytes()
    except FileNotFoundError as erro:
        raise ErroConfig(f"arquivo de configuração não encontrado: {caminho.as_posix()}") from erro
    except (OSError, ValueError) as erro:
        raise ErroConfig(f"não foi possível ler o arquivo de configuração: {caminho.as_posix()}") from erro
    try:
        return tomllib.loads(conteudo.decode("utf-8-sig")), conteudo
    except UnicodeDecodeError as erro:
        raise ErroConfig(f"{caminho.as_posix()}: o arquivo não está em UTF-8") from erro
    except tomllib.TOMLDecodeError as erro:
        # A mensagem do tomllib é em inglês; só a posição é aproveitada.
        posicao = re.search(r"line (\d+), column (\d+)", str(erro))
        onde = f" na linha {posicao[1]}, coluna {posicao[2]}" if posicao else ""
        raise ErroConfig(f"{caminho.as_posix()}: erro de sintaxe TOML{onde}") from erro
    except RecursionError as erro:
        raise ErroConfig(f"{caminho.as_posix()}: aninhamento excessivo de listas ou tabelas") from erro
    except ValueError as erro:
        # Fica por último: as duas exceções acima também são ValueError.
        raise ErroConfig(f"{caminho.as_posix()}: há um número grande demais ou um valor ilegível") from erro


def _hash(*conteudos: bytes) -> str:
    # Sem BOM e com LF, o mesmo conteúdo tem o mesmo hash em qualquer editor e sistema.
    normalizados = (c.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n") for c in conteudos)
    partes = (hashlib.sha256(c).digest() for c in normalizados)
    return hashlib.sha256(b"".join(partes)).hexdigest()


def _validar_cruzadas(arquivo: _Arquivo) -> None:
    geral, jogos, limites = arquivo.geral, arquivo.jogos, arquivo.validacao
    for menor, maior in (
        ("n_dias_min", "n_dias_max"),
        ("n_jogos_min", "n_jogos_max"),
        ("min_jogos_teste_erro", "min_jogos_teste_alerta"),
    ):
        if getattr(limites, menor) > getattr(limites, maior):
            raise ErroConfig(f"[validacao]: {menor} não pode exceder {maior}")
    if not limites.n_dias_min <= geral.n_dias <= limites.n_dias_max:
        raise ErroConfig(f"[geral].n_dias deve estar entre {limites.n_dias_min} e {limites.n_dias_max}")
    if not limites.n_jogos_min <= jogos.n <= limites.n_jogos_max:
        raise ErroConfig(f"[jogos].n deve estar entre {limites.n_jogos_min} e {limites.n_jogos_max}")
    if limites.min_jogos_teste_alerta > limites.n_jogos_max:
        raise ErroConfig("[validacao]: min_jogos_teste_alerta não pode exceder n_jogos_max")
    if arquivo.features.dias_aquecimento >= geral.n_dias:
        raise ErroConfig("[features].dias_aquecimento deve ser menor que [geral].n_dias")
    if arquivo.entregadores.taxa_base_minima + arquivo.entregadores.taxa_base_amplitude > 1:
        raise ErroConfig("[entregadores]: taxa_base_minima + taxa_base_amplitude não pode exceder 1")
    if jogos.duracao_minima_min > jogos.duracao_maxima_min:
        raise ErroConfig("[jogos]: duracao_minima_min não pode exceder duracao_maxima_min")
    # Garante no máximo um jogo do time dentro do horizonte H de qualquer hora (dados.md, seção 4.2).
    minimo_min = 2 * arquivo.features.horizonte_horas * 60 + jogos.duracao_maxima_min
    if jogos.descanso_min_horas * 60 < minimo_min - TOLERANCIA_MIN:
        raise ErroConfig(
            f"[jogos].descanso_min_horas deve ser no mínimo {minimo_min / 60:.12g} "
            "(2 x horizonte_horas + duração máxima)"
        )


def _verificar_limites_afrouxados(limites: Validacao, caminho: Path) -> None:
    frouxos = [
        f"{nome} = {getattr(limites, nome)} (requisito: {requisito})"
        for nome, (requisito, sentido) in LIMITES_DOS_REQUISITOS.items()
        if (getattr(limites, nome) - requisito) * sentido > 0
    ]
    if not frouxos:
        return
    lista = ", ".join(frouxos)
    if not limites.permitir_limites_frouxos:
        raise ErroConfig(
            f"{caminho.as_posix()}: [validacao] afrouxa os limites dos requisitos ({lista}); isso só é aceito com "
            "permitir_limites_frouxos = true, em perfil de teste que não serve para avaliar resultados"
        )
    _log.warning("aviso: %s: limites de [validacao] mais frouxos que os requisitos: %s", caminho.as_posix(), lista)
