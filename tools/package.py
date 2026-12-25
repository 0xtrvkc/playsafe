#!/usr/bin/env python3
"""Build dist/playsafe.zip for uploading to claude.ai (Customize > Skills).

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
    # keep the public download link in step with the skill
    os.makedirs(os.path.join(ROOT, "download"), exist_ok=True)
    shutil.copy(out, os.path.join(ROOT, "download", "playsafe.zip"))
    print(out)


if __name__ == "__main__":
    main()
