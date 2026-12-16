"""Logs em `chave=valor`, no console e em `logs/etapa_NN_<carimbo>.log` (ADR 0012, RNF-14).

Duas garantias valem para tudo o que passa por aqui:

- Sem caminhos pessoais: o saneamento (`saneamento.py`) é feito no formatador, o último ponto antes da
  escrita, para cobrir também o evento, mensagens de terceiros e pilhas de exceção.
- Sem dado individual: `registrar` só aceita valores simples e recusa os nomes de campo das linhas
  geradas. Texto livre (`log.info`, ou o conteúdo de um valor de texto) não é inspecionado: nele só
  entram agregados.

O carimbo de tempo existe só no nome e nas linhas do log. Logs ficam fora do git e dos manifestos:
carimbos nunca entram em arquivo que tenha o hash conferido (RNF-01).
"""

import contextlib
import logging
import re
import sys
import time
import traceback
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime
from numbers import Real
from pathlib import Path, PurePath
from types import TracebackType

from propensao.infra.saneamento import Saneador

# Colunas por entregador, por observação e da verdade latente (dados.md, seções 3 e 3.6): nunca vão
# para o log. Agregados com outro nome (ex.: fanatismo_medio, entregadores) são permitidos.
CAMPOS_INDIVIDUAIS = frozenset(
    {
        "entregador",
        "entregador_id",
        "time",
        "time_id",
        "fanatismo",
        "taxa_aceite_base",
        "taxa_aceite_hist",
        "turno",
        "no_turno",
        "em_corrida",
        "online",
        "aceitou",
        "corrida_continua",
        "queda_liquida",
        "p_online",
        "p_aceitou",
        "p_aceitou_sem_jogo",
    }
)
# Sem "_" e sem caixa, para pegar também camelCase (idEntregador).
_SEM_SEPARADOR = frozenset(campo.replace("_", "") for campo in CAMPOS_INDIVIDUAIS) | {
    junto
    for id_ in ("id", "ids")
    for quem in ("entregador", "entregadores", "time", "times")
    for junto in (id_ + quem, quem + id_)
}
# Chaves que o formatador já escreve; repeti-las tornaria a linha ambígua.
_RESERVADAS = frozenset({"momento", "nivel", "origem", "evento", "mensagem", "tipo_excecao", "causa", "pilha"})
_CONTROLE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")
_PASTA_DOS_PACOTES = Path(__file__).parents[2]

