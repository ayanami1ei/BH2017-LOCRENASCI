# syntax=docker/dockerfile:1.7

FROM --platform=linux/amd64 debian:bookworm-slim@sha256:311f7a192fd9a92b165a86b32fa3aae9005b11849bfb1db2d4fd784559ee464f

ARG DEBIAN_MIRROR=deb.debian.org
ARG GRADLE_VERSION=8.9
ARG GRADLE_SHA256=d725d707bfabd4dfdc958c624003b3c80accc03f7037b5122c4b1d0ef15cecab
ARG GRADLE_URL=https://services.gradle.org/distributions/gradle-8.9-bin.zip
ARG CMDLINE_TOOLS_VERSION=13114758
ARG CMDLINE_TOOLS_SHA1=5fdcc763663eefb86a5b8879697aa6088b041e70
ARG CMDLINE_TOOLS_URL=https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip
ARG ZIG_VERSION=0.15.2
ARG ZIG_SHA256=02aa270f183da276e5b5920b1dac44a63f1a49e55050ebde3aecc9eb82f93239
ARG ZIG_URL=https://ziglang.org/download/0.15.2/zig-x86_64-linux-0.15.2.tar.xz
ARG VGMSTREAM_VERSION=r2168
ARG VGMSTREAM_SHA256=2dfdfddda68e0e36e62f20dc050a4e45f4bc3318c7efeadf8a063df646d57c84
ARG VGMSTREAM_URL=https://github.com/vgmstream/vgmstream/releases/download/r2168/vgmstream-linux.zip
ARG FFMPEG_SHA256=756f21505777d765c8debd32f8a5104a5b46537e0da002928c0dbc2d9675920a
ARG FFMPEG_URL=https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/latest/ffmpeg-n9.1-latest-linux64-gpl-9.1.tar.xz

ENV DEBIAN_FRONTEND=noninteractive \
    JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64

ENV ANDROID_HOME=/opt/android-sdk \
    ANDROID_SDK_ROOT=/opt/android-sdk \
    ANDROID_USER_HOME=/cache/android-user \
    GRADLE_USER_HOME=/cache/gradle-user \
    SERVER19_BUILD_PYTHON=/opt/bh3/venv/bin/python \
    PYTHONDONTWRITEBYTECODE=1

ENV PATH=/opt/bh3/venv/bin:/opt/bh3/gradle-8.9/bin:/opt/bh3/zig:/opt/bh3/vgmstream:/opt/bh3/ffmpeg/bin:/opt/android-sdk/platform-tools:/opt/android-sdk/cmdline-tools/latest/bin:${JAVA_HOME}/bin:${PATH}

RUN sed -i \
        -e "s|deb.debian.org|${DEBIAN_MIRROR}|g" \
        -e "s|security.debian.org|${DEBIAN_MIRROR}|g" \
        /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        curl \
        file \
        git \
        openjdk-17-jdk-headless \
        python3.11 \
        python3.11-dev \
        python3.11-venv \
        python3-tk \
        unzip \
        xz-utils \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /opt/bh3 /opt/android-sdk/cmdline-tools /cache \
    && curl -L --fail --retry 8 --retry-all-errors \
        -o /tmp/gradle.zip \
        "${GRADLE_URL}" \
    && echo "${GRADLE_SHA256}  /tmp/gradle.zip" | sha256sum -c - \
    && unzip -q /tmp/gradle.zip -d /opt/bh3 \
    && curl -L --fail --retry 8 --retry-all-errors \
        -o /tmp/cmdline-tools.zip \
        "${CMDLINE_TOOLS_URL}" \
    && echo "${CMDLINE_TOOLS_SHA1}  /tmp/cmdline-tools.zip" | sha1sum -c - \
    && unzip -q /tmp/cmdline-tools.zip -d /tmp/android-cmdline-tools \
    && mv /tmp/android-cmdline-tools/cmdline-tools /opt/android-sdk/cmdline-tools/latest \
    && curl -L --fail --retry 8 --retry-all-errors \
        -o /tmp/zig.tar.xz \
        "${ZIG_URL}" \
    && echo "${ZIG_SHA256}  /tmp/zig.tar.xz" | sha256sum -c - \
    && mkdir -p /opt/bh3/zig \
    && tar -xJf /tmp/zig.tar.xz -C /opt/bh3/zig --strip-components=1 \
    && curl -L --fail --retry 8 --retry-all-errors \
        -o /tmp/vgmstream.zip \
        "${VGMSTREAM_URL}" \
    && echo "${VGMSTREAM_SHA256}  /tmp/vgmstream.zip" | sha256sum -c - \
    && mkdir -p /opt/bh3/vgmstream \
    && unzip -q /tmp/vgmstream.zip -d /opt/bh3/vgmstream \
    && curl -L --fail --retry 8 --retry-all-errors \
        -o /tmp/ffmpeg.tar.xz \
        "${FFMPEG_URL}" \
    && echo "${FFMPEG_SHA256}  /tmp/ffmpeg.tar.xz" | sha256sum -c - \
    && mkdir -p /opt/bh3/ffmpeg \
    && tar -xJf /tmp/ffmpeg.tar.xz -C /opt/bh3/ffmpeg --strip-components=1 \
    && chmod 755 /opt/bh3/zig/zig /opt/bh3/vgmstream/vgmstream-cli \
        /opt/bh3/ffmpeg/bin/ffmpeg /opt/bh3/ffmpeg/bin/ffprobe \
    && rm -rf /tmp/gradle.zip /tmp/cmdline-tools.zip /tmp/android-cmdline-tools \
        /tmp/zig.tar.xz /tmp/vgmstream.zip /tmp/ffmpeg.tar.xz

COPY src/requirements-build.txt /tmp/requirements-build.txt

RUN python3.11 -m venv /opt/bh3/venv \
    && /opt/bh3/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/bh3/venv/bin/pip install --no-cache-dir \
        -r /tmp/requirements-build.txt \
    && rm -f /tmp/requirements-build.txt

RUN set -eux; \
    yes | sdkmanager --licenses >/dev/null || true; \
    sdkmanager --install \
        "platform-tools" \
        "platforms;android-35" \
        "build-tools;35.0.0"; \
    test -x /opt/android-sdk/build-tools/35.0.0/zipalign; \
    test -x /opt/android-sdk/build-tools/35.0.0/apksigner; \
    java -version; \
    python --version; \
    gradle --version | sed -n '1,7p'; \
    zig version; \
    /opt/bh3/ffmpeg/bin/ffmpeg -hide_banner -demuxers 2>/dev/null | grep -qi usm; \
    file /opt/bh3/vgmstream/vgmstream-cli

COPY docker/entrypoint.sh /usr/local/bin/bh3-builder
RUN chmod 755 /usr/local/bin/bh3-builder

WORKDIR /workspace
ENTRYPOINT ["bh3-builder"]
CMD ["plan", "--target", "apk", "--config", "/config/build.json"]
