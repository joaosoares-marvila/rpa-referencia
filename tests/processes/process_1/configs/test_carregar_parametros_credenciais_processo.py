"""Testes unitários do carregador de parâmetros e credenciais do processo 1."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from src.common.maestro import BotcityMaestro
from src.common.schemas import CredenciaisSchema
from src.processes.process_1.configs import carregar_parametros_credenciais_processo


def _yaml_processo_valido(tmp_path: Path) -> dict[str, object]:
    """Monta dicionário válido de parâmetros estáticos do processo 1 para os testes."""
    return {
        "destinatarios_email": ["dest@exemplo.local"],
        "diretorio_download": str(tmp_path / "downloads"),
        "diretorio_saida": str(tmp_path / "saida"),
        "diretorio_logs": str(tmp_path / "logs"),
        "label_processo": "processo_1",
        "nome_processo": "Registro de Despesas",
        "label_credenciais_iprocess_web": "cred_iprocess",
    }


def test_carregar_parametros_credenciais_processo_local(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante carregamento local de parâmetros estáticos e credenciais via ambiente."""
    BotcityMaestro.conectado = False
    monkeypatch.setenv("login_iprocess_web", "usuario_local")
    monkeypatch.setenv("senha_iprocess_web", "valor_ficticio_local")

    with patch(
        "src.processes.process_1.configs.carregar_parametros_credenciais_processo.ler_yaml",
        return_value=_yaml_processo_valido(tmp_path),
    ):
        estaticos, credenciais = carregar_parametros_credenciais_processo()

    assert estaticos.label_processo == "processo_1"
    assert credenciais.iprocess_web.login == "usuario_local"
    assert credenciais.iprocess_web.senha == "valor_ficticio_local"


def test_carregar_parametros_credenciais_processo_conectado(tmp_path: Path) -> None:
    """Garante carregamento das credenciais do processo pelo cofre do Maestro quando conectado."""
    BotcityMaestro.conectado = True
    cred_esperada = CredenciaisSchema(login="usuario_maestro", senha="valor_ficticio_maestro")

    with (
        patch(
            "src.processes.process_1.configs.carregar_parametros_credenciais_processo.ler_yaml",
            return_value=_yaml_processo_valido(tmp_path),
        ),
        patch.object(BotcityMaestro, "obter_credenciais", return_value=cred_esperada) as mock_cred,
    ):
        estaticos, credenciais = carregar_parametros_credenciais_processo()

    assert estaticos.label_credenciais_iprocess_web == "cred_iprocess"
    assert credenciais.iprocess_web == cred_esperada
    mock_cred.assert_called_once_with(label="cred_iprocess")


def test_carregar_parametros_credenciais_processo_erro_yaml() -> None:
    """Garante erro contextualizado quando falha a leitura do YAML do processo."""
    with (
        patch(
            "src.processes.process_1.configs.carregar_parametros_credenciais_processo.ler_yaml",
            side_effect=FileNotFoundError("ausente"),
        ),
        pytest.raises(Exception, match="Erro inesperado ao obter parâmetros estáticos do processo"),
    ):
        carregar_parametros_credenciais_processo()


def test_carregar_parametros_credenciais_processo_erro_credenciais(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Garante erro contextualizado quando faltam credenciais locais do processo."""
    BotcityMaestro.conectado = False
    monkeypatch.delenv("login_iprocess_web", raising=False)
    monkeypatch.delenv("senha_iprocess_web", raising=False)

    with (
        patch(
            "src.processes.process_1.configs.carregar_parametros_credenciais_processo.ler_yaml",
            return_value=_yaml_processo_valido(tmp_path),
        ),
        pytest.raises(Exception, match="Erro inesperado ao obter as credenciais do processo"),
    ):
        carregar_parametros_credenciais_processo()
