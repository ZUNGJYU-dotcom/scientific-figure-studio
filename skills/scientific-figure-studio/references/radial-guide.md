# 太极式总览与环形分组图

## 先看中心要表达什么

- 中间是**一对能直接比较的状态**，例如接触前后、同一样品的实物与响应。用 `taiji`，也就是常说的八卦图。两幅图分别位于白色和深色半区。内圈三段，每段对应外圈相邻两类，每类放一张或两张示例。
- 中间是**一个装置或概念**，外面是它的几个分支。用 `orbit`。中心一幅图，外围两至四类，每类一张或两张示例。四类各两张时，外面有八幅小图。
- 需要六个功能围绕单图时，见 [wheel](composition.md)。有独立验证条目和分组术语时，见 [taxonomy](composition.md)。六类、十二张图的单中心版可用 `atlas`。请按研究问题选版式，不凑分类数量。

所有扇区按类别等分，不编码数值。若图中箭头会让读者误以为过程循环，设 `"arrows": false`。此开关只对太极图生效。单中心图始终使用无方向的分类环。图内英文文字、分区和内圈都可在 PowerPoint 中编辑，每一幅渲染图为独立图片。SVG 与 PPTX 使用同一套布局和图像。图源与改编记录在演讲者备注中，投稿时把需要的署名移到稿件图注或图内。

## 可以直接发给 Agent

> 请用 scientific-figure-studio 做一张太极式光纤触觉总览。圆心左侧放未加载状态，右侧放受压状态。内环分接触、光路和读出三个部分，外圈按探头、支撑、布线、纤芯、接收和光源分六组。先用包内示意模型，图宽 150 mm，保留 PPT 分组、SVG 与中英文图注，检查文字和边缘。

> 用我的模块照片替换整套示例。中心放组装后的装置。外面按实际功能分三组，每组使用两张图。保留照片宽高比和标尺，短标签用英文，图注用中文。没有依据的部件不要补画。

## Agent 执行步骤

在技能目录中解析脚本路径，在用户项目的新文件夹里写入。以下示例中的 `work` 代表项目路径。运行示例无需 Blender 或 PowerPoint。

```sh
python scripts/paper.py init taiji --portable --out work/plan
python scripts/paper.py build work/plan/figure.json --out work/large
python scripts/paper.py revise work/large --preset single --out work/small
python scripts/studio.py check work/small/figure.pptx --project work/small/figure.json --strict --require-notes
```

保留原来的主字号并改成窄版时，把 `--preset single` 换成 `--width-mm 85`。太极图和单中心图的模板文字采用同一主字号。换用自己的研究素材时，替换 `artwork-*.png` 或修改工程内文件名，同时更新每个来源和图注。把第一行的 `taiji` 换成 `orbit` 即可切换版式。只看成品可打开 [太极图](../assets/optics/taiji.pptx) 和 [环形图](../assets/optics/orbit.pptx)。图内模型可用下面的命令重新生成。此命令在全新的 Blender 后台场景中工作，`--blend` 保存可自行改动的模型。

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/fiber_models.py -- --scale 0.72 --samples 96 --blend --out work/models
```

压头和支撑的检查只覆盖示例状态，不能据此判断实际器件性能或整个行程。橙色线代表光纤。示意形变、器件尺寸和颜色均不承载实验数据。

## 换成自己的材料

1. 从完整的 `figure.json` 例子开始，先替换标题和图注。把授权图片放入同一项目的 `art` 目录。给每个来源写出作者、图号、修改、使用许可或自有作品信息，见[来源说明](provenance.md)。科研项目中替换全部以 `@` 开头的演示素材，保留对应的 `source` 标识。
2. `center` 是按顺序排列的列表。`taiji` 中的第一幅在浅色半区，第二幅在深色半区。明确对应位置、拍摄方向与状态。示例中两个状态在同一相机视角下绘制。若原图并非等比例，必须在图注里说明。
3. `sectors` 中每个条目包含 `title` 和 `items`。每个小图与中心图都需要 `title`、`image`、`source`，可选 `alt`。太极图从左侧起顺时针，依次为左、左上、右上、右、右下、左下。内圈 `bands` 按此顺序每两类对应一个段。单中心环形图从左侧分界开始顺时针，无需填 `bands`。
4. `key` 默认 `auto`。窄图或长名称可以传 `--key below`，图里只放小写字母，完整名称排在下方。强制把小图名放在图内使用 `--key inline`。内外环标题应保持简短。标题过长时，同组标题可移到索引，圆心使用 S1/S2，内环用大写字母，外圈用数字。用 `--key inline` 时若无法放下就会提示缩短。如果索引里仍放不下，向作者确认简称或改宽度，不自动缩小字号。
5. 试把整张图放到实际版心查看，核对曲线分区、字母与图例的一一对应、白底和深色底上的图像边界。图注在 `caption.txt` 中。修改时沿用 [单图工程与返修](paper-guide.md)。

### One sector in a new project

```json
{
  "title": "Probes",
  "items": [
    {"title": "Ball tip", "image": "art/ball.png", "source": "photos"},
    {"title": "Flat tip", "image": "art/flat.png", "source": "photos"}
  ]
}
```

这个片段只代表 `sectors` 数组中的一项。把 `photos` 定义在工程的 `sources` 中。对照图的素材必须实际对应其标签。图片看不清时，询问作者或明确标记需要复核的部件。

## Composition sources

The paired center and three-band layout adapt the arrangement of [Wang et al., Figure 1](https://doi.org/10.1007/s40820-023-01013-9). The single center and outer views draw on [Hegde et al., Figure 1](https://doi.org/10.1021/acsnano.3c04089). © 2023 the respective authors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). These examples use new editable paths, text, colors and original Blender models. They contain no article insets.
