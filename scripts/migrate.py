"""Preview one personal Skill move. Apply only the exact reviewed plan."""
import argparse
import hashlib
import json
import os
import stat
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def tree(root):
    require((root / "SKILL.md").is_file(), f"Missing SKILL.md: {root}")
    rows = []
    def visit(folder):
        for path in sorted(folder.iterdir()):
            info = path.lstat()
            require(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)()
                    and not getattr(info, "st_file_attributes", 0) & 1024
                    and path.name != ".git", f"Manual review: {path}")
            value = None
            if stat.S_ISDIR(info.st_mode):
                visit(path)
            else:
                require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Special file: {path}")
                h = hashlib.sha256()
                with path.open("rb") as stream:
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        h.update(block)
                value = h.hexdigest()
            rows.append((str(path.relative_to(root)), info.st_mode, value))
    visit(root)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def plain(path):
    value = path.expanduser().absolute()
    require(value.resolve() == value and not value.is_symlink(), f"Check linked path: {value}")
    return value


def move(src, dst):
    require(not os.path.lexists(dst), f"Occupied: {dst}")
    src.rename(dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("library", type=Path)
    parser.add_argument("--backup", type=Path, help="Existing private folder outside Skill roots for identical copies")
    parser.add_argument("--apply", help="Plan ID returned by preview")
    args = parser.parse_args()
    src, library = plain(args.source), plain(args.library)
    require(src.is_dir() and library.is_dir() and not src.name.startswith(".")
            and src.name != "skill-manager" and src not in Path(__file__).resolve().parents, "Invalid source or library")
    dst = plain(library / src.name)
    require(src != dst and src not in dst.parents and dst not in src.parents, "Overlapping paths")
    digest = tree(src)
    existing = dst.exists()
    saved = dst
    if existing:
        require(tree(dst) == digest, "Conflicting versions. Leave both in place.")
        require(args.backup, "Identical copy. Specify --backup outside all discovery roots.")
        folder = plain(args.backup)
        require(folder.is_dir() and all(folder != p and p not in folder.parents
                for p in (src.parent, library)), "Unsafe backup directory")
        saved = plain(folder / src.name)
    require(not os.path.lexists(saved) and saved.parent.stat().st_dev == src.stat().st_dev,
            "Backup occupied or cross-device move")
    plan = dict(source=str(src), move_to=str(saved), link_to=str(dst), fingerprint=digest)
    token = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    print(json.dumps(dict(plan, plan_id=token), ensure_ascii=False), flush=True)
    if args.apply is None:
        return
    require(args.apply == token, "Changed plan. Preview again.")
    move(src, saved)
    linked = False
    try:
        src.symlink_to(dst, target_is_directory=True)
        linked = True
        require(src.resolve(strict=True) == dst and tree(dst) == digest
                and (not existing or tree(saved) == digest), "Verification failed")
    except BaseException:
        if linked and src.is_symlink() and os.readlink(src) == str(dst):
            src.unlink()
        move(saved, src)
        raise
    print("Verified")


if __name__ == "__main__":
    main()
