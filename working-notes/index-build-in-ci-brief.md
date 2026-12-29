# Package index: build in CI, sign on Mike's Mac (brief, 2026-12-22)

**For the next session.** Read the repo's `AGENTS.md` first (Package index, Third-party code, Secrets), then
`briefing-2026-12-21.md`, then this. Repo-wide work.

## Goal

Publishing an update takes Mike one command and one passphrase. CI does the rest: it tests every set, builds the zips
and `index.json`, and checks them. Signing stays on Mike's Mac, and the key never goes to GitHub (Mike, 2026-12-22).

Why the key stays off GitHub: the signature protects users if someone gets into Mike's GitHub account or the Pages
site and swaps the index or a zip. A key held as a GitHub secret would go with the account, and the signature would
then protect almost nothing. The ThingStudio spec says the same ("Signing never happens in CI", package-index §3.4, as
published in *Publishing add-ons*, "Signing").

## What to build

1. **`.github/workflows/index.yml`**, on a push to `main` and on Run workflow:
   - For each set with a `package.json`: `setup.sh` into the runner's own work folder, the set's tests, and
     `tools/package-index.py package-json <set> --check`. Then `python3 docs/check-docs.py`.
   - Fetch the live `index.json` from `https://mkarliner.github.io/ThingStudioExtras/` as `--previous` (none on a
     404, which only happens before the first publish), then `package-index.py build` with
     `--url https://mkarliner.github.io/ThingStudioExtras/{id}-{version}.zip`, then `check`.
   - When nothing changed (same versions as the live index), stop with "nothing to publish", not an error.
   - Upload the new `index.json` and only the new zips as one artifact, and print each file's sha256 in the job
     summary.
   - No secrets, no `contents: write`, no push to `gh-pages`. Actions pinned by full commit hash, Node 22 and Python
     as the sets' tests need, each in `THIRD-PARTY.md`.
2. **`tools/publish-index.sh <run id>`**, run by Mike on his Mac:
   - Downloads the artifact (`gh run download`) into a fresh folder outside the repository.
   - Shows what will change against the live index: each add-on and version added, with its sha256 and size, and the
     serial. Mike reads this before signing: signing what CI made is only safe if he checks what it is.
   - With `--rebuild`, also builds the same commit locally (`setup.sh`, `package-index.py build`) and refuses unless
     every zip and the index are byte for byte the same. The zips are reproducible, so this is a full check that CI
     wasn't tampered with. A few minutes.
   - Signs with `main` (`catalogue_sign.py sign --file`, from Mike's ThingStudio checkout), verifies, copies the new
     files into `~/Src/ThingStudioExtras-pages` beside the old ones, shows `git status` there, and asks before it
     commits and pushes.
   - Then fetches the live index and checks its sha256 against the signed one, retrying for up to five minutes while
     Pages deploys.
   - It never deletes or changes a file already in the pages folder.
3. **Docs**: `AGENTS.md`, Package index: how to publish (push, wait for the workflow, run the script). Update the
   hosting line if needed.

## Points to watch

- The sets pin different ThingStudio builds, so the workflow builds each pin. Cache by commit if it is slow.
- A workflow file written from the agent sandbox may not be writable or pushable from there: hand Mike the file and
  the commands if so.
- `catalogue_sign.py` needs a ThingStudio source checkout. That is the gap in ThingStudio issue #43; don't work round
  it here.
- `build` already refuses to rebuild a published version with different bytes. Keep that: it is what stops a zip
  changing under an index that lists it.

## Done when

- A push that raises one set's version gives an artifact with a new index (serial 1) and that one zip, and a push with
  no version change says "nothing to publish".
- `publish-index.sh` with `--rebuild` matches CI's files, signs, publishes, and the live index checks out, and an
  installed App shows the update in Tools → Add-ons….
- A briefing for the next session, naming every toolchain and action version used.
