"""Regras de caminho do log, com bases Windows, POSIX e UNC em qualquer sistema (achados 1, 3, 4 do PR #45)."""

from pathlib import PurePosixPath, PureWindowsPath

import pytest

from propensao.infra import saneamento
from propensao.infra.saneamento import Saneador

PROJETO = PureWindowsPath(r"E:\trabalho\proj")
WINDOWS = Saneador(PROJETO, casa=PureWindowsPath(r"C:\Users\Maria Souza"), usuario="zuleide")
LINUX = Saneador(PurePosixPath("/app"))
UNC = Saneador(PureWindowsPath(r"\\srv\share\proj"))


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (r"C:\dados\ref.toml não corresponde a data/sintetico/jogos.csv",
         "<externo>/ref.toml não corresponde a data/sintetico/jogos.csv"),
        (r"não achei C:\Users\Maria e desisti depois de 3 tentativas",
         "não achei <externo>/usuario e desisti depois de 3 tentativas"),
        (r"D:\a\b.csv, taxa 3/4", "<externo>/b.csv, taxa 3/4"),
        ("/srv/x/a.csv difere de dados/b.csv", "<externo>/a.csv difere de dados/b.csv"),
        (r"C:\a\b.csv difere de Dados/c.csv", "<externo>/b.csv difere de Dados/c.csv"),
        ("(a+b)/(c+d) e [fator]/x", "(a+b)/(c+d) e [fator]/x"),
        ("home/office e Users/grupos", "home/office e Users/grupos"),
        ("min/max, 3 / 4, https://exemplo.org/a", "min/max, 3 / 4, https://exemplo.org/a"),
        (r"(ver C:\a\b.csv).", "(ver <externo>/b.csv)."),
        (r"C:\a\ref.toml Difere/x e C:\a\b.json Falhou/y", "<externo>/ref.toml Difere/x e <externo>/b.json Falhou/y"),
        (r"\\?\E:\trabalho\proj\a.csv", "a.csv"),
    ],
)  # fmt: skip
def test_nao_engole_a_prosa(texto: str, esperado: str) -> None:
    assert WINDOWS.texto(texto) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "erro em path:/srv/empresa/cliente/a.csv",
        r"erro em path:\\servidor\compart\a.csv",
        "erro em file:///srv/empresa/cliente/a.csv",
        r"erro em file:///C:/empresa/cliente/a.csv",
        r"erro em D:empresa\a.csv",
        r"erro em \\?\C:\empresa\cliente\a.csv",
        r"erro em \\?\UNC\servidor\empresa\a.csv",
        r"erro em \empresa\cliente\a.csv",
        "erro em 'D:\\empresa\\minha pasta\\a.csv'",
        repr(r"D:\empresa\minha pasta\a.csv"),
        r"erro em D:\Área de Trabalho\Maria Silva\a.csv",
    ],
)
def test_caminhos_que_passavam_viram_externo(texto: str) -> None:
    saida = WINDOWS.texto(texto)
    assert saida.rstrip("'").endswith("<externo>/a.csv")
    for vazado in ("srv", "empresa", "cliente", "servidor", "Maria", "?"):
        assert vazado not in saida


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (r"C:\Users\Maria Souza", "<externo>/~"),
        (r"C:\Users\Maria Souza\Área de Trabalho\x.toml: falhou", "<externo>/x.toml: falhou"),
        (r"c:\users\maria souza\docs\x.toml", "<externo>/x.toml"),
        (r"C:\Users\José da Silva\x.csv", "<externo>/x.csv"),
        (r"C:\Users\José da Silva", "<externo>/usuario"),
        ("/home/fulano", "<externo>/usuario"),
        (r"..\..\Users\Fulano\x", r"..\..\Users\usuario\x"),
    ],
)
def test_pasta_de_usuario(texto: str, esperado: str) -> None:
    assert WINDOWS.texto(texto) == esperado


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        # Limite: pasta com minúscula após espaço, solta e fora das bases. Some a raiz, sobra o resto.
        (r"D:\empresa\minha pasta\a.csv", r"<externo>/minha pasta\a.csv"),
        # Limite: sobrenome em minúsculas, solto, de outro usuário.
        (r"C:\Users\ana paula", "<externo>/usuario paula"),
        (r"C:\Users\Maria Souza\meus docs\x.toml", r"<externo>/meus docs\x.toml"),
    ],
)
def test_limites_conhecidos_de_caminho_solto(texto: str, esperado: str) -> None:
    assert WINDOWS.texto(texto) == esperado


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("/app/data/a.csv | /var/app/dados.csv | /opt/x/src/app/x.py",
         "data/a.csv | <externo>/dados.csv | <externo>/x.py"),
        ("projeto/src/app/x.py", "projeto/src/app/x.py"),
        ("em /app, e '/app/b.csv'", "em ., e 'b.csv'"),
        ("/APP/a.csv", "<externo>/a.csv"),
    ],
)  # fmt: skip
def test_base_posix_curta_so_casa_no_inicio(texto: str, esperado: str) -> None:
    assert LINUX.texto(texto) == esperado


