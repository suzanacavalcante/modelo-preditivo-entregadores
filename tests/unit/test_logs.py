"""Formato, arquivo, cronômetro e proteção de dados dos logs (RNF-14, F0-03)."""

import errno
import json
import logging
from datetime import datetime
from pathlib import Path

import pytest

from propensao.infra import logs, saneamento

AGORA = datetime(2026, 3, 1, 14, 5, 9)
_log = logging.getLogger("propensao.teste")


def _relogio() -> datetime:
    return AGORA


@pytest.fixture(autouse=True)
def _na_pasta_temporaria(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


def _ler(caminho: Path | None) -> str:
    assert caminho is not None
    return caminho.read_text(encoding="utf-8")


def _registrado(mensagem: str, *argumentos: object) -> str:
    with logs.configurar(1, agora=_relogio) as arquivo:
        _log.info(mensagem, *argumentos)
    return _ler(arquivo)


def test_arquivo_com_etapa_e_carimbo() -> None:
    with logs.configurar(3, agora=_relogio) as arquivo:
        pass
    assert arquivo == Path("logs/etapa_03_20260301-140509.log")
    assert arquivo.is_file()


def test_mesmo_segundo_nao_sobrescreve() -> None:
    arquivos = []
    for texto in ("primeira", "segunda", "terceira"):
        with logs.configurar(1, agora=_relogio) as arquivo:
            _log.info(texto)
        arquivos.append(arquivo)
    assert len(set(arquivos)) == 3
    for texto, arquivo in zip(("primeira", "segunda", "terceira"), arquivos, strict=True):
        assert texto in _ler(arquivo)
        assert _ler(arquivo).count("\n") == 1


def test_formato_chave_valor_no_arquivo_e_no_console(capsys: pytest.CaptureFixture[str]) -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        logs.registrar(_log, "inicio", semente=7, hash_config="abc", nota="com espaço", vazio="", nulo=None)
    linha = _ler(arquivo)
    assert linha.startswith("momento=2026-")
    assert " nivel=INFO origem=propensao.teste evento=inicio semente=7 hash_config=abc " in linha
    assert 'nota="com espaço" vazio="" nulo=nulo' in linha
    assert capsys.readouterr().err == linha


def test_mensagem_livre_vira_chave_mensagem() -> None:
    assert 'nivel=INFO origem=propensao.teste mensagem="ação concluída"' in _registrado("ação concluída")


def test_quebra_de_linha_nao_forja_outra_linha() -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        _log.info("a\nnivel=ERROR falso")
        logs.registrar(_log, "x", valor='b\r\n"c')
    assert _ler(arquivo).count("\n") == 2


def test_chamadas_repetidas_nao_duplicam_handlers(capsys: pytest.CaptureFixture[str]) -> None:
    for _ in range(2):
        with logs.configurar(1, agora=_relogio):
            pass
    with logs.configurar(1, agora=_relogio) as arquivo:
        _log.info("uma vez")
    assert _ler(arquivo).count("uma vez") == 1
    assert capsys.readouterr().err.count("uma vez") == 1
    assert logging.getLogger("propensao").handlers == []
    assert logging.getLogger("propensao").propagate is True


def test_logs_sem_escrita_segue_no_console(capsys: pytest.CaptureFixture[str]) -> None:
    Path("logs").write_text("um arquivo no lugar da pasta", encoding="utf-8")
    with logs.configurar(1, agora=_relogio) as arquivo:
        _log.info("continua")
    assert arquivo is None
    erro = capsys.readouterr().err
    assert "nivel=WARNING" in erro
    assert "não foi possível criar o arquivo de log" in erro
    assert "continua" in erro


def test_sem_permissao_segue_no_console(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def negar(*args: object, **kwargs: object) -> None:
        raise PermissionError(13, "negado", str(Path.home() / "x.log"))

    monkeypatch.setattr(logs, "_Arquivo", negar)
    with logs.configurar(1, agora=_relogio) as arquivo:
        _log.info("continua")
    assert arquivo is None
    erro = capsys.readouterr().err
    assert "continua" in erro
    assert str(Path.home()) not in erro


def test_cronometro_com_relogio_injetado() -> None:
    instantes = iter([10.0, 12.5, 14.0])
    cronometro = logs.Cronometro(relogio=lambda: next(instantes))
    assert cronometro.segundos() == 2.5
    assert cronometro.segundos() == 4.0


@pytest.mark.parametrize(
    ("caminho", "esperado"),
    [
        (r"C:\Users\Fulano\dados\x.csv", "<externo>/x.csv"),
        (r"D:\Maria Silva\Minha Pasta\x.csv", "<externo>/x.csv"),
        ("c:/users/Fulano de Tal/x.csv", "<externo>/x.csv"),
        (r"\\servidor\pasta\x.csv", "<externo>/x.csv"),
        ("/home/fulano/dados/x.csv", "<externo>/x.csv"),
        ("/Users/fulano/x.csv", "<externo>/x.csv"),
        ("/var/x.csv", "<externo>/x.csv"),
        (r"\dados\Minha Pasta\x.csv", "<externo>/x.csv"),
    ],
)
def test_caminho_absoluto_de_fora_perde_as_pastas(caminho: str, esperado: str) -> None:
    for texto in (f"lendo {caminho}: falhou", f"lendo {caminho!r}"):
        linha = _registrado("%s", texto)
        assert esperado in linha
        for vazado in ("Fulano", "fulano", "Maria", "servidor", "Users", "home", "var/", "dados", "C:", "D:"):
            assert vazado not in linha


@pytest.mark.parametrize("caminho", [r"C:\Users\Fulano", "/home/fulano", r"C:\Users\Maria Silva"])
def test_a_propria_pasta_do_usuario_nao_revela_o_nome(caminho: str) -> None:
    linha = _registrado("pasta %s", caminho)
    assert "ulano" not in linha
    assert "Maria" not in linha


def test_nome_do_usuario_solto_e_ocultado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(saneamento.getpass, "getuser", lambda: "zuleide")
    linha = _registrado("arquivo de Zuleide em ../../zuleide/x")
    assert "uleide" not in linha
    assert "<usuario>" in linha


def test_sem_nome_de_usuario_no_sistema(monkeypatch: pytest.MonkeyPatch) -> None:
    def falhar() -> str:
        raise OSError("sem usuário")

    monkeypatch.setattr(saneamento.getpass, "getuser", falhar)
    assert "ok" in _registrado("ok")


def test_caminho_dentro_do_projeto_fica_relativo(tmp_path: Path) -> None:
    dentro = tmp_path / "data" / "x.csv"
    with logs.configurar(1, agora=_relogio) as arquivo:
        logs.registrar_saida(_log, dentro)
        _log.info("lido %s", str(dentro))
        _log.info("base %r", str(tmp_path))
        _log.info("vizinho %s-2", tmp_path)
    texto = _ler(arquivo)
    assert "evento=saida caminho=data/x.csv" in texto
    assert str(tmp_path) not in texto
    assert tmp_path.as_posix() not in texto
    assert "base '.'" in texto


def test_texto_que_nao_e_caminho_fica_intacto() -> None:
    mensagem = "min/max e/ou 3 / 4 em [fator].piso: https://exemplo.org/a"
    assert mensagem in _registrado(mensagem)


@pytest.mark.parametrize("campo", ["entregador_id", "time_id", "turno", "fanatismo", "taxa_aceite_base", "aceitou"])
def test_campo_individual_e_recusado(campo: str) -> None:
    with pytest.raises(ValueError, match="individual"):
        logs.registrar(_log, "x", **{campo: 1})


@pytest.mark.parametrize("valor", [[1, 2], {"a": 1}, (1,), object()])
def test_so_aceita_valor_simples(valor: object) -> None:
    with pytest.raises(TypeError, match="valor simples"):
        logs.registrar(_log, "x", linhas=valor)


def test_numeros_do_numpy_sao_aceitos() -> None:
    np = pytest.importorskip("numpy")
    with logs.configurar(1, agora=_relogio) as arquivo:
        logs.registrar_tabela(_log, "jogos", linhas=np.int64(300), colunas=9)
    assert "evento=tabela nome=jogos linhas=300 colunas=9" in _ler(arquivo)


def test_excecao_registra_tipo_e_pilha_sem_mensagem_nem_caminho_absoluto() -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        try:
            raise KeyError("linha do entregador 17")
        except KeyError:
            _log.exception("falhou")
    texto = _ler(arquivo)
    assert "tipo_excecao=KeyError" in texto
    assert "test_logs.py:" in texto
    assert "entregador 17" not in texto
    assert str(Path(__file__).parent) not in texto
    assert texto.count("\n") == 1


def test_argumentos_errados_nao_despejam_pilha_nem_valores(capsys: pytest.CaptureFixture[str]) -> None:
    linha = _registrado("linhas=%d", "entregador 17")
    assert 'mensagem="mensagem ilegível: linhas=%d"' in linha
    erro = capsys.readouterr().err
    assert "Traceback" not in erro
    assert "entregador 17" not in erro


@pytest.mark.parametrize("evento", [r"gravado em C:\Users\Maria Souza\x.csv", "gravado em /srv/empresa/x.csv"])
def test_evento_tambem_e_saneado_e_citado(evento: str) -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        logs.registrar(_log, evento)
    assert 'evento="gravado em <externo>/x.csv"' in _ler(arquivo)


@pytest.mark.parametrize(
    "chave",
    [
        "Entregador_ID", "entregadorId", "id_entregador", "entregador", "entregador_ids", "ids_entregadores",
        "id_time", "time", "TIME_ID", "p_online", "p_aceitou", "p_aceitou_sem_jogo", "queda_liquida",
        "corrida_continua", "Aceitou", "taxa_aceite_hist",
    ],
)  # fmt: skip
def test_variacoes_de_campo_individual_sao_recusadas(chave: str) -> None:
    with pytest.raises(ValueError, match="individual"):
        logs.registrar(_log, "x", **{chave: 1})


def test_agregados_continuam_permitidos() -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        logs.registrar(_log, "x", entregadores=60, fanatismo_medio=0.5, linhas_online=3, ids_jogos=2)
    assert "entregadores=60 fanatismo_medio=0.5 linhas_online=3 ids_jogos=2" in _ler(arquivo)


@pytest.mark.parametrize("chave", ["nivel", "evento", "momento", "origem", "mensagem", "pilha", "a b", "a=b"])
def test_chave_reservada_ou_invalida_e_recusada(chave: str) -> None:
    with pytest.raises(ValueError, match="reservada"):
        logs.registrar(_log, "x", **{chave: 1})


def test_valor_com_igual_ou_aspas_e_citado() -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        logs.registrar(_log, "x", a="b=c", d='e"f')
    assert 'evento=x a="b=c" d="e\\"f"' in _ler(arquivo)


def test_controles_sao_escapados(capsys: pytest.CaptureFixture[str]) -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        _log.info("a\x1b[31mb\tc\x9bd")
        logs.registrar(_log, "x", valor="a\x1b\x00")
    texto = _ler(arquivo) + capsys.readouterr().err
    assert "\x1b" not in texto
    assert "a\\x1b[31mb\\tc\\x9bd" in texto
    assert 'valor="a\\x1b\\x00"' in texto


def test_caractere_invalido_em_utf8_nao_perde_a_linha() -> None:
    assert "a\\udcffb" in _registrado("a\udcffb")


class _SemEspaco:
    def write(self, texto: str) -> None:
        raise OSError(errno.ENOSPC, "disco cheio", str(Path.home() / "x.log"))

    def flush(self) -> None:
        self.write("")

    def close(self) -> None:
        self.write("")


def test_falha_de_escrita_avisa_uma_vez_e_nao_levanta(capsys: pytest.CaptureFixture[str]) -> None:
    raiz = logging.getLogger("propensao")
    with logs.configurar(1, agora=_relogio):
        [arquivo] = [h for h in raiz.handlers if isinstance(h, logging.FileHandler)]
        assert arquivo.stream
        arquivo.stream.close()
        arquivo.stream = _SemEspaco()  # type: ignore[assignment]
        _log.info("primeira")
        _log.info("segunda")
    erro = capsys.readouterr().err
    assert erro.count("falha ao escrever o arquivo de log (OSError)") == 1
    assert "primeira" in erro and "segunda" in erro
    assert "Logging error" not in erro and "Traceback" not in erro
    assert str(Path.home()) not in erro
    assert raiz.handlers == [] and raiz.propagate is True


def test_falha_no_console_nao_despeja_pilha(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    with logs.configurar(1, agora=_relogio):
        [console] = [h for h in logging.getLogger("propensao").handlers if type(h).__name__ == "_Console"]
        monkeypatch.setattr(console, "format", lambda record: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            console.format(logging.makeLogRecord({}))
        monkeypatch.setattr(console, "emit", lambda record: console.handleError(record))
        _log.info("segredo")
    erro = capsys.readouterr().err
    assert "falha ao escrever uma linha de log" in erro
    assert "segredo" not in erro and "Traceback" not in erro


def test_o_arquivo_e_fechado_ao_sair() -> None:
    with logs.configurar(1, agora=_relogio):
        handlers = list(logging.getLogger("propensao").handlers)
    [arquivo] = [h for h in handlers if isinstance(h, logging.FileHandler)]
    assert arquivo.stream is None


def test_excecao_traz_a_cadeia_e_o_arquivo_sem_a_mensagem() -> None:
    with logs.configurar(1, agora=_relogio) as arquivo:
        try:
            try:
                open(Path("data") / "nao_existe.csv")  # noqa: SIM115
            except OSError as erro:
                raise RuntimeError("linha do entregador 17") from erro
        except RuntimeError:
            _log.exception("falhou")
        try:
            json.loads("{entregador 17")
        except ValueError:
            try:
                raise KeyError("17")  # noqa: B904
            except KeyError:
                _log.exception("falhou")
    texto = _ler(arquivo)
    assert "tipo_excecao=RuntimeError causa=FileNotFoundError errno=2 arquivo=data/nao_existe.csv" in texto
    assert "tipo_excecao=KeyError causa=JSONDecodeError pilha=" in texto
    assert "entregador" not in texto


def test_pilha_saneada_e_pacotes_identificados() -> None:
    codigo = compile("raise KeyError(1)", r"C:\Users\Fulano\segredo\x.py", "exec")
    with logs.configurar(1, agora=_relogio) as arquivo:
        acoes = [
            lambda: exec(codigo),
            lambda: json.loads(None),  # type: ignore[arg-type]
            lambda: logs.registrar(_log, "a b", time=1),
        ]
        for acao in acoes:
            try:
                acao()
            except (KeyError, TypeError, ValueError):
                _log.exception("falhou")
    texto = _ler(arquivo)
    assert "<externo>/x.py:1 <module>" in texto
    assert "Fulano" not in texto and "segredo" not in texto
    assert "propensao/infra/logs.py:" in texto
    assert str(Path(__file__).parents[2]) not in texto


@pytest.mark.parametrize(
    "chave", ["idEntregador", "IdEntregador", "identregador", "idsEntregadores", "idTime", "timeId"]
)
def test_identificador_em_camel_case_e_recusado(chave: str) -> None:
    with pytest.raises(ValueError, match="individual"):
        logs.registrar(_log, "x", **{chave: 1})


def test_erro_de_formatacao_nao_acusa_o_arquivo(capsys: pytest.CaptureFixture[str]) -> None:
    linha = _registrado("%c", 10**30)
    assert 'mensagem="mensagem ilegível: %c"' in linha
    assert "falha ao escrever" not in capsys.readouterr().err
