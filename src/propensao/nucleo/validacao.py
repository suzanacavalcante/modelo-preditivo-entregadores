"""Conversão de tabelas já lidas (dicionários) em dataclasses imutáveis, com limites por campo.

Puro: não lê arquivos. Rejeita chave ausente ou desconhecida, para um erro de digitação não virar padrão silencioso.
"""

import dataclasses
import math
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any, get_args, get_origin, get_type_hints

from propensao.nucleo.erros import ErroConfig

# A especificação TOML só garante inteiros de 64 bits; o tomllib aceita maiores, que estouram depois.
MAIOR_INTEIRO = 2**63 - 1


def regra(
    *,
    minimo: float | None = None,
    maximo: float | None = None,
    maior_que: float | None = None,
    itens: tuple[int, int] | None = None,
) -> Any:
    """Declara os limites de um campo; em listas, os limites numéricos valem para cada item.

    Args:
        minimo: menor valor aceito (inclusive).
        maximo: maior valor aceito (inclusive).
        maior_que: limite inferior exclusivo.
        itens: quantidade mínima e máxima de itens de uma lista (sem isso, basta não ser vazia).
    """
    limites = {"minimo": minimo, "maximo": maximo, "maior_que": maior_que, "itens": itens}
    return dataclasses.field(metadata=limites)


def construir[T](classe: type[T], tabela: object, caminho: str = "") -> T:
    """Constrói a dataclass a partir da tabela, validando chaves, tipos e limites.

    Args:
        classe: dataclass de destino.
        tabela: dicionário lido do arquivo.
        caminho: posição no arquivo, usada nas mensagens.

    Raises:
        ErroConfig: na primeira chave, tipo ou limite inválido.
    """
    if not isinstance(tabela, dict):
        raise ErroConfig(f"{caminho} deve ser uma tabela")
    tipos = get_type_hints(classe)
    campos = dataclasses.fields(classe)  # type: ignore[arg-type]
    prefixo = f"{caminho}: " if caminho else ""
    for chave in tabela:
        if chave not in tipos:
            raise ErroConfig(f"{prefixo}chave desconhecida '{chave}'")
    valores: dict[str, Any] = {}
    for campo in campos:
        if campo.name not in tabela:
            raise ErroConfig(f"{prefixo}falta a chave '{campo.name}'")
        tipo = tipos[campo.name]
        if caminho:
            destino = f"{caminho}.{campo.name}"
        else:
            destino = f"[{campo.name}]" if dataclasses.is_dataclass(tipo) else campo.name
        valores[campo.name] = _converter(tipo, tabela[campo.name], destino, campo.metadata)
    return classe(**valores)


def _converter(tipo: Any, valor: object, caminho: str, limites: Any) -> Any:
    if dataclasses.is_dataclass(tipo):
        return construir(tipo, valor, caminho)  # type: ignore[arg-type]
    if get_origin(tipo) is tuple:
        return _lista(get_args(tipo)[0], valor, caminho, limites)
    if tipo is bool:
        if not isinstance(valor, bool):
            raise ErroConfig(f"{caminho} deve ser verdadeiro ou falso")
        return valor
    if tipo is date:
        # datetime é subclasse de date e precisa ser recusado à parte.
        if not isinstance(valor, date) or isinstance(valor, datetime):
            raise ErroConfig(f"{caminho} deve ser uma data AAAA-MM-DD, sem aspas")
        return valor
    if tipo in (str, Path):
        if not isinstance(valor, str):
            raise ErroConfig(f"{caminho} deve ser um texto")
        if not valor.strip():
            raise ErroConfig(f"{caminho} não pode ser vazio")
        # Categorias C*: controle (inclui NUL) e formatação (inclui largura zero).
        if any(unicodedata.category(c).startswith("C") for c in valor):
            raise ErroConfig(f"{caminho} não pode conter caractere invisível ou de controle")
        return tipo(valor)
    return _numero(tipo, valor, caminho, limites)


def _lista(tipo_item: Any, valor: object, caminho: str, limites: Any) -> tuple[Any, ...]:
    if not isinstance(valor, list):
        raise ErroConfig(f"{caminho} deve ser uma lista")
    quantidade = limites.get("itens")
    if quantidade is None and not valor:
        raise ErroConfig(f"{caminho} não pode ser vazio")
    if quantidade is not None and not quantidade[0] <= len(valor) <= quantidade[1]:
        menor, maior = quantidade
        faixa = f"{menor}" if menor == maior else f"de {menor} a {maior}"
        raise ErroConfig(f"{caminho} deve ter {faixa} itens")
    # Posições contadas a partir de 1 nas mensagens.
    return tuple(_converter(tipo_item, item, f"{caminho}[{i}]", limites) for i, item in enumerate(valor, 1))


def _numero(tipo: type, valor: object, caminho: str, limites: Any) -> int | float:
    # bool é subclasse de int: sem a checagem, `true` seria aceito como 1.
    aceitos = (int,) if tipo is int else (int, float)
    if isinstance(valor, bool) or not isinstance(valor, aceitos):
        nome = "um número inteiro" if tipo is int else "um número"
        raise ErroConfig(f"{caminho} deve ser {nome}")
    if isinstance(valor, int) and not -MAIOR_INTEIRO - 1 <= valor <= MAIOR_INTEIRO:
        raise ErroConfig(f"{caminho} é um número grande demais")
    # TOML aceita nan e inf, que passariam por qualquer comparação de limite.
    if isinstance(valor, float) and not math.isfinite(valor):
        raise ErroConfig(f"{caminho} deve ser um número finito")
    minimo, maximo, maior_que = limites.get("minimo"), limites.get("maximo"), limites.get("maior_que")
    if minimo is not None and valor < minimo:
        raise ErroConfig(f"{caminho} deve ser no mínimo {minimo}")
    if maior_que is not None and valor <= maior_que:
        raise ErroConfig(f"{caminho} deve ser maior que {maior_que}")
    if maximo is not None and valor > maximo:
        raise ErroConfig(f"{caminho} deve ser no máximo {maximo}")
    return float(valor) if tipo is float else int(valor)
