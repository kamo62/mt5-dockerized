FROM ghcr.io/linuxserver/baseimage-selkies:debiantrixie@sha256:6a79ef677c8d6e16fd6513bff6eb7d6069075171c4cf5bac22b76b7b907746b3 AS runtime
ENV TITLE="MT5 Desktop" SELKIES_WAYLAND=false SELKIES_WM=false
RUN set -eu; \
    curl -fsSL https://dl.winehq.org/wine-builds/winehq.key -o /etc/apt/keyrings/winehq.asc; \
    echo 'd965d646defe94b3dfba6d5b4406900ac6c81065428bf9d9303ad7a72ee8d1b8  /etc/apt/keyrings/winehq.asc' | sha256sum -c -; \
    dpkg --add-architecture i386; \
    echo 'deb [signed-by=/etc/apt/keyrings/winehq.asc] https://dl.winehq.org/wine-builds/debian trixie main' > /etc/apt/sources.list.d/winehq.list; \
    apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      winehq-stable winbind cabextract fonts-liberation fonts-dejavu-core \
      openbox tint2 thunar xterm mousepad adwaita-icon-theme xclip xdotool xcompmgr; \
    apt-get clean

FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS compiler
RUN apt-get update && apt-get install -y --no-install-recommends gcc-mingw-w64-x86-64-posix
COPY dialog-probe.c /
RUN x86_64-w64-mingw32-gcc -Wall -Wextra -Werror -Os -s -mwindows /dialog-probe.c -o /dialog-probe.exe

FROM runtime AS desktop
COPY --from=compiler /dialog-probe.exe /opt/desktop/
COPY session/ /opt/desktop/session/
COPY --chmod=755 session.sh mt5.sh input-guard.py /opt/desktop/
RUN printf '#!/bin/bash\nexec /opt/desktop/session.sh\n' > /defaults/startwm.sh