_RAIZ = logging.getLogger("propensao")
_log = logging.getLogger(__name__)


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
        ValueError: se a chave for um campo individual, reservada ou não for um identificador.
        TypeError: se o valor for uma coleção ou outro objeto composto.
    """
    for chave, valor in campos.items():
        if _e_individual(chave):
            raise ValueError(f"campo individual não pode ir para o log: {chave}")
        if chave in _RESERVADAS or not chave.isidentifier():
            raise ValueError(f"chave reservada ou inválida no log: {chave!r}")
        if not (valor is None or isinstance(valor, str | Real | PurePath)):
            raise TypeError(f"o campo {chave} exige um valor simples, recebido {type(valor).__name__}")
    log.info(evento, extra={"campos": campos})


def _e_individual(chave: str) -> bool:
    nome = chave.casefold()
    partes = set(nome.split("_"))
    identificador = partes & {"id", "ids"} and partes & {"entregador", "entregadores", "time", "times"}
    return nome.replace("_", "") in _SEM_SEPARADOR or bool(identificador)


def registrar_tabela(log: logging.Logger, nome: str, linhas: int, colunas: int) -> None:
    """Registra o tamanho de uma tabela."""
    registrar(log, "tabela", nome=nome, linhas=linhas, colunas=colunas)


def registrar_saida(log: logging.Logger, caminho: Path) -> None:
    """Registra o caminho de um arquivo gravado (relativo à pasta de execução)."""
    registrar(log, "saida", caminho=caminho)


@contextmanager
def configurar(
    etapa: int,
    pasta: Path = Path("logs"),
    agora: Callable[[], datetime] = datetime.now,
    pastas_da_config: Sequence[Path] = (),
) -> Iterator[Path | None]:
    """Liga o console e o arquivo de log durante uma etapa e desliga ao sair.

    Args:
        etapa: número do script.
        pasta: pasta dos arquivos de log.
        agora: relógio do carimbo no nome do arquivo.
        pastas_da_config: pastas informadas pelo usuário, para não aparecerem em mensagens.

    Yields:
        O arquivo criado, ou None se não foi possível criá-lo (os logs seguem só no console).
    """
    formatador = _Formatador(Saneador.do_ambiente(pastas_da_config))
    anteriores = _RAIZ.level, _RAIZ.propagate
    handlers: list[logging.Handler] = [_Console(sys.stderr)]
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
        # O arquivo sai primeiro: uma falha ao fechá-lo ainda é avisada no console.
        for handler in reversed(handlers):
            _RAIZ.removeHandler(handler)
            handler.close()
        _RAIZ.setLevel(anteriores[0])
        _RAIZ.propagate = anteriores[1]


class _Console(logging.StreamHandler):  # type: ignore[type-arg]
    # O tratamento padrão imprimiria a pilha e os argumentos crus, sem saneamento.
    def handleError(self, record: logging.LogRecord) -> None:  # noqa: N802
        with contextlib.suppress(OSError, ValueError):
            sys.stderr.write("falha ao escrever uma linha de log no console\n")


class _Arquivo(logging.FileHandler):
    """Arquivo de log cujas falhas (ex.: disco cheio) não derrubam a etapa nem vazam caminhos."""

    _falhou = False

    def handleError(self, record: logging.LogRecord) -> None:  # noqa: N802
        self._avisar()

    def close(self) -> None:
        try:
            super().close()
        # ValueError: o stream já foi fechado por fora.
        except (OSError, ValueError):
            self._avisar()

    def _avisar(self) -> None:
        if self._falhou:
            return
        self._falhou = True
        erro = sys.exc_info()[1]
        _log.warning("falha ao escrever o arquivo de log (%s); confira o console", type(erro).__name__)


def _criar_arquivo(pasta: Path, nome: str) -> tuple[_Arquivo, Path]:
    pasta.mkdir(parents=True, exist_ok=True)
    # O modo "x" cria sem sobrescrever, mesmo com duas execuções no mesmo segundo.
    for numero in range(1, 1000):
        caminho = pasta / (f"{nome}.log" if numero == 1 else f"{nome}_{numero}.log")
        try:
            return _Arquivo(caminho, mode="x", encoding="utf-8", errors="backslashreplace"), caminho
        except FileExistsError:
            continue
    raise FileExistsError(nome)


class _Formatador(logging.Formatter):
    """Uma linha `chave=valor` por registro, já saneada."""

    def __init__(self, saneador: Saneador) -> None:
        super().__init__(datefmt="%Y-%m-%dT%H:%M:%S")
        self._saneador = saneador

    def format(self, record: logging.LogRecord) -> str:
        partes = [
            f"momento={self.formatTime(record, self.datefmt)}",
            f"nivel={record.levelname}",
            f"origem={record.name}",
        ]
        campos: dict[str, object] | None = getattr(record, "campos", None)
        if campos is None:
            partes.append(f"mensagem={_citar(self._saneador.texto(_mensagem(record)))}")
        else:
            partes.append(f"evento={self._valor(record.getMessage())}")
            partes.extend(f"{chave}={self._valor(valor)}" for chave, valor in campos.items())
        if record.exc_info and record.exc_info[1]:
            partes.extend(self._excecao(record.exc_info[1], record.exc_info[2]))
        return " ".join(partes)

    def _valor(self, valor: object) -> str:
        if valor is None:
            return "nulo"
        texto = self._saneador.caminho(valor) if isinstance(valor, PurePath) else self._saneador.texto(str(valor))
        if not texto or _CONTROLE.search(texto) or any(c.isspace() or c in '="' for c in texto):
            return _citar(texto)
        return texto

    # A mensagem de uma exceção inesperada pode trazer linhas de dados: vão só os tipos, a pilha e,
    # para erro do sistema, o número e o arquivo.
    def _excecao(self, erro: BaseException, pilha: TracebackType | None) -> list[str]:
        cadeia = _causas(erro)
        partes = [f"tipo_excecao={type(erro).__name__}"]
        if cadeia:
            partes.append(f"causa={','.join(type(causa).__name__ for causa in cadeia)}")
        do_sistema = next((e for e in [erro, *cadeia] if isinstance(e, OSError)), None)
        if do_sistema and do_sistema.errno is not None:
            partes.append(f"errno={do_sistema.errno}")
        if do_sistema and isinstance(do_sistema.filename, str | PurePath):
            partes.append(f"arquivo={self._valor(Path(do_sistema.filename))}")
        quadros = traceback.StackSummary.extract(traceback.walk_tb(pilha), lookup_lines=False)
        pontos = " | ".join(f"{self._arquivo_do_quadro(q.filename)}:{q.lineno} {q.name}" for q in quadros)
        return [*partes, f"pilha={_citar(pontos)}"]

    def _arquivo_do_quadro(self, nome: str) -> str:
        caminho = Path(nome)
        # Nomes de pacote e de biblioteca são úteis e não identificam ninguém, onde quer que estejam.
        if "site-packages" in caminho.parts:
            return "/".join(caminho.parts[caminho.parts.index("site-packages") :])
        if caminho.is_relative_to(_PASTA_DOS_PACOTES):
            return caminho.relative_to(_PASTA_DOS_PACOTES).as_posix()
        return self._saneador.caminho(caminho)


def _causas(erro: BaseException) -> list[BaseException]:
    causas: list[BaseException] = []
    atual: BaseException | None = erro
    while atual is not None:
        atual = atual.__cause__ or (None if atual.__suppress_context__ else atual.__context__)
        if atual is None or atual is erro or atual in causas:
            break
        causas.append(atual)
    return causas


def _mensagem(record: logging.LogRecord) -> str:
    # Sem isto, uma mensagem com argumentos errados perderia a linha inteira.
    try:
        return record.getMessage()
    except Exception:
        return f"mensagem ilegível: {record.msg}"


def _citar(texto: str) -> str:
    # Controles escapados: um valor não pode forjar outra linha nem comandar o terminal.
    escapado = _CONTROLE.sub(lambda achado: repr(achado[0])[1:-1], texto.replace('"', '\\"'))
    return f'"{escapado}"'
