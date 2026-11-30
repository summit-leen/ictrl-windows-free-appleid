#!/usr/bin/env python3
"""Fix nested test-bundle identifiers inside an .ipa so free-Apple-ID sideloaders accept it.

Why this exists
---------------
iCTRL's official `iCTRLUITests-Runner.ipa` (v1.98.16) ships with a nested
`PlugIns/iCTRLUITests.xctest` whose `CFBundleIdentifier` is *identical* to the
outer app's identifier (`com.openminis.ictrl.uitests.xctrunner`).  Apple's
bundle validation - and therefore iLoader / SideStore / Sideloadly - rejects it:

    Invalid bundle: Extension iCTRLUITests is not part of the main app bundle
    identifier: com.openminis.ictrl.uitests.xctrunner

Apple requires a nested bundle's identifier to be prefixed by the host app's
identifier, so we rename the nested one to `<main-id>.<bundle-name>` and make
sure it carries `CFBundleVersion` / `CFBundleShortVersionString`, which the
official IPA also omits.

Usage
-----
    python patch_xctest_bundle_id.py iCTRLUITests-Runner.ipa
    python patch_xctest_bundle_id.py in.ipa out.ipa
    python patch_xctest_bundle_id.py in.ipa out.ipa --suffix .UITests --dry-run

Only the nested Info.plist files are touched; no binaries are re-signed, because
the sideloader signs every Mach-O after the fact anyway.
"""

from __future__ import annotations

import argparse
import plistlib
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

NESTED_SUFFIXES = (".xctest", ".appex")


def _load_plist(path: Path) -> dict:
    with path.open("rb") as fh:
        return plistlib.load(fh)


def _dump_plist(path: Path, data: dict) -> None:
    with path.open("wb") as fh:
        plistlib.dump(data, fh, fmt=plistlib.FMT_BINARY, sort_keys=False)


def patch_tree(root: Path, suffix: str | None, dry_run: bool) -> list[str]:
    payload = root / "Payload"
    if not payload.is_dir():
        raise SystemExit(f"no Payload/ directory in {root} - is this really an .ipa?")

    apps = sorted(p for p in payload.iterdir() if p.suffix == ".app")
    if not apps:
        raise SystemExit("no Payload/*.app found")

    changes: list[str] = []

    for app in apps:
        main_plist_path = app / "Info.plist"
        main_plist = _load_plist(main_plist_path)
        main_id = main_plist["CFBundleIdentifier"]
        main_version = str(main_plist.get("CFBundleVersion", "1"))
        main_short = str(main_plist.get("CFBundleShortVersionString", main_version))

        print(f"main app : {app.name}")
        print(f"main id  : {main_id}")

        for container in ("PlugIns", "Watch", "AppClips"):
            holder = app / container
            if not holder.is_dir():
                continue
            for nested in sorted(holder.iterdir()):
                if nested.suffix not in NESTED_SUFFIXES:
                    continue
                nested_plist_path = nested / "Info.plist"
                if not nested_plist_path.is_file():
                    continue
                nested_plist = _load_plist(nested_plist_path)
                nested_id = nested_plist.get("CFBundleIdentifier", "")
                stem = nested.stem

                target_id = nested_id
                if nested_id == main_id or not nested_id.startswith(main_id + "."):
                    target_id = f"{main_id}{suffix or '.' + stem}"

                added = []
                if "CFBundleVersion" not in nested_plist:
                    nested_plist["CFBundleVersion"] = main_version
                    added.append("CFBundleVersion")
                if "CFBundleShortVersionString" not in nested_plist:
                    nested_plist["CFBundleShortVersionString"] = main_short
                    added.append("CFBundleShortVersionString")

                if target_id == nested_id and not added:
                    print(f"  ok      : {container}/{nested.name} ({nested_id})")
                    continue

                print(f"  patched : {container}/{nested.name}")
                print(f"            {nested_id!r} -> {target_id!r}")
                if added:
                    print(f"            added keys: {', '.join(added)}")
                changes.append(f"{container}/{nested.name}: {nested_id} -> {target_id}")

                if not dry_run:
                    nested_plist["CFBundleIdentifier"] = target_id
                    _dump_plist(nested_plist_path, nested_plist)

    return changes


def repack(src_dir: Path, out_path: Path) -> None:
    if out_path.exists():
        out_path.unlink()
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(src_dir.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(src_dir).as_posix())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ipa", type=Path, help="input .ipa")
    ap.add_argument("out", type=Path, nargs="?", help="output .ipa (default: <name>-patched.ipa)")
    ap.add_argument("--suffix", help="suffix to append to the main id (default: '.<bundle-name>')")
    ap.add_argument("--dry-run", action="store_true", help="report changes without writing")
    args = ap.parse_args(argv)

    ipa = args.ipa.resolve()
    if not ipa.is_file():
        raise SystemExit(f"no such file: {ipa}")
    out = (args.out or ipa.with_name(ipa.stem + "-patched.ipa")).resolve()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        with zipfile.ZipFile(ipa) as zf:
            zf.extractall(tmp_dir)

        changes = patch_tree(tmp_dir, args.suffix, args.dry_run)

        if not changes:
            print("\nnothing to patch - nested identifiers already valid")
            return 0

        if args.dry_run:
            print(f"\n[dry-run] {len(changes)} bundle(s) would be patched")
            return 0

        repack(tmp_dir, out)
        size = out.stat().st_size
        print(f"\n{len(changes)} bundle(s) patched")
        print(f"wrote {out} ({size:,} bytes)")
        print("\nnext: import this file into iLoader / SideStore / Sideloadly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