def test_objetos_de_caminho() -> None:
    assert LINUX.caminho(PurePosixPath("/app/data/a.csv")) == "data/a.csv"
    assert LINUX.caminho(PurePosixPath("/var/minha pasta/a.csv")) == "<externo>/a.csv"
    assert LINUX.caminho(PurePosixPath("/home/fulano")) == "<externo>/usuario"
    assert LINUX.caminho(PurePosixPath("/app/../etc/a")) == "<externo>/a"
    assert LINUX.caminho(PurePosixPath("data/a.csv")) == "data/a.csv"
    assert WINDOWS.caminho(PureWindowsPath(r"e:\TRABALHO\proj\a b\x.csv")) == "a b/x.csv"
    assert WINDOWS.caminho(PureWindowsPath(r"D:\zuleide.csv")) == "<externo>/<usuario>.csv"


def test_base_unc() -> None:
    dentro = PureWindowsPath(r"\\srv\share\proj\data\sintetico\a.csv")
    assert UNC.caminho(dentro) == "data/sintetico/a.csv"
    assert UNC.texto(str(dentro)) == r"data\sintetico\a.csv"
    assert UNC.texto(repr(str(dentro))) == r"'data\\sintetico\\a.csv'"
    assert UNC.texto(r"\\srv\share\outro\a.csv") == "<externo>/a.csv"


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (r"e:\TRABALHO\PROJ\a.csv", "a.csv"),
        (r"E:\trabalho\proj-outro\a.csv", "<externo>/a.csv"),
        (r"E:\trabalho\proj.bak\a.csv", "<externo>/a.csv"),
        (r"E:\trabalho\proj - cópia\a.csv", "<externo>/proj - cópia\\a.csv"),
        (r"base E:\trabalho\proj. Fim", "base .. Fim"),
    ],
)
def test_fronteira_e_caixa_da_base(texto: str, esperado: str) -> None:
    assert WINDOWS.texto(texto) == esperado


@pytest.mark.parametrize("base", [PurePosixPath("/"), PureWindowsPath("C:\\"), PureWindowsPath(r"\\srv\share")])
def test_raiz_nao_serve_de_base(base: PurePosixPath) -> None:
    raiz = str(base).rstrip("\\/")
    assert Saneador(base).texto(f"{raiz}/var/dados/x") == "<externo>/x"


def test_pasta_da_config_fora_da_base_vira_externo() -> None:
    pastas = [PureWindowsPath(r"D:\minhas coisas\config"), PROJETO / "config"]
    saneador = Saneador(PROJETO, pastas)
    assert saneador.texto("D:/minhas coisas/config/padrao.toml: x") == "<externo>/padrao.toml: x"
    assert saneador.texto(r"em D:\minhas coisas\config") == "em <externo>"
    assert saneador.texto(str(PROJETO / "config" / "a.toml")) == r"config\a.toml"


