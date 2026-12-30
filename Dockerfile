# Pinned: upstream :latest has not moved since 2021
FROM deiger/aircon:0.3.19

ARG VERSION=1.2.0
LABEL version="${VERSION}"
LABEL description="hisense-ac-bridge patched for hismart-us Fahrenheit units"

# Patch 1: app_mappings.py - remove hismart-us from CELSIUS_BASED_APPS
RUN sed -i \
    "s/CELSIUS_BASED_APPS = {'fglair-eu', 'hisense-eu', 'hismart-eu', 'hismart-us'}/CELSIUS_BASED_APPS = {'fglair-eu', 'hisense-eu', 'hismart-eu'}/" \
    /app/aircon/app_mappings.py \
  && ! grep "^CELSIUS_BASED_APPS.*hismart-us" /app/aircon/app_mappings.py

# Patch 2,3,4: temperature decoding + retained MQTT
COPY patch.py /tmp/patch.py
RUN cd /app && python3 /tmp/patch.py && rm /tmp/patch.py

# Patch 5: replace run.sh with version that correctly passes
# --mqtt_port and --local_ip arguments
COPY run.sh /run.sh
RUN chmod +x /run.sh

# Clear pyc cache so patched source is used
RUN find /app/aircon/__pycache__ -name "*.pyc" -delete 2>/dev/null; true && echo "pyc cleared"

# Write version file for runtime logging
RUN echo "${VERSION}" > /app/VERSION

# Log monitoring API (port 8889)
COPY log_api.py /app/log_api.py

# NOTE: the AC unit's config_*.json (LAN key) is device-specific and is
# NOT baked into this image. Mount it into the Config Directory volume
# (CONFIG_DIR, e.g. /config/hisense) at runtime instead - see README.
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
