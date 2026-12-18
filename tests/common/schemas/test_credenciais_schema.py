"""Testes unitários dos schemas de credenciais compartilhadas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.common.schemas import CredenciaisCompartilhadasSchema, CredenciaisSchema


def test_credenciais_schema_valido() -> None:
    """Garante que `CredenciaisSchema` aceita login e senha preenchidos."""
    credencial = CredenciaisSchema(login="usuario_teste", senha="valor_ficticio_teste")

    assert credencial.login == "usuario_teste"
    assert credencial.senha == "valor_ficticio_teste"


def test_credenciais_schema_oculta_valor_em_erro() -> None:
    """Garante que `CredenciaisSchema` rejeita strings vazias e oculta valores na mensagem de erro."""
    segredo_teste = "valor_ficticio_invalido"

    with pytest.raises(ValidationError) as exc_info:
        CredenciaisSchema(login="", senha=segredo_teste)

    assert segredo_teste not in str(exc_info.value)


def test_credenciais_compartilhadas_schema_valido() -> None:
    """Garante que `CredenciaisCompartilhadasSchema` encapsula a credencial SMTP."""
    credenciais = CredenciaisCompartilhadasSchema(
        smtp=CredenciaisSchema(login="bot@exemplo.local", senha="valor_ficticio_teste")
    )

    assert credenciais.smtp.login == "bot@exemplo.local"
