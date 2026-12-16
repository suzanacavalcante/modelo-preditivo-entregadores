"""Configuração do projeto: TOML para dataclasses imutáveis e validadas (ADR 0012).

O significado de cada parâmetro do gerador está em docs/dados.md, seção 5.
"""

import dataclasses
import hashlib
import re
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from propensao.config_referencia import Referencia, validar_referencia
from propensao.nucleo.aleatorio import SEMENTE_MAXIMA
from propensao.nucleo.erros import ErroConfig
from propensao.nucleo.validacao import construir, regra

NOME_REFERENCIA = "referencia.toml"


@dataclass(frozen=True)
class Geral:
    """Seção [geral]."""

    data_inicio: date
    raiz_dados: Path
    gravar_verdade_latente: bool
    semente: int = regra(minimo=0, maximo=SEMENTE_MAXIMA)
    n_dias: int = regra(minimo=1)


@dataclass(frozen=True)
class Entregadores:
    """Seção [entregadores]."""

    n: int = regra(minimo=1)
    fracao_sem_time: float = regra(minimo=0, maximo=1)
    fanatismo_alfa: float = regra(maior_que=0)
    fanatismo_beta: float = regra(maior_que=0)
    taxa_base_minima: float = regra(minimo=0, maximo=1)
    taxa_base_amplitude: float = regra(minimo=0, maximo=1)
    taxa_base_alfa: float = regra(maior_que=0)
    taxa_base_beta: float = regra(maior_que=0)


@dataclass(frozen=True)
class Jogos:
    """Seção [jogos]."""

    n: int = regra(minimo=1)
    p_classico: float = regra(minimo=0, maximo=1)
    acrescimo_classico: float = regra(maior_que=0, maximo=1)
    duracao_minima_min: int = regra(minimo=105, maximo=120)
    duracao_maxima_min: int = regra(minimo=105, maximo=120)
    descanso_min_horas: float = regra(minimo=0)
    max_tentativas: int = regra(minimo=1)


@dataclass(frozen=True)
class Contexto:
    """Seção [contexto]: demanda e chuva por hora."""

    demanda_base: float = regra(minimo=0, maximo=1)
    pico_almoco_amplitude: float = regra(minimo=0)
    pico_almoco_centro: float = regra(minimo=0, maximo=24)
    pico_almoco_desvio: float = regra(maior_que=0)
    pico_jantar_amplitude: float = regra(minimo=0)
    pico_jantar_centro: float = regra(minimo=0, maximo=24)
    pico_jantar_desvio: float = regra(maior_que=0)
    fator_fim_de_semana: float = regra(maior_que=0)
    ruido_desvio: float = regra(minimo=0)
    p_inicio_chuva: float = regra(minimo=0, maximo=1)
    p_persistencia_chuva: float = regra(minimo=0, maximo=1)
    chuva_alfa: float = regra(maior_que=0)
    chuva_beta: float = regra(maior_que=0)


@dataclass(frozen=True)
class Efeito:
    """Seção [efeito]: mecanismo escondido do gerador. Nunca chega à modelagem."""

    ganho_queda: float = regra(minimo=0)
    queda_max: float = regra(minimo=0, maximo=1)
    fracao_pre: float = regra(minimo=0, maximo=1)
    fracao_comp: float = regra(minimo=0, maximo=1)
    janela_compensacao_min: int = regra(minimo=0)
    p_corrida_continua: float = regra(minimo=0, maximo=1)
    escala: float = regra(minimo=0, maximo=1)


@dataclass(frozen=True)
class Features:
    """Seção [features]."""

    # 1,5 h cobre o pré-jogo e a compensação (dados.md, seção 4.2).
    horizonte_horas: float = regra(minimo=1.5)
    peso_prior: float = regra(minimo=0)
    prior_taxa: float = regra(minimo=0, maximo=1)
    dias_aquecimento: int = regra(minimo=0)


@dataclass(frozen=True)
class Hiperparametros:
    """Uma combinação da grade do modelo."""

    max_iter: int = regra(minimo=1)
    taxa_aprendizado: float = regra(maior_que=0, maximo=1)


@dataclass(frozen=True)
class Modelo:
    """Seção [modelo]."""

    # ADR 0007: grade pequena, no máximo 6 combinações.
    grade: tuple[Hiperparametros, ...] = regra(itens=(1, 6))


