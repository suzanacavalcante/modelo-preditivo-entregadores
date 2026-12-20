"""Comando único de qualidade (ADR 0011): o que roda na máquina do desenvolvedor é o que roda na CI.

Somente biblioteca padrão. As ferramentas externas (ruff, mypy, import-linter, pytest) são chamadas com o
Python do ambiente ativo, o que funciona igual no Windows e no Linux. Todos os passos rodam mesmo quando um
falha, para que uma execução mostre o conjunto completo de problemas.

Uso: python tools/ci_local.py [--rapido] [--aceitacao]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
LIMITE_LINHAS = 300  # RNF-11: módulos curtos
PASTAS_DE_CODIGO = ("src", "scripts", "tools")
# RNF-08: o repositório só versiona código, configuração e documentação, nunca dados, modelos, relatórios ou logs.
PASTAS_PROIBIDAS = ("data", "models", "reports", "logs")
EXTENSOES_DE_DADOS = frozenset(
    {".csv", ".tsv", ".parquet", ".feather", ".xlsx", ".xls", ".joblib", ".pkl", ".pickle", ".h5", ".db", ".sqlite"}
)
COBERTURA_MINIMA = 80


class FerramentaError(Exception):
    """Falha ao preparar uma checagem (por exemplo, git indisponível); distinta de uma checagem reprovada."""


@dataclass(frozen=True)
class Opcoes:
    """Opções da linha de comando."""

    rapido: bool = False
    aceitacao: bool = False


@dataclass(frozen=True)
class Passo:
    """Uma checagem: um comando externo ou uma função que devolve se passou."""

    nome: str
    comando: tuple[str, ...] | None = None
    verificacao: Callable[[], bool] | None = None
    rodar_comando: Callable[[Sequence[str], Path], int] | None = None
    raiz: Path = RAIZ

    def rodar(self) -> bool:
        """Executa o passo e diz se passou."""
        if self.verificacao is not None:
            return self.verificacao()
        assert self.comando is not None  # invariante de construção
        executar = self.rodar_comando or rodar_subprocesso
        return executar(self.comando, self.raiz) == 0


def ler_opcoes(argv: Sequence[str]) -> Opcoes:
    """Interpreta os argumentos; opção desconhecida encerra com erro."""
    analisador = argparse.ArgumentParser(
        prog="ci_local.py", description="Lint, tipos, arquitetura, privacidade e testes."
    )
    analisador.add_argument("--rapido", action="store_true", help="pula a cobertura de testes")
    analisador.add_argument("--aceitacao", action="store_true", help="inclui os testes lentos (marcador 'lento')")
    args = analisador.parse_args(argv)
    return Opcoes(rapido=args.rapido, aceitacao=args.aceitacao)


def rodar_subprocesso(comando: Sequence[str], raiz: Path) -> int:
    """Roda um comando em `raiz`, repassando a saída; ferramenta ausente vira falha com mensagem."""
    try:
        return subprocess.run(list(comando), cwd=raiz, check=False).returncode
    except OSError as erro:
        print(f"não foi possível executar {comando[0]}: {erro.strerror or erro}")
        return 127


def listar_versionados(raiz: Path) -> list[str]:
    """Caminhos versionados pelo git (relativos, com `/`)."""
    try:
        resultado = subprocess.run(
            ["git", "ls-files", "-z"], cwd=raiz, capture_output=True, text=True, check=True, encoding="utf-8"
        )
    except (OSError, subprocess.CalledProcessError) as erro:
        raise FerramentaError("a checagem de privacidade precisa de um clone git (git ls-files falhou)") from erro
    return [c for c in resultado.stdout.split("\0") if c]


def verificar_privacidade(versionados: Sequence[str]) -> list[str]:
    """Aponta arquivos de dados versionados (RNF-08). A checagem de colunas dos CSVs entra na F1-11."""
    problemas = []
    for caminho in versionados:
        caminho_puro = Path(caminho)
        pasta_proibida = caminho_puro.parts[0] in PASTAS_PROIBIDAS
        if pasta_proibida or caminho_puro.suffix.lower() in EXTENSOES_DE_DADOS:
            problemas.append(f"arquivo de dados versionado: {caminho}")
    return problemas


def verificar_tamanho_modulos(raiz: Path) -> list[str]:
    """Aponta módulos com mais de `LIMITE_LINHAS` linhas (RNF-11)."""
    problemas = []
    for pasta in PASTAS_DE_CODIGO:
        for arquivo in sorted((raiz / pasta).rglob("*.py")):
            linhas = len(arquivo.read_text(encoding="utf-8").splitlines())
            if linhas > LIMITE_LINHAS:
                relativo = arquivo.relative_to(raiz).as_posix()
                problemas.append(f"{relativo}: {linhas} linhas (limite {LIMITE_LINHAS})")
    return problemas


def _como_verificacao(checagem: Callable[[], list[str]]) -> Callable[[], bool]:
    def verificacao() -> bool:
        try:
            problemas = checagem()
        except FerramentaError as erro:
            problemas = [str(erro)]
        for problema in problemas:
            print(problema)
        return not problemas

    return verificacao


def montar_passos(raiz: Path, opcoes: Opcoes) -> list[Passo]:
    """Lista, em ordem, as checagens a executar."""
    py = sys.executable
    # Os contratos estão em [tool.importlinter] no pyproject.toml.
    lint_imports = "import sys; from importlinter.cli import lint_imports_command; sys.exit(lint_imports_command())"
    pytest = [py, "-m", "pytest"]
    if not opcoes.aceitacao:
        pytest += ["-m", "not lento"]
    if not opcoes.rapido:
        pytest += ["--cov=propensao", "--cov-report=term-missing:skip-covered", f"--cov-fail-under={COBERTURA_MINIMA}"]
    return [
        Passo("ruff check", (py, "-m", "ruff", "check", "."), raiz=raiz),
        Passo("ruff format --check", (py, "-m", "ruff", "format", "--check", "."), raiz=raiz),
        Passo("mypy", (py, "-m", "mypy"), raiz=raiz),
        Passo("import-linter", (py, "-c", lint_imports), raiz=raiz),
        Passo("tamanho de módulo", verificacao=_como_verificacao(lambda: verificar_tamanho_modulos(raiz))),
        Passo(
            "privacidade",
            verificacao=_como_verificacao(lambda: verificar_privacidade(listar_versionados(raiz))),
        ),
        Passo("pytest", tuple(pytest), raiz=raiz),
    ]


def executar_passos(passos: Sequence[Passo]) -> int:
    """Roda todos os passos, imprime o resumo e devolve 0 (tudo passou) ou 1."""
    resultados: list[tuple[str, bool]] = []
    for passo in passos:
        print(f"\n==> {passo.nome}", flush=True)
        passou = passo.rodar()
        print(f"<== {passo.nome}: {'ok' if passou else 'FALHOU'}", flush=True)
        resultados.append((passo.nome, passou))
    print("\nResumo")
    for nome, passou in resultados:
        print(f"  {'ok    ' if passou else 'FALHOU'} {nome}")
    return 0 if all(passou for _, passou in resultados) else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada: devolve o código de saída do processo."""
    opcoes = ler_opcoes(sys.argv[1:] if argv is None else argv)
    return executar_passos(montar_passos(RAIZ, opcoes))


if __name__ == "__main__":
    sys.exit(main())
