#!/usr/bin/env python3
"""Build dist/playsafe.zip (the skill, for uploading to Claude) and
dist/playsafe-for-buyers.zip (what a buyer receives). Run tools/build_single.py first.

The zip holds the skill folder at its root, as claude.ai expects.
Usage: python3 tools/package.py
"""
import os
import shutil
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "playsafe")
DIST = os.path.join(ROOT, "dist")


def main():
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "playsafe.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirs, files in os.walk(SKILL):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if f.endswith(".pyc"):
                    continue
                full = os.path.join(dirpath, f)
                z.write(full, os.path.join("playsafe", os.path.relpath(full, SKILL)))
        z.write(os.path.join(ROOT, "LICENSE"), "playsafe/LICENSE.txt")
    # keep the public download link in step with the skill
    os.makedirs(os.path.join(ROOT, "download"), exist_ok=True)
    shutil.copy(out, os.path.join(ROOT, "download", "playsafe.zip"))
    # what a buyer receives: the skill zip, the one-file version and the guide
    bundle = os.path.join(DIST, "playsafe-for-buyers.zip")
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(out, "playsafe.zip")
        for f in ("PLAYSAFE.md", "HOW-TO-USE.md", "LICENSE"):
            z.write(os.path.join(ROOT, f), f if f != "LICENSE" else "LICENSE.txt")
    # Agensi wants SKILL.md at the root of the zip, not inside a folder
    agensi = os.path.join(DIST, "playsafe-agensi.zip")
    with zipfile.ZipFile(agensi, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirs, files in os.walk(SKILL):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if f.endswith(".pyc"):
                    continue
                full = os.path.join(dirpath, f)
                z.write(full, os.path.relpath(full, SKILL))
        z.write(os.path.join(ROOT, "LICENSE"), "LICENSE.txt")
    print(out)
    print(bundle)
    print(agensi)


if __name__ == "__main__":
    main()
