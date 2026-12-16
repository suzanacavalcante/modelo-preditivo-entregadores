"""Um teste por regra de validação, com mensagem em português e valores de borda."""

from pathlib import Path

import pytest

from propensao.config import carregar_config
from propensao.nucleo.erros import ErroConfig
from tests.apoio_config import copiar_config, definir, substituir

Alteracao = tuple[str, str, str]


def _carregar(tmp_path: Path, *alteracoes: Alteracao) -> None:
    pasta = copiar_config(tmp_path)
    for secao, chave, valor in alteracoes:
        definir(pasta / "padrao.toml", secao, chave, valor)
    carregar_config(pasta / "padrao.toml")


def _rejeita(tmp_path: Path, trecho: str, *alteracoes: Alteracao) -> None:
    with pytest.raises(ErroConfig) as erro:
        _carregar(tmp_path, *alteracoes)
    assert trecho in str(erro.value)


ACEITOS = [
    [("geral", "n_dias", "150")],
    [("geral", "n_dias", "180")],
    [("jogos", "n", "250")],
    [("jogos", "n", "350")],
    [("features", "horizonte_horas", "1.5")],
    # 2 x 3 h + 120 min = 8 h
    [("jogos", "descanso_min_horas", "8")],
    [("geral", "semente", "0")],
    [("geral", "semente", "4294967295")],
    [("fator", "piso", "1")],
    [("efeito", "escala", "0")],
    [("validacao", "min_jogos_teste_erro", "50")],
    [("jogos", "duracao_maxima_min", "105")],
]


@pytest.mark.parametrize("alteracoes", ACEITOS)
def test_aceita_valores_de_borda(tmp_path: Path, alteracoes: list[Alteracao]) -> None:
    _carregar(tmp_path, *alteracoes)


REJEITADOS = [
    ("geral", "n_dias", "149", "[geral].n_dias deve estar entre 150 e 180"),
    ("geral", "n_dias", "181", "[geral].n_dias deve estar entre 150 e 180"),
    ("jogos", "n", "249", "[jogos].n deve estar entre 250 e 350"),
    ("jogos", "n", "351", "[jogos].n deve estar entre 250 e 350"),
    ("features", "horizonte_horas", "1.49", "[features].horizonte_horas deve ser no mínimo 1.5"),
    ("jogos", "descanso_min_horas", "7.99", "[jogos].descanso_min_horas deve ser no mínimo 8"),
    ("geral", "semente", "-1", "[geral].semente deve ser no mínimo 0"),
    ("geral", "semente", "4294967296", "[geral].semente deve ser no máximo 4294967295"),
    ("geral", "raiz_dados", '""', "[geral].raiz_dados não pode ser vazio"),
    ("geral", "raiz_dados", "1", "[geral].raiz_dados deve ser um texto"),
    ("modelo", "grade", "1", "[modelo].grade deve ser uma lista"),
    ("geral", "data_inicio", '"2030-01-07"', "[geral].data_inicio deve ser uma data"),
    ("geral", "data_inicio", "2030-01-07T10:00:00", "[geral].data_inicio deve ser uma data"),
    ("geral", "gravar_verdade_latente", "1", "[geral].gravar_verdade_latente deve ser verdadeiro ou falso"),
    ("entregadores", "n", "0", "[entregadores].n deve ser no mínimo 1"),
    ("entregadores", "n", "1.5", "[entregadores].n deve ser um número inteiro"),
    ("entregadores", "n", "true", "[entregadores].n deve ser um número inteiro"),
    ("entregadores", "fracao_sem_time", "1.01", "[entregadores].fracao_sem_time deve ser no máximo 1"),
    ("entregadores", "fanatismo_alfa", "0", "[entregadores].fanatismo_alfa deve ser maior que 0"),
    ("entregadores", "taxa_base_amplitude", "0.6", "taxa_base_minima + taxa_base_amplitude"),
    ("jogos", "p_classico", "-0.1", "[jogos].p_classico deve ser no mínimo 0"),
    ("jogos", "acrescimo_classico", "0", "[jogos].acrescimo_classico deve ser maior que 0"),
    ("jogos", "duracao_minima_min", "104", "[jogos].duracao_minima_min deve ser no mínimo 105"),
    ("jogos", "duracao_maxima_min", "121", "[jogos].duracao_maxima_min deve ser no máximo 120"),
    ("jogos", "max_tentativas", "0", "[jogos].max_tentativas deve ser no mínimo 1"),
    ("contexto", "p_inicio_chuva", "1.1", "[contexto].p_inicio_chuva deve ser no máximo 1"),
    ("contexto", "pico_jantar_desvio", "0", "[contexto].pico_jantar_desvio deve ser maior que 0"),
    ("contexto", "demanda_base", "nan", "[contexto].demanda_base deve ser um número finito"),
    ("contexto", "demanda_base", '"0.1"', "[contexto].demanda_base deve ser um número"),
    ("efeito", "ganho_queda", "-1", "[efeito].ganho_queda deve ser no mínimo 0"),
    ("efeito", "queda_max", "1.1", "[efeito].queda_max deve ser no máximo 1"),
    ("efeito", "p_corrida_continua", "1.1", "[efeito].p_corrida_continua deve ser no máximo 1"),
    ("features", "prior_taxa", "1.1", "[features].prior_taxa deve ser no máximo 1"),
    ("features", "peso_prior", "-1", "[features].peso_prior deve ser no mínimo 0"),
    ("avaliacao", "bins_calibracao", "1", "[avaliacao].bins_calibracao deve ser no mínimo 2"),
    ("avaliacao", "reamostras", "0", "[avaliacao].reamostras deve ser no mínimo 1"),
    ("avaliacao", "epsilon_mono", "0", "[avaliacao].epsilon_mono deve ser maior que 0"),
    ("fator", "piso", "1.1", "[fator].piso deve ser no máximo 1"),
    ("fator", "piso", "0", "[fator].piso deve ser maior que 0"),
    ("fator", "eps", "0", "[fator].eps deve ser maior que 0"),
    ("validacao", "min_jogos_teste_erro", "51", "min_jogos_teste_erro não pode exceder min_jogos_teste_alerta"),
    ("validacao", "n_dias_min", "181", "n_dias_min não pode exceder n_dias_max"),
    ("validacao", "n_jogos_min", "351", "n_jogos_min não pode exceder n_jogos_max"),
]


