ARG BUILD_FROM=ghcr.io/home-assistant/base:latest
FROM $BUILD_FROM
RUN apk add --no-cache python3 py3-pyserial py3-paho-mqtt py3-yaml py3-websocket-client
COPY bridge.py provision.py run.sh /
COPY dashboard /dashboard
RUN chmod a+x /run.sh
CMD ["/run.sh"]
