# 每个客户端怎样收起小工具

`manual` 的目标是减少默认候选，同时保留用户点名的路径。隐藏不是权限控制。不要解除用户原来的禁用、权限或信任设置。先核对实际加载的版本、同名副本和更高优先级的项目设置。

| 客户端 | Manager 写入的位置 | 如何验证 |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | 支持 skillOverrides 的版本在个人 settings.json 按名设 user-invocable-only | 新会话输入 /voice |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | 工具 agents/openai.yaml 的 policy.allow_implicit_invocation 为 false | 新会话输入 $voice |
| [WorkBuddy、CodeBuddy](https://www.codebuddy.cn/docs/enterprise/219307390043959296) | 各自 ~/.workbuddy 或 ~/.codebuddy 的 settings.json 中 skillOverrides 按名设置 user-invocable-only | 在各端 /skills 核对 user-only，点名试用。该状态控制清单，不保证阻止已知名称的调用 |
| [OpenCode V2](https://opencode.ai/docs/skills/) | SKILL.md 顶部 metadata 下的 opencode/autoinvoke 为 false | 技能仍注册，autoinvoke 为 false，可按 ID 显式加载 |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) | SKILL.md 顶部 disable-model-invocation 为 true | /reload 后试 /skill:voice |
| [Antigravity CLI](https://antigravity.google/docs/skills/) | 与 Pi 共用 disable-model-invocation。不能使用 disable-slash-command，后者会关闭手动入口 | 输入 /工具名，避开内置命令名，修改后开新会话 |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | settings.json 的 skills.disabled 加入名称，另建[自定义命令](https://geminicli.com/docs/cli/custom-commands/) | 重启后输入 /sm:voice 加需求。它请求读取原说明，不执行原生 activate_skill，也不会获得额外目录权限 |

## 共享时的限制

Pi 与 Antigravity CLI 使用同一个通用字段，不能在同一文件上取相反值。即使只在 Pi 设置，也可能改变 Claude、WorkBuddy、CodeBuddy 或其他读取同一文件的客户端。先列出受影响的真实路径和客户端，明确取得同意后将对应名称加入对应方案顶层 pi_shared 或 antigravity_shared 数组。不接受连带影响时不写 Pi 规则。若要求其中一个手动、Claude 或两个 Buddy 自动，脚本会拒绝冲突。OpenCode V2 的专用字段优先于通用字段。只改 OpenCode 不会写 Pi 字段。

Gemini CLI 是兼容模式。先明确告诉用户会禁用原生激活，征得同意后使用。改回 auto 只撤销 Manager 管理的同名禁用和未编辑的命令。命令冲突、已被用户禁用、来源不明或权限不足时保留原状。读取项目外的文件时，需用户允许访问该工具的实际目录。Gemini CLI 可用 --include-directories 指定这一个目录。不要自动授权整个家目录。两个 Buddy 在非交互模式下也可能拒绝读取，请在交互模式下核准。能看见斜杠命令不保证有权读取正文。

更改后，先检查原文件、入口、链接，再开新会话分别测普通请求和显式点名。未测的标为待验证。不同版本、YAML 复杂结构、JSON 注释或自定义路径不兼容时，停止该项，不重写整份文件来绕过失败。

## 验证范围

以下为 macOS 上的测试范围，不代表所有客户端版本。

- Claude Code 和 Codex 通过本地模拟响应检查请求。Pi 经实际加载器检查注册及提示词，OpenCode V2 经本机服务检查注册和 autoinvoke。
- WorkBuddy 内置 CLI 2.185.0、CodeBuddy 2.191.6 和 Gemini CLI 0.74.1 使用真实 CLI、临时目录、模拟模型。普通请求检查候选，手动命令验证路径和参数，模拟模型请求读取测试文件，验证正文返回及切回自动后的候选。测试显式允许读取测试目录。两个 Buddy 的普通 -p 文本模式曾把命令当原文发送，测试使用 stream-json 模式。
- Antigravity CLI 1.6.3 在临时项目用两个 Skill 交换通用开关，分别检查普通回答和显式命令。只验证了 CLI 的项目级行为，未验证 IDE 或全局链接。通用字段依赖版本，先验证再推广。
