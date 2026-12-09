import os
from pathlib import Path

from src.common.maestro import BotcityMaestro
from src.common.schemas import (
    CredenciaisCompartilhadasSchema,
    CredenciaisSchema,
    ParametrosEstaticosCompartilhadosSchema,
    ParametrosExecucaoCompartilhadosSchema,
)
from src.common.utils import ler_yaml


def _obter_parametros_execucao_compartilhados() -> ParametrosExecucaoCompartilhadosSchema:
    """Obtém os parâmetros de execução do Maestro ou das variáveis de ambiente locais.

    Returns:
        ParametrosExecucaoCompartilhadosSchema: Parâmetros de execução já validados.

    Raises:
        Exception: Se ocorrer algum erro inesperado ao obter ou validar os parâmetros.
    """
    try:
        return ParametrosExecucaoCompartilhadosSchema(
            ambiente_prd=BotcityMaestro.ler_parametro(nome="ambiente_prd", padrao="False"),
            enviar_email=BotcityMaestro.ler_parametro(nome="enviar_email", padrao="False"),
            headless=BotcityMaestro.ler_parametro(nome="headless", padrao="False"),
            processo=BotcityMaestro.ler_parametro(nome="processo"),
            smtp_porta=BotcityMaestro.ler_parametro(nome="smtp_porta", padrao="587"),
            smtp_servidor=BotcityMaestro.ler_parametro(nome="smtp_servidor"),
        )
    except Exception as error:
        raise Exception(f"Erro ao obter os parâmetros de execução compartilhados | {error}") from error


def _obter_parametros_estaticos_compartilhados() -> ParametrosEstaticosCompartilhadosSchema:
    """Lê o YAML de parâmetros estáticos compartilhados e valida os dados com o schema.

    O arquivo lido é `resources/common/compartilhado.yaml.example`, relativo à raiz do repositório.

    Returns:
        ParametrosEstaticosCompartilhadosSchema: Parâmetros estáticos compartilhados já validados.

    Raises:
        Exception: Se o YAML não puder ser lido ou os dados não atenderem ao schema.
    """
    try:
        caminho_base = Path(__file__).resolve().parents[3]
        caminho_arquivo = caminho_base / "resources" / "common" / "compartilhado.yaml.example"
        dados = ler_yaml(caminho_arquivo=caminho_arquivo)
        return ParametrosEstaticosCompartilhadosSchema(**dados)
    except Exception as error:
        raise Exception(f"Erro inesperado ao obter parâmetros estáticos compartilhados. | {str(error)}") from error


def _obter_credenciais_compartilhadas(label_credenciais_smtp: str) -> CredenciaisCompartilhadasSchema:
    """Obtém as credenciais compartilhadas, do cofre do Maestro ou das variáveis de ambiente locais.

    Dentro do ambiente da BotCity, usa a label informada. Fora dele, lê as variáveis `login_smtp` e `senha_smtp`.

    Args:
        label_credenciais_smtp (str): Label da credencial SMTP no cofre do Maestro.

    Raises:
        Exception: Se a credencial não puder ser obtida no cofre do Maestro, ou se o login ou a senha não atenderem ao
            schema, por exemplo quando as variáveis locais não estão definidas.

    Returns:
        CredenciaisCompartilhadasSchema: Credenciais do servidor SMTP.
    """
    try:
        if BotcityMaestro.conectado:
            return CredenciaisCompartilhadasSchema(smtp=BotcityMaestro.obter_credenciais(label=label_credenciais_smtp))
        return CredenciaisCompartilhadasSchema(
            smtp=CredenciaisSchema(
                login=os.getenv(key="login_smtp"),
                senha=os.getenv(key="senha_smtp"),
            )
        )

    except Exception as error:
        raise Exception(f"Erro inesperado ao obter as credenciais compartilhadas | {error}") from error


def carregar_parametros_credenciais_compartilhados() -> tuple[
    ParametrosExecucaoCompartilhadosSchema, ParametrosEstaticosCompartilhadosSchema, CredenciaisCompartilhadasSchema
]:
    """Carrega os parâmetros de execução, os parâmetros estáticos e as credenciais compartilhados entre processos.

    Raises:
        Exception: Se ocorrer algum erro ao carregar os parâmetros ou as credenciais.

    Returns:
        tuple: Parâmetros de execução, parâmetros estáticos e credenciais compartilhados, nessa ordem.
    """
    try:
        parametros_execucao = _obter_parametros_execucao_compartilhados()
        parametros_estaticos = _obter_parametros_estaticos_compartilhados()
        credenciais = _obter_credenciais_compartilhadas(
            label_credenciais_smtp=parametros_estaticos.label_credenciais_smtp
        )
        return parametros_execucao, parametros_estaticos, credenciais

    except Exception as error:
        raise Exception(f"Erro inesperado ao carregar parâmetros e credenciais compartilhados | {error}") from error
