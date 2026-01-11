@echo off
cd /d "%~dp0"
echo.
echo ============================================================================
echo  SVONY STUDIO - DETAILED 3D LOGO GALLERY (BORG GREEN)
echo ============================================================================
echo.

echo [STYLE 1] Simple3D Mint (Your Original Choice)
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" --block-font simple3d --filled --palette-colors "#00ff80,#00ffaa,#00ffcc" -d horizontal
echo.
pause

echo [STYLE 2] ANSI Shadow - Clean Block 3D
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "ANSI Shadow" --palette-colors "#00ff00,#00cc00,#009900" -d vertical
echo.
pause

echo [STYLE 3] 3D-ASCII - Detailed Shadow Letters
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "3D-ASCII" --palette-colors "#39ff14,#00ff41,#00cc00" -d diagonal
echo.
pause

echo [STYLE 4] Isometric1 - True 3D Perspective
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "Isometric1" --palette-colors "#00ff00,#33ff33,#66ff66" -d vertical
echo.
pause

echo [STYLE 5] Isometric3 - Geometric 3D Lines
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "Isometric3" --palette-colors "#00ff00,#00ee00,#00dd00" -d diagonal
echo.
pause

echo [STYLE 6] Larry 3D - Elegant Curved 3D
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "Larry 3D" --palette-colors "#00ff00,#33ff33,#66ff66" -d horizontal
echo.
pause

echo [STYLE 7] Impossible - Escher-style 3D
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "Impossible" --palette-colors "#00ff00,#00ee00,#00dd00" -d vertical
echo.
pause

echo [STYLE 8] Roman - Classic 3D Bubbles
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "Roman" --palette-colors "#00ff00,#22ff22,#44ff44" -d diagonal
echo.
pause

echo [STYLE 9] Bloody - Textured Matrix Green
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "Bloody" --palette-colors "#00ff00,#00dd00,#00bb00" -d vertical
echo.
pause

echo [STYLE 10] Elite - Compact Tech Green
echo ----------------------------------------------------------------------------
call npx -y oh-my-logo "Svony Studio" -f "Elite" --palette-colors "#00ff88,#00ffaa,#00ffcc" -d horizontal
echo.
pause

echo ============================================================================
echo  Pick your favorite style number (1-10)
echo ============================================================================
