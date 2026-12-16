"""Casos apontados pelo QA no PR #44: lacunas de teste, bordas, entradas absurdas e avisos."""

import logging
from pathlib import Path

import pytest

from propensao.config import carregar_config
from propensao.nucleo.erros import ErroConfig
from tests.apoio_config import copiar_config, definir, substituir
from tests.conftest import RAIZ

PADRAO = RAIZ / "config" / "padrao.toml"


@pytest.fixture
def pasta(tmp_path: Path) -> Path:
    return copiar_config(tmp_path)


def _erro(pasta: Path) -> str:
    with pytest.raises(ErroConfig) as erro:
        carregar_config(pasta / "padrao.toml")
    return str(erro.value)


# Regras que já valiam, mas sem teste que as protegesse.


def test_texto_so_com_espacos(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "geral", "raiz_dados", '"   "')
    assert "[geral].raiz_dados não pode ser vazio" in _erro(pasta)


def test_inteiro_em_campo_float_vira_float(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "fator", "piso", "1")
    assert type(carregar_config(pasta / "padrao.toml").fator.piso) is float


def test_erro_do_arquivo_principal_cita_o_caminho(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "fator", "piso", "2")
    assert _erro(pasta).startswith(f"{(pasta / 'padrao.toml').as_posix()}: ")


def test_taxa_base_somando_exatamente_um_e_aceita(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "entregadores", "taxa_base_amplitude", "0.5")
    carregar_config(pasta / "padrao.toml")


def test_ids_de_times_fora_de_ordem(pasta: Path) -> None:
    referencia = pasta / "referencia.toml"
    for antigo, novo in [("1", "0"), ("2", "1"), ("0", "2")]:
        substituir(referencia, f"time_id = {antigo}, nome", f"time_id = {novo}, nome")
    assert "em ordem" in _erro(pasta)


def test_campeonato_repetido(pasta: Path) -> None:
    referencia = pasta / "referencia.toml"
    substituir(referencia, "peso = 0.55", "peso = 0.45")
    fase = '{ nome = "r", peso = 1.0, importancia_base = 0.3 }'
    extra = f'\n[[campeonatos]]\nnome = "brasileirao"\npeso = 0.10\nfases = [{fase}]\n'
    referencia.write_text(referencia.read_text(encoding="utf-8") + extra, encoding="utf-8")
    assert "os campeonatos devem ser exatamente" in _erro(pasta)


def test_turno_repetido(pasta: Path) -> None:
    referencia = pasta / "referencia.toml"
    substituir(referencia, "peso = 0.40, horas", "peso = 0.30, horas")
    substituir(referencia, "turnos = [\n", 'turnos = [\n    { nome = "almoco", peso = 0.10, horas = [11] },\n')
    assert "os turnos devem ser exatamente" in _erro(pasta)


@pytest.mark.parametrize("peso", ["0.5505", "0.549999"])
def test_soma_um_pouco_fora_e_recusada(pasta: Path, peso: str) -> None:
    substituir(pasta / "referencia.toml", "peso = 0.55", f"peso = {peso}")
    assert "soma dos pesos" in _erro(pasta)


def test_soma_com_erro_de_ponto_flutuante_e_aceita(pasta: Path) -> None:
    substituir(pasta / "referencia.toml", "peso = 0.55", "peso = 0.5500000000001")
    carregar_config(pasta / "padrao.toml")


def test_mensagem_de_soma_mostra_a_diferenca(pasta: Path) -> None:
    substituir(pasta / "referencia.toml", "peso = 0.20, horas", "peso = 0.2000001, horas")
    assert "(é 1.0000001)" in _erro(pasta)


# Borda exata do descanso mínimo.


def _descanso(pasta: Path, horizonte: str, duracao: str, descanso: str) -> None:
    arquivo = pasta / "padrao.toml"
    definir(arquivo, "features", "horizonte_horas", horizonte)
    definir(arquivo, "jogos", "duracao_maxima_min", duracao)
    definir(arquivo, "jogos", "descanso_min_horas", descanso)


