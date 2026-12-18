"""Testes unitários do schema `DespesaSchema`."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.processes.process_1.schemas import DespesaSchema


@pytest.mark.parametrize(
    ("texto_data", "esperado"),
    [
        ("2026-03-15 14:30:00", date(2026, 3, 15)),
        ("2026-03-15", date(2026, 3, 15)),
        ("15/03/2026", date(2026, 3, 15)),
        (" 15/03/2026 ", date(2026, 3, 15)),
    ],
)
def test_despesa_schema_aceita_formatos_de_data(texto_data: str, esperado: date) -> None:
    """Garante que `DespesaSchema` converte todos os formatos de data aceitos."""
    despesa = DespesaSchema(
        Id="EXP-001",
        Date=texto_data,
        Requester="Ana Silva",
        Category="Travel",
        Value="120.50",
    )

    assert despesa.data == esperado
    assert despesa.valor == Decimal("120.50")


def test_despesa_schema_aceita_date_nativo() -> None:
    """Garante que `DespesaSchema` aceita objeto `date` diretamente."""
    despesa = DespesaSchema(
        id="EXP-002",
        data=date(2026, 3, 16),
        solicitante="Bruno",
        categoria="Meals",
        valor=Decimal("45.00"),
    )

    assert despesa.data == date(2026, 3, 16)


@pytest.mark.parametrize("data_invalida", ["", "   ", "15-03-2026", "invalida"])
def test_despesa_schema_rejeita_data_invalida_ou_vazia(data_invalida: str) -> None:
    """Garante que `DespesaSchema` rejeita datas vazias ou em formato não reconhecido."""
    with pytest.raises(ValidationError):
        DespesaSchema(
            Id="EXP-001",
            Date=data_invalida,
            Requester="Ana Silva",
            Category="Travel",
            Value="10.00",
        )


def test_despesa_schema_converte_opcionais_vazios_para_none() -> None:
    """Garante que campos opcionais vazios ou com espaços são convertidos em `None`."""
    despesa = DespesaSchema(
        Id="EXP-001",
        Date="2026-03-15",
        Requester="Ana Silva",
        Category="Travel",
        Value="10.00",
        Description="   ",
        Status="",
    )

    assert despesa.descricao is None
    assert despesa.status is None


def test_despesa_schema_preserva_opcionais_preenchidos() -> None:
    """Garante que campos opcionais preenchidos são preservados."""
    despesa = DespesaSchema(
        Id="EXP-001",
        Date="2026-03-15",
        Requester="Ana Silva",
        Category="Travel",
        Value="10.00",
        Description="Almoço",
        Status="OK",
    )

    assert despesa.descricao == "Almoço"
    assert despesa.status == "OK"


@pytest.mark.parametrize("campo", ["Id", "Requester", "Category"])
def test_despesa_schema_rejeita_obrigatorio_em_branco(campo: str) -> None:
    """Garante que campos obrigatórios de texto não aceitam apenas espaços."""
    dados = {
        "Id": "EXP-001",
        "Date": "2026-03-15",
        "Requester": "Ana Silva",
        "Category": "Travel",
        "Value": "10.00",
    }
    dados[campo] = "   "

    with pytest.raises(ValidationError, match="não pode estar vazio"):
        DespesaSchema(**dados)
