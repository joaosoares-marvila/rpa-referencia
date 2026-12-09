import os
from pathlib import Path

from src.common.maestro import BotcityMaestro
from src.common.schemas import CredenciaisSchema
from src.common.utils import ler_yaml
from src.processes.process_1.schemas import (
    CredenciaisProcessoSchema,
    ParametrosEstaticosProcessoSchema,
)


def _obter_parametros_estaticos_processo() -> ParametrosEstaticosProcessoSchema:
    """Lê o YAML de parâmetros estáticos e valida os dados com o schema.

    Returns:
        ParametrosEstaticosProcessoSchema: Parâmetros estáticos do processo já validados.

    Raises:
        Exception: Se o YAML não puder ser lido ou os dados não atenderem ao schema.
    """
    try:
        caminho_base = Path(__file__).resolve().parents[4]
        caminho_arquivo = caminho_base / "resources" / "process_1" / "processo_1.yaml.example"
        dados = ler_yaml(caminho_arquivo=caminho_arquivo)
        return ParametrosEstaticosProcessoSchema(**dados)
    except Exception as error:
        raise Exception(f"Erro inesperado ao obter parâmetros estáticos do processo. | {str(error)}") from error


def _obter_credenciais_processo(label_credenciais_iprocess_web: str) -> CredenciaisProcessoSchema:
    """Obtém as credenciais do processo 1, do cofre do Maestro ou das variáveis de ambiente locais.

    Dentro do ambiente da BotCity, usa a label informada. Fora dele, lê as variáveis `login_iprocess_web` e
    `senha_iprocess_web`.

    Args:
        label_credenciais_iprocess_web (str): Label da credencial do iProcess Web no cofre do Maestro.

    Raises:
        Exception: Se a credencial não puder ser obtida no cofre do Maestro, ou se as variáveis locais não estiverem definidas.

    Returns:
        CredenciaisProcessoSchema: Credenciais do iProcess Web.
    """
    try:
        if BotcityMaestro.conectado:
            return CredenciaisProcessoSchema(
                iprocess_web=BotcityMaestro.obter_credenciais(label=label_credenciais_iprocess_web)
            )
        return CredenciaisProcessoSchema(
            iprocess_web=CredenciaisSchema(
                login=os.getenv(key="login_iprocess_web"),
                senha=os.getenv(key="senha_iprocess_web"),
            )
        )

    except Exception as error:
        raise Exception(f"Erro inesperado ao obter as credenciais do processo | {error}") from error


def carregar_parametros_credenciais_processo() -> tuple[ParametrosEstaticosProcessoSchema, CredenciaisProcessoSchema]:
    """Carrega os parâmetros estáticos e as credenciais do processo 1.

    Raises:
        Exception: Se ocorrer algum erro ao carregar os parâmetros ou as credenciais.

    Returns:
        tuple: Parâmetros estáticos e credenciais do processo, nessa ordem.
    """
    try:
        parametros_estaticos = _obter_parametros_estaticos_processo()
        credenciais = _obter_credenciais_processo(
            label_credenciais_iprocess_web=parametros_estaticos.label_credenciais_iprocess_web
        )
        return parametros_estaticos, credenciais

    except Exception as error:
        raise Exception(f"Erro inesperado ao carregar parâmetros e credenciais do processo 1 | {error}") from error
