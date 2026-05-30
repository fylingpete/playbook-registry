#!/usr/bin/env python3
"""Re-scan profiles/*.profile.md and rebuild playbooks-index.json from scratch.

Use after schema migrations or manual profile edits. Preserves the
`repo_url` and `registered_at` fields from the existing index entries.

Usage:
    python scripts/rebuild_index.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from _common import (  # noqa: E402
    INDEX_PATH,
    PROFILES_DIR,
    now_iso,
    parse_frontmatter,
    read_json,
    write_json,
)


# Mirror the curated subset from add_playbook.py
INDEX_FIELDS = [
    "company", "slug", "playbook_version", "generated_at",
    "playbook_captured_at_company_age_years",
    "target_profile", "icp", "mechanic_type",
    "acquisition_channels", "ad_creative_signature",
    "content_strategy", "proof_points",
    "required_preconditions", "contraindicators",
    "underlying_market_dependencies", "keywords",
]


def main() -> int:
    if not PROFILES_DIR.exists():
        print(f"no profiles/ dir at {PROFILES_DIR}", file=sys.stderr)
        return 1

    old = read_json(INDEX_PATH, default={"playbooks": []})
    old_by_slug = {p.get("slug"): p for p in old.get("playbooks", [])}

    new_playbooks = []
    for profile in sorted(PROFILES_DIR.glob("*.profile.md")):
        slug = profile.stem.replace(".profile", "")
        fm = parse_frontmatter(profile)
        if fm is None:
            print(f"WARN: could not parse {profile}, skipping", file=sys.stderr)
            continue
        entry = {k: fm.get(k) for k in INDEX_FIELDS}
        entry["slug"] = slug
        entry["profile_local_path"] = f"profiles/{slug}.profile.md"
        # Preserve repo_url + registered_at if we had them
        if slug in old_by_slug:
            entry["repo_url"] = old_by_slug[slug].get("repo_url")
            entry["registered_at"] = old_by_slug[slug].get("registered_at")
        else:
            entry["repo_url"] = None
            entry["registered_at"] = now_iso()
        new_playbooks.append(entry)

    new_index = {
        "updated_at": now_iso(),
        "playbook_count": len(new_playbooks),
        "playbooks": sorted(new_playbooks, key=lambda p: p["slug"]),
    }
    write_json(INDEX_PATH, new_index)
    print(f"rebuilt index with {len(new_playbooks)} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
