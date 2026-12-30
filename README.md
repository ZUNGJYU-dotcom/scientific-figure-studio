# Scientific Figure Studio

**[下载发给 Agent 的 ZIP](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/raw/refs/heads/main/delivery/scientific-figure-studio.zip)**　·　[查看最新正式版](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/latest)　·　[更新和离线使用](skills/scientific-figure-studio/references/updates.md)

把 `scientific-figure-studio.zip` 和想画的内容一起发给能读文件、运行 Python 的 Agent。可以直接这样说

> 用附件里的 Skill，把样品制备、标定、加载和误差分析画成一张英文技术路线图。请给我能在 PowerPoint 里改字和箭头的文件。

这个入口会在安装或画图时核对 GitHub 正式版，下载并运行校验通过的版本。安装到项目后，后续照常提绘图需求。**v1.2 和 v1.3 的老用户只需换用这个入口一次**。断网时可使用本地版本和已缓存的素材。只打开附件不会运行脚本。

[English](README.en.md) · [30 张科研图](docs/studies.md) · [可编辑 PPTX 图集](skills/scientific-figure-studio/assets/studies/research-figures.pptx) · [取得 v1.4.0](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/archive/refs/tags/v1.4.0.zip) · [老用户升级](skills/scientific-figure-studio/references/agent-guide.md#更新旧版)

在你平时使用的 Agent 里做论文和答辩示意图。可以从自己的实验步骤、装置照片、草图开始，也可以先拆开一个示例。**图内使用英文，标注、引线和箭头是 PowerPoint 对象。** 三维视图可替换，修改零件时用附带的 Blender 脚本重建。

| [太极双状态总览](skills/scientific-figure-studio/assets/optics/taiji.pptx) | [六轴机械臂与平行夹爪](docs/fields/25-arm-structure.png) |
|:---:|:---:|
| [![初始和压入状态位于太极圆心](docs/student/taiji.png)](skills/scientific-figure-studio/assets/optics/taiji.pptx) | [![白色工业机械臂的六个转动关节](docs/fields/25-arm-structure.png)](docs/fields/25-arm-structure.png) |

## 先选一张图

[完整图集](docs/studies.md)收录 15 个主题。每个主题包含一张结构图和一张过程或对照图。点击下方图片可以放大。进入图集可查阅对应文献。

| 生物 | 化学 | 环境 |
|:---:|:---:|:---:|
| [![保卫细胞](docs/fields/01-stomata-structure.png)](docs/fields/01-stomata-structure.png) | [![铂催化表面](docs/fields/07-catalysis-structure.png)](docs/fields/07-catalysis-structure.png) | [![井水位与潜水面](docs/fields/12-aquifer-comparison.png)](docs/fields/12-aquifer-comparison.png) |
| **材料** | **医学** | **工程** |
| [![复合材料铺层](docs/fields/13-laminate-structure.png)](docs/fields/13-laminate-structure.png) | [![眼球调节光路](docs/fields/18-eye-comparison.png)](docs/fields/18-eye-comparison.png) | [![机械臂等倍率比较](docs/fields/26-arm-comparison.png)](docs/fields/26-arm-comparison.png) |

> 使用 scientific-figure-studio，提取第 25、26 页的六轴机械臂。保留整机、夹爪接触的放大视图和图源，给我能继续修改的 PPTX、SVG 与中英文图注。说明哪些检查实际完成了。

[第一次使用](skills/scientific-figure-studio/START_HERE.md) · [16 条示例指令](skills/scientific-figure-studio/references/student-prompts.md) · [按主题提取](skills/scientific-figure-studio/references/field-guide.md) · [验证范围](docs/VERIFICATION.md)

## 选择安装方式

希望持续更新时，使用页首的交付包和[一次安装说明](skills/scientific-figure-studio/references/agent-guide.md#把交付包交给-agent)。如果课题组要求固定版本或全程离线使用，可以按以下方式安装完整快照。

1. [下载仓库的 v1.4.0 快照](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/archive/refs/tags/v1.4.0.zip)，或在 GitHub 仓库页面用 **Code → Download ZIP** 获取当前主分支。解压后只将 `skills/scientific-figure-studio` 这个文件夹安装到项目中。检查里面有 `SKILL.md`、`scripts`、`references` 和 `assets`。快照内的完整 Skill 自带 30 页图集，保留下载时的版本。
2. 在[安装指南](skills/scientific-figure-studio/references/agent-guide.md)中找到你的工具，把文件夹放入项目技能目录。列有 Codex、Claude Code、Gemini CLI、Cursor、OpenCode、VS Code 中的 GitHub Copilot、Qwen Code、TRAE、Qoder CLI、OpenClaw 的目录及官方文档。支持直接让 Agent 检查并复制到指定项目。
3. 按宿主说明刷新或开启新会话。附上你有权使用的素材。第一次可以只发一段方法描述，看看输出是否能在自己的编辑器里继续修改。

> 使用 scientific-figure-studio。实验顺序是样品制备、力传感器标定、加载测试和误差分析。请画一张宽 150 mm 的技术路线图。用英文短标签，给我可编辑 PPTX、SVG 和中英文图注。不要补写我没做过的实验。

> 导师要求改为 85 mm 单栏。第二步改成 Force calibration，保留其他步骤和顺序。按最终尺寸重排，字号至少 8 pt。保留原稿并同步导出新版本。

**使用条件**　基础出图需要 Agent 能读写项目文件、运行 Python 3.10+，仅聊天的环境可以提供构图方案。基础脚本只使用标准库。用交付包获取新版和未缓存的图片需要访问 GitHub。宿主、账号和模型权限由使用者自备。不同版本的技能发现方式可能不同。十种目录均在独立项目内试装并运行过脚本，客户端登录和自动触发没有逐一实测。完整 Skill 和示例可在本仓库免费获取。

## 六种可调整的单图版式

| 类型 | 交给 Agent 的材料 | 打开示例 |
| --- | --- | --- |
| 太极式八卦图 | 两种状态、三个内环分组、六个外区，每区一至两幅图 | [PPTX](skills/scientific-figure-studio/assets/optics/taiji.pptx) · [85 mm 单栏](docs/student/taiji-85mm.png) |
| 单中心环图 | 一幅主图、外围两至四类，每类一至两幅图 | [PPTX](skills/scientific-figure-studio/assets/optics/orbit.pptx) · [预览](docs/student/orbit.png) |
| 装置标注 | 一张自有图片、1 至 12 个可辨认的位置及名称 | [PPTX](skills/scientific-figure-studio/assets/teaching/device.pptx) · [预览](docs/student/device.png) |
| 技术路线 | 按顺序给出 2 至 8 步可复核的操作，可逐步配图 | [PPTX](skills/scientific-figure-studio/assets/teaching/route.pptx) · [预览](docs/student/route.png) |
| 双状态对照 | 两幅保持视角和比例的图片，说明什么发生了改变 | [PPTX](skills/scientific-figure-studio/assets/teaching/pair.pptx) · [预览](docs/student/pair.png) |
| 多图拼版 | 2 至 6 幅图片，以及需要保留的标尺与出处 | [PPTX](skills/scientific-figure-studio/assets/teaching/plate.pptx) · [预览](docs/student/plate.png) |

[![电容式传感器从底部电极、间隔柱到顶层与引线的装配路线](docs/student/route.png)](skills/scientific-figure-studio/assets/teaching/route.pptx)

`paper.py` 为每张图保留 PPTX、SVG、图注、工程文件和预检记录。SVG 中的位图仍然是位图。使用 Windows 桌面 PowerPoint 校样后，可将匹配的 PNG 和可编辑图注放入新的 Word 文档。详见[执行手册](skills/scientific-figure-studio/references/paper-guide.md)。教学图不代表实测数据。

<details>
<summary>在 Codex 中通过安装器获取固定版本</summary>

```text
$skill-installer 请从 https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/tree/v1.4.0/skills/scientific-figure-studio 安装该 Skill。
```

安装后开启新会话。若已有旧版本，先备份改过的文件，避免同一项目出现多个版本。

</details>

## 触觉传感案例

三张图分别展示了怎样组织一个研究领域、怎样拆解概念，以及怎样在同一尺度的版面上比较多种机理。点击图片可以查看大图。

| 从接触到感知任务 | 触觉线索与参照测量 | 十六种触觉换能机理 |
|:---:|:---:|:---:|
| [![触觉传感总览，中心为皮肤压入模型，外围依次为接触、换能和任务](docs/gallery/tactile-overview.png)](docs/gallery/tactile-overview.png) | [![触觉线索分类，六组接触和物性变量围绕中心排列](docs/gallery/tactile-cues.png)](docs/gallery/tactile-cues.png) | [![按电学、信号生成、场与传输、光学分行比较十六种传感机理](docs/gallery/transducers.png)](docs/gallery/transducers.png) |
| [环形总览的来源](docs/CREDITS.md#1-tactile-sensing) | [分类图的来源](docs/CREDITS.md#2-tactile-cues) | [各机理的文献](docs/CREDITS.md#3-transduction-principles) |

这三张经许可公开的案例以静态图展示。第一张含有裁切、缩放和重新编排的论文分图。请随图保留[作者、原文图号、改动与许可记录](docs/CREDITS.md)。仓库中的安装包和可编辑模板以独立建模的弹簧加载装置与流通池为例。

## 七种可编辑版式

[![弹簧加载对照，表壳位于横梁以外，标注指向表壳边缘](docs/templates/pair.png)](skills/scientific-figure-studio/assets/templates/pair.pptx)

单击下表中的版式名称可打开对应 PPTX。每张图都可以单独使用。文字、分组、引线、箭头及分区保留为原生 PowerPoint 对象。装置是可替换的 PNG 渲染图，三维几何可通过附带的 Blender 脚本重建。

| 版式 | 解决的问题 | 预览 |
| --- | --- | --- |
| [双状态机理图](skills/scientific-figure-studio/assets/templates/pair.pptx) | 什么在动，什么固定，传感器读出什么 | [pair](docs/templates/pair.png) |
| [结构与爆炸图](skills/scientific-figure-studio/assets/templates/assembly.pptx) | 部件怎样定位、装配和接触 | [assembly](docs/templates/assembly.png) |
| [四步技术路线](skills/scientific-figure-studio/assets/templates/route.pptx) | 每一步改变了哪些结构 | [route](docs/templates/route.png) |
| [部件功能环](skills/scientific-figure-studio/assets/templates/wheel.pptx) | 六个子系统怎样协同工作 | [wheel](docs/templates/wheel.png) |
| [多层环形总览](skills/scientific-figure-studio/assets/templates/atlas.pptx) | 三个过程、六个领域与十二个实例如何对应 | [atlas](docs/templates/atlas.png) |
| [四行四列机理图](skills/scientific-figure-studio/assets/templates/catalog.pptx) | 同类设计的结构和作用有什么区别 | [catalog](docs/templates/catalog.png) |
| [六区分类图](skills/scientific-figure-studio/assets/templates/taxonomy.pptx) | 怎样把术语、类别和独立核验方法放在一张图里 | [taxonomy](docs/templates/taxonomy.png) |

[![分层流通池从底板、垫片、盖板到接头的四步装配路线](docs/templates/route.png)](docs/templates/assembly.png)

## 本地运行

使用 Python 3.10 或更新版本。在仓库根目录执行下列命令。输出目录需要使用新名称。基础流程只用 Python 标准库，无需联网。

```sh
cd skills/scientific-figure-studio
python scripts/agent_setup.py --self-test
python scripts/gallery.py list
python scripts/paper.py demo --out student-examples
python scripts/studio.py demo --out demo-files --collection
python scripts/studio.py check demo-files/collection.pptx --strict --require-notes --project assets/example/project.json
```

创建自己的工程。先运行 `init`，把获准使用的 PNG 放进 `work/art`。修改 `work/project.json` 中的标签、来源、定位点与禁入区域，删除 `example` 标志并替换所有 `@template` 图片，再执行 `build`。

```sh
python scripts/studio.py init --layout pair --layout assembly --out work
python scripts/studio.py build work/project.json --out figures --collection
```

每个工程会输出单图 PPTX 和 `manifest.json`。`--collection` 还会按工程顺序生成一份合集。图注与来源保存在备注中，单独导出图片时要把署名一起带到图注或相邻的来源说明里。

## 用 PowerPoint 实测

Windows 桌面版 PowerPoint 可以一次导出逐页校样和文字边界，并检查遮挡。对已保存、已关闭的可信文件运行下面的命令。透明轮廓检查需安装 Pillow。

```sh
python scripts/studio.py proof demo-files/collection.pptx --project assets/example/project.json --out proof --require-notes --silhouettes
```

查看 `proof/report.json`。其中 `text_metrics` 为 `complete` 表示测量结果和文字对象完整对应，`accepted` 表示通过本次自动检查。常规布局预检标为 `geometry-only`。交付前仍要看一遍逐页校样。

## 碰撞检查能发现什么

- **版面**　检查文字、图片、引线交叉、边界越界及旋转分组。为表盘、镜头、孔位等关键部件设置 `keep_clear`，让引线和标注点避开这些区域。
- **渲染图**　安装 Pillow 后加 `--silhouettes`，检查圆点中心是否落在透明背景中，以及运动箭头是否挡住模型。适用于保留原生对象名称的双状态图和装置图。
- **三维装配**　Blender 脚本按指定零件对和帧检查间隙、接触、表面相交与相机投影。另可按标注坐标追踪相机射线，判断首先碰到的是丝杆、旋钮还是其他零件。需要原模型和指定的零件名称。只有一张 PNG 时无法验证实体是否相交。
- **最终校样**　Windows 桌面版 PowerPoint 可导出 PDF、逐页 PNG 和文字实测边界。脚本将边界与源文件指纹对应，避免误用上一版的测量结果。

自动检查有明确范围。交付前仍需核对每条引线指向的零件、示意与实测的区别、实际印刷字号和每一项来源。本项目不使用图像生成模型，不提供实验数据绘图、统计图表或结果拼页。

[构图方法](skills/scientific-figure-studio/references/composition.md) · [工程格式](skills/scientific-figure-studio/references/project.md) · [碰撞检查与导出](skills/scientific-figure-studio/references/geometry.md) · [Zotero 与署名](skills/scientific-figure-studio/references/provenance.md) · [验证记录](docs/VERIFICATION.md)

## 许可

原创代码、文档和自制资源采用 [MIT 许可证](LICENSE)，复用或改编时请保留版权和许可文本。参考版式和逐图文献的署名保存在演讲者备注中。涉及第三方素材的部分继续适用各自的原许可，详见[来源清单](docs/CREDITS.md)。

## 改图与升级

用 `paper.py revise` 另存一版，PPTX、SVG 和工程使用同一份新标签。遇到外部手改的文件时，程序先报告差异。收到一份 PPTX 和匹配工程后，用 `studio.py check --project` 核对标签、引线与圆点的连接、题图来源、分区和方向。校样时仍需对照实际零件和参考资料。

```sh
python scripts/paper.py init taiji --portable --out draft-plan
python scripts/paper.py build draft-plan/figure.json --out first
python scripts/paper.py revise first --width-mm 85 --rename Indented Loaded --out revised
python scripts/studio.py check revised/figure.pptx --project revised/figure.json --strict --require-notes
```

旧版项目可先在新下载的技能目录中运行 `python scripts/agent_setup.py --agent claude --project "path/to/thesis" --upgrade` 查看目标。按实际情况选择[宿主代号](skills/scientific-figure-studio/references/agent-guide.md)，确认后添加 `--apply --self-test`，保留旧目录并测试新版。
