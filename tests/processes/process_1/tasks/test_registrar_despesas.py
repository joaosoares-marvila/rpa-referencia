"""Testes unitários da tarefa `registrar_despesas`."""

from __future__ import annotations

from collections.abc import Callable
from unittest.mock import MagicMock, patch

import pytest

from src.common.maestro import AlertType
from src.common.utils.exceptions import RegraNegocioError
from src.processes.process_1.schemas import DespesaSchema
from src.processes.process_1.tasks import registrar_despesas


def test_registrar_despesas_fluxo_feliz(despesa_factory: Callable[..., DespesaSchema]) -> None:
    """Garante registro bem-sucedido de todas as despesas e gravação única do relatório."""
    d1 = despesa_factory(id="EXP-001")
    d2 = despesa_factory(id="EXP-002")
    iprocess = MagicMock()
    iprocess.registrar_despesa.side_effect = ["OK", "OK"]
    relatorio = MagicMock()

    with patch("src.processes.process_1.tasks.registrar_despesas.BotcityMaestro.alertar") as mock_alertar:
        resultado = registrar_despesas(
            iprocess_web=iprocess,
            despesas=[d1, d2],
            relatorio_despesas_excel=relatorio,
            nome_processo="Processo 1",
        )

    assert resultado.total == 2
    assert resultado.processados == 2
    assert resultado.falhas == 0
    assert d1.status == "OK"
    assert d2.status == "OK"
    relatorio.atualizar_despesas.assert_called_once_with(despesas=[d1, d2])
    mock_alertar.assert_not_called()


def test_registrar_despesas_trata_regra_negocio_e_erro_inesperado_sem_parar_lote(
    despesa_factory: Callable[..., DespesaSchema],
) -> None:
    """Garante que falhas de negócio e inesperadas geram alertas distintos e seguem o lote."""
    d1 = despesa_factory(id="EXP-001")
    d2 = despesa_factory(id="EXP-002")
    d3 = despesa_factory(id="EXP-003")
    iprocess = MagicMock()
    iprocess.registrar_despesa.side_effect = [
        RegraNegocioError("Categoria inválida"),
        RuntimeError("Timeout elemento"),
        "OK",
    ]
    relatorio = MagicMock()

    with patch("src.processes.process_1.tasks.registrar_despesas.BotcityMaestro.alertar") as mock_alertar:
        resultado = registrar_despesas(
            iprocess_web=iprocess,
            despesas=[d1, d2, d3],
            relatorio_despesas_excel=relatorio,
            nome_processo="Processo 1",
        )

    assert resultado.total == 3
    assert resultado.processados == 1
    assert resultado.falhas == 2
    assert d1.status == "Categoria inválida"
    assert d2.status == "Erro inesperado | Timeout elemento"
    assert d3.status == "OK"
    assert mock_alertar.call_count == 2
    assert mock_alertar.call_args_list[0].kwargs["tipo"] == AlertType.WARN
    assert mock_alertar.call_args_list[1].kwargs["tipo"] == AlertType.ERROR
    relatorio.atualizar_despesas.assert_called_once()


def test_registrar_despesas_falha_ao_gravar_relatorio_alerta_e_relanca(
    despesa_factory: Callable[..., DespesaSchema],
) -> None:
    """Garante emissão de alerta e relançamento quando falha a gravação do Excel."""
    d1 = despesa_factory(id="EXP-001")
    iprocess = MagicMock()
    iprocess.registrar_despesa.return_value = "OK"
    relatorio = MagicMock()
    relatorio.atualizar_despesas.side_effect = PermissionError("planilha bloqueada")

    with (
        patch("src.processes.process_1.tasks.registrar_despesas.BotcityMaestro.alertar") as mock_alertar,
        pytest.raises(Exception, match="Erro inesperado ao registrar despesas"),
    ):
        registrar_despesas(
            iprocess_web=iprocess,
            despesas=[d1],
            relatorio_despesas_excel=relatorio,
            nome_processo="Processo 1",
        )

    mock_alertar.assert_called_once()
    assert "Falha ao gravar relatório de despesas" in mock_alertar.call_args.kwargs["titulo"]
