---
name: whatsapp-login-rate-limit
description: Use on WhatsApp 428/Connection Failure or a relinked account stuck stopped: inspect, no retry loops, cooldown, restart to reload, rescan on pairing failure.
---

# WhatsApp login after status 428

A 428 drop on WhatsApp Web is the server telling the client to re-pair. If retries happen too fast, WhatsApp responds with 405 and extends a short rate-limit on the device/IP. Repeated `whatsapp_login start` calls during that window stay as Connection Failure and lengthen the penalty.

## Procedure

1. Inspect, do not retry. Open the gateway log and confirm the pattern before touching anything:

   ```
   tail -n 500 ~/Library/Logs/openclaw/gateway.log | grep -iE "whatsapp|428|405|Connection Failure"
   ```

   If you see several `Web connection closed during setup (status 405)` lines after an initial 428, the device is being throttled.

2. Call `whatsapp_login start` at most once to confirm state. If it returns Connection Failure, stop. Do not try `force:true` or clear auth yet — a clean directory does not shorten the penalty.

3. Wait the cooldown. Budget 15–30 minutes from the last 405. Set a `cron add` for a single retry attempt that announces back on success, rather than looping in the current turn.

4. When the cooldown passes, retry once. On success send the QR to the user via private channel; on failure double the wait and schedule one more attempt.

5. Only clear auth when the login succeeds up to QR but the pairing fails, or the log explicitly says `loggedOut`. In that case back up the dir:

   ```
   mv ~/.openclaw/whatsapp-session ~/.openclaw/whatsapp-session.bak-$(date +%Y%m%d-%H%M%S)
   mkdir -p ~/.openclaw/whatsapp-session
   ```

   The gateway refuses `force:true` outside its managed path, so manual `mv` is the right tool.

## After a successful relink

Treat a scan as successful only when the log shows no `WhatsApp creds save queue error: Error: WhatsApp login is no longer active.` and `channels status --probe` reports the account `linked` and `running`. A touched `creds.json` mtime is not proof: an expired or closed login still writes partial credentials. When the scan did not complete, do not restart to repair it; generate a fresh QR once the cooldown has passed.

A completed scan does not restart the listener. The account can still read `linked` with `error: Connection Failure`, `stopped`, and outbound fails with `No active WhatsApp Web listener (account: <id>)`.

1. Read the account-level state with `openclaw channels status --probe`. The channel summary in `openclaw status` can say ON/OK while the account is stopped, so trust the probe.
2. Do not scan again and do not clear the auth directory. The credentials are already new.
3. Reload the channel by restarting the gateway through the `openclaw` tool, not a shell command. A probe alone never reconnects a stopped account.
4. If the `openclaw` tool fails with the Claude 5-hour limit, that call applied nothing: keep the new credentials, schedule one repair run for after the reset, and stop.
5. Verify with `channels status --probe` (linked, not stopped) and exactly one test message to the owner number. A second send failure is a stop condition; report the exact error instead of retrying.

## Rules

- Three consecutive Connection Failure results = hard stop. Do not schedule or trigger another `whatsapp_login start`; hand the retry back to Horizon.
- One retry per cooldown; never loop the tool to "check if it's back."
- Log evidence before action. A `Connection Failure` string without the 405 pattern can be transient network and warrants a single quick retry.
- Keep Horizon informed of the wait time. When autonomy is exhausted, say so and wait for Horizon to decide the next attempt; do not park another self-triggered retry.
