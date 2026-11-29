#!/usr/bin/env bash
# Kopiuje karty i dashboard do katalogu dodatku (Supervisor buduje obraz tylko z c14_mqtt/).
# Uruchom po każdej zmianie w dashboard/*.js lub dashboard/dashboard.yaml.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p c14_mqtt/dashboard
cp dashboard/c14-rekuperator-card.js dashboard/c14-schedule-card.js dashboard/dashboard.yaml c14_mqtt/dashboard/
echo "Zsynchronizowano zasoby dashboardu do c14_mqtt/dashboard/"
