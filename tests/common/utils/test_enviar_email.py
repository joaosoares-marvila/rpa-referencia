"""Testes unitários do utilitário `enviar_email`."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.common.utils import enviar_email


def test_enviar_email_desabilitado_nao_abre_smtp() -> None:
    """Garante que, com `habilitado=False`, nenhuma conexão SMTP é iniciada."""
    with patch("src.common.utils.enviar_email.smtplib.SMTP") as mock_smtp:
        enviar_email(
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha="valor_ficticio_teste",
            destinatarios=["dest@exemplo.local"],
            assunto="Teste",
            corpo="Corpo",
            habilitado=False,
        )

    mock_smtp.assert_not_called()


def test_enviar_email_com_anexos_envia_mensagem(tmp_path: Path) -> None:
    """Garante envio SMTP com STARTTLS, login e anexos com e sem mimetype conhecido."""
    anexo_txt = tmp_path / "relatorio.txt"
    anexo_txt.write_text("conteudo", encoding="utf-8")
    anexo_sem_tipo = tmp_path / "dados.desconhecido123"
    anexo_sem_tipo.write_bytes(b"123")

    smtp_instancia = MagicMock()
    smtp_cm = MagicMock()
    smtp_cm.__enter__.return_value = smtp_instancia
    credencial_teste = "valor_ficticio_teste"

    with patch("src.common.utils.enviar_email.smtplib.SMTP", return_value=smtp_cm) as mock_smtp:
        enviar_email(
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha=credencial_teste,
            destinatarios=["a@exemplo.local", "b@exemplo.local"],
            assunto="Relatório",
            corpo="Segue anexo",
            anexos=[anexo_txt, anexo_sem_tipo],
            habilitado=True,
        )

    mock_smtp.assert_called_once_with(host="smtp.exemplo.local", port=587, timeout=30)
    smtp_instancia.starttls.assert_called_once()
    smtp_instancia.login.assert_called_once_with(user="bot@exemplo.local", password=credencial_teste)
    smtp_instancia.send_message.assert_called_once()

    mensagem = smtp_instancia.send_message.call_args.kwargs["msg"]
    assert mensagem["From"] == "bot@exemplo.local"
    assert mensagem["To"] == "a@exemplo.local, b@exemplo.local"
    assert mensagem["Subject"] == "Relatório"
    assert [parte.get_filename() for parte in mensagem.iter_attachments()] == [
        "relatorio.txt",
        "dados.desconhecido123",
    ]


def test_enviar_email_anexo_inexistente_lanca_file_not_found(tmp_path: Path) -> None:
    """Garante que anexo ausente lança `FileNotFoundError` antes de conectar ao SMTP."""
    with (
        patch("src.common.utils.enviar_email.smtplib.SMTP") as mock_smtp,
        pytest.raises(FileNotFoundError, match="não foi encontrado"),
    ):
        enviar_email(
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha="valor_ficticio_teste",
            destinatarios=["dest@exemplo.local"],
            assunto="Teste",
            corpo="Corpo",
            anexos=[tmp_path / "nao_existe.xlsx"],
            habilitado=True,
        )

    mock_smtp.assert_not_called()


def test_enviar_email_erro_smtp_lanca_excecao_contextualizada() -> None:
    """Garante que falhas de conexão ou envio SMTP são encapsuladas com contexto."""
    with (
        patch("src.common.utils.enviar_email.smtplib.SMTP", side_effect=OSError("conexao recusada")),
        pytest.raises(Exception, match="Erro inesperado ao enviar o e-mail"),
    ):
        enviar_email(
            servidor="smtp.exemplo.local",
            porta=587,
            remetente="bot@exemplo.local",
            senha="valor_ficticio_teste",
            destinatarios=["dest@exemplo.local"],
            assunto="Teste",
            corpo="Corpo",
            habilitado=True,
        )
