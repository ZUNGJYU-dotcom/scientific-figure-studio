# Agent 执行手册

这份手册给执行绘图的 Agent 使用。学生只需提供素材、用途和要讲清的关系。Agent 负责选择命令、组织文件、执行检查和返修。始终从当前技能目录解析相对路径，把输出放到用户指定的项目目录。

## 先读环境与素材

1. 核实能否查看图片、执行本地 Python 和写入文件。缺少视觉能力时，使用用户给出的明确编号、标记坐标或描述，不猜指向。没有脚本权限时，直接给出英文短标签、按比例构图方案和图注草稿，并说明未生成文件。
2. 先查原图比例、标尺、版权标识、数据含义及目标版面。照片只读，保留完整版。遇到来源不清的论文分图，请用户补充原始来源或换用自有素材。不要把未知来源改标为原创。
3. 将中文需求转成简短的英文学术用语。保留数量、顺序、物理量和前后状态。使图中术语和稿件一致。中文解释放到图注和对话。不要暗示已进行没有证据的实验。
4. 使用 `python scripts/agent_setup.py` 核实所需文件和运行环境。基础功能只依赖 Python 3.10+。Pillow 用于 JPEG 导入和透明轮廓检查。Blender 和桌面 PowerPoint 都是可选增强。

## 可运行的最短路径

以下命令均在技能目录下示意。新输出目录应尚未创建。已有文件请使用新目录保留原件。

```sh
python scripts/paper.py demo --out examples
python scripts/paper.py init device --out apparatus
python scripts/paper.py build apparatus/figure.json --out draft
python scripts/paper.py build draft/figure.json --preset single --out one-column
```

`demo` 创建四张独立教学示例。`init` 支持 `route`、`device`、`pair`、`plate`。实际任务应替换教学素材、标题、图注、来源和落点。`build` 把使用过的项目图像单独存为本地 PNG，按相对路径重写 `figure.json`，连同 `figure.pptx`、`figure.svg`、`caption.txt` 和 `report.json` 一起输出。移动工程时复制整个输出目录。

## 文字路线图

用纯文本逐行记录实际步骤，每行一个英文步骤。可在竖线之后放一句短说明。仅在真实顺序为线性时使用顺序箭头。流程有反馈、并行或决策分支时，按实际结构重新布局。

```text
Sample preparation
Force calibration
Loading test
Error analysis
```

```sh
python scripts/paper.py route steps.txt --title "Sensor test" --caption "Test sequence for the sensor." --caption-zh "传感器测试流程。" --source-note "Procedure provided by the author" --out route
```

支持 2 至 8 个步骤。`--flow auto` 在图宽和字号不变的条件下尝试单行、折返或纵排，`report.json` 记录实际采用的排列方式，`row` 为单行，`column` 为纵排，`snake` 为两行折返。文字过长先精简。带配图请改用 `init route` 后在各个 `panels` 条目里填写图像信息。配图需全部给齐。

## 装置标注

```json
{
  "kind": "device",
  "title": "Loading fixture",
  "caption": "Fixture with a clamped beam and a load hanger.",
  "caption_zh": "悬臂梁与加载装置示意图。",
  "preset": "thesis",
  "sources": {
    "bench": {
      "kind": "original",
      "credit": "Author photograph",
      "locator": "Fixture, view A"
    }
  },
  "panels": [{
    "title": "Fixture",
    "image": "art/fixture.png",
    "source": "bench",
    "keep_clear": [{"name": "Scale", "box": [0.62, 0.20, 0.73, 0.31]}]
  }],
  "labels": [
    {"text": "Clamp", "at": [0.16, 0.30], "side": "left"},
    {"text": "Load hanger", "at": [0.82, 0.47], "side": "right", "level": 0.56}
  ]
}
```

上例为字段说明，坐标与署名均需以实际照片为准。`panels` 只有一张原图。支持 1 至 12 条引线。`at` 是原图左上角起算的归一化坐标，依次为横向、纵向。可选 `side` 为 `left`、`right` 或 `auto`，默认选择就近一侧并尝试减少相交。`level` 是标签所在的垂直位置比例。避让框按左、上、右、下四个分数填写，供指针、刻度、孔位等使用。避免让一张图背负过多标注。

贴片、弹簧、薄层等应把圆心放在可见实体上。内置的四张带标注教学图有固定相机表面记录，程序只能核对与预设名称匹配的点。普通照片无法据此判断零件身份。有真实模型时，使用 [Blender 射线检查](geometry.md)。在 `report.json` 检查 `matched_demo_parts` 数量，切勿声称已核对自定义照片的零件。

