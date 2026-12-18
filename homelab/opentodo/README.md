# OpenTodo (Docker / Dockhand)

Single-container OpenTodo stack with SQLite, attachments, and application state
persisted in a Docker named volume. The image defaults to the mutable `stable`
tag, which follows the latest released version. Override `OPENTODO_IMAGE_TAG`
with a specific version for reproducible deployments, or `latest` to follow
unreleased main-branch builds.

## Dockhand setup

1. Create a Git-backed stack named `opentodo` from this repository, using
   `homelab/opentodo/compose.yaml`.
2. Dockhand reads the Git-tracked `.env` alongside Compose as non-secret defaults.
   Override values in Dockhand's stack variables; its Git-stack overrides take
   precedence over the repository `.env`. `.env.example` mirrors the defaults.
   Never put actual secrets in the checked-in `.env`; use Dockhand's variables
   and bound 1Password provider instead.
3. Confirm Traefik and this stack use the same Docker environment, with the
   existing external network `traefik`. Traefik must have its Docker provider
   enabled and the `compression@file` and `security-headers@file` middleware.
4. Point LAN DNS for `opentodo.socko.us` at your existing ingress. This stack
   follows the other stacks' `web` entrypoint and shared middleware; it does not
   create Traefik, publish a host port, or provision a certificate. The public
   browser URL is `https://opentodo.socko.us`, so your existing ingress must
   terminate HTTPS upstream of `web` and preserve the forwarded host/protocol.
   If your ingress terminates TLS directly on a different Traefik entrypoint,
   adjust the router entrypoint and TLS labels to match that configuration before
   deploying.
5. Deploy and open `https://opentodo.socko.us`. The first visitor creates the owner
   account; no setup token or setup code is required.

Registration is intentionally open for this LAN deployment
(`OPENTODO_ALLOW_SIGNUP=true`). Anyone who can reach the instance can register,
and the first visitor can claim a fresh instance. This stack does not itself
enforce LAN-only access: keep the host out of public ingress and limit access
with your existing network/firewall configuration. Local accounts are enabled;
SMTP and OIDC are left unconfigured.

Changing `OPENTODO_HOSTNAME` updates both the Traefik host rule and OpenTodo's
HTTPS base URL. Use a dedicated hostname, not a URL path prefix. OpenTodo uses
this URL for origin checks, secure cookies, passkeys, and generated links.

## 1Password secrets through Dockhand

The initial configuration needs no deployment secrets: owner credentials are
created in OpenTodo, not injected from Compose. Do not add a setup token for this
deployment.

For future SMTP, OIDC, or other secrets:

1. Configure and test Dockhand's **1Password** external secret provider in its
   Secrets management settings, with access limited to the required vault.
   Keep the provider credential in Dockhand, never in this repository or the
   OpenTodo container.
2. Bind that provider to the OpenTodo stack.
3. Add stack variables whose values are 1Password references, for example
   `OPENTODO_SMTP_PASSWORD=op://YOUR_VAULT/OpenTodo/smtp_password`. Use the actual
   reference copied from your 1Password item. Mark the variable as secret to
   mask/store the reference appropriately in Dockhand.
4. Add explicit Compose environment mappings for the settings you enable.
   Dockhand resolves stack references before Compose interpolation; it does not
   automatically pass stack variables into the container.

For example, when enabling SMTP later, add these mappings under the service's
`environment` block and configure the matching stack variables:

```yaml
OPENTODO_SMTP_HOST: ${OPENTODO_SMTP_HOST:?Set SMTP host and port}
OPENTODO_SMTP_FROM: ${OPENTODO_SMTP_FROM:?Set sender address}
OPENTODO_SMTP_USER: ${OPENTODO_SMTP_USER:-}
OPENTODO_SMTP_PASSWORD: ${OPENTODO_SMTP_PASSWORD:?Resolve SMTP password through Dockhand}
```

Put `op://...` references in **Dockhand stack variables**, not directly in Compose.
Marking a literal as secret only changes its storage; a reference plus the bound
provider is what triggers lookup. Redeploy through Dockhand after changing a
secret. Do not recreate a secret-dependent stack with plain Compose outside
Dockhand, and do not print resolved Compose output or container environments.
Injected environment secrets remain visible to administrators with Docker access.

## Operations

- In Dockhand, check the service's health and logs. The image's native
  `/opentodo healthcheck` probes the application; `/healthz` is available through
  the normal hostname for an uptime monitor.
- Enable scheduled backups in OpenTodo's server settings and keep a copy off the
  Docker host. The named volume is persistence, not a backup. Test a restore
  before relying on it.
- Before upgrading, take a backup and read the upstream release notes. Pull and
  redeploy in Dockhand to fetch a newer image for `stable`; restarting alone does
  not update it. You can also change `OPENTODO_IMAGE_TAG`. Database migrations run
  at startup; reverting an image tag is not a database rollback.
- Preserve the stack/project name so the same `opentodo_data` volume is reused.
  Do not remove volumes when redeploying or use `docker compose down -v`.
- Do not add buffering middleware to the live-update stream or rewrite the app's
  HTML/JavaScript at ingress. Preserve WebDAV methods if you enable CalDAV later.

For local Compose deployment without secrets, from this folder:

```bash
docker compose config --quiet
docker compose up -d
docker compose ps
```

The existing Traefik network, DNS, middleware, and upstream HTTPS are still
required; this is not a standalone ingress deployment.

## References

- [OpenTodo self-hosting handbook](https://open-todo.app/docs/self-hosting/README/)
- [Docker and reverse-proxy guidance](https://open-todo.app/docs/self-hosting/docker/)
- [OpenTodo configuration](https://open-todo.app/docs/self-hosting/configuration/)
- [Dockhand external secrets](https://dockhand.pro/manual/#external-secrets)
