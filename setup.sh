#!/bin/bash

# ============================================
# Job Hunter Bot - Setup Script (Linux)
# ============================================
# Este script instala y configura el bot para
# que corra automaticamente al encender la maquina.
#
# Uso: bash setup.sh
# ============================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo "=========================================="
echo "   Job Hunter Bot - Setup"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo -e "${RED}No ejecutes este script como root. Usa tu usuario normal.${NC}"
    exit 1
fi

BOT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_CMD=""

# Find Python
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo -e "${RED}Python no encontrado. Instalalo primero:${NC}"
    echo "  sudo apt install python3 python3-pip python3-venv"
    exit 1
fi

echo -e "${GREEN}Python encontrado:${NC} $($PYTHON_CMD --version)"
echo -e "${GREEN}Directorio del bot:${NC} $BOT_DIR"
echo ""

# Create virtual environment
echo -e "${YELLOW}[1/5] Creando entorno virtual...${NC}"
$PYTHON_CMD -m venv "$BOT_DIR/venv"
source "$BOT_DIR/venv/bin/activate"

# Install dependencies
echo -e "${YELLOW}[2/5] Instalando dependencias...${NC}"
pip install --upgrade pip -q
pip install -r "$BOT_DIR/requirements.txt" -q
pip install "python-telegram-bot[job-queue]" -q
echo -e "${GREEN}Dependencias instaladas.${NC}"

# Configure .env
echo -e "${YELLOW}[3/5] Configurando credenciales...${NC}"
if [ ! -f "$BOT_DIR/.env" ]; then
    cp "$BOT_DIR/.env.example" "$BOT_DIR/.env"

    echo ""
    read -p "Token del bot de Telegram (de @BotFather): " BOT_TOKEN
    read -p "Tu Chat ID (admin): " ADMIN_ID
    read -p "API Key de Groq (Enter para omitir): " GROQ_KEY

    cat > "$BOT_DIR/.env" << ENVEOF
TELEGRAM_BOT_TOKEN=$BOT_TOKEN
TELEGRAM_CHAT_ID=$ADMIN_ID
ADMIN_CHAT_ID=$ADMIN_ID
GROQ_API_KEY=$GROQ_KEY
ENVEOF

    chmod 600 "$BOT_DIR/.env"
    echo -e "${GREEN}.env creado y protegido.${NC}"
else
    echo -e "${GREEN}.env ya existe, se mantiene.${NC}"
fi

# Test bot
echo -e "${YELLOW}[4/5] Probando conexion con Telegram...${NC}"
source "$BOT_DIR/.env"
RESPONSE=$(curl -s "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/getMe")
if echo "$RESPONSE" | grep -q '"ok":true'; then
    BOT_NAME=$(echo "$RESPONSE" | grep -o '"username":"[^"]*"' | cut -d'"' -f4)
    echo -e "${GREEN}Bot conectado: @$BOT_NAME${NC}"
else
    echo -e "${RED}Error conectando con Telegram. Verifica el token en .env${NC}"
    echo "$RESPONSE"
    exit 1
fi

# Create systemd service
echo -e "${YELLOW}[5/5] Creando servicio de arranque automatico...${NC}"

SERVICE_FILE="/etc/systemd/system/jobhunter.service"
VENV_PYTHON="$BOT_DIR/venv/bin/python"

sudo bash -c "cat > $SERVICE_FILE" << SERVICEEOF
[Unit]
Description=Job Hunter Telegram Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
Group=$USER
WorkingDirectory=$BOT_DIR
ExecStart=$VENV_PYTHON $BOT_DIR/bot.py
Restart=always
RestartSec=10
EnvironmentFile=$BOT_DIR/.env

# Logs
StandardOutput=append:$BOT_DIR/bot.log
StandardError=append:$BOT_DIR/bot.log

[Install]
WantedBy=multi-user.target
SERVICEEOF

sudo systemctl daemon-reload
sudo systemctl enable jobhunter
sudo systemctl start jobhunter

echo ""
echo "=========================================="
echo -e "${GREEN}   Bot instalado y corriendo!${NC}"
echo "=========================================="
echo ""
echo "Comandos utiles:"
echo "  sudo systemctl status jobhunter   - Ver estado"
echo "  sudo systemctl stop jobhunter     - Detener"
echo "  sudo systemctl start jobhunter    - Iniciar"
echo "  sudo systemctl restart jobhunter  - Reiniciar"
echo "  tail -f $BOT_DIR/bot.log          - Ver logs en vivo"
echo ""
echo "El bot arranca automaticamente al encender la maquina."
echo "Enviale /start a @$BOT_NAME en Telegram para probarlo."
echo ""
