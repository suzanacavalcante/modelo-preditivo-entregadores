"""Cada checagem de qualidade reprova quando deve (evidência de que o comando único não é decorativo)."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

from tests.conftest import RAIZ


def _ruff_stdin(codigo: str, nome: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--config",
            str(RAIZ / "pyproject.toml"),
            "--stdin-filename",
            nome,
            "-",
        ],
        input=codigo,
        capture_output=True,
        text=True,
        cwd=RAIZ,
        check=False,
    )


def test_funcao_publica_sem_docstring_reprova_no_lint() -> None:
    resultado = _ruff_stdin("def calcula(x: int) -> int:\n    return x\n", "src/propensao/exemplo.py")
    assert resultado.returncode != 0
    assert "D103" in resultado.stdout


def test_funcao_publica_com_docstring_passa_no_lint() -> None:
    codigo = '"""Modulo."""\n\n\ndef calcula(x: int) -> int:\n    """Devolve o dobro de x."""\n    return x * 2\n'
    assert _ruff_stdin(codigo, "src/propensao/exemplo.py").returncode == 0


def test_funcao_sem_tipos_reprova_no_mypy(tmp_path: Path) -> None:
    modulo = tmp_path / "propensao" / "exemplo.py"
    modulo.parent.mkdir()
    (modulo.parent / "__init__.py").write_text("", encoding="utf-8")
    modulo.write_text('def f(x):\n    """Sem tipos."""\n    return x\n', encoding="utf-8")
    resultado = subprocess.run(
        [sys.executable, "-m", "mypy", "--config-file", str(RAIZ / "pyproject.toml"), str(modulo)],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        check=False,
    )
    assert resultado.returncode != 0
    assert "no-untyped-def" in resultado.stdout


def _lint_imports(cwd: Path, pythonpath: Path) -> subprocess.CompletedProcess[str]:
    comando = "import sys; from importlinter.cli import lint_imports_command; sys.exit(lint_imports_command())"
    ambiente = {**os.environ, "PYTHONPATH": str(pythonpath)}
    return subprocess.run(
        [sys.executable, "-c", comando], capture_output=True, text=True, cwd=cwd, env=ambiente, check=False
    )


def _copia_do_projeto(destino: Path) -> None:
    shutil.copytree(RAIZ / "src", destino / "src", ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
    shutil.copy(RAIZ / "pyproject.toml", destino / "pyproject.toml")


def test_contratos_passam_no_codigo_atual(tmp_path: Path) -> None:
    _copia_do_projeto(tmp_path)
    resultado = _lint_imports(tmp_path, tmp_path / "src")
    assert resultado.returncode == 0, resultado.stdout


def test_modelagem_importando_observacoes_reprova(tmp_path: Path) -> None:
    _copia_do_projeto(tmp_path)
    (tmp_path / "src/propensao/modelagem/treino.py").write_text("import propensao.observacoes\n", encoding="utf-8")
    resultado = _lint_imports(tmp_path, tmp_path / "src")
    assert resultado.returncode != 0
    assert "BROKEN" in resultado.stdout


def test_dominio_importando_infra_reprova(tmp_path: Path) -> None:
    _copia_do_projeto(tmp_path)
    (tmp_path / "src/propensao/jogos/leitura.py").write_text("import propensao.infra.logs\n", encoding="utf-8")
    resultado = _lint_imports(tmp_path, tmp_path / "src")
    assert resultado.returncode != 0
    assert "BROKEN" in resultado.stdout


def test_nucleo_importando_infra_reprova(tmp_path: Path) -> None:
    _copia_do_projeto(tmp_path)
    (tmp_path / "src/propensao/nucleo/x.py").write_text("import propensao.infra.logs\n", encoding="utf-8")
    resultado = _lint_imports(tmp_path, tmp_path / "src")
    assert resultado.returncode != 0


def test_nucleo_importando_dominio_reprova(tmp_path: Path) -> None:
    _copia_do_projeto(tmp_path)
    (tmp_path / "src/propensao/nucleo/y.py").write_text("import propensao.jogos\n", encoding="utf-8")
    resultado = _lint_imports(tmp_path, tmp_path / "src")
    assert resultado.returncode != 0
    assert "Nucleo e infra nao importam o dominio BROKEN" in resultado.stdout


def test_infra_importando_dominio_reprova(tmp_path: Path) -> None:
    _copia_do_projeto(tmp_path)
    (tmp_path / "src/propensao/infra/y.py").write_text("import propensao.entregadores\n", encoding="utf-8")
    resultado = _lint_imports(tmp_path, tmp_path / "src")
    assert resultado.returncode != 0
    assert "Nucleo e infra nao importam o dominio BROKEN" in resultado.stdout