装有 Pillow 且图片不超过 3200 万像素时，`anchor_samples` 会列出圆点遮盖前原图上的像素坐标、RGB 和透明度。坐标从图片左上角的 (0, 0) 起算，JPEG 先按照片方向校正。放大该处并与作者标记对照。例如在教学图 `pillars.png` 中，深蓝色基底上方有一层金色电极。落点即使不在透明背景中，也可能指错其中一层。颜色有助于定位，不足以辨认材料或确定物理接触。改动引线后请重新检查。

## 状态对照和多图拼版

`pair` 需要两幅图。`plate` 需要 2 至 6 幅图，`columns` 可取 1 至 3。每幅提供 `title`、`image`、`source` 和可选 `alt`。示例和真实素材分开。检查机位、朝向和比例，清楚区分“同角度”和“同尺度”。在展示原始实验结果时，保留标尺和图例。请参考 [来源规范](provenance.md)，给每个文件填写独立的来源条目。

## 尺寸与输出

- `--preset thesis`、`single`、`double`、`defense` 的起始图宽分别为 150、85、178 和 305 mm，字体起点为 9、8、9 和 16 pt。
- 通过 `--width-mm`、`--font-pt` 或工程中的 `width_mm` 和 `font_pt` 指定刊物要求。字号支持 0.5 pt 的间隔。`line_pt` 控制线宽，`palette` 或 `--palette` 可设为 `teal`、`blue`、`copper`、`mono`。
- SVG 中只有线条、文字、面板号等是矢量。原始位图继续是位图。请检查有效 ppi、文字宽度及实际显示。任何自动检查都不能替代最终目测。
- 输入图片应放在工程文件夹下，用正斜杠分隔。优先使用静态 PNG，JPEG 需 Pillow。图像不通过外部服务下载。不要在公开成稿里保留个人路径、未授权资料和隐私信息。

## 只改一个标签

```sh
python scripts/rename_label.py draft/figure.pptx "Clamp" "Jaw" --page 1 --out revised.pptx
```

仅适用于唯一匹配、单段、单文本运行的普通英文标签。可以加 `--id` 指定形状编号。出现歧义、溢出、脚本不支持的内容时保留原稿，回到源工程或原生编辑器。单独改 PPTX 不会修改 SVG、备注、图注和工程。若用户还需要这些同步变化，修改 `figure.json` 副本再重建并对照。

## 真实校样和 Word

```sh
python scripts/studio.py proof draft/figure.pptx --out proof --require-notes --width 1772
python scripts/word_figure.py draft proof --out paper-figure.docx
```

在 Windows 桌面 PowerPoint 下，对可信且关闭的文件执行。此示例的 1772 像素适用于约 150 mm 图宽、300 ppi 的导出，按实际图宽与要求重新换算。`paper.py` 的单图方案与多图 `studio.py` 的工程结构不同。不要将 `paper.py` 的 `figure.json` 传入 `studio.py check --project`。避让区已在构图时检查，改图后需重测。

Word 插入对应 PNG，图注采用独立可编辑段落。先检查和补全 `caption.txt`，包含需要公开的来源和许可，再生成 Word 插图。图号与图注沿用该文件的文字。学位论文中的图号需和学校格式统一。图片指纹不匹配、测量不全或检查未通过时拒绝导出。请按实际页面检查长图、长图注和缩小后的字体。

没有桌面 PowerPoint 时仍可交付原生 PPTX、SVG、图注和预检记录。需要交付其他格式时，使用宿主已经可用的本地导出能力，说明使用的编辑器和核实范围。

## 重建教学模型

用新的空目录运行。脚本需要 Blender，在 5.3.1 测试过。第一条命令同时输出透明 PNG、可编辑的 Blender 模型和命名接触检查。第二条命令给未改动相机的正交视图生成表面查询记录。

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/student_models.py -- --views beam beam_rest capacitor compressed electrode pillars sandwich sensor --blend --out teaching-models
blender --background --disable-autoexec teaching-models/beam.blend --python-exit-code 1 --python scripts/surface_map.py -- teaching-models/beam.hit.json
```

只打开自己生成或信任的模型。改过零件、相机、裁剪或画幅后，请放弃旧的定位表，以新图像、相机和部件名重新验证。将新 PNG 放在项目目录里作为普通素材，核对每一个点，别沿用预设演示图的身份。自有模型的核对步骤见[相机与几何检查](geometry.md)。内置装置用于讲解，没有实测量程或灵敏度。
