"""Erros do domínio."""


# Nomes em português fixados no plano (F0-03); por isso sem o sufixo "Error".
class ErroConfig(Exception):  # noqa: N818
    """Configuração ausente, ilegível ou inválida; a mensagem é mostrada ao usuário."""


class ErroGeracao(Exception):  # noqa: N818
    """Os dados sintéticos não puderam ser gerados com os parâmetros dados."""


class ErroDados(Exception):  # noqa: N818
    """Dados lidos ou gerados violam uma regra de validação que bloqueia a etapa."""
