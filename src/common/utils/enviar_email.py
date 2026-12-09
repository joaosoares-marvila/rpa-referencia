import mimetypes
import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from loguru import logger


def enviar_email(
    servidor: str,
    porta: int,
    remetente: str,
    senha: str,
    destinatarios: list[str],
    assunto: str,
    corpo: str,
    anexos: list[str | Path] | None = None,
    habilitado: bool = False,
) -> None:
    """Envia um e-mail através de um servidor SMTP com STARTTLS e autenticação.

    O certificado e o nome do host do servidor são validados pelo contexto SSL padrão do sistema, antes do login.

    Args:
        servidor (str): Endereço do servidor SMTP.
        porta (int): Porta do servidor SMTP (ex.: 587 para STARTTLS).
        remetente (str): Endereço de e-mail usado para autenticar e como remetente.
        senha (str): Senha de autenticação no servidor SMTP.
        destinatarios (list[str]): Lista de e-mails que receberão a mensagem.
        assunto (str): Assunto do e-mail.
        corpo (str): Texto do corpo do e-mail.
        anexos (list[str | Path] | None, optional): Caminhos completos dos arquivos que serão anexados. Defaults to None.
        habilitado (bool, optional): Quando False, o e-mail não é enviado e apenas um aviso é registrado no log. Defaults to False.

    Raises:
        FileNotFoundError: Se algum dos anexos não existir.
        Exception: Se ocorrer algum erro inesperado ao enviar o e-mail, inclusive certificado inválido do servidor.
    """
    if not habilitado:
        logger.warning(f"Envio de e-mail desabilitado. O e-mail '{assunto}' não será enviado.")
        return

    try:
        mensagem = EmailMessage()
        mensagem["From"] = remetente
        mensagem["To"] = ", ".join(destinatarios)
        mensagem["Subject"] = assunto
        mensagem.set_content(corpo)

        for caminho_anexo in anexos or []:
            if not os.path.isfile(path=caminho_anexo):
                raise FileNotFoundError(f"O anexo '{caminho_anexo}' não foi encontrado.")

            tipo, _ = mimetypes.guess_type(url=caminho_anexo)
            tipo_principal, subtipo = (tipo or "application/octet-stream").split("/", 1)

            with open(file=caminho_anexo, mode="rb") as arquivo:
                mensagem.add_attachment(
                    arquivo.read(),
                    maintype=tipo_principal,
                    subtype=subtipo,
                    filename=os.path.basename(p=caminho_anexo),
                )

        contexto = ssl.create_default_context()
        with smtplib.SMTP(host=servidor, port=porta, timeout=30) as smtp:
            smtp.starttls(context=contexto)
            smtp.login(user=remetente, password=senha)
            smtp.send_message(msg=mensagem)

        logger.info(f"E-mail '{assunto}' enviado para {len(destinatarios)} destinatário(s).")

    except FileNotFoundError:
        raise

    except Exception as error:
        raise Exception(f"Erro inesperado ao enviar o e-mail '{assunto}' | {error}") from error
