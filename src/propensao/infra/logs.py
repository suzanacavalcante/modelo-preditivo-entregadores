"""Logs em `chave=valor`, no console e em `logs/etapa_NN_<carimbo>.log` (ADR 0012, RNF-14).

Duas garantias valem para tudo o que passa por aqui:

- Sem caminhos pessoais: o saneamento é feito no formatador, o último ponto antes da escrita, para
  cobrir também mensagens de terceiros e pilhas de exceção.
- Sem dado individual: `registrar` só aceita valores simples e recusa os nomes de campo das linhas
  geradas. Texto livre (`log.info`) não é inspecionado: nele só entram agregados.

O carimbo de tempo existe só no nome e nas linhas do log. Logs ficam fora do git e dos manifestos:
carimbos nunca entram em arquivo que tenha o hash conferido (RNF-01).
"""

import getpass
import logging
import re
import sys
import time
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime
from numbers import Real
from pathlib import Path, PurePath
from types import TracebackType

# Colunas por entregador ou por linha de observação (dados.md): nunca vão para o log.
CAMPOS_INDIVIDUAIS = frozenset(
    {
        "entregador_id",
        "time_id",
        "fanatismo",
        "taxa_aceite_base",
        "turno",
        "no_turno",
        "em_corrida",
        "online",
        "aceitou",
    }
)

_RAIZ = logging.getLogger("propensao")
_log = logging.getLogger(__name__)

# Aplicados nesta ordem: o nome na pasta de usuários sai antes de as pastas serem descartadas,
# senão um caminho que termina nele o deixaria como "nome do arquivo".
_PASTA_DE_USUARIO = re.compile(r'(?i)(?<![\w-])((?:users|home)[\\/]+)[^\\/:"<>|*?\r\n]+')
_PASTAS_WINDOWS = re.compile(
    r'(?:(?<![A-Za-z0-9])[A-Za-z]:(?=[\\/])|(?<![\w.:>\\/])[\\/]{2,}(?=[^\\/\s]))[\\/]*(?:[^\\/:"<>|*?\r\n]+[\\/]+)*'
)
# Enraizado sem letra de disco; exige ao menos uma pasta para não confundir com escapes como "\\n".
_PASTAS_SEM_DISCO = re.compile(r'(?<![\w.~:<>%\\/-])(?:\\+[^\\/:"<>|*?\s][^\\/:"<>|*?\r\n]*)+\\+')
_PASTAS_POSIX = re.compile(r'(?<![\w.~:<>\\/-])/(?=[^/\s])(?:[^/\s:"<>][^/:"<>\r\n]*/)*')


class Cronometro:
    """Mede o tempo decorrido desde a criação."""

    def __init__(self, relogio: Callable[[], float] = time.perf_counter) -> None:
        """Começa a contar usando o relógio informado, em segundos."""
        self._relogio = relogio
        self._inicio = relogio()

    def segundos(self) -> float:
        """Segundos desde a criação."""
        return self._relogio() - self._inicio


def registrar(log: logging.Logger, evento: str, /, **campos: object) -> None:
    """Registra um evento com pares chave=valor.

    Args:
        log: logger do módulo que registra.
        evento: nome curto do evento.
        campos: valores simples (texto, número, caminho ou None), sempre agregados.

    Raises:
        ValueError: se a chave for um campo individual.
        TypeError: se o valor for uma coleção ou outro objeto composto.
    """
    for chave, valor in campos.items():
        if chave in CAMPOS_INDIVIDUAIS:
            raise ValueError(f"campo individual não pode ir para o log: {chave}")
        if not (valor is None or isinstance(valor, str | Real | PurePath)):
            raise TypeError(f"o campo {chave} exige um valor simples, recebido {type(valor).__name__}")
    log.info(evento, extra={"campos": campos})


def registrar_tabela(log: logging.Logger, nome: str, linhas: int, colunas: int) -> None:
    """Registra o tamanho de uma tabela."""
    registrar(log, "tabela", nome=nome, linhas=linhas, colunas=colunas)


def registrar_saida(log: logging.Logger, caminho: Path) -> None:
    """Registra o caminho de um arquivo gravado (relativo à pasta de execução)."""
    registrar(log, "saida", caminho=caminho)


@contextmanager
def configurar(
    etapa: int, pasta: Path = Path("logs"), agora: Callable[[], datetime] = datetime.now
) -> Iterator[Path | None]:
    """Liga o console e o arquivo de log durante uma etapa e desliga ao sair.

    Args:
        etapa: número do script.
        pasta: pasta dos arquivos de log.
        agora: relógio do carimbo no nome do arquivo.

    Yields:
        O arquivo criado, ou None se não foi possível criá-lo (os logs seguem só no console).
    """
    formatador = _Formatador(Path.cwd())
    anteriores = _RAIZ.level, _RAIZ.propagate
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    handlers[0].setFormatter(formatador)
    _RAIZ.addHandler(handlers[0])
    _RAIZ.setLevel(logging.INFO)
    # Outro handler no logger raiz escreveria o texto sem saneamento.
    _RAIZ.propagate = False
    try:
        caminho = None
        try:
            arquivo, caminho = _criar_arquivo(pasta, f"etapa_{etapa:02d}_{agora():%Y%m%d-%H%M%S}")
        except OSError as erro:
            _log.warning(
                "não foi possível criar o arquivo de log em %s (%s); os logs seguem só no console",
                pasta.as_posix(),
                type(erro).__name__,
            )
        else:
            arquivo.setFormatter(formatador)
            handlers.append(arquivo)
            _RAIZ.addHandler(arquivo)
        yield caminho
    finally:
        for handler in handlers:
            _RAIZ.removeHandler(handler)
            handler.close()
        _RAIZ.setLevel(anteriores[0])
        _RAIZ.propagate = anteriores[1]


