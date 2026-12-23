---
name: nginx-static-serving
description: Use when nginx serves static files, a maintenance page, or a SPA build: avoid 403, copy to web root, set asset fallback and cache headers, verify.
---

# Serve a built static file through nginx

## 1. Find the effective block

Run `sudo nginx -T | grep -n -B3 -A8 '<filename>'` and note the `root`, the location match type (`=`, prefix, regex), and any `error_page 502 503 504 =503 /file` that rewrites upstream errors to this page.

## 2. Check permissions before editing

Run `namei -l <path>` or inspect each parent with `ls -ld`.
nginx workers run as `nginx` or `www-data` and need `o+x` on every parent and `o+r` on the file. A root under `/home/<user>` normally returns **403** even when the file exists.
Confirm with `curl -sI https://host/<file>`: a 403 means traversal or permission, not a missing file.
Never fix this by opening the home directory.

## 3. Prefer copying into the existing web root

Keep the config's current `root` and copy the built artifact:

```
sudo cp <build-dir>/<file> /usr/share/nginx/html/<file>
sudo chmod 644 /usr/share/nginx/html/<file>
```

This avoids permission and SELinux/AppArmor context changes.
Use a custom root only under `/srv` or `/var/www`; if the file must live elsewhere, add `o+x` to each parent, `o+r` to the file, and record why.

## 4. Backup, test, reload

```
ts=$(date +%s); sudo cp <conf> <conf>.bak.$ts
# edit the config
sudo nginx -t && sudo systemctl reload nginx || sudo cp <conf>.bak.$ts <conf>
```

Never reload before `nginx -t` passes.

## 5. Verify the bytes actually served

```
curl -s -o /tmp/served -w '%{http_code} %{content_type}\n' https://host/<file>
sha256sum /tmp/served <source-file>
grep -o '<marker-from-new-build>' /tmp/served
```

Require 200, identical hashes, and the new marker.
For a maintenance page also check `Cache-Control: no-store`.

## 6. Keep the copy fresh across deploys

A copied file goes stale on the next build.
Add the copy to the deploy script after the build (needs sudo), or serve from a path the deploy owns and nginx can read.
After a deploy, confirm the served hash equals the new build.

## 7. SPA builds: hashed assets and cached shells

Serve `index.html` with `Cache-Control: no-store, no-cache, must-revalidate` so a client picks up the new shell after a deploy.
Match `/assets/` before the SPA fallback and use `try_files $uri =404`; never let a missing hashed JS/CSS path fall back to `index.html`, because a 200 `text/html` response executed as JavaScript blanks the page.
Verify an old asset path returns 404 and a current asset path returns 200 with `application/javascript` or `text/css`.

## Preferences

- Keep a timestamped backup of the nginx config before every edit.
- Report the served HTTP status and the sha256 of the served file, not "done".