@dataclass(frozen=True)
class Avaliacao:
    """Seção [avaliacao]."""

    epsilon_ruido: float = regra(maior_que=0, maximo=1)
    epsilon_mono: float = regra(maior_que=0, maximo=1)
    n_min_faixa: int = regra(minimo=1)
    n_min_grupo_a: int = regra(minimo=1)
    n_min_dias: int = regra(minimo=1)
    bins_calibracao: int = regra(minimo=2)
    reamostras: int = regra(minimo=1)


@dataclass(frozen=True)
class Fator:
    """Seção [fator]."""

    # Piso maior que zero: o fator prioriza, nunca exclui um entregador.
    piso: float = regra(maior_que=0, maximo=1)
    eps: float = regra(maior_que=0)


@dataclass(frozen=True)
class Validacao:
    """Seção [validacao]: limites de volume, que mudam entre o perfil padrão e o de teste."""

    n_dias_min: int = regra(minimo=1)
    n_dias_max: int = regra(minimo=1)
    n_jogos_min: int = regra(minimo=1)
    n_jogos_max: int = regra(minimo=1)
    min_jogos_teste_erro: int = regra(minimo=1)
    min_jogos_teste_alerta: int = regra(minimo=1)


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
    caminho_referencia = caminho.with_name(NOME_REFERENCIA)
    dados, conteudo = _ler(caminho)
    dados_referencia, conteudo_referencia = _ler(caminho_referencia)
    try:
        arquivo = construir(_Arquivo, dados)
        _validar_cruzadas(arquivo)
    except ErroConfig as erro:
        raise ErroConfig(f"{caminho}: {erro}") from erro
    try:
        referencia = construir(Referencia, dados_referencia)
        validar_referencia(referencia, arquivo.jogos.duracao_maxima_min)
    except ErroConfig as erro:
        raise ErroConfig(f"{caminho_referencia}: {erro}") from erro

    secoes = {campo.name: getattr(arquivo, campo.name) for campo in dataclasses.fields(arquivo)}
    if semente is not None:
        if not 0 <= semente <= SEMENTE_MAXIMA:
            raise ErroConfig(f"a semente deve estar entre 0 e {SEMENTE_MAXIMA}, recebido {semente}")
        secoes["geral"] = dataclasses.replace(arquivo.geral, semente=semente)
    return Config(**secoes, referencia=referencia, hash_config=_hash(conteudo, conteudo_referencia))


def _ler(caminho: Path) -> tuple[dict[str, Any], bytes]:
    try:
        conteudo = caminho.read_bytes()
    except FileNotFoundError as erro:
        raise ErroConfig(f"arquivo de configuração não encontrado: {caminho}") from erro
    except OSError as erro:
        raise ErroConfig(f"não foi possível ler o arquivo de configuração: {caminho}") from erro
    try:
        return tomllib.loads(conteudo.decode("utf-8-sig")), conteudo
    except UnicodeDecodeError as erro:
        raise ErroConfig(f"{caminho}: o arquivo não está em UTF-8") from erro
    except tomllib.TOMLDecodeError as erro:
        # A mensagem do tomllib é em inglês; só a posição é aproveitada.
        posicao = re.search(r"line (\d+), column (\d+)", str(erro))
        onde = f" na linha {posicao[1]}, coluna {posicao[2]}" if posicao else ""
        raise ErroConfig(f"{caminho}: erro de sintaxe TOML{onde}") from erro


def _hash(*conteudos: bytes) -> str:
    # CRLF vira LF para o mesmo commit ter o mesmo hash no Windows e no Linux.
    partes = (hashlib.sha256(c.replace(b"\r\n", b"\n")).digest() for c in conteudos)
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
    if arquivo.entregadores.taxa_base_minima + arquivo.entregadores.taxa_base_amplitude > 1:
        raise ErroConfig("[entregadores]: taxa_base_minima + taxa_base_amplitude não pode exceder 1")
    if jogos.duracao_minima_min > jogos.duracao_maxima_min:
        raise ErroConfig("[jogos]: duracao_minima_min não pode exceder duracao_maxima_min")
    # Garante no máximo um jogo do time dentro do horizonte H de qualquer hora (dados.md, seção 4.2).
    descanso_minimo = 2 * arquivo.features.horizonte_horas + jogos.duracao_maxima_min / 60
    if jogos.descanso_min_horas < descanso_minimo:
        raise ErroConfig(
            f"[jogos].descanso_min_horas deve ser no mínimo {descanso_minimo:g} (2 x horizonte_horas + duração máxima)"
        )
