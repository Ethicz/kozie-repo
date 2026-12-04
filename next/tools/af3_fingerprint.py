"""Fingerprint Arctic Fuse 3's skin code, so Kozie Next can prove it shares none.

Stores a short hash of every distinct AF3 XML line of 40+ characters (whitespace
squashed). No AF3 text is kept, only hashes. next/tests/test_originality.py checks
every Kozie Next line against them.

    git clone --depth 1 https://github.com/jurialmunkey/skin.arctic.fuse.3 /tmp/af3
    python3 next/tools/af3_fingerprint.py /tmp/af3
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "tests" / "af3_fingerprint.txt"
MIN_LEN = 40   # shorter lines are bare Kodi syntax (</control>, <width>0</width>)


def normalise(line):
    return re.sub(r"\s+", " ", line.strip())


def fingerprint(line):
    return hashlib.sha1(normalise(line).encode("utf-8")).hexdigest()[:12]


def main(af3):
    root = Path(af3)
    lines = {normalise(l)
             for p in root.rglob("*.xml") if ".git" not in p.parts
             for l in p.read_text(encoding="utf-8", errors="ignore").splitlines()
             if len(normalise(l)) >= MIN_LEN}
    commit = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip() or "unknown"
    version = re.search(r'<addon[^>]*\bversion="([^"]+)"', (root / "addon.xml").read_text(encoding="utf-8"))
    header = f"# Arctic Fuse 3 {version.group(1) if version else '?'} (commit {commit}): {len(lines)} line hashes\n"
    OUT.write_text(header + "\n".join(sorted(fingerprint(l) for l in lines)) + "\n", encoding="utf-8")
    print(header.strip(), "->", OUT)


if __name__ == "__main__":
    main(sys.argv[1])
