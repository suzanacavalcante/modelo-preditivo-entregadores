"""Regras de caminho do log, com bases Windows, POSIX e UNC em qualquer sistema."""

from pathlib import PurePosixPath, PureWindowsPath

import pytest

from propensao.infra.saneamento import Saneador

PROJETO = PureWindowsPath(r"E:\trabalho\proj")
WINDOWS = Saneador(PROJETO)
LINUX = Saneador(PurePosixPath("/app"))
UNC = Saneador(PureWindowsPath(r"\\srv\share\proj"))


@pytest.mark.parametrize(
    "caminho",
    [
        r"C:\Users\joao souza\x.csv",
        r"C:\Users\Maria d'Ávila\x.csv",
        r"D:\Clientes\acme ltda\a.csv",
        r"c:/users/fulano/x.csv",
        r"\\servidor\compart\a.csv",
        "/home/fulano/a.csv",
        "x)/srv/e/a.csv",
        "[x]/srv/e/a.csv",
        "</srv/e/a.csv>",
        "path:/srv/e/a.csv",
        r"D:empresa\a.csv",
        r"D:\a.csv",
        r"\\?\C:\e\a.csv",
        r"\\?\UNC\servidor\e\a.csv",
        "file:///srv/e/a.csv",
        "file:///a.csv",
        r"\empresa\a.csv",
        "'D:\\empresa\\minha pasta\\a.csv'",
        repr(r"D:\empresa\a.csv"),
    ],
)
def test_caminho_desconhecido_apaga_o_resto_do_trecho(caminho: str) -> None:
    saida = WINDOWS.texto(f"falha em {caminho} depois de Maria\ne outra linha")
    assert saida.startswith("falha em ")
    assert saida.endswith("<caminho externo>")
    for vazado in ("joao", "souza", "Maria", "acme", "fulano", "servidor", "srv", "empresa", "a.csv", "C:", "D:"):
        assert vazado not in saida


@pytest.mark.parametrize(
    "texto",
    [
        "R$/h e km /h com 50 corridas /dia",
        "a razao /2 e /3",
        "(a+b)/(c+d) e [fator]/x",
        "min/max, 3 / 4 e home/office",
        "veja https://exemplo.org/a/b e </tag>",
        "lido data/sintetico/jogos.csv e ~/notas/a.txt",
    ],
)
def test_texto_que_nao_e_caminho_absoluto_fica_intacto(texto: str) -> None:
    assert WINDOWS.texto(texto) == texto


@pytest.mark.parametrize(
    "texto",
    [
        # Limites conhecidos (ADR 0012): passam inteiros.
        "../maria souza/a.toml",
        "d./srv/e/a.csv",
        "c-/srv/e/a.csv",
        "em /segredo agora",
        "/minha pasta/a.csv",
    ],
)
def test_limites_conhecidos(texto: str) -> None:
    assert WINDOWS.texto(texto) == texto


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (r"e:\TRABALHO\PROJ\a b\x.csv: falhou", r"a b\x.csv: falhou"),
        (r"base 'E:\trabalho\proj'", "base '.'"),
        (r"base E:\trabalho\proj.", "base .."),
        (r"\\?\E:\trabalho\proj\a.csv", "<caminho externo>"),
        (r"E:\trabalho\proj-outro\a.csv", "<caminho externo>"),
        (r"E:\trabalho\proj.bak\a.csv", "<caminho externo>"),
        (r"E:\trabalho\proj - cópia\a.csv", "<caminho externo>"),
    ],
)
def test_base_relativa_e_fronteira(texto: str, esperado: str) -> None:
    assert WINDOWS.texto(texto) == esperado


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("/app/data/a.csv", "data/a.csv"),
        ("de /var/app/dados.csv", "de <caminho externo>"),
        ("projeto/src/app/x.py", "projeto/src/app/x.py"),
        ("em '/app/b.csv'", "em 'b.csv'"),
        ("/APP/sub/a.csv", "<caminho externo>"),
    ],
)
def test_base_posix_curta_so_casa_no_inicio(texto: str, esperado: str) -> None:
    assert LINUX.texto(texto) == esperado


def test_base_unc() -> None:
    dentro = PureWindowsPath(r"\\srv\share\proj\data\sintetico\a.csv")
    assert UNC.caminho(dentro) == "data/sintetico/a.csv"
    assert UNC.texto(str(dentro)) == r"data\sintetico\a.csv"
    assert UNC.texto(repr(str(dentro))) == r"'data\\sintetico\\a.csv'"
    assert UNC.texto(r"\\srv\share\outro\a.csv") == "<caminho externo>"


def test_objetos_de_caminho() -> None:
    assert LINUX.caminho(PurePosixPath("/app/data/a.csv")) == "data/a.csv"
    assert LINUX.caminho(PurePosixPath("/var/minha pasta/a.csv")) == "<externo>/a.csv"
    assert LINUX.caminho(PurePosixPath("/home/fulano")) == "<externo>/usuario"
    assert LINUX.caminho(PurePosixPath("/app/../etc/a")) == "<externo>/a"
    assert LINUX.caminho(PurePosixPath("data/a.csv")) == "data/a.csv"
    assert WINDOWS.caminho(PureWindowsPath(r"e:\TRABALHO\proj\a b\x.csv")) == "a b/x.csv"
    assert WINDOWS.caminho(PureWindowsPath(r"C:\Users\Maria Souza")) == "<externo>/usuario"


@pytest.mark.parametrize(
    ("base", "externo"),
    [
        (PurePosixPath("/"), PurePosixPath("/home/maria souza/cfg/a.csv")),
        (PureWindowsPath("C:\\"), PureWindowsPath(r"C:\Users\Maria Souza\x\a.csv")),
        (PureWindowsPath(r"\\srv\share"), PureWindowsPath(r"\\srv\share\maria\a.csv")),
    ],
)
def test_raiz_nao_serve_de_base(base: PurePosixPath, externo: PurePosixPath) -> None:
    assert Saneador(base).caminho(externo) == "<externo>/a.csv"
    assert Saneador(base).texto(f"{externo}: falhou") == "<caminho externo>"
    assert Saneador(base, [externo.parent]).texto(f"{externo}: falhou") == "<externo>/a.csv: falhou"


def test_pasta_da_config_fora_da_base_vira_externo() -> None:
    pastas = [PureWindowsPath(r"D:\Maria Souza\minhas coisas"), PROJETO / "config"]
    saneador = Saneador(PROJETO, pastas)
    assert saneador.texto("D:/Maria Souza/minhas coisas/padrao.toml: x") == "<externo>/padrao.toml: x"
    assert saneador.texto(r"D:\Maria Souza\minhas coisas\a\b\c.toml") == r"<externo>/a\b\c.toml"
    assert saneador.texto(r"em D:\Maria Souza\minhas coisas") == "em <externo>"
    assert saneador.texto(str(PROJETO / "config" / "a.toml")) == r"config\a.toml"


def test_pasta_da_config_com_pontos_sob_a_base() -> None:
    pasta = PurePosixPath("/app/../x/maria souza")
    saneador = Saneador(PurePosixPath("/app"), [pasta])
    assert saneador.texto(f"{pasta}/a.toml: falhou") == "<externo>/a.toml: falhou"
