# Docker 构建器

此目录提供 Linux x86_64 的离线构建器镜像。镜像只包含 Python、JDK、Gradle、Android SDK、Zig、FFmpeg、vgmstream 和构建依赖；原始客户端、补充资源、签名密钥与构建输出均在运行时挂载，不进入镜像。

## 准备

在仓库根目录准备以下目录和文件：

```text
inputs/
  client-1.9.apk
  client-2.4.apk
  resources-7x/StreamingAssets/{Audio,Video}/
  BH2017-LOCRENASCI-Supplements-v<版本>.zip
work/
dist/
cache/docker/
keys/
  builder.jks
```

`inputs/`、`work/`、`dist/`、`cache/` 和 `keys/` 不进入 Docker 镜像或 Git。

复制配置并按实际补充包版本修改：

```console
cp docker/config.example.json docker/config.local.json
export BH3_KEYSTORE_PASSWORD='your-store-password'
export BH3_KEY_PASSWORD='your-key-password'
export BH3_CONFIG=./config.local.json
mkdir -p work dist cache/docker
```

如果宿主用户不是 UID/GID 1000，同时设置：

```console
export BH3_UID="$(id -u)"
export BH3_GID="$(id -g)"
```

## 构建

```console
docker compose -f docker/compose.yaml build
docker compose -f docker/compose.yaml run --rm builder plan --target apk --config /config/build.json
docker compose -f docker/compose.yaml run --rm builder build --target apk --config /config/build.json
```

首次构建时配置中的 `gradle_offline` 为 `false`，用于填充 `cache/docker` 中的 Gradle 与 Chaquopy 缓存。首次完整构建成功后，将 `gradle_offline` 改为 `true`，后续构建不再依赖网络。

输出位于宿主 `work/`。使用同一 APK 签名密钥可覆盖升级；不要删除或公开 `keys/`。

## 检查

运行与 Linux 宿主工具解析、配置和打包边界相关的单元测试：

```console
docker compose -f docker/compose.yaml run --rm \
  --entrypoint /opt/bh3/venv/bin/python \
  -w /workspace/src \
  builder -B -m unittest \
    tests.test_host_tools \
    tests.test_reference_assembly \
    tests.test_packager
```

容器仍只生成 Android APK。Windows、Linux 原生客户端或 HarmonyOS NEXT 需要另行移植，不能由当前 Android APK 构建器直接替代。
