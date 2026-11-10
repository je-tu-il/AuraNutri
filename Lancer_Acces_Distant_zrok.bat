@echo off
title AURA Nutraceutics - Acces Distant Securise (zrok)
color 0A

echo ======================================================================
echo       AURA NUTRACEUTICS - ACCES DISTANT SMARTPHONE (ZROK TUNNEL)
echo ======================================================================
echo.

REM 1. Verification de l'executable zrok
where zrok >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "ZROK_CMD=zrok"
) else (
    if exist "E:\App\Pc\Installer\Cmd\Path\zrok.exe" (
        set "ZROK_CMD=E:\App\Pc\Installer\Cmd\Path\zrok.exe"
    ) else (
        echo [ERREUR] zrok.exe est introuvable sur le systeme.
        pause
        exit /b 1
    )
)

REM 2. Verification de l'activation zrok
"%ZROK_CMD%" status > "%TEMP%\zrok_status.tmp" 2>&1
findstr /i "zrok enable" "%TEMP%\zrok_status.tmp" >nul
if %ERRORLEVEL% EQU 0 (
    del "%TEMP%\zrok_status.tmp" >nul 2>&1
    goto :ACTIVATE_ZROK
)
del "%TEMP%\zrok_status.tmp" >nul 2>&1
goto :START_TUNNEL

:ACTIVATE_ZROK
echo [!] Votre environnement zrok n'est pas encore active sur cet ordinateur.
echo.
echo   [1] J'ai deja mon token zrok (lancer 'zrok enable')
echo   [2] Obtenir un token gratuit (lancer 'zrok invite')
echo   [3] Quitter
echo.
set /p CHOIX="Votre choix [1/2/3] : "

if "%CHOIX%"=="1" (
    echo.
    set /p ZTOKEN="Collez votre token zrok ici : "
    if "%ZTOKEN%"=="" (
        echo [!] Token vide. Operation annulee.
        pause
        exit /b 1
    )
    echo [+] Activation de votre environnement zrok...
    "%ZROK_CMD%" enable %ZTOKEN%
    if %ERRORLEVEL% NEQ 0 (
        echo [ERREUR] Impossible d'activer ce token zrok.
        pause
        exit /b 1
    )
    echo [OK] zrok active avec succes !
    echo.
    goto :START_TUNNEL
)

if "%CHOIX%"=="2" (
    echo.
    echo [+] Inscription zrok gratuite :
    "%ZROK_CMD%" invite
    echo.
    echo Validez votre compte via l'email recu, puis relancez ce script en choisissant [1].
    pause
    exit /b 0
)

exit /b 0

:START_TUNNEL
REM 3. Demarrage du serveur AURA s'il n'est pas encore actif
netstat -ano | findstr /R ":8080 " >nul
if %ERRORLEVEL% NEQ 0 (
    echo [+] Demarrage du serveur AURA local sur le port 8080...
    start "Serveur AURA Local" /min python "%~dp0server.py"
    timeout /t 2 /nobreak >nul
) else (
    echo [OK] Serveur local AURA deja actif sur le port 8080.
)

echo.
echo ======================================================================
echo  OUVERTURE DU TUNNEL PUBLIC ZROK EN COURS...
echo  L'URL publique HTTPS ci-dessous est accessible directement
echo  depuis votre telephone (4G / 5G / autre Wi-Fi).
echo  Appuyez sur Ctrl+C pour arreter le partage.
echo ======================================================================
echo.

"%ZROK_CMD%" share public http://localhost:8080 --backend-mode proxy

echo.
echo Tunnel zrok arrete.
pause
