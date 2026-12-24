#!/usr/bin/env python3
"""Check duplicated runtime and Android build settings for accidental drift."""

from __future__ import annotations

import configparser
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def normalized_requirement(value: str) -> tuple[str, str]:
    match = re.fullmatch(r"\s*([A-Za-z0-9_.-]+)\s*(.*)\s*", value)
    if not match:
        raise ValueError(f"Unsupported requirement syntax: {value!r}")
    name = re.sub(r"[-_.]+", "-", match.group(1)).lower()
    return name, match.group(2).replace(" ", "").lower()


def read_requirements(path: Path) -> dict[str, str]:
    requirements = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        name, version = normalized_requirement(stripped)
        if name in requirements:
            raise ValueError(f"Duplicate dependency {name!r} in {path.name}")
        requirements[name] = version
    return requirements


def main() -> None:
    spec = configparser.ConfigParser(interpolation=None)
    if not spec.read(ROOT / "buildozer.spec", encoding="utf-8"):
        raise SystemExit("Could not read buildozer.spec")
    app = spec["app"]

    local = read_requirements(ROOT / "requirements.txt")
    android = {}
    for item in app["requirements"].split(","):
        name, version = normalized_requirement(item)
        if name in {"python3", "hostpython3"}:
            continue
        if name in android:
            raise SystemExit(f"Duplicate Android dependency {name!r} in buildozer.spec")
        android[name] = version
    if local != android:
        missing = sorted(set(local) - set(android))
        extra = sorted(set(android) - set(local))
        changed = sorted(name for name in set(local) & set(android) if local[name] != android[name])
        raise SystemExit(
            "Runtime dependency pins differ between requirements.txt and buildozer.spec. "
            f"Missing in spec: {missing}; extra in spec: {extra}; version mismatches: {changed}"
        )

    commit = app.get("p4a.commit", "").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise SystemExit("p4a.commit must be a full 40-character lowercase Git SHA")
    if app.get("p4a.branch", "").strip() != "develop":
        raise SystemExit("p4a.branch must remain the branch containing the pinned commit")
    archs = [arch.strip() for arch in app.get("android.archs", "").split(",") if arch.strip()]
    if archs != ["arm64-v8a"]:
        raise SystemExit(
            "android.archs must remain arm64-v8a until the armv7 cryptography build is fixed"
        )
    if app.getboolean("android.skip_update", fallback=False):
        raise SystemExit("Keep android.skip_update unset so local Buildozer can provision the SDK")

    workflow = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
    api_match = re.search(r"^\s+ANDROID_API:\s*['\"]?(\d+)['\"]?\s*$", workflow, re.MULTILINE)
    tools_match = re.search(
        r"^\s+ANDROID_BUILD_TOOLS:\s*['\"]?([0-9.]+)['\"]?\s*$",
        workflow,
        re.MULTILINE,
    )
    if api_match is None or int(api_match.group(1)) != app.getint("android.api"):
        raise SystemExit("The workflow's ANDROID_API must match android.api in buildozer.spec")
    if tools_match is None or "build-tools;${ANDROID_BUILD_TOOLS}" not in workflow:
        raise SystemExit("The workflow must install its explicitly pinned build-tools package")
    if "echo 'android.skip_update = True' >> buildozer.spec" not in workflow:
        raise SystemExit("CI must skip SDK updates only in its ephemeral Buildozer spec")

    print("Build configuration is consistent.")


if __name__ == "__main__":
    main()
