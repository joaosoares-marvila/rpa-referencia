"""Testes unitários da classe `RelatorioDespesasExcel`."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

from src.processes.process_1.files import RelatorioDespesasExcel
from src.processes.process_1.schemas import DespesaSchema


def test_ler_retorna_lista_de_despesas(planilha_despesas_factory: Callable[..., Path]) -> None:
    """Garante que `ler` converte linhas da planilha em instâncias válidas de `DespesaSchema`."""
    caminho = planilha_despesas_factory(
        [
            {
                "Id": "EXP-001",
                "Date": "15/03/2026",
                "Requester": "Ana Silva",
                "Category": "Travel",
                "Value": "150.75",
                "Description": "Passagem",
                "Status": "",
            },
            {
                "Id": "EXP-002",
                "Date": "2026-03-16",
                "Requester": "Bruno Lima",
                "Category": "Meals",
                "Value": "45.00",
                "Description": "",
                "Status": "OK",
            },
        ]
    )
    relatorio = RelatorioDespesasExcel(caminho_arquivo=caminho)

    despesas = relatorio.ler()

    assert len(despesas) == 2
    assert despesas[0].id == "EXP-001"
    assert despesas[0].data == date(2026, 3, 15)
    assert despesas[0].valor == Decimal("150.75")
    assert despesas[1].descricao is None
    assert despesas[1].status == "OK"


def test_ler_rejeita_ids_repetidos(planilha_despesas_factory: Callable[..., Path]) -> None:
    """Garante que `ler` rejeita planilha contendo identificadores duplicados."""
    caminho = planilha_despesas_factory(
        [
            {
                "Id": "EXP-001",
                "Date": "2026-03-15",
                "Requester": "Ana",
                "Category": "Travel",
                "Value": "10.00",
                "Description": "",
                "Status": "",
            },
            {
                "Id": " EXP-001 ",
                "Date": "2026-03-16",
                "Requester": "Bruno",
                "Category": "Meals",
                "Value": "20.00",
                "Description": "",
                "Status": "",
            },
        ]
    )
    relatorio = RelatorioDespesasExcel(caminho_arquivo=caminho)

    with pytest.raises(Exception, match="Ids repetidos no relatório de despesas"):
        relatorio.ler()


def test_ler_arquivo_inexistente_lanca_erro(tmp_path: Path) -> None:
    """Garante que `ler` encapsula erro quando a planilha não existe."""
    relatorio = RelatorioDespesasExcel(caminho_arquivo=tmp_path / "ausente.xlsx")

    with pytest.raises(Exception, match="Erro inesperado ao ler relatório de despesas"):
        relatorio.ler()


def test_atualizar_despesas_grava_status_e_preserva_aba(
    planilha_despesas_factory: Callable[..., Path],
    despesa_factory: Callable[..., DespesaSchema],
) -> None:
    """Garante que `atualizar_despesas` grava colunas atualizadas preservando o nome da aba."""
    caminho = planilha_despesas_factory(sheet_name="Despesas2026")
    relatorio = RelatorioDespesasExcel(caminho_arquivo=caminho)
    despesa_atualizada = despesa_factory(id="EXP-001", status="OK", descricao=None)

    relatorio.atualizar_despesas([despesa_atualizada])

    with pd.ExcelFile(caminho) as excel:
        assert excel.sheet_names == ["Despesas2026"]

    tabela = pd.read_excel(caminho, dtype=str, keep_default_na=False)
    assert tabela.loc[0, "Status"] == "OK"
    assert tabela.loc[0, "Description"] == ""
    assert tabela.loc[0, "Date"] == "2026-03-15 00:00:00"


def test_atualizar_despesas_rejeita_coluna_id_ausente(
    tmp_path: Path,
    despesa_factory: Callable[..., DespesaSchema],
) -> None:
    """Garante que `atualizar_despesas` falha quando a coluna `'Id'` não existe na planilha."""
    caminho = tmp_path / "sem_id.xlsx"
    pd.DataFrame([{"OutraColuna": "1"}]).to_excel(caminho, index=False)
    relatorio = RelatorioDespesasExcel(caminho_arquivo=caminho)

    with pytest.raises(Exception, match="Coluna 'Id' não encontrada"):
        relatorio.atualizar_despesas([despesa_factory()])


def test_atualizar_despesas_rejeita_id_nao_encontrado(
    planilha_despesas_factory: Callable[..., Path],
    despesa_factory: Callable[..., DespesaSchema],
) -> None:
    """Garante que `atualizar_despesas` falha quando o `Id` informado não consta na planilha."""
    caminho = planilha_despesas_factory()
    relatorio = RelatorioDespesasExcel(caminho_arquivo=caminho)

    with pytest.raises(Exception, match="Despesa com Id EXP-999 não encontrada"):
        relatorio.atualizar_despesas([despesa_factory(id="EXP-999")])


def test_atualizar_despesas_faz_retry_em_oserror_e_relanca(
    planilha_despesas_factory: Callable[..., Path],
    despesa_factory: Callable[..., DespesaSchema],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante que `atualizar_despesas` realiza 5 tentativas em `OSError` antes de relançar."""
    caminho = planilha_despesas_factory()
    relatorio = RelatorioDespesasExcel(caminho_arquivo=caminho)
    tentativas = {"n": 0}

    def falhar_to_excel(*_args: object, **_kwargs: object) -> None:
        tentativas["n"] += 1
        raise PermissionError("arquivo aberto no Excel")

    monkeypatch.setattr(RelatorioDespesasExcel.atualizar_despesas.retry, "sleep", lambda _: None)
    monkeypatch.setattr(pd.DataFrame, "to_excel", falhar_to_excel)

    with pytest.raises(PermissionError, match="arquivo aberto no Excel"):
        relatorio.atualizar_despesas([despesa_factory()])

    assert tentativas["n"] == 5


def test_atualizar_despesas_formata_datetime(
    planilha_despesas_factory: Callable[..., Path],
    despesa_factory: Callable[..., DespesaSchema],
) -> None:
    """Garante que valores `datetime` retornados pelo schema são formatados com data e hora."""
    caminho = planilha_despesas_factory()
    relatorio = RelatorioDespesasExcel(caminho_arquivo=caminho)
    despesa = despesa_factory(id="EXP-001", status="OK")
    dados_com_datetime = despesa.model_dump(by_alias=True)
    dados_com_datetime["Date"] = datetime(2026, 3, 15, 14, 30, 0)

    with patch.object(type(despesa), "model_dump", return_value=dados_com_datetime):
        relatorio.atualizar_despesas([despesa])

    tabela = pd.read_excel(caminho, dtype=str, keep_default_na=False)
    assert tabela.loc[0, "Date"] == "2026-03-15 14:30:00"
