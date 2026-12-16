"""Retira caminhos pessoais de um texto de log (seguranca-privacidade.md, seção 5).

Três regras, nesta ordem:

1. Bases conhecidas (pasta de execução, pasta da configuração, home), casadas só no começo de um
   caminho: aceitam espaços no nome porque o texto exato é conhecido.
2. Nome que segue `Users` ou `home`, e nome do usuário atual.
3. Qualquer outro caminho absoluto vira `<externo>/nome`. Entre aspas, vai até a aspa. Solto, termina
   no espaço, para não engolir a prosa seguinte; só continua quando as palavras começam com
   maiúscula (ou `de`, `da`, `do`) e chegam a outra barra, como em `Área de Trabalho/`.

Limite da regra 3: em caminho solto fora das bases, uma pasta com palavra minúscula após o espaço
deixa o restante visível, sem a raiz. Quem tem o objeto `Path` deve usar `caminho`, sem esse limite.
"""

import getpass
import re
from collections.abc import Iterable
from pathlib import Path, PurePath, PureWindowsPath

_PALAVRA = r'[^\s\\/:"<>|,;()]'
_NOME_APOS_USERS = re.compile(
    rf"(?<=[\\/])((?i:users|home)[\\/]+){_PALAVRA}+"
    rf"(?:(?: +(?:de|da|do|das|dos))? +[A-ZÀ-ÖØ-Þ]{_PALAVRA}*)*"
)
_PREFIXO_LONGO_UNC = re.compile(r"[\\/]{2,}\?[\\/]+(?i:UNC)[\\/]+")
_PREFIXO_LONGO = re.compile(r"[\\/]{2,}\?[\\/]+")
# Onde começa um caminho absoluto: disco, URI de arquivo, UNC, POSIX ou barra invertida inicial.
_INICIO = (
    r'(?:(?<![A-Za-z0-9_])[A-Za-z]:(?=[\\/]|[^\s\\/:"\'<>|]+[\\/])'
    r"|(?<![A-Za-z0-9_])(?i:file):(?=[\\/])"
    r"|(?<![\w.~%<>)\]+*\\/-])(?<!http:)(?<!https:)(?<!ftp:)"
    # "/2" é divisão, não pasta. Após "<" só com duas partes, para não pegar "</tag>".
    r'(?:[\\/]{2,}(?=[^\\/\s"\'])|/(?=[^\\/\s"\'])(?!\d+[.,;:)]?(?:\s|$))|\\(?=[^\\/\s"\']+\\))'
    r'|(?<=<)/(?=[^\\/\s"\'<>]+/))'
)
_MAIS_PALAVRAS = (
    r"(?<!\.\w\w)(?<!\.\w{3})(?<!\.\w{4})"
    r'(?: +(?:(?:de|da|do|das|dos) +)?[A-ZÀ-ÖØ-Þ0-9(][^\s"<>|\\/]*)+(?=[\\/])'
)
_ENTRE_ASPAS = re.compile(rf"""(["'])(?={_INICIO})((?:(?!\1)[^\r\n])*)\1(?!\w)""")
_SOLTO = re.compile(rf'{_INICIO}(?:[\\/]+|[^\s"<>|\\/]+|{_MAIS_PALAVRAS})*')
_DISCO = re.compile(r"(?i)[a-z]:|file:")


