# playbook-registry

Index of all known funnel-playbook profiles, with pointers to the
per-company playbook repos.

This repo is intentionally **data-only**. No skills, no agents, no code
beyond the tiny `scripts/` helpers used by the playbook-harness to add
new entries.

## What's here

- **`playbooks-index.json`** — the index. Every entry is a frontmatter copy
  from a per-company `PLAYBOOK_PROFILE.md`, plus the URL of the company's
  playbook repo.
- **`profiles/<slug>.profile.md`** — local copies of each `PLAYBOOK_PROFILE.md`
  for offline browsing. The canonical version lives in the per-company
  repo; this is a snapshot taken at registration time.
- **`scripts/add_playbook.py`** — invoked by the harness after a successful
  run. Reads a PLAYBOOK_PROFILE.md, extracts the frontmatter, updates the
  index, and saves the profile copy.
- **`scripts/rebuild_index.py`** — full re-scan of all `profiles/*.profile.md`.
  Used after schema migrations or manual edits.

## Who consumes this

- **playbook-matcher skill** — clones this repo at runtime, reads the index,
  recommends matching playbooks for a user's situation.
- **You** — `cat playbooks-index.json | jq '.playbooks[] | select(.business_model == "B2B")'`.
- **Other tools** in the future (dashboards, vector search, etc.).

## Per-company playbook repos

The actual playbooks (with screenshots, ad videos, transcripts, source
files) live in `fylingpete/playbook-<slug>` repos, one per company. The
registry stores only the *index* — it does NOT clone the full playbook
data.

Why split? Per-company repos can be 100-500 MB each. Cloning all of them
into one mono-registry would balloon to GB. Keeping the registry tiny
means the matcher can pull it in seconds.

## Schema

See [profile-schema.md](https://github.com/fylingpete/playbook-harness/blob/master/skills/funnel-playbook-generator/references/profile-schema.md)
in the harness repo — it defines the frontmatter every profile must have.

## How an entry is added

Automatically, by the harness, after a company's playbook completes:

```
harness → init_and_push (creates fylingpete/playbook-<slug>)
       → _try_registry_update
           → clone playbook-registry
           → scripts/add_playbook.py
           → git commit + push
```

You don't normally edit `playbooks-index.json` by hand. If you do, run
`scripts/rebuild_index.py` afterward to keep the file canonicalized.
