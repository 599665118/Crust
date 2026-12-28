"""Regenerate receipt.json deterministically, offline. Stdlib only."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
FILES = ["README.md", "quote_display.py", "quote_display.crust",
         "fixtures.json", "test_quote_display.py", "run.py"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "test_quote_display", "-v"],
        cwd=HERE, capture_output=True, text=True)
    receipt = {
        "slot": "LIB-04",
        "issue": "https://github.com/Solizardking/Crust/issues/1007",
        "offline": True,
        "network_calls": 0,
        "python": sys.version.split()[0],
        "tests": {
            "command": "python3 -m unittest test_quote_display -v",
            "exit_code": proc.returncode,
            "result": "pass" if proc.returncode == 0 else "fail",
            "tail": proc.stderr.strip().splitlines()[-3:],
        },
        "sha256": {name: sha256(HERE / name) for name in FILES},
    }
    (HERE / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    sums = "".join(f"{receipt['sha256'][n]}  {n}\n" for n in FILES)
    sums += f"{sha256(HERE / 'receipt.json')}  receipt.json\n"
    (HERE / "SHA256SUMS").write_text(sums)
    print(proc.stderr)
    print("receipt.json and SHA256SUMS written")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
