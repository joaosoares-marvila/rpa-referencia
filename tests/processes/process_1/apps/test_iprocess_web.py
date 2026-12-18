"""Testes unitários da classe `IprocessWeb`."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.common.utils.exceptions import RegraNegocioError
from src.processes.process_1.apps import IprocessWeb
from src.processes.process_1.schemas import DespesaSchema


def _mock_wait_sequencia(*retornos: object) -> MagicMock:
    """Cria um mock de `WebDriverWait` cujo método `until` retorna os valores em sequência."""
    wait_instancia = MagicMock()
    wait_instancia.until.side_effect = list(retornos)
    return wait_instancia


def test_iprocess_web_autentica_em_prd_e_hml() -> None:
    """Garante seleção correta da URL de login entre produção e homologação."""
    driver_prd = MagicMock()
    elementos_prd = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]

    with patch(
        "src.processes.process_1.apps.iprocess_web.WebDriverWait",
        return_value=_mock_wait_sequencia(*elementos_prd),
    ):
        IprocessWeb(driver=driver_prd, login="user", senha="valor_ficticio_teste", ambiente_prd=True)

    driver_prd.get.assert_called_once_with(url="https://www.iprocess.com.br/treinamento/rpa/login.html")

    driver_hml = MagicMock()
    elementos_hml = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]

    with patch(
        "src.processes.process_1.apps.iprocess_web.WebDriverWait",
        return_value=_mock_wait_sequencia(*elementos_hml),
    ):
        IprocessWeb(driver=driver_hml, login="user", senha="valor_ficticio_teste", ambiente_prd=False)

    driver_hml.get.assert_called_once_with(url="https://www.iprocess-hml.com.br/treinamento/rpa/login.html")


def test_iprocess_web_erro_autenticacao() -> None:
    """Garante encapsulamento de erro quando a autenticação falha."""
    driver = MagicMock()
    wait_erro = MagicMock()
    wait_erro.until.side_effect = RuntimeError("timeout login")

    with (
        patch("src.processes.process_1.apps.iprocess_web.WebDriverWait", return_value=wait_erro),
        pytest.raises(Exception, match="Erro inesperado ao criar a automação do iProcess Web"),
    ):
        IprocessWeb(driver=driver, login="user", senha="valor_ficticio_teste", ambiente_prd=False)


def test_baixar_relatorio_despesas_sucesso_e_timeout(tmp_path: Path) -> None:
    """Garante retorno do caminho do relatório no download válido e exceção no timeout."""
    driver = MagicMock()
    elementos_login = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]
    elementos_download = [MagicMock(), MagicMock()]

    with patch(
        "src.processes.process_1.apps.iprocess_web.WebDriverWait",
        side_effect=[
            _mock_wait_sequencia(*elementos_login),
            _mock_wait_sequencia(*elementos_download),
            _mock_wait_sequencia(*elementos_download),
        ]
        * 2,
    ):
        app = IprocessWeb(driver=driver, login="user", senha="valor_ficticio_teste", ambiente_prd=False)

        with patch("src.processes.process_1.apps.iprocess_web.aguardar_arquivo_criado", return_value=True):
            caminho = app.baixar_relatorio_despesas(diretorio_download=tmp_path)

        assert caminho == tmp_path / "expenses.xlsx"

        with (
            patch("src.processes.process_1.apps.iprocess_web.aguardar_arquivo_criado", return_value=False),
            pytest.raises(Exception, match="Erro inesperado ao baixar relatório de despesas"),
        ):
            app.baixar_relatorio_despesas(diretorio_download=tmp_path)


def test_registrar_despesa_sucesso_e_regra_negocio(despesa_factory: Callable[..., DespesaSchema]) -> None:
    """Garante retorno `'OK'` na confirmação e `RegraNegocioError` quando recusado pelo sistema."""
    driver = MagicMock()
    elementos_login = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]

    msg_sucesso = MagicMock()
    msg_sucesso.text = "Despesa cadastrada com sucesso!"
    elementos_ok = [MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock(), msg_sucesso]

    msg_recusa = MagicMock()
    msg_recusa.text = "Valor acima do limite permitido"
    elementos_recusa = [
        MagicMock(),
        MagicMock(),
        MagicMock(),
        MagicMock(),
        MagicMock(),
        MagicMock(),
        MagicMock(),
        MagicMock(),
        msg_recusa,
    ]

    with (
        patch("src.processes.process_1.apps.iprocess_web.Select"),
        patch(
            "src.processes.process_1.apps.iprocess_web.WebDriverWait",
            return_value=_mock_wait_sequencia(*(elementos_login + elementos_ok + elementos_recusa)),
        ),
    ):
        app = IprocessWeb(driver=driver, login="user", senha="valor_ficticio_teste", ambiente_prd=False)
        assert app.registrar_despesa(despesa=despesa_factory(descricao=None)) == "OK"

        with pytest.raises(RegraNegocioError, match="Valor acima do limite permitido"):
            app.registrar_despesa(despesa=despesa_factory())


def test_registrar_despesa_erro_inesperado(despesa_factory: Callable[..., DespesaSchema]) -> None:
    """Garante encapsulamento de erro inesperado durante o preenchimento do formulário."""
    driver = MagicMock()
    elementos_login = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]
    wait_erro = MagicMock()
    wait_erro.until.side_effect = RuntimeError("elemento nao encontrado")

    with patch(
        "src.processes.process_1.apps.iprocess_web.WebDriverWait",
        side_effect=[
            _mock_wait_sequencia(*elementos_login),
            _mock_wait_sequencia(*elementos_login),
            _mock_wait_sequencia(*elementos_login),
            _mock_wait_sequencia(*elementos_login),
            wait_erro,
        ],
    ):
        app = IprocessWeb(driver=driver, login="user", senha="valor_ficticio_teste", ambiente_prd=False)

        with pytest.raises(Exception, match="Erro inesperado ao registrar despesa no iProcess Web"):
            app.registrar_despesa(despesa=despesa_factory())