@pytest.mark.parametrize(
    ("horizonte", "duracao", "descanso"),
    [("1.6", "111", "5.05"), ("3.0", "110", "7.83333333333")],
)
def test_borda_exata_do_descanso_e_aceita(pasta: Path, horizonte: str, duracao: str, descanso: str) -> None:
    _descanso(pasta, horizonte, duracao, descanso)
    carregar_config(pasta / "padrao.toml")


def test_descanso_abaixo_da_borda_e_recusado(pasta: Path) -> None:
    _descanso(pasta, "1.6", "111", "5.04")
    assert "deve ser no mínimo 5.05 " in _erro(pasta)


def test_minimo_informado_na_mensagem_e_aceito(pasta: Path) -> None:
    _descanso(pasta, "3.0", "110", "7.8333")
    assert "deve ser no mínimo 7.83333333333 " in _erro(pasta)


# Entradas absurdas viram ErroConfig.


@pytest.mark.parametrize(
    "valor",
    ["1" + "0" * 400, "0x" + "f" * 5000, "9223372036854775808", "-9223372036854775809"],
)
def test_inteiro_fora_de_64_bits(pasta: Path, valor: str) -> None:
    definir(pasta / "padrao.toml", "features", "peso_prior", valor)
    assert "[features].peso_prior é um número grande demais" in _erro(pasta)


def test_inteiro_enorme_em_lista_da_referencia(pasta: Path) -> None:
    substituir(pasta / "referencia.toml", "times = [1, 2]", "times = [1, 0x" + "f" * 5000 + "]")
    assert "número grande demais" in _erro(pasta)


def test_inteiro_com_mais_de_4300_digitos(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "features", "peso_prior", "1" * 5000)
    assert "número grande demais" in _erro(pasta)


def test_aninhamento_excessivo(tmp_path: Path) -> None:
    arquivo = tmp_path / "x.toml"
    arquivo.write_text("a = " + "[" * 100_000 + "]" * 100_000, encoding="utf-8")
    with pytest.raises(ErroConfig, match="aninhamento excessivo"):
        carregar_config(arquivo)


@pytest.mark.parametrize("caminho", ["", ".", RAIZ.anchor])
def test_caminho_sem_nome_de_arquivo(caminho: str) -> None:
    with pytest.raises(ErroConfig, match="não é um arquivo de configuração"):
        carregar_config(Path(caminho))


def test_caminho_com_nul() -> None:
    with pytest.raises(ErroConfig, match="não foi possível ler"):
        carregar_config(Path("a\0b.toml"))


# Valores incoerentes.


@pytest.mark.parametrize(
    ("antigo", "novo", "trecho"),
    [
        ("dias = [2]", "dias = [5]", "dia repetido entre grupos de 'brasileirao'"),
        ('hora = "18:30"', 'hora = "16:00"', "horários repetidos em um slot de 'brasileirao'"),
        ('nome = "Corinthians"', 'nome = " flamengo "', "nomes de times repetidos"),
        ('nome = "Corinthians"', 'nome = "FLAMENGO"', "nomes de times repetidos"),
        ('nome = "Corinthians"', 'nome = "\\u200b"', "times[2].nome não pode conter caractere invisível"),
        ('nome = "Corinthians"', 'nome = "Flamengo\\u200b"', "não pode conter caractere invisível"),
        ("peso = 40", "peso = 1e308", "times[1].peso deve ser no máximo 1000000"),
    ],
)
def test_referencia_incoerente(pasta: Path, antigo: str, novo: str, trecho: str) -> None:
    substituir(pasta / "referencia.toml", antigo, novo)
    assert trecho in _erro(pasta)


def test_nul_em_raiz_dados(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "geral", "raiz_dados", '"da\\u0000ta"')
    assert "[geral].raiz_dados não pode conter caractere invisível" in _erro(pasta)


def test_aquecimento_tem_de_sobrar_dia(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "features", "dias_aquecimento", "179")
    carregar_config(pasta / "padrao.toml")
    definir(pasta / "padrao.toml", "features", "dias_aquecimento", "180")
    assert "[features].dias_aquecimento deve ser menor que [geral].n_dias" in _erro(pasta)


