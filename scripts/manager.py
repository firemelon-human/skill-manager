"""Local skill library. No daemon, network calls or third-party dependencies."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from inventory import inventory
from visibility import OVERRIDES, frontmatter, gemini

HOME = Path.home().resolve()
BASE = HOME / ".skill-manager"
STATE = BASE / "plan.json"
SELF = Path(__file__).resolve().parents[1]
ROOTS = {
    "claude": Path(os.environ.get("CLAUDE_CONFIG_DIR") or HOME / ".claude") / "skills",
    "codex": HOME / ".agents/skills",
    "antigravity": HOME / ".gemini/config/skills",
    "gemini": HOME / ".gemini/skills",
    "codebuddy": HOME / ".codebuddy/skills",
    "workbuddy": HOME / ".workbuddy/skills",
    "opencode": HOME / ".config/opencode/skills",
    "pi": HOME / ".pi/agent/skills",
}
CODEX = Path(os.environ.get("CODEX_HOME") or HOME / ".codex") / "skills"
ALTERNATE = {"codex": [CODEX], "antigravity": [
    HOME / ".gemini/antigravity/skills", HOME / ".gemini/antigravity-cli/skills",
    HOME / ".gemini/skills", HOME / ".agents/skills"]}
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def roots(client):
    return [ROOTS[client], *ALTERNATE.get(client, [])]


def discover():
    return {k: [str(r) for r in roots(k)] for k in ROOTS
            if (CODEX if k == "codex" else ROOTS[k]).parent.is_dir()
            or (k == "antigravity" and (HOME / ".gemini/antigravity-cli").is_dir())}


def snapshot(path):
    if path.is_symlink():
        return {"link": os.readlink(path)}
    if not path.exists():
        return None
    check(path.is_file() and path.stat().st_nlink == 1, f"Unsafe file: {path}")
    return {"text": path.read_bytes().decode("utf8")}


def validate_path(path):
    check(path.is_absolute() and path.parent.resolve() == path.parent,
          f"Check redirected directory: {path.parent}")


def codex_policy(raw, manual):
    value = "false" if manual else "true"
    check(not re.search(r"(?m)^\s*(?:---|\.\.\.)|[&*!]|['\"](?:policy|allow_implicit_invocation)['\"]|^\s*<<:", raw),
          "Review complex openai.yaml manually")
    headers = list(re.finditer(r"(?m)^policy *:(.*)$", raw))
    check(len(headers) <= 1, "Duplicate policy")
    if not headers:
        check("allow_implicit_invocation" not in raw and "policy:" not in raw, "Unexpected policy")
        return raw + ("\n" if raw and not raw.endswith("\n") else "") + "policy:\n  allow_implicit_invocation: " + value + "\n"
    header = headers[0]
    check(not header[1].split("#")[0].strip(), "Inline policy needs review")
    tail = raw[header.end():]
    end = re.search(r"(?m)^[^\s#]", tail)
    block = tail[:end.start()] if end else tail
    fields = list(re.finditer(r"(?m)^ +allow_implicit_invocation *: *(true|false)(?= *(?:#.*)?$)", block))
    if fields:
        check(len(fields) == 1 and block.count("allow_implicit_invocation") == 1, "Duplicate policy key")
        i, j = fields[0].span(1)
        return raw[:header.end()] + tail[:i] + value + tail[j:]
    check(not block.strip(), "Existing policy needs review")
    return raw[:header.end()] + "\n  allow_implicit_invocation: " + value + tail


def build(plan, only=None):
    clients = plan["clients"]
    check(isinstance(clients, list) and clients and all(c in discover() for c in clients), "Check clients")
    check(set(plan) <= {"clients","share","sync_new","exclude","scenes","visibility","pi_shared","antigravity_shared"}, "Unknown plan field")
    if only is not None:
        check(NAME.fullmatch(only) and only != "skill-manager" and plan.get("share")==[only]
              and not plan.get("scenes") and not plan.get("sync_new"), "Single-tool plan must only share the named tool")
    scenes = plan.get("scenes", {})
    exclude = set(plan.get("exclude", []))
    sources, conflicts, warnings, actions = {}, set(), [], []
    locations = list(dict.fromkeys(r for c in clients for r in roots(c)))
    for root in locations:
        if not root.is_dir():
            continue
        for p in root.iterdir():
            if only and p.name != only:
                continue
            if p.name in exclude or not NAME.fullmatch(p.name) or not (p / "SKILL.md").is_file():
                continue
            real = p.resolve()
            if real != sources.setdefault(p.name, real):
                conflicts.add(p.name)
    for name in conflicts:
        sources.pop(name)
        warnings.append("Different copies: " + name)
    check("skill-manager" not in conflicts and sources.get("skill-manager", SELF) == SELF,
          "Existing Manager differs; run the installed copy")
    sources["skill-manager"] = SELF
    shared = set(plan.get("share", [])) | (set() if only else {"skill-manager"})
    for client in clients:
        for path in roots(client):
            check(path.is_absolute(), "Absolute client root required")
    if plan.get("sync_new") is True:
        # Overlapping discovery roots do not grant permission to export another client's library.
        approved = {ROOTS[c] for c in clients}
        if "codex" in clients:
            approved.add(CODEX)
        shared.update(n for n, src in sources.items() if src.parent in approved
                      and not (src / ".git").exists() and not (src / "SKILL.md").is_symlink())
    check(not (exclude & (shared | set(scenes))), "Excluded target")
    def write(path, text, kind):
        validate_path(path)
        before = snapshot(path)
        check(not before or "text" in before, f"Refuse linked file: {path}")
        after = {"text": text}
        if before != after:
            actions.append(dict(path=str(path), before=before, after=after, kind=kind))

    policies = plan.get("visibility", {})
    headers = {}
    for client in ("pi","antigravity","opencode"):
        for name, mode in policies.get(client, {}).items():
            check(mode in ("auto","manual"), "Invalid mode")
            fields = headers.setdefault(name,{})
            if client == "opencode":
                fields[client] = mode
                continue
            consent = client + "_shared"
            check(isinstance(plan.get(consent),list) and name in plan[consent],
                  f"{client} changes a portable field. Confirm affected clients and list {name} in {consent}")
            check(fields.get("portable",mode) == mode, f"Pi and Antigravity share one field: {name}")
            fields["portable"] = mode
            warnings.append(f"{name}: {client} changes disable-model-invocation for all readers of this field")
            if mode == "manual":
                for other in OVERRIDES:
                    check(policies.get(other, {}).get(name) != "auto",
                          f"{name}: portable manual can override {other} auto")
    for name, scene in scenes.items():
        dest = BASE / "entries" / name
        check(NAME.fullmatch(name) and name != "skill-manager" and name not in conflicts and
              sources.get(name, dest) == dest, f"Existing entry needs manual merge: {name}")
        description = scene["description"]
        check(description.strip() and scene["tools"], "Empty scene")
        body = ["---", "name: " + name, "description: " + json.dumps(description, ensure_ascii=False),
                "---", "", "只读与当前需求匹配的说明。路径从本机用户主目录开始解析。需要显式调用或授权时请用户点名，不自行启动受限工具。"]
        for tool, when in scene["tools"].items():
            check(tool in sources and tool not in scenes and tool != "skill-manager" and when.strip(),
                  f"Missing or recursive tool: {tool}")
            path = sources[tool] / "SKILL.md"
            check(path.is_file(), f"Missing: {path}")
            body.append(f"- {when} → {tool}，读取 ~/{path.relative_to(HOME).as_posix()}")
            shared.add(tool)
        file = dest / "SKILL.md"
        if file.exists():
            lines = file.read_bytes().splitlines(keepends=True)
            check(lines and lines[-1].strip() == marker(b"".join(lines[:-1])).strip(),
                  f"Entry edited outside Manager: {name}")
        raw = frontmatter("\n".join(body) + "\n", headers.get(name,{})).encode()
        write(file, (raw + marker(raw)).decode(), "scene")
        sources[name] = dest
        shared.add(name)

    for name in sorted(shared):
        check(name in sources and NAME.fullmatch(name), f"Missing or conflicting: {name}")
        src = sources[name]
        if name not in scenes:
            header = (src / "SKILL.md").read_text(encoding="utf-8-sig").split("---", 2)
            if len(header) != 3 or not all(re.search(r"(?m)^" + key + r": *\S", header[1])
                                           for key in ("name", "description")):
                warnings.append(f"Check name/description before sharing: {name}")
            if len(header)==3:
                delegates = re.findall(r"""(?i)call the skill tool with ["'`]+([a-z0-9-]+)""", header[2])
                for dependency in delegates:
                    if dependency not in shared:
                        warnings.append(f"{name}: verify delegated Skill {dependency} in each client")
        for client in clients:
            candidates = [r / name for r in roots(client)]
            occupied = [p for p in candidates if os.path.lexists(p)]
            if occupied:
                check(all(p.resolve() == src for p in occupied), f"Conflict: {occupied}")
                continue
            dst = candidates[0]
            validate_path(dst)
            check(dst not in src.parents and src not in dst.parents, "Recursive link")
            actions.append(dict(path=str(dst), before=None, after={"link": str(src)}, kind=client))
    for name, fields in headers.items():
        check(name in shared and name != "skill-manager", "Invalid Skill")
        if name not in scenes:
            source = sources[name] / "SKILL.md"
            validate_path(source)
            check(not source.is_symlink(), f"Linked metadata: {source}")
            write(source, frontmatter(source.read_bytes().decode(), fields), "frontmatter")
    for client, rules in policies.items():
        check(client in clients and client in ROOTS, "Unsupported visibility client")
        if client in OVERRIDES or client == "gemini":
            file = ROOTS[client].parent / "settings.json"
            validate_path(file)
            check(not file.is_symlink(), "Review linked settings")
            raw = file.read_text(encoding="utf8") if file.exists() else "{}"
            settings = json.loads(raw)
            if client in OVERRIDES:
                overrides = settings.setdefault("skillOverrides", {})
        for name, mode in rules.items():
            check(name in shared and mode in ("auto","manual") and name != "skill-manager", "Invalid rule")
            if name not in scenes:
                source = sources[name] / "SKILL.md"
                check(not source.is_symlink(), f"Linked metadata: {source}")
                header = source.read_text(encoding="utf8").split("---", 2)
                check(len(header) == 3 and re.search(r"(?m)^name: *['\"]?" + re.escape(name) + r"['\"]? *$",header[1]),
                      f"Verify invocation name: {name}")
            if client == "antigravity" and name not in scenes and mode == "manual":
                check(not re.search(r"(?mi)^disable-slash-command: *true\b", header[1]),
                      f"{name}: slash command is disabled")
            if client in ("pi","opencode","antigravity"):
                continue
            if client == "gemini":
                if mode == "manual":
                    warnings.append(f"{name}: native Gemini activation disabled; /sm:{name} reads the manual only")
                commands = file.parent / "commands"
                validate_path(commands / "sm" / (name+".toml"))
                gemini(settings,name,mode,commands,sources[name],snapshot,write,actions)
                continue
            if client in OVERRIDES:
                if mode == "auto" and name not in scenes and "portable" not in headers.get(name,{}):
                    check(not re.search(r"(?mi)^disable-model-invocation: *true\b", header[1]),
                          f"{name}: shared header may override {client} auto")
                overrides[name] = "user-invocable-only" if mode == "manual" else "on"
            else:
                policy = sources[name] / "agents/openai.yaml"
                validate_path(policy)
                check(not policy.is_symlink(), "Review linked policy")
                raw = policy.read_bytes().decode() if policy.exists() else ""
                check(not re.search(r"(?m)^[{[]", raw), "Review flow-style YAML")
                write(policy, codex_policy(raw, mode == "manual"), "codex-policy")
        if (client in OVERRIDES or client == "gemini") and json.loads(raw) != settings:
            write(file, encode(settings).decode(), client+"-policy")
    if not only:
        write(STATE, encode(plan).decode(), "plan")
    check(len({os.path.normcase(a["path"]) for a in actions}) == len(actions), "Duplicate destination")
    return actions, warnings


