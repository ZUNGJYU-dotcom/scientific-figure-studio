# 一份压缩包，按需使用 GitHub 正式版

[查看最新正式版](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/latest) · [下载固定入口](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/raw/refs/heads/main/delivery/scientific-figure-studio.zip) · [项目安装](agent-guide.md)

## 把包和需求一起发给 Agent

> 按这个包里的 Skill，把样品制备、标定、加载、误差分析画成一张宽 150 mm 的英文技术路线图。给我可编辑 PPTX、SVG 和独立图注。

只用一次，解压后在新目录里出图即可。想在同一个项目里一直用，可以让 Agent 将**带有 `CHANNEL.json` 的原始文件夹**装到该项目。以后照常说要画什么。保留这份入口，不能把它换成缓存目录。只有临时文件系统的在线平台可能在对话结束后清空文件，下一次可再附同一个包。

使用交付入口时，需信任这个项目，并允许 Agent 运行 Python 3.10+、访问 GitHub 和执行来自此仓库的新代码。仅打开压缩包不会运行程序。如果平台只会读附件、不能运行命令，Agent 可以读 [正式版说明](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/latest)，按可用材料给出构图和图注，并说明未生成哪些文件。网页可见不代表已经切换本地版本。只想离线使用时，可选完整仓库快照里的 `skills/scientific-figure-studio`，该目录不带联网入口。

## Agent 如何选择本次用的文件

1. 遇到用户要求安装或画图时，先检查来源与宿主权限。在入口目录运行 `python -B scripts/start.py`。仅需整本 30 页 PPTX 时加 `--gallery`。单个主题直接用 `gallery.py build --subjects arm --out "新目录"`，把 `arm` 换成对应[主题代号](field-guide.md)。安装时也可直接使用[安装说明](agent-guide.md)里的 `--activate`。为避免同一轮重复联网，拿到可用版本和所需素材后，后续脚本可在本次进程环境里设 `SFS_OFFLINE=1`。不要永久修改用户环境。
2. 读取返回的 `skill_file`，使用 `skill_root` 下的脚本和参考资料处理**这次**任务。脚本和输入都用绝对路径。输出写到论文项目下的新文件夹。不要把论文、原图或图稿保存在 Skill 或缓存中。原入口的 `paper.py`、`studio.py`、`gallery.py`、`rename_label.py`、`word_figure.py` 也会在正常执行时选择版本。
3. 告诉用户实际使用的 `version`。只有 `state=current` 表示已核对正式版。遇到 `offline`、`fallback`、`local-only` 请按实际情况说明。若 `ready=false`，先读 `detail`，不要假装已经出图。`--status` 和 `--offline` 只读本地，`--require-current` 可用于验收。不要用入口自身的静态版本号推断运行版本。

| 情况 | 结果 |
| --- | --- |
| 只有初始包，第一次就要画技术路线或太极图 | 可使用内置脚本、7 个固定版式、4 个教学示例和两种光学环形示例。联网时先选正式版。 |
| 第一次提取机械臂、膜分离等示例 | 只取所选主题的原图。机械臂示例共 4 张图片，约 3.36 MB。已缓存的图可以离线使用。若网络不支持分段下载，可用完整离线版。 |
| 需要整本 30 页 PPTX | `--gallery` 按原顺序拼回约 46 MB 的原始文件，复用已核对的分段，再校验整本图集。 |
| 无网络、GitHub 限流、下载不完整或校验失败 | 回到本机已验证的可用版本。缺少图集时说明限制，仍能画基础示意图。 |
| 有人修改过安装目录 | 迁移前会核对文件。保留修改，另解压干净入口到新目录。个人图稿应单独保存。 |
| 此前使用不带入口的离线版 | 需一次性取得这个入口。只更新仓库无法改变已经下载的文件。 |

## 网络与本地文件

入口向 `api.github.com` 查询公开正式版。只接受指定仓库和发布账号的稳定版本号，按标签从 `raw.githubusercontent.com` 读取清单和缺少的文件。提取图集时会向 GitHub 请求相应的文件字节范围。校验发布说明中的清单 SHA-256 与每个文件的长度、SHA-256。新版本先在临时目录里生成并检查一张太极图，通过后再保存。更新器不会把提示词、项目路径、论文、图稿或 GitHub 账号令牌传给发布者。访问 GitHub 仍会产生常规网络请求。校验依赖对 GitHub、发布账号和本机用户目录的信任，不能替代独立代码签名或代码审查。

默认缓存位于用户目录的 `.cache/scientific-figure-studio/v1`，可在启动前设置 `SFS_CACHE_DIR` 指向自己控制的独立绝对路径。每版独立，未完成的临时文件夹不会被选中。更新不会改写原包或项目图稿。不在后台运行，不设置定时任务。只在宿主允许的情况下使用联网入口。受限环境可在整个会话设置 `SFS_OFFLINE=1`，或选用完整离线版。
