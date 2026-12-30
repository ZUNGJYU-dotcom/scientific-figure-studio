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
python scripts/paper.py revise draft --preset single --out one-column
python scripts/studio.py check one-column/figure.pptx --project one-column/figure.json --strict --require-notes
```

`demo` 创建六张独立教学示例。只需要查看某一种时可加 `--kind taiji`。`init` 支持 `route`、`device`、`pair`、`plate`，以及[太极图与外围分组图](radial-guide.md)的 `taiji`、`orbit`。实际任务应替换教学素材、标题、图注、来源和落点。`build` 把使用过的项目图像单独存为本地 PNG，按相对路径重写 `figure.json`，连同 `figure.pptx`、`figure.svg`、`caption.txt` 和 `report.json` 一起输出。移动工程时复制整个输出目录。演示模型默认通过技能内的别名读取，想得到完全独立的示例素材时，请在 `init` 或 `demo` 后加 `--portable`。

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

## 方向线与放大区

[跨学科图集](field-guide.md)可提取带方向线的现成工程。也可以给普通 `device`、`pair`、`plate` 或配图路线图的单个面板添加 `arrows`。起点和终点均为原图内的归一化坐标，原点在左上角。只标示有依据的运动、光路和输运。先核对方向、颜色和图例。不要把示意箭头长度解释为速率或强度。

```json
{
  "title": "Discharge",
  "image": "art/cell.png",
  "source": "cell",
  "arrows": [
    {"start": [0.24, 0.16], "end": [0.74, 0.16], "color": "copper"},
    {"start": [0.30, 0.49], "end": [0.64, 0.49], "color": "ink"}
  ]
}
```

- `color` 可选 `ink`、`teal`、`blue`、`copper`、`white`、`red`、`gray`。连续光路段使用 `"head": false`。修改后结合 `--project` 核对起止点和箭头。将图例写入工程的 `legend`，将背景文献 ID 写入 `refs`，并在 `sources` 中给出对应 `reference`。图例和图题均用英文。
- `pair` 或 `plate` 恰好排成一行时，可选用 `"detail_box": [0.549, 0.563, 0.909, 0.977]`。此例是机械臂图的取景窗口，次序为左、上、右、下。使用同一画幅、机位和实际比例的图片，先确认同一个区域在每个面板中都含有目标。上排始终保留全图。下排是同一原图的可编辑局部裁切，不另画新内容。核对局部图的有效 ppi 和标尺。
- 装置图可用 `"halo": true` 给引线加白边，便于在深色零件上辨识。`"heading": true` 将 `title` 放入画面。返修时 `--no-heading` 可取消图内标题，`--no-legend` 适用于已将图例移到稿件中的情况。

## 尺寸与输出

- `--preset thesis`、`single`、`double`、`defense` 的起始图宽分别为 150、85、178 和 305 mm，字体起点为 9、8、9 和 16 pt。
- 通过 `--width-mm`、`--font-pt` 或工程中的 `width_mm` 和 `font_pt` 指定刊物要求。字号支持 0.5 pt 的间隔。`line_pt` 控制线宽，`palette` 或 `--palette` 可设为 `teal`、`blue`、`copper`、`mono`。
- SVG 中只有线条、文字、面板号等是矢量。原始位图继续是位图。请检查有效 ppi、文字宽度及实际显示。任何自动检查都不能替代最终目测。
- 输入图片应放在工程文件夹下，用正斜杠分隔。优先使用静态 PNG，JPEG 需 Pillow。图像不通过外部服务下载。不要在公开成稿里保留个人路径、未授权资料和隐私信息。

## 用原工程返修

`revise` 接受上一版单图文件夹或里面的 `figure.json`。每次输出到新目录，保留旧版。图内文字和排版同步写入 PPTX、SVG 和工程。图注涉及科学语义，需要修改时用 `--caption`、`--caption-zh` 明确给出新稿，未填写的语言沿用原文，在 `report.json` 的 `revision.review` 提醒复核。英文标签替换不会改写文献署名。

```sh
python scripts/paper.py revise draft --rename "Clamp" "Jaw" --caption "Fixture with a fixed jaw." --caption-zh "固定夹爪装置示意图。" --out reviewed
python scripts/paper.py revise reviewed --width-mm 85 --out narrow
python scripts/studio.py check narrow/figure.pptx --project narrow/figure.json --strict --require-notes
```

- `--rename` 只匹配一处完整标签，区分大小写。可重复传入多次，按修改前的名称查找。重名时用报错给出的字段位置核实，复制工程目录后手改对应的 JSON 字段，用 `build` 输出到新目录。
- 只改宽度并保留原有字号，传 `--width-mm 85`。需要 85 mm 和 8 pt 的起始设置，传 `--preset single`。路线图支持 `--flow column`，环形图支持 `--key below`。不要悄悄缩小字号。
- 从 v1.3 开始，返修前对照上次记录的 PPTX、SVG、原图副本、图注和工程校验值。发现改动时先保留两个版本并核对差异，在工程副本里合并，再执行 `build`。v1.2 的记录只有 PPTX 可用于此项对照。缺少记录的旧项目不要假定没有手改。
- `check --project` 可以对照工程核对文字、画布、图像、标注位置和保护区。程序只能识别计划与稿件的差异。留意加载顺序、单位、指向和引用是否真实。

## 只改一个 PPT 标签

```sh
python scripts/rename_label.py draft/figure.pptx "Clamp" "Jaw" --page 1 --out revised.pptx
```

仅适用于唯一匹配、单段、单文本运行的普通英文标签。可以加 `--id` 指定形状编号。出现歧义、溢出、脚本不支持的内容时保留原稿，回到源工程或原生编辑器。单独改 PPTX 不会修改 SVG、备注、图注和工程。若用户还需要这些同步变化，修改 `figure.json` 副本再重建并对照。

## 真实校样和 Word

```sh
python scripts/studio.py proof draft/figure.pptx --project draft/figure.json --out proof --require-notes --width 1772
python scripts/word_figure.py draft proof --out paper-figure.docx
```

在 Windows 桌面 PowerPoint 下，对可信且关闭的文件执行。此示例的 1772 像素适用于约 150 mm 图宽、300 ppi 的导出，按实际图宽与要求重新换算。`check` 和 `proof` 会识别单图与多图两种工程。提供和目标文件对应的那一版工程，保留旁边引用的图片。改图后重新测量。

Word 插入对应 PNG，图注采用独立可编辑段落。先检查和补全 `caption.txt`，包含需要公开的来源和许可，再生成 Word 插图。图号与图注沿用该文件的文字。学位论文中的图号需和学校格式统一。图片指纹不匹配、测量不全或检查未通过时拒绝导出。请按实际页面检查长图、长图注和缩小后的字体。

没有桌面 PowerPoint 时仍可交付原生 PPTX、SVG、图注和预检记录。需要交付其他格式时，使用宿主已经可用的本地导出能力，说明使用的编辑器和核实范围。

## 重建教学模型

用新的空目录运行。脚本需要 Blender，在 5.3.1 测试过。第一条命令同时输出透明 PNG、可编辑的 Blender 模型和命名接触检查。第二条命令给未改动相机的正交视图生成表面查询记录。

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/student_models.py -- --views beam beam_rest capacitor compressed electrode pillars sandwich sensor --blend --out teaching-models
blender --background --disable-autoexec teaching-models/beam.blend --python-exit-code 1 --python scripts/surface_map.py -- teaching-models/beam.hit.json
```

只打开自己生成或信任的模型。改过零件、相机、裁剪或画幅后，请放弃旧的定位表，以新图像、相机和部件名重新验证。将新 PNG 放在项目目录里作为普通素材，核对每一个点，别沿用预设演示图的身份。自有模型的核对步骤见[相机与几何检查](geometry.md)。内置装置用于讲解，没有实测量程或灵敏度。
