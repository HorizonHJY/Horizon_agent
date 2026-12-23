# Access-JWT-gated local MCP proxy (read-only)

Use when a local MCP server (for example Hindsight at 127.0.0.1:8888) must be offered to Claude as a custom connector with only a few read-only tools, behind Cloudflare Access and the tunnel from `cloudflare-tunnel-launchd`.

## 1. Proxy shape

- FastMCP exposes only the allowed tool(s); everything else is never registered.
- Wrap the ASGI app from `mcp.http_app(path="/mcp")` in a small ASGI middleware that checks auth before every request, because FastMCP has no built-in header auth.
- Bind `127.0.0.1:<port>` only; the tunnel is the ingress.

## 2. Validate `Cf-Access-Jwt-Assertion`

Use PyJWT + PyJWKClient; the team domain and AUD come from Zero Trust -> Access -> Applications (Overview).

```python
from jwt import PyJWKClient
jwks = PyJWKClient(f"{TEAM}/cdn-cgi/access/certs", cache_keys=True, lifespan=3600)
key = jwks.get_signing_key_from_jwt(token).key
claims = jwt.decode(token, key, algorithms=["RS256"], audience=AUD, issuer=TEAM,
                    options={"require": ["aud", "iss", "exp", "email"]})
if str(claims.get("email", "")).lower() != ALLOWED_EMAIL:
    return None
```

- Reject with HTTP 403 JSON on missing/invalid token; add a `/healthz` route before auth for local checks.
- Confirm the JWKS URL answers 200 (`curl -s -o /dev/null -w '%{http_code}' <TEAM>/cdn-cgi/access/certs`) before debugging tokens.

## 3. Reject write methods at the JSON-RPC layer

Buffer the request body once, parse it, then replay it to the inner app:

- Allow only `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`.
- In `tools/call`, allow only the read-only tool names (`recall`); return 403 for anything else.
- After the check, pass `receive` a replay of the buffered body (a one-shot async function), then call the inner app.

## 4. Limits and logging

- Clamp the result count to the configured maximum, set an httpx timeout, and keep a per-user monotonic-window rate counter (30/min).
- Log one JSONL line per call with timestamp, user, query, count, duration and ok; never log result text.

## 5. launchd + checks

```bash
# plist: ProgramArguments = <venv python> <proxy.py>; RunAtLoad, KeepAlive
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/<label>.plist
curl -s -o /dev/null -w 'healthz %{http_code}\n' http://127.0.0.1:<port>/healthz
curl -s -o /tmp/p -w 'no-jwt %{http_code}\n' -X POST http://127.0.0.1:<port>/mcp \
  -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
```

Expect `healthz 200` and `no-jwt 403`. A token-based (remotely managed) tunnel cannot add ingress locally: the owner adds the Public Hostname `<sub>.<domain> -> http://localhost:<port>` in Zero Trust -> Networks -> Tunnels; DNS is created by Cloudflare. Re-check DNS with `dig +short <sub>.<domain>` before an external test.

## 6. Claude custom connector: OAuth through Cloudflare Access

Claude custom connectors authenticate with OAuth 2.1 and first fetch
`/.well-known/oauth-protected-resource` and `/.well-known/oauth-authorization-server`.
A plain self-hosted Access application (email one-time PIN) answers those paths
with 302 to the Access login page, so Claude ends with "Couldn't connect" and an
`ofid_...` reference while the proxy logs show no authenticated request. Probe the
discovery paths before touching the proxy:

```bash
for p in /.well-known/oauth-protected-resource /.well-known/oauth-authorization-server /mcp; do
  curl -s -o /dev/null -w "$p %{http_code} %{redirect_url}\n" "https://<sub>.<domain>$p"
done
```

A 302 to the team domain on the well-known paths means OAuth is off. The fix is a
dashboard toggle, not code: Zero Trust -> Access -> Applications -> the
`<sub>.<domain>` application -> Advanced settings -> turn on Managed OAuth, keep
the email policy unchanged. Access then acts as the OAuth 2.0 authorization server
for non-browser clients and still injects `Cf-Access-Jwt-Assertion` on the origin
request, so the proxy's JWT and tool checks stay as they are. After enabling, reading the server metadata shows the OAuth endpoints, and an
unauthenticated `POST /mcp` returns **401** with
`WWW-Authenticate: Bearer ... resource_metadata="https://<sub>.<domain>/.well-known/cloudflare-access-protected-resource/mcp"`
instead of a 302; that 401 is the correct signal that Managed OAuth is live:

```bash
curl -s https://<sub>.<domain>/.well-known/oauth-authorization-server | python3 -m json.tool
curl -s -o /dev/null -D - -X POST "https://<sub>.<domain>/mcp" \
  -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
```

Then add the client's redirect URI. In the same application's **Additional
settings -> OAuth -> Allowed redirect URIs**, add the exact callback Claude
uses: `https://claude.ai/api/mcp/auth_callback`. Without it, dynamic client
registration fails with `400 invalid_redirect_uri` ("redirect_uri is not
allowed by the account configuration") even though Managed OAuth is on; the
`Allow localhost clients` / `Allow loopback clients` toggles only cover local
clients. Matching is exact: a trailing slash returns the same 400. Save, wait
about 15 seconds for propagation, and prove registration from the terminal
before asking the owner to retry Connect:

```bash
REG=$(curl -s https://<sub>.<domain>/.well-known/oauth-authorization-server | python3 -c 'import json,sys; print(json.load(sys.stdin)["registration_endpoint"])')
curl -s -o /tmp/dcr -w '%{http_code}\n' -X POST "$REG" -H 'Content-Type: application/json' -d '{"client_name":"connector-probe","redirect_uris":["https://claude.ai/api/mcp/auth_callback"],"grant_types":["authorization_code","refresh_token"],"response_types":["code"],"token_endpoint_auth_method":"none"}'
```

A 201 with a `client_id` means the OAuth settings are correct; the owner can
now click Connect, finish the Access login and approve the authorization.
Confirm success in the proxy log by an authenticated `POST /mcp` returning 200
and a `tools/list` that contains only the read-only tools.

Opening `https://<sub>.<domain>/mcp` directly in a browser sends GET without
`Accept: text/event-stream` and returns 406 "Client must accept text/event-stream".
That is normal: MCP Streamable HTTP clients POST with
`Accept: application/json, text/event-stream`, so use MCP Inspector or the
connector, not a browser address bar, to test the endpoint.
