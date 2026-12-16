"""Seções do arquivo principal: campos e limites de cada parâmetro (dados.md, seção 5)."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from propensao.nucleo.aleatorio import SEMENTE_MAXIMA
from propensao.nucleo.validacao import regra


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

    # Opt-in: sem ele, um limite mais frouxo que o dos requisitos é erro (só o perfil de teste o liga).
    permitir_limites_frouxos: bool
    n_dias_min: int = regra(minimo=1)
    n_dias_max: int = regra(minimo=1)
    n_jogos_min: int = regra(minimo=1)
    n_jogos_max: int = regra(minimo=1)
    min_jogos_teste_erro: int = regra(minimo=1)
    min_jogos_teste_alerta: int = regra(minimo=1)
