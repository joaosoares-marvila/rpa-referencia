import os
import shutil
from pathlib import Path


def mover_arquivo(caminho_original: str | Path, pasta_destino: str | Path) -> str:
    """Move um arquivo para uma pasta de destino, criando a pasta caso ela não exista.

    Args:
        caminho_original (str | Path): Caminho completo do arquivo que será movido.
        pasta_destino (str | Path): Pasta para onde o arquivo será movido.

    Raises:
        FileNotFoundError: Se o arquivo original não existir.
        Exception: Se ocorrer algum erro inesperado ao mover o arquivo.

    Returns:
        str: Caminho completo do arquivo após a movimentação.
    """
    try:
        if not os.path.isfile(path=caminho_original):
            raise FileNotFoundError(f"O arquivo '{caminho_original}' não foi encontrado.")

        os.makedirs(name=pasta_destino, exist_ok=True)

        caminho_novo = os.path.join(pasta_destino, os.path.basename(p=caminho_original))
        shutil.move(src=caminho_original, dst=caminho_novo)

        return caminho_novo

    except FileNotFoundError:
        raise

    except Exception as error:
        raise Exception(f"Erro inesperado ao mover o arquivo '{caminho_original}' | {error}") from error