def marker(raw):
    return f"<!-- skill-manager {digest(raw)} -->\n".encode()


def change(item, reverse=False):
    path = Path(item["path"])
    validate_path(path)
    old, new = item["before"], item["after"]
    if reverse:
        old, new = new, old
    check(snapshot(path) == old, f"Changed since preview: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if new is None:
        path.unlink()
    elif "link" in new:
        path.symlink_to(new["link"], target_is_directory=True)
    else:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(new["text"].encode())
        try:
            if old is None:
                os.link(tmp, path)
            else:
                tmp.chmod(path.stat().st_mode & 0o777)
                check(snapshot(path) == old, f"Changed: {path}")
                tmp.replace(path)
        finally:
            if tmp.exists():
                tmp.unlink()


def run(plan, apply=None, only=None):
    actions, warnings = build(plan, only)
    inputs = {}
    for item in actions:
        if item["after"] and "link" in item["after"]:
            target = Path(item["after"]["link"]) / "SKILL.md"
            if target.is_file():
                inputs[str(target)] = digest(target.read_bytes())
    token = digest(encode([only,plan,actions,warnings,inputs]))
    print(encode(dict(changes=[(a["kind"],a["path"],(a["after"] or {}).get("link")) for a in actions],
                      warnings=warnings, plan_id=token)).decode())
    if not apply:
        return token
    check(apply == token, "Plan changed; review again")
    if not actions:
        return token
    journal = BASE / "backups"
    validate_path(journal / "record")
    journal.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=journal, suffix=".json", delete=False) as f:
        f.write(encode(actions))
    print("Local recovery record:", f.name)
    done = []
    folders = set()
    record = Path(f.name)
    try:
        for action in actions:
            for folder in Path(action["path"]).parents:
                if folder.exists():
                    break
                folders.add(str(folder))
            change(action)
            done.append(action)
        for action in actions:
            p = Path(action["path"])
            check(snapshot(p) == action["after"], f"Verify: {p}")
            if action["after"] and "link" in action["after"]:
                check((p / "SKILL.md").is_file(), f"Broken link: {p}")
        receipt = {"hash":digest(record.read_bytes()), "folders":sorted(folders)}
        with record.with_suffix(".done").open("xb") as flag:
            flag.write(encode(receipt))
    except BaseException:
        for action in reversed(done):
            try:
                change(action, True)
            except Exception as e:
                print("Manual recovery:", e, file=sys.stderr)
        raise
    return token


