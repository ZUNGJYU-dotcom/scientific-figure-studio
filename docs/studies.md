# Research gallery · 跨学科图集

[30 页可编辑 PPTX](../skills/scientific-figure-studio/assets/studies/research-figures.pptx) · [按主题提取单图](../skills/scientific-figure-studio/references/field-guide.md) · [模型生成入口](../skills/scientific-figure-studio/scripts/field_models.py)

下面的图片为实际 PowerPoint 导出。每组左侧标出结构，右侧解释状态或过程。可下载图集或用主题代号提取原生 PPTX、SVG、素材、图注和工程。原始图像为本项目的 Blender 示意，参考资料用于核实机理。

The figures are editable in PowerPoint. Run `python scripts/gallery.py build --subjects arm --out robot` inside the skill, substituting the topic key. The images were modeled for this project. The citations provide scientific background and do not imply endorsement. Values and proportions are illustrative.

## 生物 · Biology

### 01–02 气孔与保卫细胞 · Stomatal aperture  `stomata`

| Structure | Comparison or sequence |
| --- | --- |
| [![Guard cells around a stomatal pore](fields/01-stomata-structure.png)](fields/01-stomata-structure.png) | [![Aperture between paired guard cells](fields/02-stomata-comparison.png)](fields/02-stomata-comparison.png) |

两幅图以相同视角表示两侧保卫细胞内壁之间的狭缝和开口。开度变化仅作示意，未据此测量膨压或气体交换。

