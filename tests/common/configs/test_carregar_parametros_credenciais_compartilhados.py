"""Testes unitários do carregador de parâmetros e credenciais compartilhados."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from src.common.configs import carregar_parametros_credenciais_compartilhados
from src.common.maestro import BotcityMaestro
from src.common.schemas import CredenciaisSchema


def test_carregar_parametros_credenciais_compartilhados_local(monkeypatch: pytest.MonkeyPatch) -> None:
    """Garante carregamento local de parâmetros e credenciais via variáveis de ambiente."""
    BotcityMaestro.conectado = False
    monkeypatch.setenv("processo", "1")
    monkeypatch.setenv("headless", "True")
    monkeypatch.setenv("ambiente_prd", "False")
    monkeypatch.setenv("enviar_email", "True")
    monkeypatch.setenv("smtp_servidor", "smtp.exemplo.local")
    monkeypatch.setenv("smtp_porta", "587")
    monkeypatch.setenv("login_smtp", "remetente_ficticio")
    monkeypatch.setenv("senha_smtp", "valor_ficticio_teste")

    with patch(
        "src.common.configs.carregar_parametros_credenciais_compartilhados.ler_yaml",
        return_value={"label_credenciais_smtp": "cred_smtp_teste"},
    ):
        execucao, estaticos, credenciais = carregar_parametros_credenciais_compartilhados()

    assert execucao.processo == "1"
    assert execucao.headless is True
    assert execucao.ambiente_prd is False
    assert execucao.enviar_email is True
    assert execucao.smtp_servidor == "smtp.exemplo.local"
    assert execucao.smtp_porta == 587
    assert estaticos.label_credenciais_smtp == "cred_smtp_teste"
    assert credenciais.smtp.login == "remetente_ficticio"
    assert credenciais.smtp.senha == "valor_ficticio_teste"


def test_carregar_parametros_credenciais_compartilhados_conectado() -> None:
    """Garante carregamento de parâmetros e credenciais pelo Maestro quando conectado."""
    BotcityMaestro.conectado = True
    cred_esperada = CredenciaisSchema(login="smtp_maestro", senha="valor_ficticio_maestro")

    with (
        patch.object(BotcityMaestro, "ler_parametro", side_effect=["True", "False", "True", "1", "2525", "smtp.local"]),
        patch(
            "src.common.configs.carregar_parametros_credenciais_compartilhados.ler_yaml",
            return_value={"label_credenciais_smtp": "cred_smtp_maestro"},
        ),
        patch.object(BotcityMaestro, "obter_credenciais", return_value=cred_esperada) as mock_cred,
    ):
        execucao, estaticos, credenciais = carregar_parametros_credenciais_compartilhados()

    assert execucao.ambiente_prd is True
    assert execucao.smtp_porta == 2525
    assert estaticos.label_credenciais_smtp == "cred_smtp_maestro"
    assert credenciais.smtp == cred_esperada
    mock_cred.assert_called_once_with(label="cred_smtp_maestro")


def test_carregar_parametros_credenciais_compartilhados_erro_credenciais_ausentes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante erro contextualizado quando faltam credenciais SMTP em execução local."""
    BotcityMaestro.conectado = False
    monkeypatch.delenv("login_smtp", raising=False)
    monkeypatch.delenv("senha_smtp", raising=False)

    with (
        patch(
            "src.common.configs.carregar_parametros_credenciais_compartilhados.ler_yaml",
            return_value={"label_credenciais_smtp": "cred_smtp"},
        ),
        pytest.raises(Exception, match="Erro inesperado ao carregar parâmetros e credenciais compartilhados"),
    ):
        carregar_parametros_credenciais_compartilhados()


def test_carregar_parametros_credenciais_compartilhados_erro_yaml() -> None:
    """Garante erro contextualizado quando falha a leitura do YAML compartilhado."""
    BotcityMaestro.conectado = False

    with (
        patch(
            "src.common.configs.carregar_parametros_credenciais_compartilhados.ler_yaml",
            side_effect=FileNotFoundError("arquivo ausente"),
        ),
        pytest.raises(Exception, match="Erro inesperado ao obter parâmetros estáticos compartilhados"),
    ):
        carregar_parametros_credenciais_compartilhados()


def test_carregar_parametros_credenciais_compartilhados_erro_parametros_execucao() -> None:
    """Garante que falhas ao ler parâmetros de execução propagam erro contextualizado."""
    BotcityMaestro.conectado = True

    with (
        patch.object(BotcityMaestro, "ler_parametro", side_effect=RuntimeError("parametro indisponivel")),
        pytest.raises(Exception, match="Erro ao obter os parâmetros de execução compartilhados"),
    ):
        carregar_parametros_credenciais_compartilhados()
