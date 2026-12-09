from dotenv import load_dotenv

from src.common.maestro import BotcityMaestro


def main():
    """Executa o processo do RPA Exemplo definido pela variável de ambiente `processo`.

    O processo é importado somente depois de escolhido, dentro do tratamento de erro. Assim, falhas ao escolher ou importar
    o processo (parâmetro ausente ou processo não mapeado) também são reportadas ao Maestro. A execução do processo fica
    fora desse tratamento, porque o próprio processo reporta as suas falhas.

    Raises:
        Exception: Se o processo não estiver mapeado, uma exceção será lançada com a mensagem de erro. Erros durante a
            execução do processo são relançados pelo próprio processo.
    """
    load_dotenv()

    processo = None
    try:
        processo = BotcityMaestro.ler_parametro(nome="processo")

        match processo:
            case "1":
                from src.processes.process_1 import executar_processo_1 as executar

            case _:
                raise Exception(f"Processo {processo} não mapeado no RPA Exemplo")
    except Exception as error:
        erro = Exception(f"Erro inesperado ao executar RPA Exemplo | {error}")
        BotcityMaestro.finalizar_tarefa_erro(erro=erro, tags={"processo": str(processo)})
        raise erro from error

    executar()


if __name__ == "__main__":
    main()
