import os
import sys
import threading
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger

from src.common.maestro import BotcityMaestro
from src.common.schemas import NivelLog

if TYPE_CHECKING:
    from loguru import Message, Record

_estado_envio = threading.local()


def configurar_log(diretorio_logs: str | Path, label_processo: str) -> str:
    """Configura o loguru para gravar no console, em um arquivo de log e no log de tabela do Maestro.

    Substitui os handlers configurados anteriormente. O arquivo recebe o nome `<label_processo>_<data e hora>.log`.

    Args:
        diretorio_logs (str | Path): Pasta onde o arquivo de log será criado. É criada quando não existir.
        label_processo (str): Prefixo do nome do arquivo e identificador do log de tabela no Maestro.

    Raises:
        Exception: Se ocorrer algum erro inesperado ao configurar o log.

    Returns:
        str: Caminho completo do arquivo de log.
    """
    try:
        os.makedirs(name=diretorio_logs, exist_ok=True)
        caminho_log = os.path.join(diretorio_logs, f"{label_processo}_{datetime.now():%Y-%m-%d_%H-%M-%S}.log")
        logger.configure(
            handlers=[
                {"sink": sys.stderr},
                {
                    "sink": caminho_log,
                    "encoding": "utf-8",
                },
                {
                    "sink": partial(_enviar_ao_maestro, nome_log_maestro=label_processo),
                    "level": "INFO",
                    "filter": _fora_do_envio_ao_maestro,
                },
            ]
        )
        return caminho_log
    except Exception as error:
        raise Exception(f"Erro inesperado ao configurar o log em '{diretorio_logs}' | {error}") from error


def _fora_do_envio_ao_maestro(record: "Record") -> bool:
    """Filtro do handler do Maestro: ignora logs emitidos durante o próprio envio (ex.: aviso de falha do `BotcityMaestro`).

    O loguru não permite reentrar em um handler, e o envio reentrante geraria recursão.

    Args:
        record (loguru.Record): Registro do log.

    Raises:
        Exception: Se ocorrer algum erro inesperado ao verificar o envio.

    Returns:
        bool: `True` se o log deve ser enviado ao Maestro.
    """
    try:
        return not getattr(_estado_envio, "enviando", False)

    except Exception as error:
        raise Exception(f"Erro inesperado ao verificar o envio de log ao Maestro | {error}") from error


def _enviar_ao_maestro(message: "Message", nome_log_maestro: str) -> None:
    """Sink do loguru que registra o log no Maestro. Nunca lança erro.

    Args:
        message (loguru.Message): Mensagem do loguru, com o `record` do log.
        nome_log_maestro (str): Identificador do log de tabela no Maestro.
    """
    _estado_envio.enviando = True
    try:
        record = message.record
        BotcityMaestro.registrar_log(
            nome=nome_log_maestro,
            nivel=NivelLog(record["level"].name),
            mensagem=record["message"],
            extra=record["extra"],
        )
    except Exception as error:
        print(f"Não foi possível enviar o log ao Maestro | {error}", file=sys.stderr)
    finally:
        _estado_envio.enviando = False
