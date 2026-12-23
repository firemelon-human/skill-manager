# Skill Manager · 用 Skill 管理 Skill

一次安装，按需同步。你只要记得「做视频」「做科研」这些工作入口。Manager 帮你把已安装的工具归到合适的位置，忘了名字也能按用途找回来。

![在 Claude Code 中扫描、分组、共享并撤销整理的模拟对话](media/skill-manager.gif)

*模拟对话，使用示例数据。可阅读[文字版演示](references/conversation.md)。*

## 一句话开始

把下面这段话发给能联网、能管理本地文件的 Agent。

> 请从 https://github.com/firemelon-human/skill-manager 下载并检查 Skill Manager，把它安装到你能发现的个人 Skill 目录，文件夹名用 skill-manager。如果已有同名目录，先别覆盖。读 SKILL.md，先扫描、分类，再问我平时主要做哪些工作。改动现有工具和设置前，先让我看方案。

## 手动安装

下载仓库 ZIP，解压后把含有 `SKILL.md` 的文件夹改名为 `skill-manager`，将它放进一个常用 Agent 的个人 Skill 目录。只放一份即可。也可以用支持本地文件操作的 Agent 打开解压目录，发给它这句话。

> 请读 SKILL.md，帮我整理 Skill。先扫描分类，再问我常用哪些，执行前让我看一下方案。

1. Manager 先找本机的客户端和 Skill。你只需说工作方向，例如「做视频、做科研」。
2. 它会建议保留哪些入口、哪些具体工具改为手动、哪些客户端共用，以及以后是否自动接入新工具。可以只选其中几项。
3. 同意后，Manager 创建入口、写入选中的设置，给其他客户端接入自己和指定工具。它会告诉你做了哪些改动、哪些还需要验证。

默认直接复用已安装的那一份。其他客户端通过链接找到它，请保留源目录。集中搬迁是可选项，需要另外同意。

## 以后怎么用

建议说「用 Manager 帮我安装这个 Skill，放到做视频下面」。只装一次即可。自己在别处装过也没关系，下次运行 Manager 时，它会检查已选客户端的个人库，按上次同意的规则补齐链接。没有后台程序。未选中的新客户端会先征求同意。

Claude Code 可用 `/skill-manager`，Codex 可用 `$skill-manager`。也可以直接问「我以前用来给视频降噪的工具叫什么？」

## 改变主意了？

说「撤销上次整理」。Manager 会先列出最近一次同步改动的入口、链接和设置。确认后再恢复。如果你后来又改过这些文件，整批暂停。这个功能从当前版本开始记录，不会卸载原始工具。单独搬迁的文件按[迁移与恢复](references/migration.md)处理。

## 适用范围

需要能操作本地文件的 Agent、Python 3.9 以上和目录符号链接权限。可探测八种客户端的常见目录。Claude Code、Codex、WorkBuddy、CodeBuddy 和 OpenCode V2 使用各端设置。Pi 和 Antigravity CLI 使用可能影响其他客户端的共享字段。Gemini CLI 使用自定义命令兼容，详见[验证范围](references/clients.md)。系统、项目专用和插件托管的工具不自动搬迁。请勿将本机方案、设置备份或个人 Skill 库上传到仓库。

[首次对话](references/conversation.md) · [做视频的例子](references/video.md) · [执行手册](references/run.md) · [调用方式](references/clients.md) · [可选迁移](references/migration.md)


## 许可

代码和文档采用 [MIT 许可证](LICENSE)。首页演示动图单独保留权利，使用 [video-talkcraft](https://github.com/Vincentwei1021/video-talkcraft) 制作，工具作者为 Vincent Wei。仓库不包含该工具的模板源码。
