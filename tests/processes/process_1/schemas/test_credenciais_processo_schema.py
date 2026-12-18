"""Testes unitários do schema `CredenciaisProcessoSchema`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.common.schemas import CredenciaisSchema
from src.processes.process_1.schemas import CredenciaisProcessoSchema


def test_credenciais_processo_schema_valido() -> None:
    """Garante que `CredenciaisProcessoSchema` aceita credenciais válidas do iProcess Web."""
    cred = CredenciaisProcessoSchema(
        iprocess_web=CredenciaisSchema(login="usuario_iprocess", senha="valor_ficticio_teste")
    )

    assert cred.iprocess_web.login == "usuario_iprocess"


def test_credenciais_processo_schema_rejeita_vazio() -> None:
    """Garante que `CredenciaisProcessoSchema` rejeita login vazio."""
    with pytest.raises(ValidationError):
        CredenciaisProcessoSchema(iprocess_web=CredenciaisSchema(login="", senha="valor_ficticio_teste"))
