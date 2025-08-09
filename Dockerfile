ARG BUILD_FROM=ghcr.io/home-assistant/amd64-base:3.19
FROM ${BUILD_FROM}

# Add Python + libs
RUN apk add --no-cache python3 py3-pip tzdata \
 && pip3 install --no-cache-dir requests lxml

# Copy files
COPY run.sh /run.sh
COPY rootfs/ / 

# s6-overlay is already in HA base images; just ensure scripts are executable
RUN chmod a+x /run.sh /usr/local/bin/cap2ha.py

CMD [ "/run.sh" ]
