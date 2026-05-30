#!/usr/bin/env python3
"""Add (or update) a playbook entry in playbooks-index.json.

Called by the playbook-harness orchestrator after a successful run with
the company's PLAYBOOK_PROFILE.md as input. Also saves a local copy of
the profile under profiles/<slug>.profile.md for offline browsing.

Usage:
    python scripts/add_playbook.py --profile /path/to/PLAYBOOK_PROFILE.md \\
                                    --repo-url https://github.com/.../playbook-foo \\
                                    --slug foo
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from _common import (  # noqa: E402
    INDEX_PATH,
    PROFILES_DIR,
    REPO_ROOT,
    now_iso,
    parse_frontmatter,
    read_json,
    write_json,
)


# Index-stored fields are a curated subset of the frontmatter. We keep
# enough for the matcher to filter without reading the full profile.
INDEX_FIELDS = [
    "company",
    "slug",
    "playbook_version",
    "generated_at",
    "playbook_captured_at_company_age_years",
    "target_profile",
    "icp",
    "mechanic_type",
    "acquisition_channels",
    "ad_creative_signature",
    "content_strategy",
    "proof_points",
    "required_preconditions",
    "contraindicators",
    "underlying_market_dependencies",
    "keywords",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Register a playbook in the index.")
    parser.add_argument("--profile", type=Path, required=True,
                        help="Path to the company's PLAYBOOK_PROFILE.md")
    parser.add_argument("--repo-url", required=True,
                        help="URL of the per-company playbook repo")
    parser.add_argument("--slug", required=True,
                        help="Company slug (used as registry key)")
    args = parser.parse_args()

    if not args.profile.exists():
        print(f"ERROR: {args.profile} not found", file=sys.stderr)
        return 1

    fm = parse_frontmatter(args.profile)
    if fm is None:
        print(f"ERROR: could not parse frontmatter from {args.profile}",
              file=sys.stderr)
        return 1

    # Build the index entry
    entry = {k: fm.get(k) for k in INDEX_FIELDS}
    entry["slug"] = args.slug  # canonical from caller
    entry["repo_url"] = args.repo_url
    entry["profile_local_path"] = f"profiles/{args.slug}.profile.md"
    entry["registered_at"] = now_iso()

    # Read / merge / write the index
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    index = read_json(INDEX_PATH, default={"playbooks": []})
    if not isinstance(index, dict) or "playbooks" not in index:
        index = {"playbooks": []}

    # Upsert by slug
    existing_idx = next(
        (i for i, p in enumerate(index["playbooks"]) if p.get("slug") == args.slug),
        None,
    )
    if existing_idx is not None:
        index["playbooks"][existing_idx] = entry
        print(f"updated entry for {args.slug}")
    else:
        index["playbooks"].append(entry)
        print(f"added entry for {args.slug}")

    # Sort by slug for stable diffs
    index["playbooks"].sort(key=lambda p: p.get("slug") or "")
    index["updated_at"] = now_iso()
    index["playbook_count"] = len(index["playbooks"])
    write_json(INDEX_PATH, index)

    # Save a local profile copy
    dest = PROFILES_DIR / f"{args.slug}.profile.md"
    shutil.copy2(args.profile, dest)
    print(f"saved profile copy: {dest.relative_to(REPO_ROOT)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
