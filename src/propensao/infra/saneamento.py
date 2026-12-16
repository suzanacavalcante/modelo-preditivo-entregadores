"""Retira caminhos pessoais de um texto de log (seguranca-privacidade.md, seção 5).

Caminho dentro de uma base conhecida (pasta de execução ou da --config) é reescrito. Qualquer outro
caminho absoluto apaga o resto do trecho: perder prosa é aceitável, vazar um nome não é. Quem precisa
do nome do arquivo passa o objeto `Path`.
"""

import re
from collections.abc import Iterable
from pathlib import Path, PurePath, PureWindowsPath

# Disco, "file:", UNC ou POSIX/barra invertida com ao menos duas partes ("/dia" e "R$/h" não casam).
_ABSOLUTO = re.compile(
    r"""(?:(?<![A-Za-z0-9_])[A-Za-z]:(?=[\\/]|[^\s\\/:"']+[\\/])|(?i:file):/"""
    r"""|(?<![\w.\\/~-])(?<!<externo>)(?<!http:)(?<!https:)[\\/]+(?=[^\s\\/"']+[\\/])).*""",
    re.DOTALL,
)
_EXTERNO = "<caminho externo>"


class Saneador:
    """Aplica as regras de caminho a textos e a objetos `Path`."""

    def __init__(self, base: PurePath, pastas_da_config: Iterable[PurePath] = ()) -> None:
        """Recebe as bases conhecidas: pasta de execução e pastas da --config."""
        self._base = base
        bases = [(base, "", ".")]
        bases += [(p, "<externo>/", "<externo>") for p in pastas_da_config if not _dentro(p, base)]
        # A mais longa primeiro; raiz e caminho relativo não são bases.
        bases.sort(key=lambda item: len(item[0].as_posix()), reverse=True)
        self._bases = [(_padrao(p), antes, so) for p, antes, so in bases if p != p.parent]

    @classmethod
    def do_ambiente(cls, pastas_da_config: Iterable[Path] = ()) -> "Saneador":
        """Monta o saneador com a pasta atual e as pastas da --config."""
        return cls(Path.cwd(), [p.absolute() for p in pastas_da_config if p.root or p.drive])

    def texto(self, texto: str) -> str:
        """Devolve o texto sem caminhos absolutos."""
        for padrao, antes, sozinha in self._bases:
            texto = padrao.sub(lambda a: antes if a["separador"] else sozinha, texto)  # noqa: B023
        return _ABSOLUTO.sub(_EXTERNO, texto)

    def caminho(self, caminho: PurePath) -> str:
        """Formata um objeto de caminho: relativo à base ou `<externo>/nome`."""
        if not (caminho.root or caminho.drive):
            return self.texto(caminho.as_posix())
        if _dentro(caminho, self._base):
            return caminho.relative_to(self._base).as_posix()
        de_usuario = caminho.parent.name.casefold() in {"users", "home"}
        return f"<externo>/{'usuario' if de_usuario else caminho.name}"


def _dentro(caminho: PurePath, base: PurePath) -> bool:
    # Na raiz, "tornar relativo" só revelaria as pastas; com "..", o caminho pode sair da base.
    return base != base.parent and ".." not in caminho.parts and caminho.is_relative_to(base)


def _padrao(pasta: PurePath) -> re.Pattern[str]:
    partes = r"[\\/]+".join(re.escape(p) for p in re.split(r"[\\/]+", pasta.as_posix()) if p)
    raiz = r"[\\/]+" if pasta.as_posix().startswith("/") else ""
    caixa = "(?i)" if isinstance(pasta, PureWindowsPath) else ""
    # Só a pasta inteira, no começo de um caminho.
    return re.compile(rf"""{caixa}(?<![\w.\\/~-]){raiz}{partes}(?:(?P<separador>[\\/]+)|(?=[:"',)]|\.?$))""")
