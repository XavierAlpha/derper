#!/usr/bin/env python3
"""Report whether upstream changes can affect the derper build (best effort)."""

import argparse
from pathlib import PurePosixPath
import re
import subprocess
import sys

MANIFEST = "cmd/derper/depaware.txt"
BUILD_FILES = {
    "go.mod", "go.sum", "build_dist.sh", "VERSION.txt", "ALPINE.txt",
    "go.toolchain.rev", "go.toolchain.next.rev",
}
BUILD_PACKAGES = {"cmd/derper", "cmd/mkversion", "version/mkversion"}


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True,
        text=True,
    ).stdout


def dependencies(repo, revision):
    result = subprocess.run(
        ["git", "-C", str(repo), "show", f"{revision}:{MANIFEST}"],
        capture_output=True, text=True,
    )
    if result.returncode:
        return None
    packages = set(re.findall(r"\btailscale\.com/([\w./-]+)", result.stdout))
    return packages | BUILD_PACKAGES if packages else None


def relevant_changes(repo, old, new):
    changed = git(repo, "diff", "--name-only", "--no-renames", "-z", old, new).strip("\0")
    if not changed:
        return []
    before, after = dependencies(repo, old), dependencies(repo, new)
    # If upstream stops maintaining the manifest, rebuild conservatively rather
    # than preventing builds or silently overlooking a production source change.
    packages = before | after if before is not None and after is not None else None
    relevant = []
    for name in changed.split("\0"):
        path = PurePosixPath(name)
        if name in BUILD_FILES:
            relevant.append(name)
            continue
        if path.name.endswith("_test.go") or path.suffix == ".md" or "testdata" in path.parts:
            continue
        in_package = (path.parent == PurePosixPath(".") and path.suffix == ".go") or packages is None or any(
            name.startswith(package + "/") for package in packages
        )
        if in_package:
            relevant.append(name)
    return relevant


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--repo", default="third_party/tailscale")
    args = parser.parse_args()
    changes = relevant_changes(args.repo, args.old, args.new)
    if changes:
        print("derper build inputs changed:\n" + "\n".join(changes), file=sys.stderr)
    else:
        print("No derper build input changes.", file=sys.stderr)
    print("true" if changes else "false")


if __name__ == "__main__":
    main()
