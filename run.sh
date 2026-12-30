#!/bin/bash
set -e

PORT=$(jq -r '.port // 8888' $OPTIONS_FILE)
TYPE=$(jq -r '.type // "ac"' $OPTIONS_FILE)
LOG_LEVEL=$(jq -r '.log_level | ascii_upcase // "WARNING"' $OPTIONS_FILE)
MQTT_HOST=$(jq -r '.mqtt_host // ""' $OPTIONS_FILE)
MQTT_PORT=$(jq -r '.mqtt_port // 1883' $OPTIONS_FILE)
MQTT_USER=$(jq -r 'if (.mqtt_user and .mqtt_pass) then (.mqtt_user + ":" + .mqtt_pass) else "" end' $OPTIONS_FILE)
APPS=$(jq -r '.app | length // 0' $OPTIONS_FILE)

mkdir -p $CONFIG_DIR

if [ -z "$(find $CONFIG_DIR -maxdepth 1 -type f -name "config_*.json")" ]; then
  rm -f config_*.json
  for i in $(seq 0 $(($APPS-1))); do
    CODE=$(jq -r '.app['$i'].code' $OPTIONS_FILE)
    USERNAME=$(jq -r '.app['$i'].username' $OPTIONS_FILE)
    PASSWORD=$(jq -r '.app['$i'].password' $OPTIONS_FILE)
    python -m aircon discovery $CODE $USERNAME $PASSWORD
  done
  mv config_*.json $CONFIG_DIR/
fi

configs=
for i in $(find $CONFIG_DIR -maxdepth 1 -type f -name "config_*.json" -exec basename {} \;)
  do configs="$configs --config $CONFIG_DIR/$i --type $TYPE"
done

LOCAL_IP=$(jq -r ".local_ip // \"\"" $OPTIONS_FILE)
LOCAL_IP_ARGS=""
[ -n "$LOCAL_IP" ] && LOCAL_IP_ARGS="--local_ip $LOCAL_IP"

MQTT_ARGS=""
if [ -n "$MQTT_HOST" ]; then
  MQTT_ARGS="--mqtt_host $MQTT_HOST --mqtt_port $MQTT_PORT"
  if [ -n "$MQTT_USER" ]; then
    MQTT_ARGS="$MQTT_ARGS --mqtt_user $MQTT_USER"
  fi
fi

echo "Starting aircon on port $PORT, MQTT ${MQTT_HOST:-off}"
python -m aircon --log_level $LOG_LEVEL run --port $PORT $LOCAL_IP_ARGS $MQTT_ARGS $configs
