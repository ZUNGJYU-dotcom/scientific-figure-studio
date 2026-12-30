# 给第一次用 Skill 画论文图的同学

**把 `scientific-figure-studio.zip` 和你想画的内容一起发给 Agent。** 例如

> 用附件里的 Skill，把样品制备、标定、加载、误差分析画成一张英文技术路线图。我要能在 PowerPoint 里改字和箭头。

如果平台不支持读取压缩包，先解压整个文件夹交给 Agent。想长期使用，可以让它把此包安装到论文项目。带 `CHANNEL.json` 的入口在你请它画图时会先核对 [GitHub 最新正式版](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/latest)，按需下载并运行本仓库的新代码。无需每次要求升级。若不允许联网，选用[离线方式](references/updates.md)。图集首次使用需要下载，基础版式随包提供。

**从你想做的图开始。** 想做带太极圆心的综述图，先打开[双状态八卦图](assets/optics/taiji.pptx)。只有一个主体时可以用[四区环形图](assets/optics/orbit.pptx)。打开 [悬臂梁装置图](assets/teaching/device.pptx)。点一下 `Strain gauge`，可以直接改字。引线、圆点和装置图各自独立。三维装置本身是透明底图，若要改零件，需要修改模型再渲染。

## 直接找自己的方向

[30 页科研图集](references/field-guide.md)涵盖生物、化学、环境、材料、医学和工程。翻到第 25–26 页可以看到白色六轴机械臂和等倍率夹持放大图。只想改其中一个主题，请参考[按主题提取](references/field-guide.md)。

> 使用 scientific-figure-studio 提取图集里的膜分离。生成独立的结构图与两种流动方式对照图，保留英文标注、中英文图注和来源。先用示例讲清楚，再换成我的材料。不要把示意图当作实测结果。

从 GitHub 下载整个仓库时，安装的是里面的 `skills/scientific-figure-studio`，不是仓库最外层。确认 `SKILL.md`、`assets`、`scripts` 和 `references` 在同一层。

## 安装一次

使用自己的 Agent。解压后保留整个 `scientific-figure-studio` 文件夹。把下面的话发给能读写该文件夹的 Agent，指定自己的论文项目目录。无需自己编写脚本。

> 请在我指定的论文项目中安装这个 scientific-figure-studio。先检查解压后的 SKILL.md 和 references/agent-guide.md，按当前宿主的项目级技能目录复制整个文件夹。不要覆盖我已有的修改。请告诉我安装位置、版本和启用方法。不要上传我的文件。

可让 Agent 运行 `python scripts/agent_setup.py --self-test`，试做并检查一张临时八卦图。已经用过旧版的同学，可以看[保留旧版的更新步骤](references/agent-guide.md#更新旧版)。安装后按宿主要求刷新或新开对话。如果 Agent 没识别到，按[对应软件的安装目录](references/agent-guide.md)检查文件夹有没有多套一层。能读文件但没有技能入口时，可请 Agent 直接阅读这份 [SKILL.md](SKILL.md) 再按文件中的步骤完成任务。

## 发出第一条绘图请求

> 使用 scientific-figure-studio。我做了样品制备、力传感器标定、加载测试和误差分析。按这四步画一张宽 150 mm 的英文技术路线图。给我能改字和箭头的 PPTX、SVG、中英文图注。请在新文件夹里保存，告诉我你检查了什么。

换成自己的实验步骤。装置图请附上你可以使用的原图，标出容易认错的零件。使用云端 Agent 时，先确认导师或课题组允许提供这些材料。

## 用一句话改图

> 把第二步改成 Force calibration。改为 85 mm 单栏，按印刷尺寸重排，字号至少 8 pt。保持其他步骤和顺序，另存一版。同步修改 SVG 和图注。

从[常用请求](references/student-prompts.md)里选一个，把尺寸、术语、图片换成你的。其他样例有[四步装配](assets/teaching/route.pptx)、[受压前后](assets/teaching/pair.pptx)、[四幅过程图](assets/teaching/plate.pptx)和[七种固定版式的说明](references/composition.md)。

## 收到文件后

- 打开 PPTX，核对英文术语、箭头指向、接触间隙、标尺和来源。保留完整输出目录，方便后续改图。
- 图内用英文。中英文图注单独交付。没有实测数据时，教学图只能作为示意。这里不画实验曲线或统计图，也不包含整篇论文。
- 基础出图需要 Agent 有文件读写、执行权限及 Python 3.10+。纯聊天环境只能给设计建议。JPEG 和透明轮廓检测需 Pillow。三维重建需 Blender。内置实测校样流程需 Windows 桌面版 PowerPoint。
- 此 Skill 的完整代码、文档和自制素材按 [MIT](LICENSE) 公开。使用自己的软件与账号，按原图要求保留第三方许可和署名。

## Quick start in English

Attach the delivery ZIP together with your drawing request. An entry with `CHANNEL.json` checks the [official stable release](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/latest) and can download and execute new code from this repository. Set `SFS_OFFLINE=1` to stay offline. Keep this folder intact. Use the [host directory table](references/agent-guide.md) or ask a file-capable agent to inspect the folder and install it for your project. Reload skills or start a new conversation. Try the following request.

> Use scientific-figure-studio to draw a 150 mm workflow with four stages. Prepare the sample, calibrate the force sensor, apply the load and analyze the error. Keep the labels and arrows editable in PowerPoint. Deliver the SVG and caption separately. Save the source plan. Tell me which checks actually ran.

[30 research figures](references/field-guide.md) · [Editable paired center](assets/optics/taiji.pptx) · [Single-center example](assets/optics/orbit.pptx) · [Skill instructions](SKILL.md) · [Agent workflow](references/paper-guide.md) · [Geometry checks](references/geometry.md) · [Source attribution](references/provenance.md)
