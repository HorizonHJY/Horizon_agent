---
name: connect-mcp-server
description: Use when asked to connect a third-party MCP server to OpenClaw: add it over stdio or HTTP, probe it, and confirm its tools load.
---

# Connect an MCP server to OpenClaw

Use when the owner names a third-party MCP server (an npm package, a Python module, a hosted URL) and wants its tools usable from chat.

1. Pick the transport from the server's own docs. A local package is stdio (`npx -y <pkg> mcp`, `python -m <module>`); a hosted endpoint is Streamable HTTP, preferred over SSE. Getting this wrong is the usual reason a definition saves but never lists tools.

2. Add it with the CLI, which checks the server before saving:

```bash
openclaw mcp add <name> --command npx --arg -y --arg prompts.chat --arg mcp
openclaw mcp add <name> --url https://host/mcp --transport streamable-http --include 'search,read_*'
```

Name the server after the service (`prompts-chat`, `docs`), not the package; re-adding the same name replaces that entry.

3. Prove reachability. A saved definition proves nothing about the server answering:

```bash
openclaw mcp doctor <name> --probe
openclaw mcp list
```

Require the probe to report the server's capabilities or `ok`, not just an entry in `mcp list`.

4. Write config directly only for bulk edits, extra fields, or a flag the CLI lacks. Read the current entries first so they survive, then dry-run the patch:

```bash
openclaw config get mcp.servers
openclaw config patch --file /tmp/mcp.patch.json5 --dry-run
openclaw config patch --file /tmp/mcp.patch.json5   # applies without a gateway restart
```

The stdio entry holds `command`, `args` and `cwd`; the HTTP entry holds `url` and `transport: "streamable-http"`. Set `enabled: false` to keep a definition without connecting it.

5. For a Python server, set `command` to the interpreter that actually has the module (the absolute path inside its venv) and set `cwd` to the project root; a bare `python` resolves to a different installation and the server exits at handshake.

5b. For a server you host on this machine, install it in its own venv and run it as a launchd user agent (`~/Library/LaunchAgents/<label>.plist` with the absolute binary path, `RunAtLoad` and `KeepAlive`) before adding its URL. A server started with `nohup ... &` inside a tool call dies with that call, and the probe then fails as if the MCP config were wrong. Confirm the service's `/health` first, then connect and probe.

6. Treat tool availability as next-turn, not now: the catalog is discovered per run, so report the server as connected only after the probe passes, and expect its tools in the following turn.

7. Never write a key into the patch file. Use the server's own login (`openclaw mcp login <name>`) for OAuth HTTP servers, or store the value through the secret mechanism and reference it from config.

## When the tools never appear

Run `openclaw mcp probe <name> --verbose` and read the tool filter (`--include`/`toolFilter`) before changing anything else. A probe that answers while the chat sees no tools means the filter or the session's tool policy is hiding them, not that the connection failed.