@pytest.mark.parametrize(("secao", "chave", "valor", "trecho"), REJEITADOS)
def test_rejeita_valor_invalido(tmp_path: Path, secao: str, chave: str, valor: str, trecho: str) -> None:
    _rejeita(tmp_path, trecho, (secao, chave, valor))


def test_duracao_minima_maior_que_a_maxima(tmp_path: Path) -> None:
    _rejeita(
        tmp_path,
        "duracao_minima_min não pode exceder duracao_maxima_min",
        ("jogos", "duracao_minima_min", "115"),
        ("jogos", "duracao_maxima_min", "110"),
    )


@pytest.mark.parametrize("combinacoes", [0, 7])
def test_grade_de_hiperparametros_tem_de_1_a_6_combinacoes(tmp_path: Path, combinacoes: int) -> None:
    itens = ", ".join(["{ max_iter = 100, taxa_aprendizado = 0.1 }"] * combinacoes)
    _rejeita(tmp_path, "[modelo].grade deve ter de 1 a 6", ("modelo", "grade", f"[{itens}]"))


def test_seis_combinacoes_sao_aceitas(tmp_path: Path) -> None:
    itens = ", ".join(["{ max_iter = 100, taxa_aprendizado = 0.1 }"] * 6)
    _carregar(tmp_path, ("modelo", "grade", f"[{itens}]"))


def test_item_de_lista_invalido_indica_a_posicao(tmp_path: Path) -> None:
    valor = "[{ max_iter = 0, taxa_aprendizado = 0.1 }]"
    _rejeita(tmp_path, "[modelo].grade[1].max_iter deve ser no mínimo 1", ("modelo", "grade", valor))


def test_chave_ausente(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    definir(pasta / "padrao.toml", "fator", "piso", None)
    with pytest.raises(ErroConfig, match=r"\[fator\]: falta a chave 'piso'"):
        carregar_config(pasta / "padrao.toml")


def test_chave_desconhecida(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    substituir(pasta / "padrao.toml", "[fator]\n", "[fator]\npisso = 0.3\n")
    with pytest.raises(ErroConfig, match=r"\[fator\]: chave desconhecida 'pisso'"):
        carregar_config(pasta / "padrao.toml")


def test_secao_ausente(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    substituir(pasta / "padrao.toml", "[fator]\npiso = 0.3\neps = 1e-6\n", "")
    with pytest.raises(ErroConfig, match="falta a chave 'fator'"):
        carregar_config(pasta / "padrao.toml")


def test_secao_que_nao_e_tabela(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    arquivo = pasta / "padrao.toml"
    texto = arquivo.read_text(encoding="utf-8")
    inicio, resto = texto.index("[fator]"), texto[texto.index("[fator]") :]
    fim = inicio + resto.index("\n[", 1)
    arquivo.write_text("fator = 1\n" + texto[:inicio] + texto[fim:], encoding="utf-8")
    with pytest.raises(ErroConfig, match=r"\[fator\] deve ser uma tabela"):
        carregar_config(arquivo)


def test_arquivo_inexistente(tmp_path: Path) -> None:
    with pytest.raises(ErroConfig, match="arquivo de configuração não encontrado"):
        carregar_config(tmp_path / "nao_existe.toml")


def test_referencia_ausente(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    (pasta / "referencia.toml").unlink()
    with pytest.raises(ErroConfig, match=r"arquivo de configuração não encontrado: .*referencia\.toml"):
        carregar_config(pasta / "padrao.toml")


def test_caminho_que_e_pasta(tmp_path: Path) -> None:
    with pytest.raises(ErroConfig, match="não foi possível ler"):
        carregar_config(tmp_path)


def test_toml_com_erro_de_sintaxe(tmp_path: Path) -> None:
    arquivo = tmp_path / "x.toml"
    arquivo.write_text("[geral]\nsemente = = 1\n", encoding="utf-8")
    with pytest.raises(ErroConfig, match="erro de sintaxe TOML.*linha 2"):
        carregar_config(arquivo)


def test_arquivo_fora_de_utf8(tmp_path: Path) -> None:
    arquivo = tmp_path / "x.toml"
    arquivo.write_bytes(b'[geral]\nraiz_dados = "\xe7"\n')
    with pytest.raises(ErroConfig, match="UTF-8"):
        carregar_config(arquivo)


def test_aceita_bom(tmp_path: Path) -> None:
    pasta = copiar_config(tmp_path)
    arquivo = pasta / "padrao.toml"
    arquivo.write_bytes(b"\xef\xbb\xbf" + arquivo.read_bytes())
    carregar_config(arquivo)
