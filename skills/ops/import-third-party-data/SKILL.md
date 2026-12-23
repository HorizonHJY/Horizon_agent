---
name: import-third-party-data
description: Use when sourcing content from GitHub (word lists, datasets, icons, fonts): check the license, import only permissive material, record the source.
---

# Import third-party data with a license check

Use when the owner says "get it from GitHub" for content rather than code: a game word list, a dataset, an icon pack, a font, a component library.

1. Find candidates. Search repositories for the topic and code for a distinctive term, because the data file name is rarely guessable:

```bash
gh search repos "<topic>" --limit 10 --json fullName,stargazersCount,description
gh search code "<distinctive term>" --limit 10 --json repository,path
```

2. Read each candidate's license before opening its data. A public file is not a licensed file.

```bash
gh api repos/<owner>/<repo> --jq '.license.spdx_id // "none"'
```

- Accept MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, CC0-1.0, Unlicense.
- Reject AGPL for anything the deployed service serves: network copyleft obliges offering the service's source to its users.
- Treat `none` and `NOASSERTION` as all rights reserved. When the API answers `NOASSERTION`, read the repo's `LICENSE` and `README` before deciding; a README line such as "all rights reserved by <name>" settles it as unusable regardless of file count.
- A large list under a restricted license is not a reason to import it.

3. Fetch the exact raw file and measure it before writing anything:

```bash
curl -s https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path> | wc -c
curl -s https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path> | head -c 400
```

A 1–2 KB file is a sample, not a bank; check the item count and shape match what the feature needs.

4. Convert into the project's existing format rather than inventing a new one, dedupe the entries, and record provenance inside the data file so the next reader does not have to search again:

```json
{ "_source": "<owner>/<repo> (<license>) — <path>", "version": 2, "pairs": [[ "a", "b" ]] }
```

5. Validate with the app's own loader, not by eyeballing the file: import it, print the count and two samples, and run the build. A JSON file that parses can still be the wrong shape for the loader.

6. Merge several permissive sources before settling for a restricted one. When only AGPL or unlicensed sources carry enough volume, stop and give the owner the trade-off in one line each — permissive but small, versus larger with an open-source obligation — and let them choose; never import restricted content silently.

7. Commit with the source and license in the message, and keep `_source` in the data file.

## Rules

- Prefer the smallest permissive file that satisfies the feature over the largest available list.
- Word lists and short factual pairs carry thin copyright, but their selection and arrangement do not; treat a compilation as licensed rather than arguing fair use.
- Do not copy a list from a repository whose own README forbids reuse, even when the file is publicly readable.
- Report the count the feature now has, and the count the rejected source would have given, so the owner can judge the gap.
