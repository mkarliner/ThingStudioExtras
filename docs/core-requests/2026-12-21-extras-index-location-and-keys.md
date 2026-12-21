# Where the App finds the Extras index, its keys, and whether it follows redirects

**Type: core**, with a **docs** part. Status: not filed yet. The keys file is `2026-12-21-thingstudio-extras.json`, beside this one.

## What we were trying to do

Publish ThingStudioExtras as the App's add-on index, built from *Publishing add-ons* alone: index id
`thingstudio-extras`, zips as GitHub release assets with one tag per set version
(`https://github.com/mkarliner/ThingStudioExtras/releases/download/<id>-<version>/<id>-<version>.zip`, the guide's own
worked example), and `index.json` with `index.json.sig` on GitHub Pages
(`https://mkarliner.github.io/ThingStudioExtras/index.json`).

## What the user guide says

*Publishing add-ons*:

- "ThingStudio App installs add-ons from one index, ThingStudioExtras, and has no setting for another."
- "What you publish": three kinds of file, "all served over HTTPS"; the zips "on any host".
- "Signing": "The App ships the keys file of each index it uses ... and fetches nothing from an index it has no keys
  for."

Nothing says at which URL the App looks for `index.json` and `index.json.sig`, or whether it follows an HTTP redirect
when it fetches a zip, the index or the signature.

## What happened

The App's installer doesn't exist yet, so nothing has fetched the index. Making the keys, with the guide's "Signing
from source" commands at ThingStudio `main` @ d8b08089 on macOS (Python 3.14.9), on a machine with no `~/keys` folder:

```
.venv/bin/python tools/catalogue_sign.py keygen spare --keys ~/keys/thingstudio-extras.json
passphrase for thingstudio-extras-spare.pem:
again:
Traceback (most recent call last):
  ...
FileNotFoundError: [Errno 2] No such file or directory: '/Users/mike/keys/thingstudio-extras.json'
```

The private key `~/.thingstudio-signing/thingstudio-extras-spare.pem` was written all the same, before the failure,
so it was in no keys file; `keygen main` did the same. Both had to be moved aside and made again after
`mkdir -p ~/keys`. Two things we found while choosing hosting:

- A GitHub release asset URL answers with a redirect (302) to `objects.githubusercontent.com`. If the App doesn't
  follow it, every zip URL in the worked example fails.
- The index URL can only come from the App, since a user can't set it.

## What we need

1. The App ships the keys file `thingstudio-extras.json`: `2026-12-21-thingstudio-extras.json` here, keys `main`
   and `spare`, made 2026-12-21.
2. The App fetches the index from `https://mkarliner.github.io/ThingStudioExtras/index.json` and
   `.../index.json.sig`, or core names the URL it wants and we serve there.
3. The App follows HTTPS redirects, to HTTPS only, when it fetches a zip (it checks the zip by SHA-256 and size, so
   the host doesn't matter), and the guide says so under "What you publish". Or, if it won't, the guide says zips need
   a URL that answers directly, and we host them elsewhere.
4. `keygen` makes the keys file's folder, or checks it can write the keys file before it writes the private key; and
   *Signing from source* says to make the folder first (`mkdir -p ~/keys`) until it does.
