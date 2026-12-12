FROM grafana/grafana:13.4.0-ubuntu@sha256:65d9af843625316b85b9cb89aad4c70f12db7238630a1cc7e66a20fc94205855

USER root
RUN apt-get update && apt-get upgrade -y \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' libc6)" ge '2.39-0ubuntu8.13' \
    && rm -rf /var/lib/apt/lists/*

USER 472
