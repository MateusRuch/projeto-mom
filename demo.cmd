@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
title MOM - Lancador da Demonstracao

echo.
echo  ==============================================
echo   MOM - Central de Chamados (RabbitMQ)
echo   Lancador da demonstracao
echo  ==============================================
echo.

REM ---------- 1) Docker engine ----------
docker info >nul 2>&1
if not errorlevel 1 goto docker_ok

echo [AVISO] Docker nao esta rodando. Iniciando Docker Desktop...
set "DOCKER_EXE=%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
if not exist "!DOCKER_EXE!" set "DOCKER_EXE=%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"
if exist "!DOCKER_EXE!" goto tem_docker
echo [ERRO] Docker Desktop nao encontrado.
echo        Instale o Docker Desktop ou inicie-o manualmente e rode este script de novo.
echo.
pause
exit /b 1

:tem_docker
start "" "!DOCKER_EXE!"
set /a tentativas=0
echo     aguardando o Docker ficar pronto (ate 2 minutos)...

:aguarda_docker
ping -n 6 127.0.0.1 >nul
docker info >nul 2>&1
if not errorlevel 1 goto docker_ok
set /a tentativas+=1
if !tentativas! geq 24 goto docker_erro
goto aguarda_docker

:docker_erro
echo [ERRO] Docker nao ficou pronto em 2 minutos. Feche este script e tente novamente.
echo.
pause
exit /b 1

:docker_ok
echo [OK] Docker em execucao.

REM ---------- 2) Broker ----------
echo.
echo [1/4] Subindo o broker RabbitMQ...
docker compose up -d
if not errorlevel 1 goto compose_ok
echo [ERRO] Falha ao executar docker compose. Verifique o docker-compose.yml.
echo.
pause
exit /b 1

:compose_ok
set /a tentativas=0

:aguarda_broker
docker exec rabbitmq-mom rabbitmq-diagnostics -q ping >nul 2>&1
if not errorlevel 1 goto broker_ok
set /a tentativas+=1
if !tentativas! geq 20 goto broker_erro
echo     aguardando o broker responder... !tentativas!/20
ping -n 4 127.0.0.1 >nul
goto aguarda_broker

:broker_erro
echo [ERRO] Broker nao respondeu a tempo. Consulte: docker compose logs rabbitmq
echo.
pause
exit /b 1

:broker_ok
echo [OK] Broker pronto. UI: http://localhost:15672 (login guest / guest)

REM ---------- 3) Ambiente Python ----------
echo.
echo [2/4] Verificando ambiente Python...
if exist ".venv\Scripts\python.exe" goto venv_ok
echo     Primeira execucao: criando ambiente e instalando dependencias...
python -m venv .venv
if not errorlevel 1 goto venv_criado
echo [ERRO] Falha ao criar a venv. Verifique se o Python esta instalado e no PATH.
echo.
pause
exit /b 1

:venv_criado
.venv\Scripts\python.exe -m pip install -q -r requirements.txt
echo [OK] Ambiente Python criado.

:venv_ok
echo [OK] Ambiente Python pronto.

REM ---------- 4) Janelas da demonstracao ----------
echo.
echo [3/4] Abrindo janela do AGENTE-1 (consumidor)...
start "AGENTE-1 (consumidor)" cmd /k ".venv\Scripts\python.exe consumer.py AGENTE-1"
echo [3/4] Abrindo janela do AGENTE-2 (consumidor)...
start "AGENTE-2 (consumidor)" cmd /k ".venv\Scripts\python.exe consumer.py AGENTE-2"
echo     Aguardando agentes conectarem ao broker...
ping -n 4 127.0.0.1 >nul
echo [4/4] Abrindo janela do PRODUTOR (15 chamados, 1 por segundo)...
start "PRODUTOR" cmd /k ".venv\Scripts\python.exe producer.py 15 1"

echo.
echo  ==============================================
echo   Demonstracao em execucao!
echo.
echo   - UI do broker: http://localhost:15672 (guest/guest)
echo   - Nos logs, cada chamado aparece em APENAS UM agente
echo   - PARA A INTERRUCAO: Ctrl+C na janela AGENTE-1
echo     durante um atendimento (log sem "Concluido").
echo     O chamado volta para a fila e o AGENTE-2 atende.
echo   - Para reiniciar o AGENTE-1: seta para cima
echo     na janela dele + Enter.
echo  ==============================================
echo.
pause
