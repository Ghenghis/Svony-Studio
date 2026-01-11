@echo off
cd /d "%~dp0"
echo.
echo ============================================================================
echo  SVONY STUDIO LOGO GALLERY - BORG THEMED
echo ============================================================================
echo.

echo [STYLE 1] Classic Borg Green - 3D Filled
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font 3d --filled --palette-colors "#00ff00,#00cc00,#009900" -d diagonal
echo.
echo.

echo [STYLE 2] Neon Matrix - Chrome
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font chrome --filled --palette-colors "#39ff14,#00ff41,#32cd32" -d vertical
echo.
echo.

echo [STYLE 3] Dark Borg - Shade with Lime Highlights  
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font shade --filled --palette-colors "#004400,#008800,#00ff00" -d horizontal
echo.
echo.

echo [STYLE 4] Collective Grid - Tech Style
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font grid --filled --palette-colors "#00ff00,#66ff66,#00aa00" -d diagonal
echo.
echo.

echo [STYLE 5] Assimilation Block - Bold Green
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font block --filled --palette-colors "#32cd32,#00ff7f,#7cfc00" -d vertical
echo.
echo.

echo [STYLE 6] Cube Style - Simple3D Mint
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font simple3d --filled --palette-colors "#00ff80,#00ffaa,#00ffcc" -d horizontal
echo.
echo.

echo [STYLE 7] Tactical Huge - Military Green
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font huge --filled --palette-colors "#228b22,#2e8b57,#00ff00" -d diagonal
echo.
echo.

echo [STYLE 8] Slick Cyberpunk - Electric Green
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font slick --filled --palette-colors "#7fff00,#adff2f,#00ff00" -d vertical
echo.
echo.

echo [STYLE 9] Pallet Industrial - Borg Hive
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font pallet --filled --palette-colors "#006600,#00aa00,#00ff00,#88ff88" -d horizontal
echo.
echo.

echo [STYLE 10] Tiny Compact - Terminal Green
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font tiny --filled --palette-colors "#00ff00,#33ff33" -d vertical
echo.
echo.

echo ============================================================================
echo  Pick your favorite style (1-10) for svony_studio.bat
echo ============================================================================
pause
