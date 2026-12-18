"""Testes unitários do schema `ResultadoLoteSchema`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.common.schemas import ResultadoLoteSchema


def test_resultado_lote_valido() -> None:
    """Garante que `ResultadoLoteSchema` aceita soma consistente entre total, processados e falhas."""
    resultado = ResultadoLoteSchema(total=5, processados=3, falhas=2)

    assert resultado.total == 5
    assert resultado.processados == 3
    assert resultado.falhas == 2


def test_resultado_lote_padrao_zerado() -> None:
    """Garante que `ResultadoLoteSchema` inicia com contadores zerados por padrão."""
    resultado = ResultadoLoteSchema()

    assert resultado.total == 0
    assert resultado.processados == 0
    assert resultado.falhas == 0


def test_resultado_lote_rejeita_soma_inconsistente() -> None:
    """Garante que `ResultadoLoteSchema` rejeita quando total difere de processados + falhas."""
    with pytest.raises(ValidationError, match="deve ser igual à soma"):
        ResultadoLoteSchema(total=5, processados=2, falhas=2)


def test_resultado_lote_rejeita_negativos() -> None:
    """Garante que `ResultadoLoteSchema` rejeita contadores negativos."""
    with pytest.raises(ValidationError):
        ResultadoLoteSchema(total=-1, processados=0, falhas=0)
