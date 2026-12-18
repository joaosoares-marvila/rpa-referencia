@echo off
setlocal
cd /d "%~dp0"

set "ZIP_NOME=rpa-exemplo.zip"
set "LISTA=%TEMP%\rpa-exemplo-arquivos.txt"

where git >nul 2>&1
if errorlevel 1 (
    echo [ERRO] git nao encontrado no PATH.
    exit /b 1
)

if exist "%ZIP_NOME%" del /q "%ZIP_NOME%"
if exist "%LISTA%" del /q "%LISTA%"

rem Lista arquivos versionados e nao ignorados pelo .gitignore (ignora testes, SonarQube e arquivos deletados do disco)
for /f "usebackq delims=" %%F in (`git ls-files -co --exclude-standard -- . ":!tests" ":!sonar-project.properties"`) do (
    if exist "%%F" echo %%F>>"%LISTA%"
)

rem Inclui os .yaml de resources/ mesmo quando ignorados pelo .gitignore (os .env continuam excluidos)
for /f "usebackq delims=" %%F in (`git ls-files -o -i --exclude-standard -- "resources/*.yaml"`) do (
    if exist "%%F" echo %%F>>"%LISTA%"
)

if not exist "%LISTA%" (
    echo [ERRO] Nenhum arquivo encontrado para zipar.
    exit /b 1
)

tar -a -c -f "%ZIP_NOME%" -T "%LISTA%"
set "RESULTADO=%ERRORLEVEL%"
del /q "%LISTA%" 2>nul

if not "%RESULTADO%"=="0" (
    echo [ERRO] Falha ao criar o zip.
    exit /b 1
)

echo Zip criado em: "%~dp0%ZIP_NOME%"
exit /b 0
