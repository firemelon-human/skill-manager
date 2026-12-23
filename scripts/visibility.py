"""Client-specific manual invocation policies. No filesystem writes here."""
import json
import re

OVERRIDES = {"claude", "codebuddy", "workbuddy"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def frontmatter(text, rules):
    """Only patch unambiguous boolean fields, preserving body, comments and CRLF."""
    match = re.match(r"\A(---\r?\n)(.*?)(^---[ \t]*(?:\r?\n|$))", text, re.M | re.S)
    require(match, "Expected YAML frontmatter")
    nl = match[1][3:]
    lines = match[2].splitlines(keepends=True)
    require(not any(re.match(r"^\t|^\s*<<:|^\s*['\"](?:metadata|opencode/autoinvoke|disable-model-invocation)['\"]", x)
                    for x in lines), "Review complex YAML keys")

    def put(key, value, indent="", start=0, end=None):
        end = len(lines) if end is None else end
        field = indent + key
        indices = [i for i in range(start,end) if re.match(re.escape(field) + r"[ \t]*:", lines[i])]
        require(len(indices) <= 1, "Duplicate field: " + key)
        if not indices:
            lines.insert(end, field + ": " + value + nl)
            return
        i = indices[0]
        m = re.fullmatch(r"([^:]+:[ \t]*)(?:true|false)([ \t]*(?:#[^\r\n]*)?\r?\n)", lines[i])
        require(m, "Review non-boolean " + key)
        lines[i] = m[1] + value + m[2]

    if "portable" in rules:
        put("disable-model-invocation", "true" if rules["portable"] == "manual" else "false")
    if "opencode" in rules:
        positions = [i for i,line in enumerate(lines) if re.match(r"^metadata\s*:", line)]
        require(len(positions) <= 1, "Duplicate metadata")
        if not positions:
            positions.append(len(lines))
            lines.append("metadata:" + nl)
        index = positions[0]
        require(re.fullmatch(r"metadata *: *(?:#[^\r\n]*)?\r?\n", lines[index]), "Review inline metadata")
        end = next((i for i in range(index+1,len(lines)) if re.match(r"^[^\s#]",lines[i])),len(lines))
        children = [x for x in lines[index+1:end] if x.strip() and not x.lstrip().startswith("#")]
        indent = "  "
        if children:
            child = re.match(r"^( +)[\w./-]+ *:", children[0])
            require(child, "Review metadata structure")
            indent = child[1]
        put("opencode/autoinvoke", "false" if rules["opencode"] == "manual" else "true",
            indent,index+1,end)
    return match[1] + "".join(lines) + text[match.start(3):]


def gemini(settings, name, mode, commands, source, snapshot, write, actions):
    """Gemini native disable plus an explicit, namespaced request to read the manual."""
    disabled = settings.get("skills", {}).get("disabled", [])
    require(isinstance(disabled,list) and all(isinstance(x,str) for x in disabled), "Review skills.disabled")
    command = commands / "sm" / (name + ".toml")
    prompt = ("请在当前权限范围内读取 " + str(source / "SKILL.md") +
              "，相对路径按该文件所在目录解析。仅按用户本次明确请求处理，不启用已禁用的工具。用户请求：{{args}}")
    require(not any(c in str(source) for c in ("{","}","\n","\r")), "Unsafe command path")
    template = '# skill-manager\ndescription = "Read ' + name + ' instructions"\nprompt = ' + json.dumps(prompt,ensure_ascii=False) + '\n'
    current = snapshot(command)
    require(current is None or current == {"text":template}, f"Command edited or occupied: {command}")
    present = any(x.lower()==name for x in disabled)
    if mode == "manual":
        require(not present or current, f"Already disabled independently: {name}")
        if not present:
            settings.setdefault("skills",{})["disabled"] = disabled + [name]
        write(command,template,"gemini-command")
    else:
        if present:
            require(current, f"Not disabled by Manager: {name}")
            settings["skills"]["disabled"] = [x for x in disabled if x.lower()!=name]
        if current:
            actions.append(dict(path=str(command),before=current,after=None,kind="gemini-command-remove"))