def test_nome_de_usuario_curto_nao_apaga_palavras() -> None:
    assert Saneador(PROJETO, usuario="de").texto("fator de queda") == "fator de queda"
    assert Saneador(PROJETO, usuario="ana").texto("Ana e banana") == "<usuario> e banana"


def test_ambiente_sem_usuario_e_sem_casa(monkeypatch: pytest.MonkeyPatch) -> None:
    def falhar_usuario() -> str:
        raise OSError("sem usuário")

    def falhar_casa() -> None:
        raise RuntimeError("sem casa")

    monkeypatch.setattr(saneamento.getpass, "getuser", falhar_usuario)
    monkeypatch.setattr(saneamento.Path, "home", falhar_casa)
    assert Saneador.do_ambiente().texto("ok") == "ok"


@pytest.mark.parametrize(
    ("base", "externo"),
    [
        (PurePosixPath("/"), PurePosixPath("/home/maria souza/cfg/a.csv")),
        (PureWindowsPath("C:\\"), PureWindowsPath(r"C:\Users\Maria Souza\x\a.csv")),
    ],
)
def test_na_raiz_nada_fica_relativo(base: PurePosixPath, externo: PurePosixPath) -> None:
    saneador = Saneador(base, [externo.parent])
    assert saneador.caminho(externo) == "<externo>/a.csv"
    assert saneador.texto(f"{externo.as_posix()}: falhou") == "<externo>/a.csv: falhou"


def test_pasta_da_config_com_pontos_sob_a_base() -> None:
    pasta = PurePosixPath("/app/../x/maria souza")
    saneador = Saneador(PurePosixPath("/app"), [pasta])
    assert saneador.texto(f"{pasta}/a.toml: falhou") == "<externo>/a.toml: falhou"


def test_caminho_entre_sinais_de_menor_e_maior() -> None:
    assert WINDOWS.texto("veja </srv/empresa/a.csv> e </tag>") == "veja <<externo>/a.csv> e </tag>"


def test_numero_apos_barra_nao_e_caminho() -> None:
    assert WINDOWS.texto("a razao /2 e /3, ou /10.") == "a razao /2 e /3, ou /10."
    assert WINDOWS.texto("em /2024/empresa/a.csv") == "em <externo>/a.csv"


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        # Delimitadores colados antes do caminho: cobri-los apagaria frações e expressões.
        ("x)/srv/empresa/a.csv", "x)/srv/empresa/a.csv"),
        ("[x]/srv/empresa/a.csv", "[x]/srv/empresa/a.csv"),
        ("5%/srv/empresa/a.csv", "5%/srv/empresa/a.csv"),
        ("a*/srv/a.csv b+/srv/a.csv c-/srv/a.csv d./srv/a.csv", "a*/srv/a.csv b+/srv/a.csv c-/srv/a.csv d./srv/a.csv"),
        # Nomes em texto solto fora das bases.
        (r"C:\Users\joao souza\x.csv", r"<externo>/usuario souza\x.csv"),
        (r"C:\Users\Maria e Silva\x", r"<externo>/usuario e Silva\x"),
        (r"C:\Users\Maria d'Ávila\x", r"<externo>/usuario d'Ávila\x"),
        (r"D:\Clientes\acme ltda\a.csv", r"<externo>/acme ltda\a.csv"),
        # Prosa perdida ou alterada: indistinguível de um nome com várias palavras.
        (r"falha em D:\dados Esperado 3/4 do total", "falha em <externo>/4 do total"),
        (r"C:\Users\Maria Não encontrado", "<externo>/usuario encontrado"),
        (r"regex \d+\s", "regex <externo>/s"),
    ],
)  # fmt: skip
def test_limites_registrados_no_adr(texto: str, esperado: str) -> None:
    assert WINDOWS.texto(texto) == esperado