class Saneador:
    """Aplica as regras de caminho a textos e a objetos `Path`."""

    def __init__(
        self,
        base: PurePath,
        pastas_da_config: Iterable[PurePath] = (),
        casa: PurePath | None = None,
        usuario: str | None = None,
    ) -> None:
        """Recebe as bases conhecidas.

        Args:
            base: pasta de execução; o que está nela fica relativo.
            pastas_da_config: pastas informadas na linha de comando; fora da base viram `<externo>`.
            casa: pasta do usuário.
            usuario: nome do usuário do sistema.
        """
        self._base = base
        # (pasta, o que fica antes do restante do caminho, o que fica quando é a própria pasta).
        # "/~" continua sendo absoluto e é reduzido ao nome do arquivo pela regra 3.
        bases = [(base, "", ".")]
        bases += [(p, "<externo>/", "<externo>") for p in pastas_da_config if not _dentro(p, base)]
        if casa:
            bases.append((casa, "/~/", "/~"))
        bases.sort(key=lambda item: len(item[0].as_posix()), reverse=True)
        # Raiz de disco ou de compartilhamento e caminho relativo não são bases.
        self._bases = [(_padrao(p), antes, sozinha) for p, antes, sozinha in bases if p != p.parent]
        # Nomes muito curtos apagariam palavras comuns.
        self._usuario = (
            re.compile(rf"(?i)(?<![^\W_]){re.escape(usuario)}(?![^\W_])") if usuario and len(usuario) >= 3 else None
        )

    @classmethod
    def do_ambiente(cls, pastas_da_config: Iterable[Path] = ()) -> "Saneador":
        """Monta o saneador com a pasta atual, a pasta do usuário e o nome do usuário."""
        try:
            usuario = getpass.getuser()
        except (OSError, ImportError, KeyError):
            usuario = None
        try:
            casa = Path.home()
        except RuntimeError:
            casa = None
        absolutas = [p.absolute() for p in pastas_da_config if p.root or p.drive]
        return cls(Path.cwd(), absolutas, casa, usuario)

    def texto(self, texto: str) -> str:
        """Devolve o texto sem caminhos absolutos nem nome de usuário."""
        texto = _PREFIXO_LONGO.sub("", _PREFIXO_LONGO_UNC.sub(r"\\\\", texto))
        for padrao, antes, sozinha in self._bases:
            texto = padrao.sub(lambda achado: antes if achado["separador"] else sozinha, texto)  # noqa: B023
        texto = _NOME_APOS_USERS.sub(r"\g<1>usuario", texto)
        texto = _ENTRE_ASPAS.sub(lambda achado: f"{achado[1]}{_resumir(achado[2])}{achado[1]}", texto)
        texto = _SOLTO.sub(_resumir_solto, texto)
        return self._sem_usuario(texto)

    def caminho(self, caminho: PurePath) -> str:
        """Formata um objeto de caminho: relativo à base ou `<externo>/nome`."""
        if not (caminho.root or caminho.drive):
            return self.texto(caminho.as_posix())
        if _dentro(caminho, self._base):
            return self._sem_usuario(caminho.relative_to(self._base).as_posix())
        de_usuario = caminho.parent.name.casefold() in {"users", "home"}
        return self._sem_usuario(f"<externo>/{'usuario' if de_usuario else caminho.name}")

    def _sem_usuario(self, texto: str) -> str:
        return self._usuario.sub("<usuario>", texto) if self._usuario else texto


def _dentro(caminho: PurePath, base: PurePath) -> bool:
    # Na raiz, "tornar relativo" só revelaria as pastas; com "..", o caminho pode sair da base.
    return base != base.parent and ".." not in caminho.parts and caminho.is_relative_to(base)


def _padrao(pasta: PurePath) -> re.Pattern[str]:
    posix = pasta.as_posix()
    inicio = r"[\\/]{2,}" if posix.startswith("//") else r"[\\/]+" if posix.startswith("/") else ""
    partes = r"[\\/]+".join(re.escape(parte) for parte in posix.split("/") if parte)
    caixa = "(?i)" if isinstance(pasta, PureWindowsPath) else ""
    # Antes: só no começo de um caminho. Depois: a pasta inteira, não uma irmã de nome parecido.
    return re.compile(
        rf"{caixa}(?<![\w.~<>%\\/-])(?<!http:)(?<!https:){inicio}{partes}"
        r"(?:(?P<separador>[\\/]+)|(?![\w~-]|\.\w| [-(]))"
    )


def _resumir(caminho: str) -> str:
    partes = [p for p in re.split(r"[\\/]+", caminho) if p and not _DISCO.fullmatch(p)]
    return f"<externo>/{partes[-1] if partes else ''}"


def _resumir_solto(achado: re.Match[str]) -> str:
    # A pontuação final é da frase, não do nome do arquivo.
    caminho = achado[0].rstrip(".,;:)]}'")
    return _resumir(caminho) + achado[0][len(caminho) :]
