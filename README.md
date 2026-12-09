# DERP in Docker

Run your own [Tailscale DERP relay](https://tailscale.com/kb/1118/custom-derp-servers) with Docker. Images support `amd64` and `arm64`:

- Docker Hub: `camllia/derper`
- GitHub Container Registry: `ghcr.io/xavieralpha/derper`

## Quick start

1. Install and sign in to Tailscale on the host. Client verification is enabled by default.
2. Save [compose.yaml](compose.yaml) in a deployment directory and change `HOSTNAME` to your server's public IP.
3. Allow inbound TCP ports **80, 443** and UDP port **3478**, then start the server:

```sh
docker compose up -d
docker compose logs derper
```

The server creates a self-signed certificate for the IP automatically. Copy the `CertName` shown in the logs and [add the server to your tailnet's DERP map](docs/configuration.md#connect-your-tailnet).

Keep the `derper-certs` and `derper-state` directories when recreating or upgrading the container.

## Choose an image

| Tag | Use |
| --- | --- |
| `latest` | Stable releases; recommended for regular use. |
| `nightly` | Development builds from Tailscale `main`. |
| `vX.Y.Z` or a commit tag | Pin a specific published build. |

Both registries offer the same tags. Upstream is checked daily, and images are published when changes affect derper's code, dependencies or build inputs.

## Configure the server

Set options under `environment` in the Compose file:

- **Public IP:** keep `CERT_MODE=manual`; the certificate is generated automatically.
- **Domain with Let's Encrypt:** set `HOSTNAME` to your domain and `CERT_MODE=letsencrypt`. Point DNS to the server and keep ports 80 and 443 reachable.
- **Your own certificate:** use `CERT_MODE=manual` and place `<hostname>.crt` and `<hostname>.key` in `derper-certs`.
- **Without host Tailscale verification:** set `VERIFY_CLIENTS="false"` and remove the `/var/run/tailscale` volume mount.

See the [configuration reference](docs/configuration.md) for all environment variables, certificate options, custom ports and a `docker run` example.

## Upgrade

```sh
docker compose pull
docker compose up -d
docker compose exec derper derper -version
```

If you pinned a version tag, change it in `compose.yaml` before upgrading. After replacing a manual certificate, restart the container; if its fingerprint changed, update `CertName` in your DERP map.

## Troubleshooting

```sh
docker compose logs --tail=100 derper
```

Check the public IP or DNS name, published ports, certificate and host Tailscale login. Use `tailscale netcheck` on a client to check connectivity. More diagnostics are available in the [upstream DERP guide](https://github.com/tailscale/tailscale/tree/main/cmd/derper#diagnostics).
