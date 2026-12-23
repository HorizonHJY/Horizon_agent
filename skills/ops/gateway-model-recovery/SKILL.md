---
name: gateway-model-recovery
description: Use when every model call fails or a provider returns 401 and the openclaw tool cannot run. Repairs the model chain in openclaw.json.
---

# Gateway model recovery

A dead primary plus a dead fallback makes every inbound message fail silently. The `openclaw` tool cannot rescue this: it needs working inference, so it answers "OpenClaw requires working inference". Repair the config file instead.

## Diagnose

1. Call `session_status` for the current session. Read the reported model, auth profile, and fallbacks. If it is missing from this session's tool catalog, start from step 2.
2. Read `~/.openclaw/openclaw.json`. Under `agents.defaults.model`, capture `primary` and `fallbacks`. Under `auth.profiles`, list the providers present.
3. Treat the chain as broken when every listed model's provider is failing. A configured profile is not a working credential: an `openai` profile can exist and still return 401. Trust the provider error text over the profile list. When the error names an API key (`Incorrect API key provided`), run `openclaw models auth list --agent <id>`: a provider can hold both an `api_key` and an `oauth` profile, and a dead api_key profile returns 401 even when a valid oauth subscription profile exists. Remove the dead key profile with `openclaw models auth logout <provider>:default --agent <id> --yes`; setting the auth order alone can still leave the runtime on the dead key. Keep the oauth profile, select a model the subscription serves (for Codex, `openai/gpt-6-astra`), and prove it with a one-line subagent task.
4. Ignore a working session model as proof of health. A session-level `/model` change masks the fault for one session; new sessions and other channels still fail.

## Repair

5. Back up before writing: `cp ~/.openclaw/openclaw.json ~/.openclaw/openclaw.json.bak-models-$(date +%Y%m%d-%H%M%S)`.
6. Set `agents.defaults.model.primary` to a model whose provider has a credential that actually answers.
7. Replace `fallbacks` with a model from that same working provider. Never leave a dead provider in the chain: one dead fallback doubles every failure and hides which provider broke.
8. Keep the broken provider's entries in `agents.defaults.models` and in `modelPolicy`. Re-authentication restores them with no second edit.
9. Change nothing else. Leave `channels`, `plugins`, `skills`, and `mcp` untouched. Keep existing indentation when rewriting so the diff stays readable.
10. Parse the file once to prove valid JSON before moving on.

## Verify

11. Call `session_status` again. Confirm the reported model, auth profile, and fallback list match the new config. The change applies without a gateway restart.
12. Report to the owner: which provider failed and why, the new primary and fallback, the backup path, and the credential step only they can perform (see below).

## Restoring a provider login

13. Verify a claimed login on the machine that runs the gateway, not the owner's laptop. Run `claude auth status` and require `loggedIn: true`, then probe inference with `claude -p "Reply with exactly: OK"`. Tokens live in the local keychain: an empty `accessToken` and `expiresAt: 0` in the `Claude Code-credentials` entry means the login never landed here, whatever the owner reported.
14. Do not drive `claude auth login` yourself. It opens a browser and waits for a pasted code, reports `stdinWritable: false`, and redacts the URL it prints. Offer the two paths that work: the owner logs in on the gateway host over SSH or screen sharing, or runs `claude setup-token` there (needs a Claude subscription) and sends the token.
15. After the credential lands, repeat step 11, then offer to switch the primary back. Keep the working provider as fallback.
16. A passing `claude auth status` and a `claude -p` probe do not by themselves make `anthropic/claude-opus-4-7` switchable through OpenClaw. The `claude-cli` agent-runtime plugin must be installed and enabled, which needs a gateway restart. Symptom: `session_status(model='anthropic/claude-opus-4-7')` returns "A runtime is not available" even though the CLI answers. Keep the working provider as primary until that runtime is enabled; do not promise the Opus switch is back on credential alone.

17. Prove a model switch actually took effect with a real turn, not with `session_status` alone. Run `openclaw agent exec --model <provider/model> --json "Reply with exactly: OK"` and read the `provider` and `model` fields from the JSON envelope; they name what actually executed. `session_status` returning `changedModel: true` does not prove the switch — a `live switch pending` or `Endpoint: unknown` line means the runtime has not taken over yet.

## Model missing despite an active subscription

- Treat the vendor's product UI and the gateway's model catalog as different lists. A subscription page can show a model the CLI/provider catalog does not expose, and no spawn can call an id that is absent.
- Read `openclaw models list` and `openclaw models status` before promising a model. Run `openclaw models refresh` to re-fetch the hosted catalog, and again after upgrading the vendor CLI; if the id is still absent, this credential does not expose it.
- There is no `openclaw models test` command. Probe an id that is already in the catalog by running a one-line turn with `openclaw agent exec --model <id> --json "Reply with exactly: OK"` and reading the provider/model fields.
- A logged-in provider is not a usable provider. `openclaw models status` prints `Unavailable auth profiles` with `cooldown (Nh)` when the account is rate-limited; re-login does not clear a usage cooldown, so wait it out or switch provider. Do not report "auth broken" from the login state alone.

## Rules

- Do not retry the `openclaw` tool after "requires working inference". It fails identically until the config is fixed; retrying burns a turn.
- When the `openclaw` tool refuses a config change with "The verified inference route changed or could not be reverified", inference is healthy and only that delegation path is blocked: make the same edit with `openclaw config patch --file <patch> --dry-run`, apply it without `--dry-run`, then read it back with `openclaw config get <path>`. Keep the file rewrite above for the case where `session_status` also reports a dead model.
- On this host, `deepseek/deepseek-v4-flash` with `deepseek/deepseek-v4-pro` as fallback is the verified working pair while the `deepseek:default` key is valid.
- After upgrading OpenClaw or Node, the running gateway still caches the old Node path: `exec` fails with `spawn /opt/homebrew/Cellar/node/<old>/bin/node ENOENT` until the gateway restarts and re-resolves. Treat an ENOENT on the code-mode bridge as a restart-needed signal, not a broken install.
- State the outage window. Silent multi-day failure is the expensive part, and the owner needs to know which messages were never answered.
- `image_generate` defaults to OpenAI (gpt-image-1.5), not the session model. A broken OpenAI key fails image generation with a 401 even while chat runs on DeepSeek — do not assume a working chat model means images work.

