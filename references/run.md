# Manager 执行手册

以下命令由 Agent 在 Manager 所在目录执行。Python 3.9 以上，仅标准库。Windows 可用对应的 Python 启动器，需有创建目录符号链接的权限。

## 确定一份稳定的源文件

`python3 -B scripts/manager.py scan` 返回候选客户端、路径、只读清单和是否有保存的方案。个人库的直接子目录按 SKILL.md 真实路径去重。嵌套及托管来源仅供补查。默认识别 Claude Code、Codex、Antigravity CLI、Gemini CLI、WorkBuddy、CodeBuddy、OpenCode、Pi 的常见目录。环境变量 CLAUDE_CONFIG_DIR、CODEX_HOME 也会影响路径。仅选择实际在用且已确认能读这些目录的客户端。

已装在稳定位置的 Manager 用自身真实目录做源，其他端建同名链接。从任一链接运行都回到这一份。不要搬动正在执行的脚本。若用户从下载或临时目录试用，经同意先将核对过的包文件放入一个未占用的稳定个人目录，再从那里运行。不要把项目根或附带私有文件的目录链接出去。若已存在另一份 Manager，先比较，优先从已安装的那一份运行。

Antigravity CLI 主目录用 ~/.gemini/config/skills，另查旧目录、~/.gemini/skills 和 ~/.agents/skills，未选择其他端时不从这些兼容路径自动向外分发。Codex 已有 ~/.codex/skills 同名工具时复用，否则写到 ~/.agents/skills。该目录可能被其他客户端直接发现，务必说明影响，不能满足独立范围时排除该项。不支持的布局、隐藏目录、特殊名称、配置重定向或链接权限不足先报告。不得自动覆盖冲突、插件、系统项、项目专用项或客户端安装器托管的内容。

## 为本机拟定方案

在私人临时文件中写 UTF-8 JSON，已有方案以它为底稿保留其他规则。下例假定 voice、chart 已在所选个人库中，名称为目录名。实际只写真实存在的工具。

```json
{
  "clients": ["claude", "codex"],
  "sync_new": true,
  "share": ["voice", "chart"],
  "exclude": [],
  "scenes": {
    "video": {
      "description": "制作短视频，需要旁白或图表画面时使用",
      "tools": {"voice": "需要录制旁白", "chart": "需要把数据画成图表"}
    }
  },
  "visibility": {
    "claude": {"voice": "manual", "chart": "manual"},
    "codex": {"voice": "manual", "chart": "auto"}
  }
}
```

- clients 是同一共享组，组内共享 Manager、场景和选中的工具。仅共享 Manager 就只填 clients。sync_new 为 true 才将组内直接安装的普通工具也纳入，包括当前已有和将来新增的。提前说明范围。遇到特殊来源、敏感工具或不应共享的项先加入 exclude。share 可显式指定已核实的链接来源，如迁移到中立目录的工具。需要部分共享时关闭 sync_new 并明确列举。移出清单不会自动撤销已有链接。
- scenes 在 ~/.skill-manager/entries 生成入口，并链接到各端。已有手写入口不得覆盖，按授权用入口模板局部合并，或另选空闲名。已生成入口带内容校验，外部编辑后先比较差异。以真实需求写规则，避免循环。手动触发要求不能用读取路径绕过。
- visibility 只写授权的字段。支持 claude、codex、workbuddy、codebuddy、opencode、pi、antigravity、gemini。自动与手动分别用 auto、manual。缺省保留，撤销时显式改回 auto。先读[客户端差异](clients.md)。Pi 或 Antigravity CLI 须另设对应顶层字段 `"pi_shared": ["voice"]` 或 `"antigravity_shared": ["voice"]`，明确授权改通用字段；Gemini CLI 须说明原生禁用与自定义命令的区别。同一份源文件的通用字段可能影响未选客户端。不得用后续自动补链授权来更改可见性。

## 只配置一个工具

用户只要安装一项、不给其他客户端安装 Manager 时，用 `sync --only 工具名 --plan "临时方案.json"`。share 只写这一项，不设置 scenes 和 sync_new，允许设置该项的 visibility。预览与 --apply 都要带 --only。不会改写已保存方案；若已保存方案与本次冲突，说明下次同步可能恢复旧规则。检查转调工具和资源路径。脚本仅提示部分直接调用形式，不能证明依赖齐全。

## 预览、执行、再验证

```sh
python3 -B scripts/manager.py sync --plan "本机方案.json"
python3 -B scripts/manager.py sync --plan "本机方案.json" --apply "预览返回的plan_id"
```

核对变更清单、源路径和警告。缺少 name 或 description 的条目先核查或排除，链接成功也可能不被客户端收录，确认后执行同一份方案。保存的是 ~/.skill-manager/plan.json，里面只有本机规则。初次执行后再次运行时，直接用以下两条命令预览和应用已批准的范围。

```sh
python3 -B scripts/manager.py sync
python3 -B scripts/manager.py sync --apply "本次预览返回的plan_id"
```

若本次只有已授权的新工具链接或缺失链接，直接补齐。检查新来源是否可信，防止把项目、插件或私人内容分享出去。已存在的同名不同副本先保留。发现配置漂移、源路径变化或用户主动取消的链接先核对，勿擅自恢复。新场景、调用策略变化、扩展客户端范围用更新后的完整方案重新预览。不要把扫描到的任意配置当成用户授权。

执行后再跑 scan 和 sync 预览，确认每端解析到相同源文件，入口按条件只读所需分支，手动工具仍能点名。预览无变化代表文件一致。另开可用客户端测试相关请求、无关请求、显式调用，不能靠文件存在断言生效。

运行错误会尝试逆序回退。恢复记录在 ~/.skill-manager/backups，可能含原始设置，不上传、不打印内容。手动恢复时按记录逆序，仅在现状与 after 相同时恢复 before；原来不存在的只移除本次创建的文件或链接，绝不递归删除目标。遇到冲突保留双方，说明未完成的项。

## 撤销最近一次同步

运行 `python3 -B scripts/manager.py undo`，只预览最新成功且尚未撤销的同步批次，包含 --only 单项操作。用本地记录核对用户指的是哪一批，不展示完整配置或密钥。没有记录就停下。出现冲突整批不动，说明变更文件，不强制覆盖。

说明会撤销哪些入口、配置、共享链接和保存的方案。用户确认后执行 `python3 -B scripts/manager.py undo --apply "刚才的plan_id"`。复核变化，提醒重新加载客户端。要再退一批，重新预览和确认。仅支持带完成标记的新批次和用户主目录内的改动，不自动撤销独立安装、手工编辑或 [migrate.py 搬迁](migration.md)。备份记录仍保留在本机。不要对来路不明的恢复记录执行命令。
