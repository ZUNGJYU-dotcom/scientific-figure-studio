# 跨学科示意图

完整仓库和已下载的图集位于 `assets/studies/research-figures.pptx`。使用[交付包](updates.md)时，单个主题按下表提取，只下载需要的原图。想要完整 30 页时，让 Agent 执行 `python -B scripts/start.py --gallery`，再从返回的 `skill_root` 打开图集。前 20 页按生物、化学、环境、材料、医学排列。每个主题先看结构，再看状态或过程。最后 10 页为工程实例。所有三维视图均为本项目在 Blender 中制作的教学示意。尺寸、颜色和接触位置不能当作实测数据或临床影像。参考文献用于核对原理，未复制论文分图。

## 按题材选择

| 方向 | 页码与主题 | 命令中的名称 |
| --- | --- | --- |
| 生物 | 1–2 叶片气孔 | `stomata` |
| 生物 | 3–4 轴突与髓鞘 | `axon` |
| 化学 | 5–6 锂离子电芯与充放电 | `cell` |
| 化学 | 7–8 铂表面的 CO 氧化 | `catalysis` |
| 环境 | 9–10 膜分离 | `membrane` |
| 环境 | 11–12 潜水含水层和井 | `aquifer` |
| 材料 | 13–14 层合复合材料 | `laminate` |
| 材料 | 15–16 立方晶胞 | `lattice` |
| 医学 | 17–18 眼球和调节 | `eye` |
| 医学 | 19–20 超声探头与回波 | `ultrasound` |
| 工程 | 21–22 微流控液滴 | `droplets` |
| 工程 | 23–24 平面 nMOS 器件 | `mosfet` |
| 工程 | 25–26 六轴机械臂和夹持过程 | `arm` |
| 工程 | 27–28 热管与毛细回流 | `heatpipe` |
| 工程 | 29–30 叠层橡胶支座受剪 | `bearing` |

## 让 Agent 帮你操作

> 使用 scientific-figure-studio，提取图集里的白色六轴机械臂和夹持对照图。先告诉我哪些部件可以在 PowerPoint 中改，哪些需要回到 Blender，再给我两张独立的 PPTX、SVG、图注和工程文件。保留指垫和工件接触的放大视图。不要把教学模型说成我的实验装置。

> 请提取环境方向全部四张图。仔细区分原水流向和透过液流向。图内用英文，图注另给中文。把我的装置照片标注任务放在新目录，保留原样例和图源记录。

命令从安装目录解析。把 `work` 换成用户的实际项目目录。出图仅需 Python 3.10+。完整仓库和缓存中的图集均可离线使用。

```sh
python scripts/gallery.py list
python scripts/gallery.py build --subjects arm --out work/robot
python scripts/gallery.py build --field medicine --collection --out work/medical
python scripts/gallery.py build --subjects stomata lattice --collection --out work/selected
```

- 可按学科选 `biology`、`chemistry`、`environment`、`materials`、`medicine` 或 `engineering`。不指定题材时提取全部 30 张。加 `--collection` 可另存选中主题的合集。
- 每个主题在 `figures` 下有一个 `-structure` 文件夹和一个 `-comparison` 文件夹。每个文件夹都包含独立的 PPTX、SVG、英文与中文图注、PNG 素材、`figure.json` 和检查报告。
- 文字、图号、引线、箭头、裁切窗口可以在 PPT 中调整。每个三维视图为单独的 PNG。对照图中若有放大行，下面各幅都使用同一归一化窗口，完整原图仍在上排。
- `assets/studies/research-figures.pptx` 与 `views.json` 配套。请在工作副本上修改。提取程序核对文件及各图的校验值，防止把别的插图与原标注混在一起。

## 调整、迁移与校样

```sh
python scripts/paper.py revise work/robot/figures/arm-structure --rename "Parallel jaw" "Gripper jaw" --no-heading --out work/arm-v2
python scripts/studio.py check work/arm-v2/figure.pptx --project work/arm-v2/figure.json --strict --require-notes
```

只在术语确实指向对应物件时改名。重排图稿前先核对原图中的箭头、坐标、图例和比例尺。论文已在图下写图题时可传 `--no-heading`。移除图内说明的 `--no-legend` 只在必要颜色键和标注已转移到稿件图注后使用。若要更换结构或照片，请复制完整单图目录，按[工程指南](paper-guide.md)替换图像、`labels`、`arrows`、`detail_box`、来源、图注和限制，再执行 `build`。不同原图不能共用未经确认的落点。

## 重建三维模型

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/field_models.py -- --subjects arm --check-only --out work/check
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/field_models.py -- --subjects arm --scale 1.1 --samples 72 --blend --out work/models
python scripts/gallery.py pack work/models --subjects arm --out work/rebuilt
```

新目录里会生成分场景模型、PNG 和几何记录。用于打包的渲染图和记录必须来自同一次生成。手改三维几何后，相机、标注点、零件名和检查项要一并更新。检查只针对脚本中列出的几何关系和画出的离散姿态。相机射线只能表明落点先遇到了哪个可见几何体，不能替代学科审阅或实物安全验证。

## Reading the examples

Open the included presentation directly, or use `python scripts/gallery.py build --subjects arm --out work/robot` for portable, individually editable files. Select a topic with the keys in the table. Read the bilingual captions and source records in the notes before reuse. The 3D artwork is illustrative. The original editable Blender geometry can be reconstructed from the supplied code. For a research claim, use verified study-specific materials and redraw the relevant features.
