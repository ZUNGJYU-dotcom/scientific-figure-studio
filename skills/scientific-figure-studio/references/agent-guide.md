# 给学生和课题组的安装说明

一个文件夹就是一个 Skill。解压后应看到 `scientific-figure-studio/SKILL.md` 与同级的 `scripts`、`assets`、`references`。保留全部文件，使用自己的 Agent 和账号。

## 让 Agent 帮你安装

将解压后的完整文件夹交给能访问本机文件的 Agent，告诉它你的论文项目在哪个目录。下面这段话可以直接发给它。

> 请阅读 scientific-figure-studio/SKILL.md 和 references/agent-guide.md，检查脚本和素材清单。按你当前宿主的项目级技能目录安装这一个 Skill。保留已有技能和我改过的文件。安装后列出入口路径，重新发现技能，并在一个新目录里生成一张四步示意图供我核对。

以下按厂商文档整理。每行是一个可选入口。用所选工具对应的**一行**即可。目录相对于论文项目根目录，末尾需要追加 `scientific-figure-studio/SKILL.md`。

| 使用环境 | 放置技能文件夹的位置 | 配置代号 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | `codex` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `claude` |
| [Gemini CLI](https://geminicli.com/docs/cli/using-agent-skills/) | `.gemini/skills/` | `gemini` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.opencode/skills/` | `opencode` |
| [Cursor 技能目录](https://cursor.com/docs/skills) | `.cursor/skills/` | `cursor` |
| [GitHub Copilot in VS Code](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference) | `.github/skills/` | `copilot` |
| [Qwen Code](https://qwenlm.github.io/qwen-code-docs/en/users/features/skills/) | `.qwen/skills/` | `qwen` |
| [TRAE](https://docs.trae.cn/ide_skills?_lang=zh) | `.trae/skills/` | `trae` |
| [Qoder CLI](https://docs.qoder.com/cli/Skills) | `.qoder/skills/` | `qoder` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | 所选 Agent 的工作区下 `skills/` | `openclaw` |

宿主版本、权限和管理员策略会影响技能发现和命令执行。这里的目录已按官方说明核对，不能据此认定所有客户端都经过登录实测。优先使用本机文件夹，远程或容器 Agent 需要能访问同一份素材。在工作区共享给他人前审查脚本和敏感文件。仅支持聊天的客户端可提供构图与文案方案，不能保证运行脚本或返回可编辑文件。

## 可选的项目级复制助手

可以把以下命令交给 Agent。以 Claude Code 为例，先查看目标，再复制到指定的项目。替换路径。安装器不会联网，遇到不同的同名技能会停止。避免在同一个项目里重复安装多个副本。

```sh
python scripts/agent_setup.py
python scripts/agent_setup.py --agent claude --project "path/to/thesis"
python scripts/agent_setup.py --agent claude --project "path/to/thesis" --apply
```

如已在 Codex 安装旧版，先确认使用中的目录，备份本地修改后再更新。同名技能同时出现在项目和用户目录可能导致版本混用。开始新会话或用宿主的刷新操作。让 Agent 读出技能名和 `python scripts/paper.py --version` 的结果，然后出一张试图，确认它确实能写文件。

## 第一条绘图消息

> 使用 scientific-figure-studio，把“样品制备、传感器标定、加载测试、数据分析”画成一张适合毕业论文的英文技术路线图。图宽 150 mm，保留四个步骤，另给中英文图注和可改的 PPTX。不要添加没有做过的实验。

如果是单栏论文，先核对期刊要求，再给具体宽度。没有给尺寸时可先试 85 mm 单栏、150 mm 学位论文或 178 mm 通栏，这些都是起步尺寸。可继续说“只把第二步改成 Force calibration，其余保持不动，另外保存一版”。

[更多使用情境](student-prompts.md) · [执行与文件说明](paper-guide.md) · [高级校样](geometry.md)
