#!/usr/bin/env bash
# Kopiuje karty Lovelace do HA przez SCP.
# Użycie:  HA_HOST=root@adres-ha [HA_PORT=22] [WWW_DIR=/config/www] ./scripts/deploy-cards.sh
# W add-onie "Advanced SSH & Web Terminal" katalog konfiguracji to /config; przy SSH na hosta HA OS (port 22222) to /homeassistant.
set -euo pipefail
: "${HA_HOST:?Ustaw HA_HOST, np. HA_HOST=root@homeassistant.local}"
HA_PORT="${HA_PORT:-22}"
WWW_DIR="${WWW_DIR:-/config/www}"
cd "$(dirname "$0")/../dashboard"
scp -P "$HA_PORT" c14-rekuperator-card.js c14-schedule-card.js "$HA_HOST:$WWW_DIR/"
echo "Skopiowano karty do $HA_HOST:$WWW_DIR/."
echo "Teraz zmień numer ?v= w adresach zasobów (Ustawienia -> Dashboardy -> Zasoby) i odśwież przeglądarkę (Ctrl+F5)."
