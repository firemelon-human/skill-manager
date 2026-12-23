"""List directly installed skills. Never execute or change them."""
import argparse
import json
from pathlib import Path


def metadata(path):
    result = {}
    with path.open(encoding="utf-8-sig") as stream:
        if stream.readline(8192).strip() != "---":
            return result
        for _ in range(80):
            line = stream.readline(8192)
            if not line or line.strip() in ("---", "..."):
                break
            key, _, value = line.partition(":")
            value = value.strip()
            if key in ("name", "description") and value and value[0] not in "|>":
                result[key] = value.strip("\"'")
    return result


def inventory(roots):
    files, issues = {}, []
    for root in roots:
        try:
            entries = sorted(root.expanduser().iterdir())
        except (OSError, RuntimeError) as error:
            issues.append(str(error))
            continue
        for entry in entries:
            path = entry / "SKILL.md"
            try:
                entry.resolve(strict=True)
                try:
                    real = path.resolve(strict=True)
                except (FileNotFoundError, NotADirectoryError):
                    if path.is_symlink():
                        issues.append("Broken link: " + str(path))
                    continue
                if not real.is_file():
                    continue
                if real not in files:
                    files[real] = dict(metadata(real), source=str(real), paths=[])
                if str(path) not in files[real]["paths"]:
                    files[real]["paths"].append(str(path))
            except (OSError, UnicodeError, RuntimeError) as error:
                issues.append(f"{path}: {error}")
    return dict(count=len(files), skills=list(files.values()), issues=issues)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs="+")
    print(json.dumps(inventory(parser.parse_args().roots), ensure_ascii=False, indent=2))
