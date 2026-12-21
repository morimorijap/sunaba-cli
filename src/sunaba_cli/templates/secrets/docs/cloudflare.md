# Cloudflare

## Where secrets live

- **Workers secrets**: encrypted per Worker. Set one with
  `wrangler secret put <KEY>`, which deploys a new version
  immediately, or with `wrangler versions secret put <KEY>`. To upload
  several with a deploy, pass `--secrets-file` to `cf deploy` or
  `wrangler deploy`. Neither the dashboard nor Wrangler shows a value
  once it is stored.
- **Secrets Store** (open beta): account-level secrets shared across
  Workers and AI Gateway. Manage them with `cf secrets-store …` or the
  dashboard, and bind one with `secrets_store_secrets` in
  `wrangler.jsonc`, or `bindings.secretsStoreSecret()` in
  `cloudflare.config.ts`. A Worker reads it with
  `await env.MY_SECRET.get()`. Local development cannot read
  production values.
- **`vars` are not secrets.** `vars` in `wrangler.jsonc` /
  `wrangler.toml` / `cloudflare.config.ts` are plain text and committed
  with the config. A Worker cannot have a var and a secret with the same
  name.

## Local dev

- **Worker secrets:** put them in `.dev.vars` or `.env`, next to the
  Worker's config file. Use one or the other, not both.
  - Per environment: `.dev.vars.<env>`, or `.env.<env>` and
    `.env.<env>.local`.
  - `sunaba`'s `.gitignore` baseline ignores `.env.*`, `.dev.vars` and
    `.dev.vars.*`. Commit only `.dev.vars.example` / `.env.example`,
    with placeholder values.
- **`cf` itself**, inside the devcontainer (`--stack cloudflare`), signs
  in one of two ways:
  - `cf auth login --no-browser` prints a URL and a code; approve
    them in a browser on the host. The container has no OS keyring, so
    `cf` stores the OAuth credentials in plain text in
    `~/.config/cloudflare`, a Docker volume that survives rebuilds.
  - Or export `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` on the
    host; the stack passes them into the container. The token takes
    priority over every saved profile.
- **`cf` also reads those variables from `.env`** in the current
  directory. That file must stay untracked.
- **`cf` does not reuse a Wrangler login**, and vice versa. Each CLI
  signs in separately.

## API tokens

- **Never use the Global API Key.** It has full access to your account,
  and `cf` does not accept it. Create a scoped **API token**.
- **CI:** use an **account API token**, and a **user API token** only
  for ad hoc scripting. Grant only the permissions the job needs, set an
  expiry, and restrict client IPs where you can. Store
  `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` as CI secrets.
- **Shown once:** Cloudflare displays a new token only once. Put it
  straight into the secret store, not into a file in the repository.

## Leak detection

- **Prefixes:** tokens created or rolled since 2026 carry a prefix:
  - `cfk_`: Global API Key
  - `cfut_`: user API token
  - `cfat_`: account API token
  - `cfoat_`: Wrangler OAuth token
- **Older tokens:** unprefixed tokens still work, and Cloudflare scans
  for them too.
- **gitleaks:** `--stack secrets` adds a `cloudflare-scannable-token`
  rule to `.gitleaks.toml`. gitleaks' default rules only catch the older
  formats, and only next to the word "cloudflare".
- **GitHub secret scanning:** Cloudflare is a partner.
  - Public repository: Cloudflare revokes a leaked token and emails you.
  - Private repository: you only get an alert, so roll the token
    yourself.

## One-line agent rule

> "Never put Cloudflare credentials in `vars`, config files or tracked
> `.env` / `.dev.vars` files, and never use the Global API Key. Use
> `wrangler secret put` or Secrets Store, and a scoped API token."
