# syntax=docker/dockerfile:1
ARG GO_VERSION=1.27.5
ARG ALPINE_VERSION=3.25.0

FROM --platform=$BUILDPLATFORM golang:${GO_VERSION}-alpine3.25 AS builder
ARG TARGETOS
ARG TARGETARCH
WORKDIR /src
RUN apk add --no-cache git
# Keep Git metadata available for upstream version stamping.
COPY .git /src/.git
COPY third_party/tailscale /src/third_party/tailscale
WORKDIR /src/third_party/tailscale
RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 GOOS=$TARGETOS GOARCH=$TARGETARCH TAGS=ts_cmd_derper \
    ./build_dist.sh --strip -buildvcs=true -o /out/derper ./cmd/derper

FROM alpine:${ALPINE_VERSION}
LABEL org.opencontainers.image.authors="Camellia Corp." \
      org.opencontainers.image.source="https://github.com/XavierAlpha/derper"
WORKDIR /root
ENV DEV=false \
    VERSION_FLAG=false \
    ADDR=":443" \
    HTTP_PORT=80 \
    STUN_PORT=3478 \
    CONFIG_PATH="" \
    CERT_MODE="manual" \
    CERT_DIR="derper-certs" \
    HOSTNAME="127.0.0.1" \
    ACME_EAB_KID="" \
    ACME_EAB_ROLLOVER="" \
    ACME_EMAIL="" \
    ACME_IP_CERTS=false \
    RUN_STUN=true \
    RUN_DERP=true \
    FLAGHOME="" \
    MESH_PSKFILE="" \
    MESH_WITH="" \
    SECRETS_URL="" \
    SECRETS_PREFIX="prod/derp" \
    SECRETS_CACHEDIR="derper-secrets" \
    BOOTSTRAP_DNS="" \
    VERIFY_CLIENTS=true \
    VERIFY_CLIENT_URL="" \
    VERIFY_FAIL_OPEN=true \
    DISALLOW_APP_NAMES="" \
    SOCKET="" \
    ACCEPT_CONNECTION_LIMIT="+Inf" \
    ACCEPT_CONNECTION_BURST=9223372036854775807 \
    RATE_CONFIG="" \
    TCP_KEEPALIVE_TIME="10m0s" \
    TCP_USER_TIMEOUT="15s" \
    TCP_WRITE_TIMEOUT="2s" \
    TCP_SAVE_SYN=false \
    ACE=false
# Alpine 3.25 already includes the Mozilla CA certificate bundle.
COPY --from=builder /out/derper /usr/local/bin/derper
COPY --chmod=755 entrypoint.sh /entrypoint.sh
EXPOSE 80/tcp 443/tcp 3478/udp
ENTRYPOINT ["/entrypoint.sh"]
CMD ["derper"]
