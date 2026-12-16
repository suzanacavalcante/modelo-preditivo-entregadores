"""Erros do domínio."""


# Nomes em português fixados no plano (F0-03); por isso sem o sufixo "Error".
class ErroConfig(Exception):  # noqa: N818
    """Configuração ausente, ilegível ou inválida; a mensagem é mostrada ao usuário."""
