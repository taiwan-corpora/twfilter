# /// script
# requires-python = ">=3.14"
# ///

import filecmp
import shutil
import sys
from pathlib import Path

if sys.version_info < (3, 14):
    sys.exit("Python 3.14 or later is required")

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "python"
DATA = ROOT / "lib/twfilter/data"
TARGET_DATA = PACKAGE / "src/twfilter/data"
LEGAL = ("LICENSE", "NOTICES.md", "licenses/APACHE-2.0.txt")


def pairs() -> list[tuple[Path, Path]]:
    result = [
        (path, TARGET_DATA / path.name)
        for path in sorted(DATA.iterdir())
        if path.is_file()
    ]
    result += [(ROOT / name, PACKAGE / name) for name in LEGAL]
    return result


def stale() -> list[str]:
    expected = {target for _, target in pairs()}
    problems = [
        str(target)
        for source, target in pairs()
        if not target.exists() or not filecmp.cmp(source, target, shallow=False)
    ]
    if TARGET_DATA.exists():
        problems += [
            str(path) for path in TARGET_DATA.iterdir() if path not in expected
        ]
    return problems


def sync() -> None:
    TARGET_DATA.mkdir(parents=True, exist_ok=True)
    expected = set()
    for source, target in pairs():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        expected.add(target)
    for path in TARGET_DATA.iterdir():
        if path not in expected:
            path.unlink()


if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        problems = stale()
        if problems:
            sys.exit(
                "out of sync with lib/twfilter/data and the legal files; run python3 tools/sync_python_package.py:\n"
                + "\n".join(problems)
            )
        print("python/ holds the tables and legal files of the gem")
    else:
        sync()
        print(f"copied {len(pairs())} files into python/")
