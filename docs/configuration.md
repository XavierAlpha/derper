# Configuration reference

Use these settings with [compose.yaml](../compose.yaml) or `docker run`. For initial setup and upgrades, see the [README](../README.md).

## Connect your tailnet

Replace the example IP with your server's public IP. Copy `CertName` from `docker compose logs derper`, then add this configuration to your tailnet policy:

```json
{
  "derpMap": {
    "Regions": {
      "900": {
        "RegionID": 900,
        "RegionCode": "custom",
        "RegionName": "My DERP",
        "Nodes": [
          {
            "Name": "900a",
            "RegionID": 900,
            "HostName": "203.0.113.10",
            "IPv4": "203.0.113.10",
            "DERPPort": 443,
            "STUNPort": 3478,
            "CertName": "sha256-raw:REPLACE_WITH_FINGERPRINT_FROM_LOGS"
          }
        ]
      }
    }
  }
}
```

For IPv6, use an unbracketed IP as `HOSTNAME` and set the node's `IPv6` field. If you change the published ports, update `DERPPort` and `STUNPort` accordingly. See the [Tailscale custom DERP guide](https://tailscale.com/kb/1118/custom-derp-servers) for more options.

## Certificates

- `CERT_MODE=manual`: upstream generates a self-signed certificate if `HOSTNAME` is an IP and the certificate is missing. For a DNS hostname, mount an existing matching certificate as `<hostname>.crt` and `<hostname>.key` in `CERT_DIR`. File names strip characters other than letters, digits, hyphens and dots; for example, `2001:db8::1` uses `2001db81.crt` and `2001db81.key`. Restart after replacing manual certificates.
- `CERT_MODE=letsencrypt`: set a public DNS `HOSTNAME`, publish TCP ports 80 and 443, and persist `CERT_DIR`. `ACME_EMAIL` is optional. For an IP-only server, set `HOSTNAME` to its public IP and `ACME_IP_CERTS=true`; HTTP-01 validation must reach port 80 on that IP. IP certificates are short-lived and renewed automatically.
- `CERT_MODE=gcp`: use a DNS `HOSTNAME` and provide `ACME_EAB_KID`, `ACME_EAB_KEY` and `ACME_EMAIL` for Google Trust Services ACME. IP certificates require `letsencrypt` mode.

The main listener serves TLS when its port is 443 or when `CERT_MODE=manual`. Keep `ADDR=:443` for ACME modes. `HTTP_PORT=-1` disables the auxiliary HTTP listener; IP ACME validation requires it on port 80.


## Client verification

`VERIFY_CLIENTS=true` is the default. Run and sign in to Tailscale on the host, and keep the `/var/run/tailscale` mount in the Compose file. The clients you want to admit must be visible to that host under your tailnet policy. Use a matching Tailscale version on the host and in the container.

For a different socket location, set `SOCKET` to its path inside the container and mount the corresponding host directory. The usual Linux path is `/var/run/tailscale/tailscaled.sock`.

To allow clients without this check, set `VERIFY_CLIENTS=false` and remove the socket mount. `VERIFY_CLIENT_URL` can instead point to your own admission controller.

## Environment variables

These are image defaults. Paths are relative to `/root` unless absolute. An empty `CONFIG_PATH` uses `/var/lib/derper/derper.key` when running as root; set a writable path when using a non-root user.