def undo(apply=None):
    """Revert the most recent completed sync only, after a full conflict check."""
    directory = BASE / "backups"
    validate_path(directory / "record")
    flags = sorted(directory.glob("*.done"), key=lambda p:p.stat().st_mtime_ns)
    if not flags:
        check(not apply, "No completed batch")
        print(encode(dict(changes=[],status="Nothing to undo")).decode())
        return
    flag = flags[-1]
    record = flag.with_suffix(".json")
    check(not flag.is_symlink() and not record.is_symlink(), "Refuse redirected record")
    receipt = json.loads(flag.read_bytes())
    data = record.read_bytes()
    check(digest(data) == receipt["hash"], "Changed recovery record")
    actions = list(reversed(json.loads(data)))
    conflicts = []
    for item in actions:
        path = Path(item["path"])
        validate_path(path)
        check(HOME in path.parents and ".." not in path.parts, "Outside home; review manually")
        if snapshot(path) != item["after"]:
            conflicts.append(str(path))
    token = digest(encode([str(flag),receipt,"undo"]))
    print(encode(dict(batch=record.name, changes=[(a["kind"],a["path"]) for a in actions],
                      conflicts=conflicts,plan_id=None if conflicts else token)).decode())
    check(not conflicts,"Files changed after sync. Nothing restored.")
    if not apply:
        return
    check(token == apply, "Undo target changed. Preview again.")
    restored = []
    try:
        for action in actions:
            change(action, True)
            restored.append(action)
        for action in actions:
            check(snapshot(Path(action["path"])) == action["before"], "Restore verification failed")
        flag.rename(flag.with_suffix(".undone"))
    except BaseException:
        for action in reversed(restored):
            try:
                change(action)
            except Exception as e:
                print("Manual recovery:", e, file=sys.stderr)
        raise
    for folder in sorted(receipt["folders"],key=len,reverse=True):
        path = Path(folder)
        if HOME in path.parents and path.resolve()==path and any(path in Path(a["path"]).parents for a in actions):
            try:
                path.rmdir()  # only an empty folder created by this batch
            except OSError:
                pass
    print("Restored",record.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["scan","sync","undo"])
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--apply")
    parser.add_argument("--only", help="Apply a single-tool plan without installing Manager or changing saved rules")
    args = parser.parse_args()
    if args.command == "undo":
        check(not args.only and not args.plan,"Undo only accepts a preview ID")
        undo(args.apply)
    elif args.command == "scan":
        found = discover()
        dirs = {r for c in found for r in roots(c) if r.is_dir()}
        if (HOME / ".agents/skills").is_dir():
            dirs.add(HOME / ".agents/skills")
        print(encode(dict(clients=found, saved=STATE.exists(), **inventory(sorted(dirs)))).decode())
    else:
        check(args.only is None or (args.only and args.plan), "--only requires a named tool and --plan")
        run(json.loads((args.plan or STATE).read_text(encoding="utf8")), args.apply, args.only)
