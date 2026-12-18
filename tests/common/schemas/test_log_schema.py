"""Testes unitários do schema de log e da enumeração `NivelLog`."""

from __future__ import annotations

import json
from datetime import datetime
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from src.common.schemas import LogSchema, NivelLog


def test_nivel_log_converte_critical_para_error() -> None:
    """Garante que `NivelLog` mapeia `'CRITICAL'` para `NivelLog.ERROR`."""
    assert NivelLog("CRITICAL") is NivelLog.ERROR


def test_nivel_log_rejeita_nivel_desconhecido() -> None:
    """Garante que `NivelLog` rejeita valores não mapeados com `ValueError`."""
    with pytest.raises(ValueError):
        NivelLog("TRACE")


def test_nivel_log_missing_erro_inesperado() -> None:
    """Garante que `NivelLog._missing_` propaga erro contextualizado quando a comparação falha."""

    class ValorIncomparavel:
        """Objeto auxiliar cuja comparação de igualdade gera erro inesperado."""

        def __eq__(self, other: object) -> bool:
            """Lança erro simulado ao comparar igualdade."""
            raise RuntimeError("comparacao invalida")

    with pytest.raises(Exception, match="Erro inesperado ao converter o nível de log"):
        NivelLog._missing_(ValorIncomparavel())


def test_log_schema_para_valores_serializa_campos_e_extra() -> None:
    """Garante que `para_valores` formata horário, nível, mensagem e JSON extra."""
    horario = datetime(2026, 3, 15, 10, 20, 30)
    log = LogSchema(
        nivel=NivelLog.INFO,
        mensagem="Item processado",
        horario=horario,
        extra={"id": "EXP-001", "data": horario.date()},
    )

    valores = log.para_valores()

    assert valores["horario"] == "2026-03-15 10:20:30"
    assert valores["nivel"] == "INFO"
    assert valores["mensagem"] == "Item processado"
    assert json.loads(valores["extra"]) == {"id": "EXP-001", "data": "2026-03-15"}


def test_log_schema_valores_padrao() -> None:
    """Garante os valores padrão de `horario` e `extra` além da conversão de `'CRITICAL'`."""
    log = LogSchema(nivel="CRITICAL", mensagem="Falha crítica")

    assert log.nivel is NivelLog.ERROR
    assert isinstance(log.horario, datetime)
    assert log.extra == {}


def test_log_schema_rejeita_nivel_invalido() -> None:
    """Garante que `LogSchema` rejeita níveis desconhecidos via `ValidationError`."""
    with pytest.raises(ValidationError):
        LogSchema(nivel="DESCONHECIDO", mensagem="Teste")


def test_log_schema_para_valores_erro_inesperado() -> None:
    """Garante que `para_valores` encapsula falhas de serialização com contexto."""
    log = LogSchema(nivel=NivelLog.ERROR, mensagem="Falha")

    with (
        patch("src.common.schemas.log_schema.json.dumps", side_effect=RuntimeError("falha json")),
        pytest.raises(Exception, match="Erro inesperado ao converter o log para o Maestro"),
    ):
        log.para_valores()
