# Package index release: brief (2026-12-18)

**For the next session.** Read the repo's `AGENTS.md` first, then this. Repo-wide work, across every set.

## Goal

Extras publishes its sets as ThingStudio add-ons: a zip per set, an `index.json` listing them, and its signature.
Work from the user guide only, as a publisher outside the project would:

- *Publishing add-ons*, https://docs.thingstudio.net/publishing-add-ons/ (or `docs/user-guide/publishing-add-ons.md`
  in the pinned checkout): the zip, `package.json`, `requires`, `index.json` and signing.
- *Check a flow without the editor*, "Options": `thingstudio-compile --spec-versions`.

Where those pages don't say enough to build something the App would accept, that is a finding and a docs core
request (AGENTS.md, Core requests), not a reason to look elsewhere.

## Steps

1. **Re-pin every set** to the ThingStudio commit that adds `--spec-versions`:
   `d8b08089b4c0bfffc886a98ed9f548a4ba70b410` (2026-12-18, on ThingStudio `main`). Update each
   `<set>/THINGSTUDIO_VERSION`, run `setup.sh` into a fresh work folder per set, and re-run each set's tests at
   the new pin. A set whose tests fail at the new pin stops here, with a briefing saying what broke.
2. **`package.json` per set**, as the guide says. `requires` comes from `--spec-versions` of that set's own pinned
   build and the guide's kinds table, so it's computed, not typed. The set's bundle folder goes under
   `custom-nodes/`; example flows go in a top-level `examples/` (the bundles keep theirs inside today: decide whether
   the zip moves them or the bundles do, and say which in the briefing).
3. **A release script** that, from a clean checkout, builds each set's zip (no `__MACOSX/`, `.DS_Store`,
   `__pycache__/`; check with `unzip -l`), computes `sha256` and `size`, writes `index.json` with the serial raised
   by one, and stops. It never signs: signing is Mike's step, on his machine, after the tests (guide, "Signing").
   The zips are hosted beside the index, on GitHub Pages (Mike, 2026-12-21; `AGENTS.md`, Package index).
4. **Keys and signing**, Mike: two keys, `main` and `spare`, with the guide's "Signing from source" commands and the
   keys file named after the index id, `thingstudio-extras.json`. The public keys file then goes to ThingStudio as a
   core request, for the App to ship.
5. **Check before publishing**: every `package.json` against its index entry, every zip's folders against
   `contains`, `hasCode` against the files, the limits, and `verify --file index.json` against the keys file.

## Not in this brief

The App's installer doesn't exist yet, so nothing can install the index end to end. Don't publish the index for
users until it does; build and check it against the guide.

## Blocked on

Step 4 waits for Mike, and so does the choice of where the zips are hosted.
