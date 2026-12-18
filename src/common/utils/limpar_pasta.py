import os
import time
from pathlib import Path

from loguru import logger


def _remover_arquivos_pasta(caminho_pasta: str | Path, limite: float | None, recursivo: bool) -> int:
    """Percorre a pasta e remove arquivos elegíveis segundo a data limite.

    Args:
        caminho_pasta (str | Path): Caminho da pasta que deverá ser percorrida.
        limite (float | None): Timestamp limite; arquivos com modificação igual ou posterior são preservados.
        recursivo (bool): Indica se as pastas filhas também devem ser percorridas.

    Returns:
        int: Quantidade de arquivos removidos.
    """
    removidos = 0
    for raiz, _, arquivos in os.walk(top=caminho_pasta):
        for nome in arquivos:
            caminho_arquivo = os.path.join(raiz, nome)
            if limite is not None and os.path.getmtime(filename=caminho_arquivo) >= limite:
                continue
            os.remove(path=caminho_arquivo)
            removidos += 1

        if not recursivo:
            break
    return removidos


def limpar_pasta(caminho_pasta: str | Path, dias_retencao: int | None = None, recursivo: bool = False) -> None:
    """Remove os arquivos de uma pasta, opcionalmente respeitando um período de retenção.

    Cria a pasta quando ela não existir.

    Args:
        caminho_pasta (str | Path): Caminho da pasta que deverá ser limpa.
        dias_retencao (int | None, optional): Quando informado, remove apenas os arquivos cuja última modificação
            seja anterior à quantidade de dias informada. Defaults to None (remove todos os arquivos).
        recursivo (bool, optional): Indica se as pastas filhas também devem ser percorridas. Defaults to False.

    Raises:
        FileNotFoundError: Se um arquivo desaparecer durante a limpeza, por exemplo, removido por outro processo.
        NotADirectoryError: Se o caminho informado não for uma pasta.
        ValueError: Se a quantidade de dias de retenção for negativa.
        Exception: Se ocorrer algum erro inesperado ao limpar a pasta.
    """
    try:
        if not os.path.exists(path=caminho_pasta):
            os.makedirs(name=caminho_pasta)
            logger.info(f"A pasta '{caminho_pasta}' foi criada. Nada para limpar.")
            return

        if not os.path.isdir(s=caminho_pasta):
            raise NotADirectoryError(f"O caminho '{caminho_pasta}' não é uma pasta.")

        if dias_retencao is not None and dias_retencao < 0:
            raise ValueError("Os dias de retenção não podem ser negativos.")

        limite = time.time() - dias_retencao * 24 * 60 * 60 if dias_retencao is not None else None
        removidos = _remover_arquivos_pasta(caminho_pasta=caminho_pasta, limite=limite, recursivo=recursivo)

        logger.info(f"Limpeza da pasta '{caminho_pasta}' concluída. {removidos} arquivos removidos.")

    except (FileNotFoundError, NotADirectoryError, ValueError):
        raise

    except Exception as error:
        raise Exception(f"Erro inesperado ao limpar a pasta '{caminho_pasta}' | {error}") from error
