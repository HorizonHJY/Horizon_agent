# Serving a local dev preview to the user

A dev server started inside an exec call dies when that call returns: the shell's
child is reaped with the session, so `nohup npm run dev &` and `&` alone leave
the port empty minutes later. macOS has no `setsid`. The detach that survives is
a subshell:

    (npm run dev -- --host 0.0.0.0 --port 4321 > /tmp/dev.log 2>&1 &)

Confirm it actually lived before giving the user a link:

    sleep 6; lsof -iTCP:4321 -sTCP:LISTEN -n -P

`lsof` must print a `node ... (LISTEN)` line. If it prints nothing, the process
was reaped and the detach did not hold.

## Expose it through the gateway

A localhost or LAN URL fails from another device (remote user, firewall, NAT).
Use the portal tool instead, which proxies HTTP and WebSockets so hot reload keeps
working and it serves a retry page until the port listens:

1. Open the portal on the target port first; it returns `publicUrl` and `port`.
2. Start the dev server on that port as a detached subshell (above).
3. Hand the user `publicUrl` unchanged.

The portal URL is a gateway-routed preview, not production, and ends when the
gateway restarts. For a real hostname, deploy only after the user approves.
