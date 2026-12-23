---
name: macos-launchagent-service
description: Use when a local macOS service (dashboard, API) must auto-start at login: plist, bootstrap, keepalive restart test, loopback proof.
---

# Local macOS service as a LaunchAgent

Use when a long-running local process must start at login and restart when it dies.

## Steps

1. Read the repo README for the start command and any env dependency, then run it manually and prove the port answers before writing any plist:

```sh
cd <repo> && (python3 <path>/serve.py > /tmp/<name>-manual.log 2>&1 & echo $! > /tmp/<name>-manual.pid)
sleep 2; curl -s -o /dev/null -w "root=%{http_code}\n" http://127.0.0.1:<port>/
kill "$(cat /tmp/<name>-manual.pid)"
```

2. Take the absolute interpreter path with `which python3`; launchd does not read the shell PATH.

3. Read an existing sibling plist first (`~/Library/LaunchAgents/com.horizon.hindsight.plist`) and copy its conventions: label `com.horizon.<name>`, `PATH` starting with `/opt/homebrew/bin` (so spawned code finds CLI tools such as `openclaw`), `HOME`, `RunAtLoad` true, `KeepAlive` true, both logs to `~/Library/Logs/<name>.log`. Write `~/Library/LaunchAgents/<label>.plist`:

```xml
<dict>
  <key>Label</key><string>com.horizon.<name></string>
  <key>ProgramArguments</key><array><string>/usr/bin/python3</string><string>/Users/<user>/<repo>/<script>.py</string></array>
  <key>WorkingDirectory</key><string>/Users/<user>/<repo></string>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <key>HOME</key><string>/Users/<user></string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/Users/<user>/Library/Logs/<name>.log</string>
  <key>StandardErrorPath</key><string>/Users/<user>/Library/Logs/<name>.log</string>
</dict>
```

4. Validate and load:

```sh
plutil -lint ~/Library/LaunchAgents/<label>.plist
launchctl bootout gui/$(id -u)/<label> 2>/dev/null
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/<label>.plist
```

5. Verify each point and keep the output for the report:
- `launchctl print gui/$(id -u)/<label> | grep -E "state = |pid = "` shows `state = running`.
- `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:<port>/` returns 200.
- `lsof -nP -iTCP:<port> -sTCP:LISTEN` shows `127.0.0.1:<port> (LISTEN)`; if it shows `*:` or `0.0.0.0`, stop and fix the bind.
- KeepAlive restart: read the pid with `awk '/\tpid = /{print $3; exit}'`, `kill` it, then wait and re-read. Right after the kill the state may be `spawn scheduled` and curl `000`; re-check after 3-10 s for a new pid and 200 rather than treating the gap as failure.
- `grep -icE "traceback|error|exception" ~/Library/Logs/<name>.log` is 0; show the log tail.
- Resource use: `ps -o pid,rss,%cpu,etime -p <pid>`.

6. Report: plist full path and contents, each verification output, RSS and %CPU, and the uninstall command `launchctl bootout gui/$(id -u)/<label>`.

## Rules

- Keep the bind on `127.0.0.1`; never switch to `0.0.0.0` or add a tunnel unless asked, and prove the listen address with `lsof`.
- Do not change the service code to make it launch; if it fails to run, report the needed change first.
- An empty pid from `launchctl print` means the job is between runs, not that it exited; check `state` and `last exit code`.
