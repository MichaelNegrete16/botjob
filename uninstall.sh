#!/bin/bash

# ============================================
# Job Hunter Bot - Uninstall Script
# ============================================

echo ""
echo "Desinstalando Job Hunter Bot..."
echo ""

sudo systemctl stop jobhunter 2>/dev/null
sudo systemctl disable jobhunter 2>/dev/null
sudo rm -f /etc/systemd/system/jobhunter.service
sudo systemctl daemon-reload

echo "Bot detenido y servicio eliminado."
echo "Los archivos del bot siguen en: $(cd "$(dirname "$0")" && pwd)"
echo "Si quieres borrar todo: rm -rf $(cd "$(dirname "$0")" && pwd)"
echo ""
