"""O workflow da CI executa o mesmo comando único, em um job e com permissão mínima (ADR 0011)."""

from tests.conftest import RAIZ

TEXTO = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


def test_roda_o_comando_unico() -> None:
    assert "run: python tools/ci_local.py" in TEXTO


def test_permissao_minima_e_ubuntu_com_python_312() -> None:
    assert "permissions:\n  contents: read" in TEXTO
    assert "runs-on: ubuntu-latest" in TEXTO
    assert 'python-version: "3.12"' in TEXTO


def test_sem_matriz_nem_auditoria_nem_aceitacao() -> None:
    assert "matrix" not in TEXTO
    assert "pip-audit" not in TEXTO
    assert "--aceitacao" not in TEXTO
    assert TEXTO.count("runs-on:") == 1