[Scientific Reports (2023). Vacuolar control of stomatal opening revealed by 3D imaging of the guard cells](https://doi.org/10.1038/s41598-023-34273-x)

### 03–04 轴突与髓鞘 · Axons and myelin  `axon`

| Structure | Comparison or sequence |
| --- | --- |
| [![Myelin and nodes along a peripheral axon](fields/03-axon-structure.png)](fields/03-axon-structure.png) | [![Action potential propagation along an axon](fields/04-axon-comparison.png)](fields/04-axon-comparison.png) |

箭头表示无髓轴突沿膜传播与有髓轴突在郎飞结处再生动作电位的差别。图标不代表真实通道密度或速度，省略部分胶质细胞结构。

[StatPearls. Histology, Axon](https://www.ncbi.nlm.nih.gov/books/NBK554388/) · [Grider et al. Neuroanatomy, Nodes of Ranvier](https://www.ncbi.nlm.nih.gov/books/NBK537273/)

## 化学 · Chemistry

### 05–06 锂离子电芯 · Lithium-ion cell  `cell`

| Structure | Comparison or sequence |
| --- | --- |
| [![Electrode stack in a lithium-ion cell](fields/05-cell-structure.png)](fields/05-cell-structure.png) | [![Charge transport in a lithium-ion cell](fields/06-cell-comparison.png)](fields/06-cell-comparison.png) |

左侧为石墨负极。放电时锂离子经浸有电解液的隔膜向正极迁移，电子通过外电路到达正极。充电时两者净迁移方向反转。球的位置仅为示意。

[US Department of Energy. Peering Into Batteries](https://www.energy.gov/science/articles/peering-batteries-x-rays-reveal-lithium-ions-mysteries) · [US Department of Energy. Propulsion Materials, 2010 Annual Progress Report](https://www.energy.gov/sites/prod/files/2014/03/f8/2010_propulsion_materials.pdf#page=50)

### 07–08 铂表面氧化 · Surface catalysis  `catalysis`

| Structure | Comparison or sequence |
| --- | --- |
| [![Coadsorption on a platinum surface](fields/07-catalysis-structure.png)](fields/07-catalysis-structure.png) | [![A surface reaction between adsorbed CO and O](fields/08-catalysis-comparison.png)](fields/08-catalysis-comparison.png) |

铂表面吸附态 CO 与 O 的反应示意。中间一幅表示吸附物相邻的构型，不代表计算得到的过渡态。右侧示出二氧化碳离开表面。

[Campbell et al. A molecular beam study of the catalytic oxidation of CO on a Pt(111) surface](https://doi.org/10.1063/1.440029)

## 环境 · Environment

### 09–10 膜分离 · Membrane separation  `membrane`

| Structure | Comparison or sequence |
| --- | --- |
| [![Layers of a cross-flow filtration module](fields/09-membrane-structure.png)](fields/09-membrane-structure.png) | [![Feed and permeate paths at a membrane](fields/10-membrane-comparison.png)](fields/10-membrane-comparison.png) |

死端过滤的主进料方向指向膜面，错流过滤的主进料方向平行于膜面。两种模式都有跨膜透过流，颗粒尺寸为示意。

[Cytiva. Cross flow filtration method handbook](https://cdn.cytivalifesciences.com/api/public/content/VSrwJM0szEyfsZZdaGb44g-pdf?v=b72d463b#page=5)

### 11–12 潜水含水层 · Groundwater  `aquifer`

| Structure | Comparison or sequence |
| --- | --- |
| [![A well in an unconfined aquifer](fields/11-aquifer-structure.png)](fields/11-aquifer-structure.png) | [![Water-table drawdown around a pumping well](fields/12-aquifer-comparison.png)](fields/12-aquifer-comparison.png) |

在理想化潜水含水层中，抽水使井附近水位下降，形成降落漏斗。图中降深不代表实测或数值模拟结果。

[US Geological Survey. Ground Water and the Rural Homeowner](https://pubs.usgs.gov/gip/gw_ruralhomeowner/pdf/gw_ruralhomeowner.pdf#page=16) · [US Geological Survey. Confined and unconfined aquifers](https://www.usgs.gov/faqs/what-difference-between-a-confined-and-a-water-table-unconfined-aquifer)

## 材料 · Materials

### 13–14 层合复合材料 · Composite laminates  `laminate`

| Structure | Comparison or sequence |
| --- | --- |
| [![Ply orientation in a composite laminate](fields/13-laminate-structure.png)](fields/13-laminate-structure.png) | [![Two four-ply layups](fields/14-laminate-comparison.png)](fields/14-laminate-comparison.png) |

两种四层铺层方案，顺序自下而上。仅比较纤维方向，不据此判断强度或刚度高低。

[A. T. Nettles. Basic Mechanics of Laminated Composite Plates, NASA RP-1351](https://ntrs.nasa.gov/citations/19950009349)

### 15–16 立方晶胞 · Cubic crystals  `lattice`

| Structure | Comparison or sequence |
| --- | --- |
| [![Sites of a face-centered cubic cell](fields/15-lattice-structure.png)](fields/15-lattice-structure.png) | [![Body-centered and face-centered cubic cells](fields/16-lattice-comparison.png)](fields/16-lattice-comparison.png) |

体心立方晶胞包含顶角和体心格点。面心立方晶胞包含顶角和六个面心格点。顶角与面心均与相邻晶胞共用。

[MIT OpenCourseWare 3.091, Introduction to Solid-State Chemistry](https://ocw.mit.edu/courses/3-091-introduction-to-solid-state-chemistry-fall-2018/fb4be166dbbac638423967647ca2799b_MIT3_091F18_REC13.pdf)

## 医学 · Medicine

### 17–18 眼球调焦 · Eye accommodation  `eye`

| Structure | Comparison or sequence |
| --- | --- |
| [![Optical structures of the eye](fields/17-eye-structure.png)](fields/17-eye-structure.png) | [![Lens shape during accommodation](fields/18-eye-comparison.png)](fields/18-eye-comparison.png) |

近调节时晶状体更厚、曲率更大，入射光束的发散程度增加。光线仅用于定性说明，未进行光学仿真，省略瞳孔调节。

[Neuroscience. The Formation of Images on the Retina](https://www.ncbi.nlm.nih.gov/books/NBK11079/) · [StatPearls. Physiology, Accommodation](https://www.ncbi.nlm.nih.gov/books/NBK542189/)

### 19–20 超声成像 · Diagnostic ultrasound  `ultrasound`

| Structure | Comparison or sequence |
| --- | --- |
| [![Layers of a piezoelectric ultrasound probe](fields/19-ultrasound-structure.png)](fields/19-ultrasound-structure.png) | [![Transmission and return of an ultrasound pulse](fields/20-ultrasound-comparison.png)](fields/20-ultrasound-comparison.png) |

脉冲经耦合层传入组织，在声阻抗不同的界面处部分反射。发射与回波路径为便于辨认而错开，不代表临床扫描或诊断结果。

[Ultrasonic transducers for medical diagnostic imaging](https://pmc.ncbi.nlm.nih.gov/articles/PMC6208471/) · [US Food and Drug Administration. Ultrasound Imaging](https://www.fda.gov/radiation-emitting-products/medical-imaging/ultrasound-imaging)

## 工程 · Engineering

### 21–22 微流控液滴 · Microfluidics  `droplets`

| Structure | Comparison or sequence |
| --- | --- |
| [![Flow focusing in a microchannel](fields/21-droplets-structure.png)](fields/21-droplets-structure.png) | [![Two geometries for droplet formation](fields/22-droplets-comparison.png)](fields/22-droplets-comparison.png) |

T 形通道中，分散相从支路进入横向连续相。流动聚焦通道中，两侧连续相使中间的分散相变窄。箭头颜色区分流体，不表示流速。

[Anna, Bontoux and Stone. Formation of dispersions using flow focusing in microchannels](https://doi.org/10.1063/1.1537519) · [Garstecki et al. Formation of droplets and bubbles in a microfluidic T-junction](https://doi.org/10.1039/b510841a)

### 23–24 平面场效应管 · Semiconductor devices  `mosfet`

| Structure | Comparison or sequence |
| --- | --- |
| [![Cross section of a planar n-channel MOSFET](fields/23-mosfet-structure.png)](fields/23-mosfet-structure.png) | [![Electron inversion at the gate dielectric](fields/24-mosfet-comparison.png)](fields/24-mosfet-comparison.png) |

增强型器件在零栅压下没有强反型沟道。栅压超过阈值且漏压较小时，电子反型层连接源漏。未画出漏电和沟道夹断。

[MIT OpenCourseWare 6.004, Computation Structures](https://ocw.mit.edu/courses/6-004-computation-structures-spring-2017/pages/c3/c3s1/)

### 25–26 六轴机械臂 · Robotics  `arm`

| Structure | Comparison or sequence |
| --- | --- |
| [![Six-axis manipulator with a parallel gripper](fields/25-arm-structure.png)](fields/25-arm-structure.png) | [![Grasp and lift of a cylindrical workpiece](fields/26-arm-comparison.png)](fields/26-arm-comparison.png) |

两指先张开，随后两侧指垫同时接触圆柱工件，再随手腕抬升。肩、肘和腕俯仰角改变，工具轴保持竖直。下排为三个状态下同一视野的等倍率局部放大。三个离散姿态仅说明几何关系，未证明力封闭或连续轨迹无碰撞。

[Lynch and Park. Modern Robotics](https://modernrobotics.northwestern.edu/nu-gm-book-resource/4-1-1-product-of-exponentials-formula-in-the-space-frame/) · [ABB Robotics. Product specification IRB 1200 on OmniCore, 3HAC081417-001, rev. M](https://library.e.abb.com/public/2a49a455c8cb40ccbd757b2dc9f33f4a/3HAC081417%20PS%20IRB%201200%20on%20OmniCore-en.pdf#page=12) · [SCHUNK. Two-finger parallel grippers, PGN-plus](https://schunk.com/ca/en/gripping-systems/parallel-gripper/pgn-plus/c/PGR_16)

### 27–28 热管 · Heat transfer  `heatpipe`

| Structure | Comparison or sequence |
| --- | --- |
| [![Liquid and vapor paths in a heat pipe](fields/27-heatpipe-structure.png)](fields/27-heatpipe-structure.png) | [![Two capillary return structures](fields/28-heatpipe-comparison.png)](fields/28-heatpipe-comparison.png) |

纵向沟槽和多孔衬层分别表示两种毛细回流结构，内部保留蒸气通道。图示尺寸和孔隙大小不是设计参数。

[NASA. Small Spacecraft Technology State of the Art](https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/) · [NASA Technical Reports Server, report 19810065690](https://ntrs.nasa.gov/api/citations/19810065690/downloads/19810065690.pdf#page=156)

### 29–30 叠层隔震支座 · Structural isolation  `bearing`

| Structure | Comparison or sequence |
| --- | --- |
| [![Steel-reinforced elastomeric bearing](fields/29-bearing-structure.png)](fields/29-bearing-structure.png) | [![Lateral displacement of a laminated bearing](fields/30-bearing-comparison.png)](fields/30-bearing-comparison.png) |

下端板固定，上端板水平平移。中间橡胶层发生剪切，钢板保持平行。仅为运动学示意，不能用来计算结构性能。

[Federal Highway Administration. Design example for prestressed concrete girder superstructures](https://www.fhwa.dot.gov/Bridge/lrfd/fhwanhi04043.pdf#page=195)

## Model scope · 核对范围

The diagrams describe selected states. Named mesh contacts, camera targets and source identities were checked separately. They do not measure performance or establish calibration, clinical validity, manufacturing tolerances, force closure or collision-free travel through intermediate configurations.

两种晶胞中的线段是边界。机械臂的六个转动关节与独立夹爪分开计数。上下排夹爪图使用同一机位的原始视图与等倍率放大区。光路未进行定量光线追迹。

[Validation record](VERIFICATION.md) · [License](../LICENSE)
