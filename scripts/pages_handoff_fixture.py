"""Public synthetic same-run handoff; no private input, no provider capability."""
import hashlib
import json
import os
from pathlib import Path
import sys
from scripts.pages_release_admission import handoff_manifest, verify_handoff

Q = {"target": "D01", "source": "a" * 40, "tree": "b" * 40,
     "asset": "123", "sha256": "c" * 64}
FIXTURE = {"index.html": b"<html>synthetic only</html>", "robots.txt": b"Disallow: /",
           "release.json": b"{}", "assets/app.js": b"/* synthetic */",
           "assets/app.css": b"/* synthetic */"}


def stage(root):
    root.mkdir(mode=0o700, exist_ok=False)
    for name, data in FIXTURE.items():
        p = root / "site" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    manifest = handoff_manifest(Q, FIXTURE)
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    (root / "manifest.json").write_bytes(raw)
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write("manifest_sha=" + hashlib.sha256(raw).hexdigest() + "\n")


def check(root, expected):
    if set(p.name for p in root.iterdir()) != {"manifest.json", "site"}:
        raise ValueError("HANDOFF_ROOT_INVENTORY")
    manifest = json.loads((root / "manifest.json").read_bytes())
    count = verify_handoff(Q, root / "site", manifest, expected)
    if count != len(FIXTURE):
        raise ValueError("HANDOFF_COUNT")
    print("SYNTHETIC_CROSS_JOB_HANDOFF=PASS")
    (root / "site/assets/app.js").write_bytes(b"tampered")
    try:
        verify_handoff(Q, root / "site", manifest, expected)
    except ValueError:
        print("SYNTHETIC_CROSS_JOB_TAMPER_DENIED=PASS")
    else:
        raise ValueError("TAMPER_ACCEPTED")


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        stage(Path(sys.argv[2]))
    elif sys.argv[1] == "check":
        check(Path(sys.argv[2]), os.environ["EXPECTED_MANIFEST"])
    else:
        raise SystemExit(2)
