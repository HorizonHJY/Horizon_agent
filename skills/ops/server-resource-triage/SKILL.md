---
name: server-resource-triage
description: Use when a Linux host is short on memory or disk or needs backups: measure, add swap, cap journald, prove a restore.
---

# Server resource triage

Answer with measured numbers, not impressions, and reclaim space only from logs.

## 1. Measure everything in one SSH call

```bash
ssh <host> 'uptime; free -h; df -h / | tail -1; ps -eo pmem,rss,comm --sort=-rss | head -6; swapon --show || echo "no swap"'
```

Read it in this order: load average, then available RAM (not "free" — buff/cache is reclaimable), then disk percentage, then the top processes.
A load near zero with tight RAM is a headroom problem, not a CPU problem; say so instead of quoting load as good news.

## 2. Find what owns the disk before promising anything

```bash
ssh <host> 'sudo du -xhd1 / | sort -hr | head -8; sudo du -sh /var/log/* | sort -hr | head -8'
```

Log bloat is the usual answer. Split it: `journalctl --disk-usage` covers the journal; application access logs live in their own files under `/var/log/<app>` and are not part of it.

## 3. Explain what a cleanup would cost before running it

Report the journal's time span (`journalctl -o short-iso | head -1` gives the oldest entry) and what dominates it. When the answer is mostly audit, PAM/ssh and a repeating system unit, the loss is old troubleshooting history only — no database rows, uploads, or repo content. State that split explicitly; "it's just logs" without the span and the contents is not an answer.

Prefer a retention cap over one aggressive vacuum. A cap keeps six weeks of history automatically and stops the disk filling again; vacuuming to a small number trades that history away for space you may not need.

## 4. Cap the journal with a drop-in, never by editing journald.conf

```bash
ssh <host> 'sudo mkdir -p /etc/systemd/journald.conf.d &&
printf "[Journal]\nSystemMaxUse=<cap>\nSystemKeepFree=1G\n" | sudo tee /etc/systemd/journald.conf.d/99-size.conf >/dev/null &&
sudo systemctl restart systemd-journald && sleep 2 &&
sudo journalctl --vacuum-size=<cap> | tail -3 &&
sudo journalctl --disk-usage && df -h / | tail -1'
```

Inspect `journalctl -u <unit> -n 50` and `/etc/systemd/journald.conf` first; when the file holds only `[Journal]` there is nothing to preserve. A drop-in merges with the packaged file, so the change is reversible by deleting one file.
Restarting `systemd-journald` does not restart application services; verify that anyway in step 6.

## 5. Silence a unit that logs on a timer

```bash
ssh <host> 'sudo mkdir -p /etc/systemd/system/<unit>@.service.d &&
printf "[Service]\nLogLevelMax=warning\n" | sudo tee /etc/systemd/system/<unit>@.service.d/loglevel.conf >/dev/null &&
sudo systemctl daemon-reload'
```

Apply the drop-in and reload only; do not restart a networking or routing unit over SSH — the restart can drop the connection doing the work. The setting takes effect the next time the unit starts.

## 6. Verify the app survived

```bash
ssh <host> 'systemctl is-active <app>.service; curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:<port>/<health-path>'
```

Expect `active` and 200. Quote both in the reply.

## 7. Report before and after, then raise swap separately

Give the two numbers for journal size and disk percentage, list each file written, and name what was not touched (database, uploads, web-server logs, code).

## 8. Add swap when RAM is under 1 GB

A host with under 1 GB RAM and no swap can be OOM-killed by concurrent requests, uploads and sockets. Ask before adding it: it is a system change outside a log cleanup.

```bash
ssh <host> 'set -e
sudo fallocate -l 2G /swapfile || sudo dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none
sudo chmod 600 /swapfile; sudo mkswap /swapfile >/dev/null; sudo swapon /swapfile
grep -q "^/swapfile" /etc/fstab || echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab >/dev/null
printf "vm.swappiness=10\n" | sudo tee /etc/sysctl.d/99-swappiness.conf >/dev/null
sudo sysctl -p /etc/sysctl.d/99-swappiness.conf >/dev/null
swapon --show; free -h'
```

Check free disk first and leave at least 2 GB spare after the file. Append the fstab line; never rewrite that file. `swappiness=10` keeps swap a guard rather than a normal memory tier. Quote the resulting swap line and `free -h` in the reply.

## 9. Back up the database nightly, then prove a restore

`sqlite3` is often absent on Amazon Linux, so use Python's backup API: it takes a consistent snapshot while the app writes, where `cp` of a live database can copy a torn file.

Write `<repo>/scripts/backup_db.py` to: open the source read-only (`file:<db>?mode=ro`), `src.backup(dst)`, gzip, upload with boto3 using the credentials the app already has (`Key/r2_config.json`: account_id, access_key_id, secret_access_key, bucket_name), keep 7 daily plus a Sunday weekly copy under `backups/db/`, prune older keys, log one line per step to `<repo>/_backups/backup.log`, and exit non-zero on failure so systemd records a failed run.

Send the script with `scp`, not an ssh heredoc: nested quotes inside Python f-strings break a quoted heredoc, and the file lands truncated or the shell errors out.

Install a timer so it runs unattended:

```bash
sudo tee /etc/systemd/system/<app>-backup.service  # Type=oneshot, User=<owner>, ExecStart=<venv>/bin/python <script>
sudo tee /etc/systemd/system/<app>-backup.timer    # OnCalendar=*-*-* 03:00:00 <IANA tz>, Persistent=true, RandomizedDelaySec=300
sudo systemctl daemon-reload && sudo systemctl enable --now <app>-backup.timer
systemctl list-timers <app>-backup.timer --no-pager | head -3
```

`OnCalendar` accepts the timezone directly, so never pre-convert to UTC. `Persistent=true` runs a missed backup after boot.

Run the service once, then perform the restore drill: download the uploaded object, gunzip, open it, and compare the table count and the row counts of the main tables against the live database. Equal numbers are the evidence; "uploaded successfully" is not. Report both sides.

Say what the backup does not cover: files already in object storage are outside a database dump, so bucket versioning is a separate switch.

