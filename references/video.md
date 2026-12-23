# 只记一个 video

假设同一技能目录下有 video、captions、sound、noise-clean 和 paper-reader。下面是可放进 video/SKILL.md 正文的示例，名称和相对路径要换成盘点得到的真实值。

> 路径从本文件所在目录算起。只读当前步骤需要的说明。
>
> - 调整字幕断句、保护人名时，读 `../captions/SKILL.md`。只改字幕时保留音轨。
> - 处理旁白、底噪或配乐时，读 `../sound/SKILL.md`。只写文案时跳过。
> - 找不到文件就报告缺失的路径，不猜测替代命令。

新装了 noise-clean？在 sound 里补一行「录音有持续风扇声时，读 `../noise-clean/SKILL.md`。只调音量时跳过。」它已经能从 video 到达，无需再抄一遍。

| 说给 Agent 的话 | 应该走的路径 |
| --- | --- |
| 把口播字幕里的名字连起来 | video → captions |
| 旁白里一直有风扇声 | video → sound → noise-clean |
| 总结这篇论文 | paper-reader |
| 我以前用哪个工具去风扇声？ | skill-manager 找到 noise-clean，回答名字和位置，停在这里 |

按路径读说明只适用于允许这样复用的内容。如果工具要求用户点名、独立权限或专属运行环境，提示用户按客户端方式启动。不要靠读取文件绕过限制。
