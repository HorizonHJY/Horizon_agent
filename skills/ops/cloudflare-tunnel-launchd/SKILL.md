---
name: cloudflare-tunnel-launchd
description: Use when exposing a local service through an existing Cloudflare Tunnel on macOS: token-file launchd service, connected check, public hostname.
---

# Cloudflare Tunnel as a macOS launchd service

Use when the tunnel already exists in the Cloudflare dashboard and its token sits in a file, and a localhost service must be reachable at a public hostname without opening router ports.

1. Confirm the token file exists and is private. Never print its contents and never pass it as `--token` (the value shows in `ps`); always use `--token-file`:

```bash
ls -l ~/.cloudflared/token    # expect -rw-------
cloudflared tunnel run --help | grep token-file
brew install cloudflared      # if missing
```

2. Write `~/Library/LaunchAgents/<label>.plist` (for example `com.horizon.cloudflared-<name>`) with `ProgramArguments` = `/opt/homebrew/bin/cloudflared`, `tunnel`, `run`, `--token-file`, `/Users/<user>/.cloudflared/token`; `RunAtLoad` true, `KeepAlive` true, and `StandardOutPath`/`StandardErrorPath` both `~/.cloudflared/<name>.log`. Do not put the token itself in the plist or command.

3. Load and check it in one go:

```bash
launchctl bootout gui/$(id -u)/<label> 2>/dev/null
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/<label>.plist
launchctl print gui/$(id -u)/<label> | grep -E "state =|pid ="
tail -5 ~/.cloudflared/<name>.log | grep "Registered tunnel connection"
```

The tunnel is connected only when `state = running` and at least one `Registered tunnel connection` line appears; expect several (one per edge).

4. Routing is configured in the Cloudflare dashboard, not locally: a tunnel started with `--token-file` is dashboard-managed, so there is no local `config.yml` to edit and the `cloudflared` CLI cannot add hostnames (that needs `cert.pem`). Check first whether you can act on Cloudflare yourself: `ls ~/.cloudflared` showing only `token` plus an empty cookie query `sqlite3 "file:$HOME/Library/Application Support/Google/Chrome/Profile 1/Cookies?mode=ro" "select host_key from cookies where host_key like '%cloudflare%'"` means no API token or dashboard session; hand the owner the exact two dashboard steps below and stop instead of claiming the hostname was added.

5. For a private service, create the Access application before the public hostname so the name is never reachable without the gate: Zero Trust → Access → Applications → Add a self-hosted application for `<sub>.<domain>`, an Allow policy whose only Include is the owner's email, One-time PIN, and the session duration the owner asked for. Then add the Public Hostname `<sub>.<domain>` → `http://localhost:<port>` in the tunnel; the local service must listen on `127.0.0.1:<port>` first. Leave sibling hostname and policy entries untouched so an existing service on the same tunnel keeps working.

6. Verify from outside, in this order. First confirm the tunnel actually received the dashboard route: `grep "Updated to new configuration" ~/.cloudflared/<name>.log | tail -1` must show `config=` JSON containing `<sub>.<domain>` with service `http://127.0.0.1:<port>` and a higher `version=` than before; if the hostname is absent from the latest config line, the dashboard edit did not reach this tunnel, so stop and tell the owner which route is missing.

   Then check DNS from a public resolver, because the local macOS resolver keeps the earlier NXDOMAIN cached (dscacheutil/mDNSResponder flush needs sudo): `dig @1.1.1.1 +short <sub>.<domain>` and `dig @8.8.8.8 +short <sub>.<domain>` must return Cloudflare proxy IPs; an empty local `dig +short` alone does not mean the record is missing. `dig <sub>.<domain> +noall +comments +authority` prints `status: NXDOMAIN` when it truly is missing — a Public Hostname save in the dashboard normally creates the proxied record; if it is missing, ask the owner to re-save the Public Hostname or add the proxied record.

   When the owner's browser still shows `DNS_PROBE_FINISHED_NXDOMAIN` after the record answers at 1.1.1.1, their device or router is holding the earlier negative answer (Cloudflare's zone SOA minimum is often 1800 s). Tell them to run `ipconfig /flushdns` on Windows, clear `chrome://net-internals/#dns`, or open the hostname on mobile data; do not conclude the tunnel route is missing from that browser error alone.

   Then check the gate: `curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" https://<sub>.<domain>/` must print `302 https://<team>.cloudflareaccess.com/cdn-cgi/access/login/<sub>.<domain>?...`, never 200 — if 200 appears, say so immediately. When local DNS is still stale, run the same curl with `--resolve <sub>.<domain>:443:<ip>` to test the gate without waiting for the cache.

   Signed in, the login page appears and the service loads after the code; then re-check that any pre-existing hostname on the same tunnel still answers as before — an Access/OAuth-protected MCP host baseline is `401` with `www-authenticate: Bearer realm="OAuth"` (not 302), so compare against its earlier response rather than expecting 302. Read cloudflared log errors by timestamp: lines such as `tls: first record does not look like a TLS handshake` or 502 from an earlier wrong service URL remain in the log after the fix and are not current failures.

## Rules

- Never echo the token, put it in argv or plist, or write it to logs or chat; logs from `cloudflared` contain connection info only.
- Bind the local service to `127.0.0.1`; the tunnel is the only ingress. For an MCP endpoint, add Access/OAuth before exposing and validate the `Cf-Access-Jwt-Assertion` (signature, aud, email) in the service or refuse to start; `references/access-jwt-mcp-proxy.md` has the working FastMCP + ASGI JWT proxy recipe and the 403 check.
- Reboot safety lives in `RunAtLoad` + `KeepAlive`; after editing the plist, `bootout` then `bootstrap` and re-check the log.