#!/bin/sh
set -eu

if [ "$#" -eq 0 ]; then
    set -- derper
fi
case "$1" in
    -*) set -- derper "$@" ;;
esac

# Keep shell/debug commands available without certificate setup or flag expansion.
case "$1" in
    derper|/usr/local/bin/derper) shift ;;
    *) exec "$@" ;;
esac

# Only nightly currently exposes this optional flag.
if [ -n "$ACME_EAB_ROLLOVER" ]; then
    set -- "-acme-eab-rollover=$ACME_EAB_ROLLOVER" "$@"
fi

# Each environment value is exactly one argument. Explicit command-line flags
# come last so they override the environment, including boolean false values.
# HOSTNAME is explicitly provided by the image's ENV.
# shellcheck disable=SC3028
set -- derper \
    "-a=$ADDR" \
    "-accept-connection-limit=$ACCEPT_CONNECTION_LIMIT" \
    "-accept-connection-burst=$ACCEPT_CONNECTION_BURST" \
    "-acme-eab-kid=$ACME_EAB_KID" \
    "-acme-eab-key=${ACME_EAB_KEY:-}" \
    "-acme-email=$ACME_EMAIL" \
    "-acme-ip-certs=$ACME_IP_CERTS" \
    "-bootstrap-dns-names=$BOOTSTRAP_DNS" \
    "-c=$CONFIG_PATH" \
    "-certdir=$CERT_DIR" \
    "-certmode=$CERT_MODE" \
    "-derp=$RUN_DERP" \
    "-dev=$DEV" \
    "-disallow-app-names=$DISALLOW_APP_NAMES" \
    "-home=$FLAGHOME" \
    "-hostname=$HOSTNAME" \
    "-http-port=$HTTP_PORT" \
    "-mesh-psk-file=$MESH_PSKFILE" \
    "-mesh-with=$MESH_WITH" \
    "-rate-config=$RATE_CONFIG" \
    "-secrets-cache-dir=$SECRETS_CACHEDIR" \
    "-secrets-path-prefix=$SECRETS_PREFIX" \
    "-secrets-url=$SECRETS_URL" \
    "-socket=$SOCKET" \
    "-stun=$RUN_STUN" \
    "-stun-port=$STUN_PORT" \
    "-tcp-keepalive-time=$TCP_KEEPALIVE_TIME" \
    "-tcp-user-timeout=$TCP_USER_TIMEOUT" \
    "-tcp-write-timeout=$TCP_WRITE_TIMEOUT" \
    "-tcp-save-syn=$TCP_SAVE_SYN" \
    "-verify-client-url=$VERIFY_CLIENT_URL" \
    "-verify-client-url-fail-open=$VERIFY_FAIL_OPEN" \
    "-verify-clients=$VERIFY_CLIENTS" \
    "-ace=$ACE" \
    "-version=$VERSION_FLAG" \
    "$@"

exec "$@"
