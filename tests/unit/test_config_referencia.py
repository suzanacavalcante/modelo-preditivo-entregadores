"""Validação das tabelas de referência (dados.md, seção 8)."""

from pathlib import Path

import pytest

from propensao.config import carregar_config
from propensao.nucleo.erros import ErroConfig
from tests.apoio_config import copiar_config, definir, substituir
from tests.conftest import RAIZ

REJEITADOS = [
    ("time_id = 2, nome", "time_id = 1, nome", "ids dos times devem ser 1 a 20, em ordem"),
    ("time_id = 2, nome", "time_id = 21, nome", "ids dos times devem ser 1 a 20, em ordem"),
    ('nome = "Corinthians"', 'nome = "Flamengo"', "nomes de times repetidos"),
    ('nome = "Corinthians"', 'nome = ""', "times[2].nome não pode ser vazio"),
    ("peso = 40", "peso = 0", "times[1].peso deve ser maior que 0"),
    ("times = [1, 2]", "times = [1, 99]", "clássico com time inexistente"),
    ("times = [1, 2]", "times = [1, 1]", "clássico de um time contra ele mesmo"),
    ("times = [1, 2]", "times = [6, 1]", "clássico repetido"),
    ("times = [1, 2]", "times = [1]", "classicos[1].times deve ter 2 itens"),
    ('nome = "brasileirao"', 'nome = "serie_b"', "campeonatos devem ser"),
    ("peso = 0.55", "peso = 0.56", "soma dos pesos dos campeonatos deve ser 1"),
    ('nome = "final", peso = 0.10', 'nome = "final", peso = 0.11', "soma dos pesos das fases de 'copa_do_brasil'"),
    ('nome = "quartas", peso = 0.30', 'nome = "oitavas", peso = 0.30', "fases repetidas em 'copa_do_brasil'"),
    ("importancia_base = 0.85", "importancia_base = 0.86", "importancia_base deve ser no máximo 0.85"),
    ("importancia_base = 0.30", "importancia_base = -0.1", "importancia_base deve ser no mínimo 0"),
    ("peso_grupo = 0.7", "peso_grupo = 0.6", "soma dos pesos dos grupos de dias de 'brasileirao'"),
    ('hora = "16:00", peso = 0.3', 'hora = "16:00", peso = 0.2', "soma dos pesos dos horários de 'brasileirao'"),
    ('hora = "16:00"', 'hora = "24:00"', "horário inválido"),
    ('hora = "16:00"', 'hora = "16h"', "horário inválido"),
    # 22:00 + 120 min termina à meia-noite, já no dia seguinte
    ('hora = "16:00"', 'hora = "22:00"', "não termina no mesmo dia"),
    ("dias = [5, 6]", "dias = [5, 7]", "slots[1].dias[2] deve ser no máximo 6"),
    ("dias = [5, 6]", "dias = [5, 5]", "dias repetidos"),
    ("dias = [5, 6]", "dias = []", "slots[1].dias não pode ser vazio"),
    ('campeonato = "brasileirao"', 'campeonato = "serie_b"', "slot de campeonato inexistente"),
    ('nome = "almoco"', 'nome = "manha"', "turnos devem ser"),
    ("peso = 0.20, horas", "peso = 0.21, horas", "soma dos pesos dos turnos deve ser 1"),
    ("horas = [11, 12, 13, 14]", "horas = [11, 24]", "turnos[1].horas[2] deve ser no máximo 23"),
    ("horas = [11, 12, 13, 14]", "horas = [11, 11]", "horas repetidas"),
    ("horas = [11, 12, 13, 14]", "horas = []", "turnos[1].horas não pode ser vazio"),
]


@pytest.mark.parametrize(("antigo", "novo", "trecho"), REJEITADOS)
def test_rejeita_referencia_invalida(tmp_path: Path, antigo: str, novo: str, trecho: str) -> None:
    pasta = copiar_config(tmp_path)
    substituir(pasta / "referencia.toml", antigo, novo)
    with pytest.raises(ErroConfig) as erro:
        carregar_config(pasta / "padrao.toml")
    assert trecho in str(erro.value)
    assert "referencia.toml" in str(erro.value)


def test_jogo_que_termina_um_minuto_antes_da_meia_noite_e_aceito(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    substituir(pasta / "referencia.toml", 'hora = "16:00"', 'hora = "21:59"')
    carregar_config(pasta / "padrao.toml")


def test_termino_no_mesmo_dia_usa_a_duracao_configurada(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    substituir(pasta / "referencia.toml", 'hora = "16:00"', 'hora = "22:00"')
    definir(pasta / "padrao.toml", "jogos", "duracao_maxima_min", "119")
    carregar_config(pasta / "padrao.toml")


def test_quantidade_de_times_e_vinte(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    referencia = pasta / "referencia.toml"
    linhas = referencia.read_text(encoding="utf-8").splitlines(keepends=True)
    referencia.write_text("".join(linha for linha in linhas if "time_id = 20," not in linha), encoding="utf-8")
    with pytest.raises(ErroConfig, match="ids dos times devem ser 1 a 20"):
        carregar_config(pasta / "padrao.toml")


def test_referencia_reproduz_a_especificacao() -> None:
    ref = carregar_config(RAIZ / "config" / "padrao.toml").referencia
    assert {c.nome: c.peso for c in ref.campeonatos} == {
        "brasileirao": 0.55,
        "copa_do_brasil": 0.20,
        "libertadores": 0.25,
    }
    fases = {c.nome: [(f.nome, f.peso, f.importancia_base) for f in c.fases] for c in ref.campeonatos}
    assert fases["brasileirao"] == [("rodada", 1.0, 0.30)]
    assert fases["copa_do_brasil"] == [
        ("oitavas", 0.40, 0.50),
        ("quartas", 0.30, 0.65),
        ("semifinal", 0.20, 0.80),
        ("final", 0.10, 0.85),
    ]
    assert fases["libertadores"] == [
        ("grupos", 0.50, 0.45),
        ("oitavas", 0.25, 0.60),
        ("quartas", 0.15, 0.70),
        ("semifinal", 0.07, 0.80),
        ("final", 0.03, 0.85),
    ]
    assert {t.nome: (t.peso, t.horas) for t in ref.turnos} == {
        "almoco": (0.20, (11, 12, 13, 14)),
        "jantar": (0.25, (18, 19, 20, 21, 22)),
        "noite": (0.15, (20, 21, 22, 23, 0, 1)),
        "integral": (0.40, tuple(range(11, 23))),
    }
    slots = {(s.campeonato, s.dias, s.peso_grupo): [(h.hora, h.peso) for h in s.horarios] for s in ref.slots}
    meio_de_semana = [("19:00", 0.4), ("21:30", 0.6)]
    assert slots == {
        ("brasileirao", (5, 6), 0.7): [("16:00", 0.3), ("18:30", 0.4), ("21:00", 0.3)],
        ("brasileirao", (2,), 0.3): meio_de_semana,
        ("copa_do_brasil", (1, 2, 3), 1.0): meio_de_semana,
        ("libertadores", (1, 2, 3), 1.0): meio_de_semana,
    }
