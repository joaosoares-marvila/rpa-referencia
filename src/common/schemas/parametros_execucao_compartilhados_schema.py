from pydantic import BaseModel


class ParametrosExecucaoCompartilhadosSchema(BaseModel):
    """Parâmetros de execução compartilhados por todos os processos, lidos do Maestro ou das variáveis de ambiente.

    Attributes:
        processo (str | None): Identificação do processo que será executado.
        headless (bool): Indica se o navegador roda sem interface gráfica. Padrão: False.
        ambiente_prd (bool): Indica se o processo usa o ambiente de produção. Padrão: False.
        enviar_email (bool): Indica se os e-mails devem ser enviados. Padrão: False.
        smtp_servidor (str | None): Endereço do servidor SMTP.
        smtp_porta (int): Porta do servidor SMTP. Padrão: 587.
    """

    processo: str | None = None
    headless: bool = False
    ambiente_prd: bool = False
    enviar_email: bool = False
    smtp_servidor: str | None = None
    smtp_porta: int = 587
