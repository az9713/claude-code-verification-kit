"""A change must not be able to modify its own check. Take app/ and data/ from the working tree,
but take tests/ and tools/ from the BASE branch. Usage: python tools/verify_trusted.py [base=main]"""
import io
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(base="main"):
    # `git -C ROOT archive` takes paths relative to this folder, also when the folder is inside a larger repo
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", base, "tests", "tools"], capture_output=True)
    if archive.returncode:
        sys.exit(f"cannot read checks from {base}: {archive.stderr.decode(errors='replace').strip()}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for folder in ("app", "data"):
            shutil.copytree(ROOT / folder, Path(tmp) / folder)
        tarfile.open(fileobj=io.BytesIO(archive.stdout)).extractall(tmp, filter="data")
        (Path(tmp) / ".claude").mkdir()
        print(f"checks come from '{base}', code comes from the working tree")
        return subprocess.run([sys.executable, "tools/verify.py"], cwd=tmp).returncode


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
