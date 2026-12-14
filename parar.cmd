@echo off
cd /d "%~dp0"
title MOM - Parar broker
echo.
echo Encerrando o broker RabbitMQ (os dados sao mantidos no volume)...
docker compose stop
echo.
echo [OK] Broker parado.
echo Para iniciar a demonstracao novamente: demo.cmd
echo (Para remover o container por completo: docker compose down)
echo.
pause
