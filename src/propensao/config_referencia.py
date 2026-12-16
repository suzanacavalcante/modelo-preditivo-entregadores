"""Tabelas de referência de config/referencia.toml: estrutura e validação (dados.md, seção 8).

As quantidades e os domínios fixos abaixo são o contrato de dados (dados.md, seções 3 e 9), não parâmetros.
"""

import math
import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from propensao.nucleo.erros import ErroConfig
from propensao.nucleo.validacao import regra

N_TIMES = 20
CAMPEONATOS = ("brasileirao", "copa_do_brasil", "libertadores")
TURNOS = ("almoco", "jantar", "noite", "integral")
MINUTOS_DO_DIA = 24 * 60
# Pesos são relativos; o teto só barra erro de digitação que dominaria ou estouraria a soma.
PESO_MAXIMO_TIME = 1_000_000


@dataclass(frozen=True)
class Time:
    """Rótulo de clube com peso relativo fictício."""

    time_id: int
    nome: str
    peso: float = regra(maior_que=0, maximo=PESO_MAXIMO_TIME)


@dataclass(frozen=True)
class Classico:
    """Par de times cujo jogo recebe acréscimo de importância."""

    times: tuple[int, ...] = regra(itens=(2, 2))


@dataclass(frozen=True)
class Fase:
    """Fase de campeonato: peso no sorteio e importância base."""

    nome: str
    peso: float = regra(maior_que=0, maximo=1)
    # Máximo 0,85: 1,0 só é alcançado com o acréscimo de clássico (RF-03).
    importancia_base: float = regra(minimo=0, maximo=0.85)


@dataclass(frozen=True)
class Campeonato:
    """Campeonato: participação no calendário e suas fases."""

    nome: str
    fases: tuple[Fase, ...]
    peso: float = regra(maior_que=0, maximo=1)


@dataclass(frozen=True)
class Horario:
    """Horário de início (HH:MM) e peso dentro do grupo de dias."""

    hora: str
    peso: float = regra(maior_que=0, maximo=1)


@dataclass(frozen=True)
class Slot:
    """Grupo de dias da semana (0 = segunda) de um campeonato e seus horários."""

    campeonato: str
    horarios: tuple[Horario, ...]
    peso_grupo: float = regra(maior_que=0, maximo=1)
    dias: tuple[int, ...] = regra(minimo=0, maximo=6)


@dataclass(frozen=True)
class Turno:
    """Turno de trabalho: peso nas cotas e horas do dia cobertas."""

    nome: str
    peso: float = regra(maior_que=0, maximo=1)
    horas: tuple[int, ...] = regra(minimo=0, maximo=23)


@dataclass(frozen=True)
class Referencia:
    """Conteúdo de referencia.toml. A ordem das listas faz parte dos dados: não reordenar."""

    times: tuple[Time, ...]
    classicos: tuple[Classico, ...]
    turnos: tuple[Turno, ...]
    campeonatos: tuple[Campeonato, ...]
    slots: tuple[Slot, ...]


def validar_referencia(referencia: Referencia, duracao_maxima_min: int) -> None:
    """Valida as regras que cruzam linhas das tabelas de referência.

    Args:
        referencia: tabelas já convertidas.
        duracao_maxima_min: maior duração de jogo configurada, em minutos.

    Raises:
        ErroConfig: na primeira regra violada.
    """
    _validar_times(referencia)
    _validar_campeonatos(referencia)
    _validar_slots(referencia, duracao_maxima_min)
    _validar_turnos(referencia)


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise ErroConfig(mensagem)


def _somar_um(pesos: Iterable[float], do_que: str) -> None:
    soma = math.fsum(pesos)
    _exigir(math.isclose(soma, 1, abs_tol=1e-9), f"a soma dos pesos {do_que} deve ser 1 (é {soma:.12g})")


def _sem_repeticao(itens: Sequence[object], mensagem: str) -> None:
    _exigir(len(set(itens)) == len(itens), mensagem)


def _validar_times(referencia: Referencia) -> None:
    ids = [time.time_id for time in referencia.times]
    _exigir(ids == list(range(1, N_TIMES + 1)), f"os ids dos times devem ser 1 a {N_TIMES}, em ordem")
    nomes = [unicodedata.normalize("NFKC", time.nome).strip().casefold() for time in referencia.times]
    _sem_repeticao(nomes, "há nomes de times repetidos (ignorando maiúsculas e espaços)")
    pares: list[set[int]] = []
    for classico in referencia.classicos:
        par = set(classico.times)
        _exigir(par <= set(ids), f"clássico com time inexistente: {list(classico.times)}")
        _exigir(len(par) == 2, f"clássico de um time contra ele mesmo: {list(classico.times)}")
        _exigir(par not in pares, f"clássico repetido: {list(classico.times)}")
        pares.append(par)


def _validar_campeonatos(referencia: Referencia) -> None:
    nomes = sorted(campeonato.nome for campeonato in referencia.campeonatos)
    _exigir(nomes == sorted(CAMPEONATOS), f"os campeonatos devem ser exatamente {', '.join(CAMPEONATOS)}")
    _somar_um((c.peso for c in referencia.campeonatos), "dos campeonatos")
    for campeonato in referencia.campeonatos:
        _sem_repeticao([f.nome for f in campeonato.fases], f"há fases repetidas em '{campeonato.nome}'")
        _somar_um((f.peso for f in campeonato.fases), f"das fases de '{campeonato.nome}'")


def _validar_slots(referencia: Referencia, duracao_maxima_min: int) -> None:
    for slot in referencia.slots:
        _exigir(slot.campeonato in CAMPEONATOS, f"slot de campeonato inexistente: '{slot.campeonato}'")
        _sem_repeticao(slot.dias, f"há dias repetidos em um slot de '{slot.campeonato}'")
        _somar_um((h.peso for h in slot.horarios), f"dos horários de '{slot.campeonato}'")
        horas = [h.hora for h in slot.horarios]
        _sem_repeticao(horas, f"há horários repetidos em um slot de '{slot.campeonato}'")
        for horario in slot.horarios:
            _validar_horario(horario.hora, duracao_maxima_min)
    for campeonato in CAMPEONATOS:
        grupos = [s.peso_grupo for s in referencia.slots if s.campeonato == campeonato]
        _somar_um(grupos, f"dos grupos de dias de '{campeonato}'")
        dias = [d for s in referencia.slots if s.campeonato == campeonato for d in s.dias]
        _sem_repeticao(dias, f"há dia repetido entre grupos de '{campeonato}'")


def _validar_horario(hora: str, duracao_maxima_min: int) -> None:
    partes = re.fullmatch(r"([01][0-9]|2[0-3]):([0-5][0-9])", hora)
    if partes is None:
        raise ErroConfig(f"horário inválido: '{hora}' (use HH:MM)")
    fim = int(partes[1]) * 60 + int(partes[2]) + duracao_maxima_min
    _exigir(fim < MINUTOS_DO_DIA, f"o jogo das {hora} com {duracao_maxima_min} min não termina no mesmo dia")


def _validar_turnos(referencia: Referencia) -> None:
    nomes = sorted(turno.nome for turno in referencia.turnos)
    _exigir(nomes == sorted(TURNOS), f"os turnos devem ser exatamente {', '.join(TURNOS)}")
    _somar_um((t.peso for t in referencia.turnos), "dos turnos")
    for turno in referencia.turnos:
        _sem_repeticao(turno.horas, f"há horas repetidas no turno '{turno.nome}'")
