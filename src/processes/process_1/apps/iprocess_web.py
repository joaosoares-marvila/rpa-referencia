from pathlib import Path

from loguru import logger
from selenium.webdriver import Chrome
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC  # noqa: N812
from selenium.webdriver.support.ui import Select, WebDriverWait

from src.common.utils import aguardar_arquivo_criado
from src.common.utils.exceptions import RegraNegocioError
from src.processes.process_1.schemas import DespesaSchema


class IprocessWeb:
    """Automação do site iProcess Web: autenticação, download do relatório de despesas e registro de despesas.

    Ao ser criada, a instância já autentica o usuário no site.
    """

    def __init__(self, driver: Chrome, login: str, senha: str, ambiente_prd: bool) -> None:
        try:
            self.__driver = driver
            self.__login = login
            self.__senha = senha

            if ambiente_prd:
                self.__url_login = "https://www.iprocess.com.br/treinamento/rpa/login.html"
            else:
                self.__url_login = "https://www.iprocess-hml.com.br/treinamento/rpa/login.html"
            self.__autenticar()

        except Exception as error:
            raise Exception(f"Erro inesperado ao criar a automação do iProcess Web | {error}") from error

    def __autenticar(self) -> None:
        """Autentica o usuário no iProcess Web.

        Raises:
            Exception: Se ocorrer algum erro durante a autenticação, uma exceção será lançada com a mensagem de erro.
        """
        try:
            logger.info("Autenticando no iProcess Web")

            self.__driver.get(url=self.__url_login)

            campo_login = WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "Login"))
            )
            campo_login.send_keys(self.__login)

            campo_senha = WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "Senha"))
            )
            campo_senha.send_keys(self.__senha)

            WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "btnLogin"))
            ).click()

            WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.XPATH, "//a[contains(@href, 'home.html')]"))
            )

            logger.info("Autenticado no iProcess Web com sucesso")
        except Exception as error:
            raise Exception(f"Erro inesperado ao autenticar no iProcess | {error}") from error

    def baixar_relatorio_despesas(self, diretorio_download: str | Path) -> Path:
        """Baixa o relatório de despesas (`expenses.xlsx`) para a pasta informada.

        Args:
            diretorio_download (str | Path): Pasta onde o relatório será salvo pelo navegador.

        Raises:
            Exception: Se o relatório não for baixado no tempo esperado ou ocorrer algum erro inesperado. O
                `FileNotFoundError` do download é embrulhado nesta exceção.

        Returns:
            Path: Caminho completo do relatório baixado.
        """
        try:
            logger.info("Baixando relatório de despesas")

            WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.XPATH, "//a[contains(text(), 'Expenses Report')]"))
            ).click()

            WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.XPATH, "//button[contains(text(), 'Download Expenses Report')]"))
            ).click()

            caminho_arquivo = Path(diretorio_download, "expenses.xlsx")

            if not aguardar_arquivo_criado(caminho_arquivo=str(caminho_arquivo), tempo_maximo=60):
                raise FileNotFoundError(f"O arquivo '{caminho_arquivo}' não foi baixado no tempo esperado.")

            logger.info("Relatório de despesas baixado com sucesso")
            return caminho_arquivo

        except Exception as error:
            raise Exception(f"Erro inesperado ao baixar relatório de despesas | {error}") from error

    def registrar_despesa(self, despesa: DespesaSchema) -> str:
        """Registra uma despesa no iProcess Web, preenchendo o formulário de despesa e enviando o cadastro.

        Uma recusa do sistema com mensagem de negócio é sinalizada com `RegraNegocioError`, exceção mapeada que a task
        converte em status de falha do item. Qualquer outro problema é embrulhado em `Exception`.

        Args:
            despesa (DespesaSchema): Despesa que será cadastrada no iProcess Web.

        Raises:
            RegraNegocioError: Se o iProcess Web recusar o cadastro. A mensagem traz o texto exibido na tela.
            Exception: Se ocorrer algum erro inesperado durante o preenchimento do formulário ou a leitura do resultado.

        Returns:
            str: `"OK"` quando o sistema confirma o cadastro.
        """
        try:
            logger.info(f"Registrando despesa | {despesa}")

            WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.XPATH, "//a[contains(text(), 'Register Expense')]"))
            ).click()

            campo_id = WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "Id"))
            )
            campo_id.send_keys(despesa.id)

            campo_data = WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "Date"))
            )
            campo_data.send_keys(str(despesa.data))

            campo_solicitante = WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "Requester"))
            )
            campo_solicitante.send_keys(despesa.solicitante)

            select_categoria = Select(
                webelement=WebDriverWait(driver=self.__driver, timeout=10).until(
                    EC.element_to_be_clickable(mark=(By.ID, "Category"))
                )
            )
            select_categoria.select_by_visible_text(text=despesa.categoria)

            campo_valor = WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "Value"))
            )
            campo_valor.send_keys(str(despesa.valor))

            campo_descricao = WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "Description"))
            )
            campo_descricao.send_keys(despesa.descricao or "Nenhuma descrição fornecida")

            WebDriverWait(driver=self.__driver, timeout=10).until(
                EC.element_to_be_clickable(mark=(By.ID, "btnRegister"))
            ).click()

            resultado_registro = (
                WebDriverWait(driver=self.__driver, timeout=10)
                .until(EC.presence_of_element_located(locator=(By.XPATH, "//div[@class='content']//div")))
                .text
            )

            if "Despesa cadastrada com sucesso!" in resultado_registro:
                return "OK"

            raise RegraNegocioError(f"Erro ao registrar despesa no IprocessWeb | {resultado_registro}")

        except RegraNegocioError:
            raise

        except Exception as error:
            raise Exception(f"Erro inesperado ao registrar despesa no iProcess Web |{despesa} | {error}") from error
