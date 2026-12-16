"""Apoio aos testes de configuração: copia os TOML reais e altera um valor por vez."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tests.conftest import RAIZ


def copiar_config(destino: Path) -> Path:
    """Copia a pasta config/ para o destino e devolve a cópia."""
    pasta = destino / "config"
    shutil.copytree(RAIZ / "config", pasta)
    return pasta


def substituir(arquivo: Path, antigo: str, novo: str) -> None:
    """Troca a primeira ocorrência de um trecho, falhando se ele não existir."""
    texto = arquivo.read_text(encoding="utf-8")
    assert antigo in texto, antigo
    arquivo.write_text(texto.replace(antigo, novo, 1), encoding="utf-8")


def definir(arquivo: Path, secao: str, chave: str, valor: str | None) -> None:
    """Define (ou remove, com None) a chave dentro de uma seção simples do TOML."""
    texto = arquivo.read_text(encoding="utf-8")
    bloco = re.search(rf"(?ms)^\[{secao}\]\n.*?(?=^\[|\Z)", texto)
    assert bloco, secao
    nova_linha = "" if valor is None else f"{chave} = {valor}\n"
    alterado, n = re.subn(rf"(?m)^{chave} = .*\n", lambda _: nova_linha, bloco.group(0))
    assert n == 1, f"[{secao}].{chave}"
    arquivo.write_text(texto[: bloco.start()] + alterado + texto[bloco.end() :], encoding="utf-8")


def rodar_script(script: str, *argumentos: str, pasta: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Roda um script com UTF-8 na escrita do filho e na leitura do pai.

    Sem `pasta`, roda em uma cópia temporária do config/, para os logs não caírem no repositório.
    """
    with tempfile.TemporaryDirectory() as temporaria:
        if pasta is None:
            pasta = Path(temporaria)
            copiar_config(pasta)
        return subprocess.run(
            [sys.executable, str(RAIZ / "scripts" / f"{script}.py"), *argumentos],
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            check=False,
            cwd=pasta,
        )