| Environment variable | derper flag | Image default | Purpose |
| --- | --- | --- | --- |
| `DEV` | `-dev` | `false` | Development mode; overrides the listener to `:3340`. |
| `VERSION_FLAG` | `-version` | `false` | Print version and exit. |
| `ADDR` | `-a` | `:443` | Main HTTP/HTTPS address; also determines the bind IP for HTTP and STUN. |
| `HTTP_PORT` | `-http-port` | `80` | Auxiliary HTTP port; `-1` disables it. |
| `STUN_PORT` | `-stun-port` | `3478` | UDP STUN port. |
| `CONFIG_PATH` | `-c` | `""` | Server identity configuration file. |
| `CERT_MODE` | `-certmode` | `manual` | `manual`, `letsencrypt` or `gcp`. |
| `CERT_DIR` | `-certdir` | `derper-certs` | Certificate files/cache, relative to `/root` unless absolute. |
| `HOSTNAME` | `-hostname` | `127.0.0.1` | Server IP address or DNS name for the certificate. |
| `ACME_EAB_KID` | `-acme-eab-kid` | `""` | External Account Binding key ID; required for `gcp`. |
| `ACME_EAB_KEY` | `-acme-eab-key` | `""` | Base64-encoded EAB HMAC key; required for `gcp`. |
| `ACME_EAB_ROLLOVER` | `-acme-eab-rollover` | `""` | **Nightly only**: opt into EAB account key rollover. Empty omits the flag; upstream default is `false`. |
| `ACME_EMAIL` | `-acme-email` | `""` | ACME contact email; required for `gcp`. |
| `ACME_IP_CERTS` | `-acme-ip-certs` | `false` | Obtain Let's Encrypt certificates for public IP addresses. |
| `RUN_STUN` | `-stun` | `true` | Enable STUN. |
| `RUN_DERP` | `-derp` | `true` | Enable the DERP relay. |
| `FLAGHOME` | `-home` | `""` | Default homepage, `blank`, or a redirect URL. |
| `MESH_PSKFILE` | `-mesh-psk-file` | `""` | Mesh key file: 64 lowercase hexadecimal characters, with surrounding whitespace trimmed. |
| `MESH_WITH` | `-mesh-with` | `""` | Comma-separated mesh peers; `hostname/dial-hostname` is supported. |
| `SECRETS_URL` | `-secrets-url` | `""` | SETEC server URL for the mesh key. |
| `SECRETS_PREFIX` | `-secrets-path-prefix` | `prod/derp` | SETEC mesh secret path prefix. |
| `SECRETS_CACHEDIR` | `-secrets-cache-dir` | `derper-secrets` | SETEC cache directory; required when using SETEC. |
| `BOOTSTRAP_DNS` | `-bootstrap-dns-names` | `""` | Comma-separated names from Tailscale's own fallback DNS allowlist. Arbitrary domains are rejected upstream. |
| `VERIFY_CLIENTS` | `-verify-clients` | `true` | Verify clients using a local tailscaled. |
| `VERIFY_CLIENT_URL` | `-verify-client-url` | `""` | Admission controller URL for client verification. |
| `VERIFY_FAIL_OPEN` | `-verify-client-url-fail-open` | `true` | Admit clients if the admission controller cannot be reached. |
| `DISALLOW_APP_NAMES` | `-disallow-app-names` | `""` | Comma-separated advertised application names to reject; trusted mesh peers are exempt. |
| `SOCKET` | `-socket` | `""` | Alternate tailscaled socket path for client verification. |
| `ACCEPT_CONNECTION_LIMIT` | `-accept-connection-limit` | `+Inf` | Rate limit for accepting connections. |
| `ACCEPT_CONNECTION_BURST` | `-accept-connection-burst` | `9223372036854775807` | Connection acceptance burst limit on amd64/arm64. |
| `RATE_CONFIG` | `-rate-config` | `""` | Experimental JSON rate configuration; reload with SIGHUP. |
| `TCP_KEEPALIVE_TIME` | `-tcp-keepalive-time` | `10m0s` | TCP keepalive interval. |
| `TCP_USER_TIMEOUT` | `-tcp-user-timeout` | `15s` | TCP user timeout. |
| `TCP_WRITE_TIMEOUT` | `-tcp-write-timeout` | `2s` | Client TCP write timeout; `0` disables it. Does not apply to mesh connections. |
| `TCP_SAVE_SYN` | `-tcp-save-syn` | `false` | Linux TCP_SAVE_SYN support for client MSS metrics. |
| `ACE` | `-ace` | `false` | Experimental embedded ACE server; upstream still marks it undocumented. |

Set variables under `environment` in Compose or pass them with `docker run -e NAME=value`. Additional command-line flags override the corresponding environment values. Disable boolean flags with `-flag=false`.

```sh
docker run --rm camllia/derper:latest -help
docker run --rm camllia/derper:latest -version
```

For production meshing, use `MESH_PSKFILE` or SETEC. `TAILSCALE_DERPER_MESH_KEY` is only read in development mode (`DEV=true`).

For rate limits, mount a JSON file matching the upstream [RateConfig schema](https://github.com/tailscale/tailscale/blob/v1.106.4/derp/derpserver/derpserver.go) and set `RATE_CONFIG` to its container path. Reload it with `docker kill --signal=HUP derper`.

## Run without Compose

```sh
docker run -d --name derper --restart unless-stopped \
  -p 80:80/tcp -p 443:443/tcp -p 3478:3478/udp \
  -e HOSTNAME=203.0.113.10 \
  -e CERT_MODE=manual \
  -v "$(pwd)/derper-certs:/root/derper-certs" \
  -v "$(pwd)/derper-state:/var/lib/derper" \
  -v /var/run/tailscale:/var/run/tailscale \
  camllia/derper:latest
```

Preserve `derper-certs` and `derper-state` when recreating the container.
