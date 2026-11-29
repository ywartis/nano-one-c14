#!/usr/bin/with-contenv bashio
export SERIAL_DEVICE="$(bashio::config 'device')"
export BAUDRATE="$(bashio::config 'baudrate')"
export DEVICE_NAME="$(bashio::config 'device_name')"
export MIN_INTERVAL="$(bashio::config 'min_interval')"
export LOG_CHANGES="$(bashio::config 'log_changes')"
export WRITE_TEST="$(bashio::config 'write_test')"
export SCAN_LIST="$(bashio::config 'scan_list')"
export WINDOW_TEST="$(bashio::config 'window_test')"
export FILTER_INTERVAL="$(bashio::config 'filter_interval')"
export ALLOW_WRITE="$(bashio::config 'allow_write')"
export SKIP_COMPAT_CHECK="$(bashio::config 'skip_compat_check')"
export SCAN="$(bashio::config 'scan')"
export MQTT_HOST="$(bashio::services mqtt host)"
export MQTT_PORT="$(bashio::services mqtt port)"
export MQTT_USER="$(bashio::services mqtt username)"
export MQTT_PASS="$(bashio::services mqtt password)"
export AUTO_SETUP="$(bashio::config 'auto_setup')"
export RESET_DASHBOARD="$(bashio::config 'reset_dashboard')"
# karty i dashboard Lovelace: w tle (HA może jeszcze startować), nie blokuje odczytu magistrali
python3 -u /provision.py &
exec python3 -u /bridge.py
