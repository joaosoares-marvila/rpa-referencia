"""Testes unitários dos schemas de parâmetros compartilhados."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.common.schemas import (
    ParametrosEstaticosCompartilhadosSchema,
    ParametrosExecucaoCompartilhadosSchema,
)


def test_parametros_execucao_compartilhados_padroes() -> None:
    """Garante os valores padrão de `ParametrosExecucaoCompartilhadosSchema`."""
    params = ParametrosExecucaoCompartilhadosSchema()

    assert params.processo is None
    assert params.headless is False
    assert params.ambiente_prd is False
    assert params.enviar_email is False
    assert params.smtp_servidor is None
    assert params.smtp_porta == 587


def test_parametros_execucao_compartilhados_conversao_tipos() -> None:
    """Garante a coerção de strings para booleanos e inteiros nos parâmetros de execução."""
    params = ParametrosExecucaoCompartilhadosSchema(
        processo="1",
        headless="True",
        ambiente_prd="false",
        enviar_email="1",
        smtp_servidor="smtp.exemplo.local",
        smtp_porta="2525",
    )

    assert params.processo == "1"
    assert params.headless is True
    assert params.ambiente_prd is False
    assert params.enviar_email is True
    assert params.smtp_servidor == "smtp.exemplo.local"
    assert params.smtp_porta == 2525


def test_parametros_estaticos_compartilhados_strip_e_obrigatorio() -> None:
    """Garante remoção de espaços e rejeição de string vazia em `label_credenciais_smtp`."""
    params = ParametrosEstaticosCompartilhadosSchema(label_credenciais_smtp="  cred_smtp  ")
    assert params.label_credenciais_smtp == "cred_smtp"

    with pytest.raises(ValidationError):
        ParametrosEstaticosCompartilhadosSchema(label_credenciais_smtp="   ")
