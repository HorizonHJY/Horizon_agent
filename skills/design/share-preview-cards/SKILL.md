---
name: share-preview-cards
description: Shared links unfurl with title, price and photo: crawler-served OG meta plus a per-platform fallback. Use when a link posts as a bare URL.
---

# Share preview cards

Chat apps fetch the URL themselves and read meta tags from the raw HTML. A
client-rendered SPA returns an empty shell, so the link previews as a bare URL.
The fix is server-rendered meta on a dedicated item URL, plus a fallback for
apps that ignore it.

## Steps

1. Add a server route for the item URL above the SPA catch-all.

```python
@app.route('/market/l/<listing_id>')      # must sit before the catch-all
```

Leave it unauthenticated: crawlers carry no session, and a login check makes
them fetch a login page instead of the item. Unknown id returns a small 404
page, not the app shell.

2. Emit the meta in the initial HTML body.

- `og:title` = name plus price, e.g. `宜家落地灯 · $28`
- `og:description` = first ~120 chars, newlines collapsed
- `og:image` = absolute URL of the first photo; omit the tag when the item has none
- `og:url`, `og:type=product`, `og:site_name`
- `twitter:card=summary_large_image`, `twitter:title`, `twitter:description`
- `product:price:amount` when the item has a price

3. Serve humans the app on the same URL. Match the request's user agent against
crawler names (WhatsApp, facebookexternalhit, Twitterbot, Telegram, Slack,
Discord, LinkedIn, Pinterest, Google, Bing, WeChat/MicroMessenger) and return the
meta stub; everyone else gets `index.html`, or the stub with
`<meta http-equiv="refresh">` plus `window.location.replace` pointing at the
client route. Crawlers do not run JS, so the meta stays readable either way.

4. Put default og/twitter tags in the app shell as well, so pages without their
own route stop previewing blank. Point that default at a neutral brand image,
never at a feature illustration: every route without a dedicated card inherits
it, so a chart or mascot shipped for one page becomes the unfurl for unrelated
links.

5. When the card lives on a new path (for example a short `/t/<id>`), add the
matching client route that forwards to the real page. The server route only
answers crawlers; a person who taps the link enters the SPA and falls through
the catch-all unless the client router knows the path.

6. Verify with a crawler user agent before claiming it works.

```bash
curl -s -A "WhatsApp/2" "http://127.0.0.1:5100/market/l/<id>" | grep -o 'og:[a-z:]*" content="[^"]*"'
curl -s -o /dev/null -w '%{http_code}\n' -A "WhatsApp/2" "http://127.0.0.1:5100/market/l/nope"   # 404
curl -s "http://127.0.0.1:5100/market/l/<id>" | head -3                                            # human gets the shell
```

Repeat the crawler check against production with an id that exists there. A
local or demo id returns the shell fallback and reads exactly like a route that
never shipped; confirm the record first, then judge the meta.

7. Test the preview in the destination app after deploy, and keep an image
fallback ready. Rendering differs by platform: WhatsApp and Telegram build cards
from OG tags; WeChat's in-app browser and Instagram show no card for a
third-party domain at all, however correct the tags are. For those two, treat the
image card as the delivery format rather than a fallback — title, price, first
photo and a QR code pointing at the item URL — and say so when the user asks for
share support, instead of promising a preview that will not appear.

## Rules

- Omit `og:image` when the item has no photo; a missing image degrades to a text
  card, a 404 image URL degrades to no card at all.
- Use absolute URLs for `og:image` and `og:url`; relative paths resolve against
  the crawler's fetch, not your site.
- Keep the item lookup read-only and fast; crawlers time out at a few seconds and
  a slow response drops the card.
- Re-check the real app after each deploy; a localhost curl proves the tags
  exist, not that the channel renders them.