def test_alerta_nao_passa_do_maximo_de_jogos(pasta: Path) -> None:
    definir(pasta / "padrao.toml", "validacao", "min_jogos_teste_alerta", "350")
    carregar_config(pasta / "padrao.toml")
    definir(pasta / "padrao.toml", "validacao", "min_jogos_teste_alerta", "351")
    assert "min_jogos_teste_alerta não pode exceder n_jogos_max" in _erro(pasta)


# Limites afrouxados: só com opt-in explícito, e ainda assim com aviso (U4).

LIMITES_AFROUXADOS = [
    ("n_dias_min", 149, 150),
    ("n_dias_max", 181, 180),
    ("n_jogos_min", 249, 250),
    ("n_jogos_max", 351, 350),
    ("min_jogos_teste_erro", 29, 30),
    ("min_jogos_teste_alerta", 49, 50),
]


def _avisos(caplog: pytest.LogCaptureFixture, arquivo: Path) -> list[str]:
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="propensao"):
        carregar_config(arquivo)
    return [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]


def _permitir(arquivo: Path) -> None:
    definir(arquivo, "validacao", "permitir_limites_frouxos", "true")


def test_so_o_perfil_de_teste_permite_limites_frouxos() -> None:
    assert carregar_config(PADRAO).validacao.permitir_limites_frouxos is False
    assert carregar_config(RAIZ / "config" / "teste.toml").validacao.permitir_limites_frouxos is True


@pytest.mark.parametrize(("chave", "valor", "requisito"), LIMITES_AFROUXADOS)
def test_limite_afrouxado_sem_a_chave_e_recusado(pasta: Path, chave: str, valor: int, requisito: int) -> None:
    definir(pasta / "padrao.toml", "validacao", chave, str(valor))
    mensagem = _erro(pasta)
    assert mensagem.startswith(f"{(pasta / 'padrao.toml').as_posix()}: [validacao] afrouxa os limites dos requisitos (")
    assert f"({chave} = {valor} (requisito: {requisito}))" in mensagem
    assert "só é aceito com permitir_limites_frouxos = true" in mensagem


@pytest.mark.parametrize(("chave", "valor", "requisito"), LIMITES_AFROUXADOS)
def test_limite_afrouxado_com_a_chave_carrega_e_avisa(
    pasta: Path, caplog: pytest.LogCaptureFixture, chave: str, valor: int, requisito: int
) -> None:
    arquivo = pasta / "padrao.toml"
    definir(arquivo, "validacao", chave, str(valor))
    _permitir(arquivo)
    [aviso] = _avisos(caplog, arquivo)
    assert aviso.endswith(f": {chave} = {valor} (requisito: {requisito})")


def test_padrao_nao_avisa(caplog: pytest.LogCaptureFixture) -> None:
    assert _avisos(caplog, PADRAO) == []


def test_chave_ligada_sem_afrouxar_nao_avisa(pasta: Path, caplog: pytest.LogCaptureFixture) -> None:
    _permitir(pasta / "padrao.toml")
    assert _avisos(caplog, pasta / "padrao.toml") == []


def test_perfil_de_teste_lista_o_que_afrouxou(caplog: pytest.LogCaptureFixture) -> None:
    [aviso] = _avisos(caplog, RAIZ / "config" / "teste.toml")
    assert "n_dias_min = 30 (requisito: 150)" in aviso
    assert "n_jogos_min = 40 (requisito: 250)" in aviso
    assert "min_jogos_teste_erro = 3 (requisito: 30)" in aviso
    assert "n_dias_max" not in aviso


def test_limite_mais_rigido_nao_exige_a_chave(pasta: Path, caplog: pytest.LogCaptureFixture) -> None:
    definir(pasta / "padrao.toml", "validacao", "n_dias_min", "160")
    definir(pasta / "padrao.toml", "validacao", "min_jogos_teste_erro", "31")
    assert _avisos(caplog, pasta / "padrao.toml") == []


# Hash.


def test_hash_ignora_bom(pasta: Path) -> None:
    antes = carregar_config(pasta / "padrao.toml").hash_config
    for arquivo in pasta.glob("*.toml"):
        arquivo.write_bytes(b"\xef\xbb\xbf" + arquivo.read_bytes())
    assert carregar_config(pasta / "padrao.toml").hash_config == antes
