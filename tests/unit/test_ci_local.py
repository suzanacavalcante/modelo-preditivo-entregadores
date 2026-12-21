"""Lógica do comando único de qualidade (tools/ci_local.py, RNF-03, RNF-08, RNF-11)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from tools import ci_local
from tools.ci_local import Opcoes, Passo

from tests.conftest import RAIZ


def _comandos(opcoes: Opcoes) -> dict[str, tuple[str, ...]]:
    return {p.nome: p.comando for p in ci_local.montar_passos(RAIZ, opcoes) if p.comando}


# --- opções -------------------------------------------------------------------------------------------------------


def test_opcoes_padrao() -> None:
    assert ci_local.ler_opcoes([]) == Opcoes(rapido=False, aceitacao=False)


def test_opcoes_rapido_e_aceitacao() -> None:
    assert ci_local.ler_opcoes(["--rapido", "--aceitacao"]) == Opcoes(rapido=True, aceitacao=True)


def test_opcao_desconhecida_e_rejeitada() -> None:
    with pytest.raises(SystemExit):
        ci_local.ler_opcoes(["--tudo"])


# --- ordem e comandos ---------------------------------------------------------------------------------------------


def test_ordem_dos_passos() -> None:
    nomes = [p.nome for p in ci_local.montar_passos(RAIZ, Opcoes())]
    assert nomes == [
        "ruff check",
        "ruff format --check",
        "mypy",
        "import-linter",
        "tamanho de módulo",
        "privacidade",
        "pytest",
    ]


def test_pytest_padrao_tem_cobertura_e_exclui_lento() -> None:
    cmd = _comandos(Opcoes())["pytest"][2:]
    assert "--cov=propensao" in cmd
    assert "--cov-fail-under=80" in cmd
    assert cmd[cmd.index("-m") + 1] == "not lento"


def test_rapido_remove_cobertura() -> None:
    cmd = _comandos(Opcoes(rapido=True))["pytest"][2:]
    assert not any(a.startswith("--cov") for a in cmd)
    assert "not lento" in cmd


def test_aceitacao_inclui_marcador_lento() -> None:
    cmd = _comandos(Opcoes(aceitacao=True))["pytest"][2:]
    assert "-m" not in cmd
    assert "--cov-fail-under=80" in cmd


def test_ferramentas_rodam_com_o_python_do_ambiente() -> None:
    for cmd in _comandos(Opcoes()).values():
        assert cmd[0] == sys.executable


# --- execução e código de saída -----------------------------------------------------------------------------------


def _passo(nome: str, codigo: int, chamadas: list[str]) -> Passo:
    def executar() -> bool:
        chamadas.append(nome)
        return codigo == 0

    return Passo(nome, verificacao=executar)


def test_todos_passam_retorna_zero(capsys: pytest.CaptureFixture[str]) -> None:
    chamadas: list[str] = []
    assert ci_local.executar_passos([_passo("a", 0, chamadas), _passo("b", 0, chamadas)]) == 0
    assert chamadas == ["a", "b"]
    assert "FALHOU" not in capsys.readouterr().out


def test_falha_propaga_codigo_e_continua_os_demais(capsys: pytest.CaptureFixture[str]) -> None:
    chamadas: list[str] = []
    passos = [_passo("a", 0, chamadas), _passo("b", 1, chamadas), _passo("c", 0, chamadas)]
    assert ci_local.executar_passos(passos) == 1
    assert chamadas == ["a", "b", "c"]
    saida = capsys.readouterr().out
    assert "FALHOU" in saida
    assert "b" in saida.split("Resumo")[1]


def test_passo_de_comando_usa_o_codigo_de_saida() -> None:
    ok = Passo("x", comando=("python", "-c", "pass"), rodar_comando=lambda cmd, raiz: 0)
    ruim = Passo("y", comando=("python", "-c", "pass"), rodar_comando=lambda cmd, raiz: 3)
    assert ok.rodar() is True
    assert ruim.rodar() is False


def test_ferramenta_ausente_vira_falha_clara(capsys: pytest.CaptureFixture[str]) -> None:
    codigo = ci_local.rodar_subprocesso(("programa-que-nao-existe-xyz",), RAIZ)
    assert codigo != 0
    assert "não foi possível executar" in capsys.readouterr().out


# --- tamanho de módulo (RNF-11) -----------------------------------------------------------------------------------


def _modulo(pasta: Path, nome: str, linhas: int) -> Path:
    caminho = pasta / nome
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text("x = 1\n" * linhas, encoding="utf-8")
    return caminho


def test_modulo_no_limite_passa(tmp_path: Path) -> None:
    _modulo(tmp_path / "src", "ok.py", ci_local.LIMITE_LINHAS)
    assert ci_local.verificar_tamanho_modulos(tmp_path) == []


def test_modulo_acima_do_limite_reprova(tmp_path: Path) -> None:
    _modulo(tmp_path / "src", "grande.py", ci_local.LIMITE_LINHAS + 1)
    _modulo(tmp_path / "scripts", "pequeno.py", 3)
    problemas = ci_local.verificar_tamanho_modulos(tmp_path)
    assert len(problemas) == 1
    assert "grande.py" in problemas[0]
    assert str(ci_local.LIMITE_LINHAS + 1) in problemas[0]


def test_modulo_grande_em_tools_e_scripts_tambem_reprova(tmp_path: Path) -> None:
    _modulo(tmp_path / "tools", "t.py", ci_local.LIMITE_LINHAS + 1)
    _modulo(tmp_path / "scripts", "s.py", ci_local.LIMITE_LINHAS + 1)
    assert len(ci_local.verificar_tamanho_modulos(tmp_path)) == 2


def test_codigo_real_respeita_o_limite() -> None:
    assert ci_local.verificar_tamanho_modulos(RAIZ) == []


# --- privacidade: nenhum arquivo de dados ou segredo versionado (RNF-08) ------------------------------------------


@pytest.mark.parametrize(
    "caminho",
    [
        "data/sintetico/entregadores.csv",
        "dados.csv",
        "docs/amostra.parquet",
        "models/modelo.joblib",
        "x.pkl",
        "reports/avaliacao/saida.md",
        "logs/etapa_01.log",
        "docs/Planilha.XLSX",
        "dump.sqlite",
        "dump.sqlite3",
        "src/data/x.txt",
        "src/propensao/models/leia.txt",
        "docs/reports/r.md",
        "amostra.npy",
        "amostra.npz",
        ".env",
        ".env.local",
        "config/.env.producao",
        "credenciais.pem",
        "chave.key",
        "cert.p12",
        "dados_\U0001f600.csv",
    ],
)
def test_arquivo_de_dados_versionado_reprova(caminho: str) -> None:
    problemas = ci_local.verificar_privacidade([caminho])
    assert len(problemas) == 1
    assert caminho in problemas[0]


def test_arquivos_de_codigo_e_config_passam() -> None:
    permitidos = [
        ".env.example",
        "src/propensao/infra/logs.py",
        "src/propensao/config.py",
        "docs/dados.md",
        "config/padrao.toml",
        "src/propensao/config.py",
        "docs/hld.md",
        "README.md",
        "tests/dados/__init__.py",
    ]
    assert ci_local.verificar_privacidade(permitidos) == []


def test_repositorio_real_nao_versiona_dados() -> None:
    assert ci_local.verificar_privacidade(ci_local.listar_versionados(RAIZ)) == []


def test_listar_versionados_usa_o_git(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "dados.csv").write_text("a\n", encoding="utf-8")
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    assert sorted(ci_local.listar_versionados(tmp_path)) == ["dados.csv", "ok.py"]
    assert len(ci_local.verificar_privacidade(ci_local.listar_versionados(tmp_path))) == 1


def test_fora_de_repositorio_git_a_falha_e_clara(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    with pytest.raises(ci_local.FerramentaError, match="git"):
        ci_local.listar_versionados(tmp_path)


def test_git_sem_arquivos_nao_passa_em_branco(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    with pytest.raises(ci_local.FerramentaError, match="nenhum arquivo"):
        ci_local.listar_versionados(tmp_path)


def test_pasta_que_nao_e_a_raiz_do_clone_falha(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    with pytest.raises(ci_local.FerramentaError, match="raiz do clone"):
        ci_local.listar_versionados(tmp_path / "sub")


def test_privacidade_sem_clone_reprova_o_passo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    passo = next(p for p in ci_local.montar_passos(tmp_path, Opcoes()) if p.nome == "privacidade")
    assert passo.rodar() is False
    assert "clone git" in capsys.readouterr().out


# --- limite exato de linhas (literais, independentes da constante) ------------------------------------------------


def test_300_linhas_passam_e_301_reprovam(tmp_path: Path) -> None:
    _modulo(tmp_path / "src", "a.py", 300)
    assert ci_local.verificar_tamanho_modulos(tmp_path) == []
    _modulo(tmp_path / "src", "b.py", 301)
    assert len(ci_local.verificar_tamanho_modulos(tmp_path)) == 1


# --- robustez da saída e das ferramentas --------------------------------------------------------------------------


def test_nome_fora_do_cp1252_nao_derruba_a_saida() -> None:
    codigo = (
        "from tools import ci_local; ci_local.configurar_saida(); "
        "[print(p) for p in ci_local.verificar_privacidade(['dados_\\U0001f600.csv'])]"
    )
    ambiente = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    resultado = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=ambiente, capture_output=True, check=False)
    assert resultado.returncode == 0, resultado.stderr
    assert b"dados_" in resultado.stdout


def test_excecao_em_um_passo_vira_falha_e_os_demais_rodam(capsys: pytest.CaptureFixture[str]) -> None:
    chamadas: list[str] = []

    def explode() -> bool:
        raise RuntimeError("quebrou")

    passos = [Passo("a", verificacao=explode), _passo("b", 0, chamadas)]
    assert ci_local.executar_passos(passos) == 1
    assert chamadas == ["b"]
    assert "RuntimeError" in capsys.readouterr().out


def test_ferramenta_ausente_mostra_como_instalar(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(ci_local, "ferramentas_ausentes", lambda: ["ruff"])
    assert ci_local.main([]) == 1
    assert "pip install -e .[dev]" in capsys.readouterr().out


def test_ferramentas_instaladas_no_ambiente_de_teste() -> None:
    assert ci_local.ferramentas_ausentes() == []
