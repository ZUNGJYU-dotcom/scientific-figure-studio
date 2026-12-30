# Scientific Figure Studio

[English](README.en.md) · [下载 Skill](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/download/v1.1.0/scientific-figure-studio-v1.1.0.zip) · [可编辑 PPTX](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/download/v1.1.0/scientific-schematics.pptx) · [PDF 预览](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/download/v1.1.0/scientific-schematics.pdf)

用于论文、海报和答辩的**英文科研示意图**制作工具。它把构图、建模、原生 PowerPoint 标注、来源记录和碰撞检查整理成一个 Codex Skill，也可以单独运行本地脚本。

## 触觉传感案例

三张图分别展示了怎样组织一个研究领域、怎样拆解概念，以及怎样在同一尺度的版面上比较多种机理。点击图片可以查看大图。

| 从接触到感知任务 | 触觉线索与参照测量 | 十六种触觉换能机理 |
|:---:|:---:|:---:|
| [![触觉传感总览，中心为皮肤压入模型，外围依次为接触、换能和任务](docs/gallery/tactile-overview.png)](docs/gallery/tactile-overview.png) | [![触觉线索分类，六组接触和物性变量围绕中心排列](docs/gallery/tactile-cues.png)](docs/gallery/tactile-cues.png) | [![按电学、信号生成、场与传输、光学分行比较十六种传感机理](docs/gallery/transducers.png)](docs/gallery/transducers.png) |
| [环形总览的来源](docs/CREDITS.md#1-tactile-sensing) | [分类图的来源](docs/CREDITS.md#2-tactile-cues) | [各机理的文献](docs/CREDITS.md#3-transduction-principles) |

这三张经许可公开的案例以静态图展示。第一张含有裁切、缩放和重新编排的论文分图。请随图保留[作者、原文图号、改动与许可记录](docs/CREDITS.md)。仓库中的安装包和可编辑模板以独立建模的弹簧加载装置与流通池为例。

## 在 Codex 中使用

把下面一句话发给 Codex，或下载页面顶部的安装包，把解压后的 `scientific-figure-studio` 文件夹放进 `$CODEX_HOME/skills`。默认路径是 `~/.codex/skills`。文件夹内应直接包含 `SKILL.md`。

```text
$skill-installer 请从 https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/tree/v1.1.0/skills/scientific-figure-studio 安装这个 Skill。
```

安装后，在下一轮对话中附上结构草图、已有 PPT 或建模文件。可以这样提要求。

> $scientific-figure-studio 请用我的装置图画一张英文工作机理图。左边是原始状态，右边是受压状态。保持机位、比例和固定部件一致，标明位移与力各由哪个部件测量。引线避开指针和导线。交付可编辑 PPTX、校样和碰撞检查结果。

> $scientific-figure-studio 按我给的参考图学习分区和阅读顺序，用我的材料和术语重画技术路线。先交代输入，再展示关键结构变化和最终读出。把各分图的出处、许可和改动写进备注。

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

原创代码、文档和自制资源采用 [MIT 许可证](LICENSE)，复用或改编时请保留版权和许可文本。两种参考文献版式的署名保存在模板备注中。涉及第三方素材的部分继续适用各自的原许可，详见[来源清单](docs/CREDITS.md)。