def _criar_arquivo(pasta: Path, nome: str) -> tuple[logging.FileHandler, Path]:
    pasta.mkdir(parents=True, exist_ok=True)
    # O modo "x" cria sem sobrescrever, mesmo com duas execuções no mesmo segundo.
    for numero in range(1, 1000):
        caminho = pasta / (f"{nome}.log" if numero == 1 else f"{nome}_{numero}.log")
        try:
            return logging.FileHandler(caminho, mode="x", encoding="utf-8", errors="backslashreplace"), caminho
        except FileExistsError:
            continue
    raise FileExistsError(nome)


class _Formatador(logging.Formatter):
    """Uma linha `chave=valor` por registro, já saneada."""

    def __init__(self, base: Path) -> None:
        super().__init__(datefmt="%Y-%m-%dT%H:%M:%S")
        self._base = _padrao_da_base(base)
        self._usuario = _padrao_do_usuario()

    def format(self, record: logging.LogRecord) -> str:
        partes = [
            f"momento={self.formatTime(record, self.datefmt)}",
            f"nivel={record.levelname}",
            f"origem={record.name}",
        ]
        campos: dict[str, object] | None = getattr(record, "campos", None)
        if campos is None:
            partes.append(f"mensagem={_citar(self._sanear(_mensagem(record)))}")
        else:
            partes.append(f"evento={record.getMessage()}")
            partes.extend(f"{chave}={self._valor(valor)}" for chave, valor in campos.items())
        if record.exc_info and record.exc_info[0]:
            partes.extend(self._excecao(record.exc_info[0], record.exc_info[2]))
        return " ".join(partes)

    def _valor(self, valor: object) -> str:
        if valor is None:
            return "nulo"
        texto = self._sanear(valor.as_posix() if isinstance(valor, PurePath) else str(valor))
        if not texto or any(c.isspace() or c in '="' for c in texto):
            return _citar(texto)
        return texto

    # Só o tipo e os pontos da pilha: a mensagem de uma exceção inesperada pode trazer linhas de dados.
    def _excecao(self, tipo: type[BaseException], pilha: TracebackType | None) -> list[str]:
        quadros = traceback.StackSummary.extract(traceback.walk_tb(pilha), lookup_lines=False)
        pontos = " | ".join(f"{Path(q.filename).as_posix()}:{q.lineno} {q.name}" for q in quadros)
        return [f"tipo_excecao={tipo.__name__}", f"pilha={_citar(self._sanear(pontos))}"]

    def _sanear(self, texto: str) -> str:
        if self._base:
            texto = self._base.sub(lambda achado: "" if achado["separador"] else ".", texto)
        texto = _PASTA_DE_USUARIO.sub(r"\g<1>usuario", texto)
        texto = _PASTAS_WINDOWS.sub("<externo>/", texto)
        texto = _PASTAS_SEM_DISCO.sub("<externo>/", texto)
        texto = _PASTAS_POSIX.sub("<externo>/", texto)
        if self._usuario:
            texto = self._usuario.sub("<usuario>", texto)
        return texto


def _mensagem(record: logging.LogRecord) -> str:
    # Sem isto, o logging imprimiria a pilha e os argumentos crus no console.
    try:
        return record.getMessage()
    except (TypeError, ValueError, KeyError):
        return f"mensagem ilegível: {record.msg}"


def _citar(texto: str) -> str:
    # Sem quebras de linha: um valor não pode forjar outra linha de log.
    return '"' + "\\n".join(texto.splitlines()).replace('"', '\\"') + '"'


def _padrao_da_base(base: Path) -> re.Pattern[str] | None:
    # Na raiz do disco, "tornar relativo" só revelaria as pastas de usuário.
    if len(base.parts) < 2:
        return None
    partes = r"[\\/]+".join(re.escape(parte.strip("\\/")) for parte in base.parts)
    return re.compile(rf"(?i){partes}(?:(?P<separador>[\\/]+)|(?![\w.~-]))")


def _padrao_do_usuario() -> re.Pattern[str] | None:
    try:
        usuario = getpass.getuser()
    except (OSError, ImportError, KeyError):
        return None
    # Nomes muito curtos apagariam palavras comuns.
    if len(usuario) < 3:
        return None
    return re.compile(rf"(?i)(?<![^\W_]){re.escape(usuario)}(?![^\W_])")
