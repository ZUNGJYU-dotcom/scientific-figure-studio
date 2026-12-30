# 给第一次用 Skill 画论文图的同学

**先看一个例子。** 打开 [悬臂梁装置图](assets/teaching/device.pptx)。点一下 `Strain gauge`，可以直接改字。引线、圆点和装置图各自独立。三维装置本身是透明底图，若要改零件，需要修改模型再渲染。

## 安装一次

使用自己的 Agent。解压后保留整个 `scientific-figure-studio` 文件夹。把下面的话发给能读写该文件夹的 Agent，指定自己的论文项目目录。无需自己编写脚本。

> 请在我指定的论文项目中安装这个 scientific-figure-studio。先检查解压后的 SKILL.md 和 references/agent-guide.md，按当前宿主的项目级技能目录复制整个文件夹。不要覆盖我已有的修改。请告诉我安装位置、版本和启用方法。不要上传我的文件。

安装后按宿主要求刷新或新开对话。如果 Agent 没识别到，按[对应软件的安装目录](references/agent-guide.md)检查文件夹有没有多套一层。能读文件但没有技能入口时，可请 Agent 直接阅读这份 [SKILL.md](SKILL.md) 再按文件中的步骤完成任务。

## 发出第一条绘图请求

> 使用 scientific-figure-studio。我做了样品制备、力传感器标定、加载测试和误差分析。按这四步画一张宽 150 mm 的英文技术路线图。给我能改字和箭头的 PPTX、SVG、中英文图注。请在新文件夹里保存，告诉我你检查了什么。

换成自己的实验步骤。装置图请附上你可以使用的原图，标出容易认错的零件。使用云端 Agent 时，先确认导师或课题组允许提供这些材料。

## 用一句话改图

> 把第二步改成 Force calibration。改为 85 mm 单栏，按印刷尺寸重排，字号至少 8 pt。保持其他步骤和顺序，另存一版。同步修改 SVG 和图注。

从[12 条常用请求](references/student-prompts.md)里选一个，把尺寸、术语、图片换成你的。其他样例有[四步装配](assets/teaching/route.pptx)、[受压前后](assets/teaching/pair.pptx)、[四幅过程图](assets/teaching/plate.pptx)和[七种固定版式的说明](references/composition.md)。

## 收到文件后

- 打开 PPTX，核对英文术语、箭头指向、接触间隙、标尺和来源。保留完整输出目录，方便后续改图。
- 图内用英文。中英文图注单独交付。没有实测数据时，教学图只能作为示意。这里不画实验曲线或统计图，也不包含整篇论文。
- 基础出图需要 Agent 有文件读写、执行权限及 Python 3.10+。纯聊天环境只能给设计建议。JPEG 和透明轮廓检测需 Pillow。三维重建需 Blender。内置实测校样流程需 Windows 桌面版 PowerPoint。
- 此 Skill 的完整代码、文档和自制素材按 [MIT](LICENSE) 公开。使用自己的软件与账号，按原图要求保留第三方许可和署名。

## Quick start in English

Keep this folder intact. Use the [host directory table](references/agent-guide.md) or ask a file-capable agent to inspect the folder and install it for your project. Reload skills or start a new conversation. Try the following request.

> Use scientific-figure-studio to draw a 150 mm workflow with four stages. Prepare the sample, calibrate the force sensor, apply the load and analyze the error. Keep the labels and arrows editable in PowerPoint. Deliver the SVG and caption separately. Save the source plan. Tell me which checks actually ran.

[Skill instructions](SKILL.md) · [Agent workflow](references/paper-guide.md) · [Geometry checks](references/geometry.md) · [Source attribution](references/provenance.md)
