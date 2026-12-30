"""Editorial content for paired classroom plates. Citations are contextual, not art sources."""

REFS = {
    "pores": (
        "Scientific Reports (2023). Vacuolar control of stomatal opening revealed by 3D imaging of the guard cells",
        "Guard-cell shape and aperture",
        "10.1038/s41598-023-34273-x",
    ),
    "nodes": (
        "Grider et al. Neuroanatomy, Nodes of Ranvier",
        "Myelin gaps and nodal conduction",
        "https://www.ncbi.nlm.nih.gov/books/NBK537273/",
    ),
    "axon": (
        "StatPearls. Histology, Axon",
        "Axonal anatomy and myelination",
        "https://www.ncbi.nlm.nih.gov/books/NBK554388/",
    ),
    "doe": (
        "US Department of Energy. Peering Into Batteries",
        "Lithium transport and electrode roles during discharge",
        "https://www.energy.gov/science/articles/peering-batteries-x-rays-reveal-lithium-ions-mysteries",
    ),
    "foil": (
        "US Department of Energy. Propulsion Materials, 2010 Annual Progress Report",
        "Electrode coatings and metallic current collectors",
        "https://www.energy.gov/sites/prod/files/2014/03/f8/2010_propulsion_materials.pdf#page=50",
    ),
    "platinum": (
        "Campbell et al. A molecular beam study of the catalytic oxidation of CO on a Pt(111) surface",
        "Surface CO and oxygen adatoms",
        "10.1063/1.440029",
    ),
    "filter": (
        "Cytiva. Cross flow filtration method handbook",
        "Principles of cross-flow and normal-flow filtration, section 1.1",
        "https://cdn.cytivalifesciences.com/api/public/content/VSrwJM0szEyfsZZdaGb44g-pdf?v=b72d463b#page=5",
    ),
    "well": (
        "US Geological Survey. Ground Water and the Rural Homeowner",
        "Water levels during pumping, diagram of a cone of depression",
        "https://pubs.usgs.gov/gip/gw_ruralhomeowner/pdf/gw_ruralhomeowner.pdf#page=16",
    ),
    "aquifer": (
        "US Geological Survey. Confined and unconfined aquifers",
        "Water table in an unconfined aquifer",
        "https://www.usgs.gov/faqs/what-difference-between-a-confined-and-a-water-table-unconfined-aquifer",
    ),
    "plies": (
        "A. T. Nettles. Basic Mechanics of Laminated Composite Plates, NASA RP-1351",
        "Lamina axes and the laminate coordinate system",
        "https://ntrs.nasa.gov/citations/19950009349",
    ),
    "lattice": (
        "MIT OpenCourseWare 3.091, Introduction to Solid-State Chemistry",
        "Recitation 13, Bravais lattices and crystal packing",
        "https://ocw.mit.edu/courses/3-091-introduction-to-solid-state-chemistry-fall-2018/fb4be166dbbac638423967647ca2799b_MIT3_091F18_REC13.pdf",
    ),
    "lens": (
        "Neuroscience. The Formation of Images on the Retina",
        "Corneal and lens refraction",
        "https://www.ncbi.nlm.nih.gov/books/NBK11079/",
    ),
    "accommodation": (
        "StatPearls. Physiology, Accommodation",
        "Accommodation for near vision",
        "https://www.ncbi.nlm.nih.gov/books/NBK542189/",
    ),
    "probe": (
        "Ultrasonic transducers for medical diagnostic imaging",
        "Structure of a conventional piezoelectric ultrasound transducer",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC6208471/",
    ),
    "echo": (
        "US Food and Drug Administration. Ultrasound Imaging",
        "Reflected acoustic waves and image formation",
        "https://www.fda.gov/radiation-emitting-products/medical-imaging/ultrasound-imaging",
    ),
    "flow": (
        "Anna, Bontoux and Stone. Formation of dispersions using flow focusing in microchannels",
        "Flow-focusing geometry",
        "10.1063/1.1537519",
    ),
    "tee": (
        "Garstecki et al. Formation of droplets and bubbles in a microfluidic T-junction",
        "Geometry and breakup at a junction",
        "10.1039/b510841a",
    ),
    "nmos": (
        "MIT OpenCourseWare 6.004, Computation Structures",
        "Section 3.1 on MOSFET cross sections and channels",
        "https://ocw.mit.edu/courses/6-004-computation-structures-spring-2017/pages/c3/c3s1/",
    ),
    "axes": (
        "ABB Robotics. Product specification IRB 1200 on OmniCore, 3HAC081417-001, rev. M",
        "p. 12, figure xx1300000365, axis conventions only. This original model is not a manufacturer CAD file",
        "https://library.e.abb.com/public/2a49a455c8cb40ccbd757b2dc9f33f4a/3HAC081417%20PS%20IRB%201200%20on%20OmniCore-en.pdf#page=12",
    ),
    "grip": (
        "SCHUNK. Two-finger parallel grippers, PGN-plus",
        "Parallel fingers and linear guides. Concept only",
        "https://schunk.com/ca/en/gripping-systems/parallel-gripper/pgn-plus/c/PGR_16",
    ),
    "robot": (
        "Lynch and Park. Modern Robotics",
        "Chapter 4. Forward kinematics of open chains in the space frame",
        "https://modernrobotics.northwestern.edu/nu-gm-book-resource/4-1-1-product-of-exponentials-formula-in-the-space-frame/",
    ),
    "capillary": (
        "NASA Technical Reports Server, report 19810065690",
        "Capillary structures and axial grooves",
        "https://ntrs.nasa.gov/api/citations/19810065690/downloads/19810065690.pdf#page=156",
    ),
    "wick": (
        "NASA. Small Spacecraft Technology State of the Art",
        "Section 7. Thermal control and heat pipes",
        "https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/",
    ),
    "bearing": (
        "Federal Highway Administration. Design example for prestressed concrete girder superstructures",
        "Steel-reinforced elastomeric bearing design and shear deformation",
        "https://www.fhwa.dot.gov/Bridge/lrfd/fhwanhi04043.pdf#page=195",
    ),
}


def citation(key):
    credit, locator, source = REFS[key]
    value = dict(kind="reference", credit=credit, locator=locator)
    value["doi" if source.startswith("10.") else "url"] = source
    return value


def case(field, name, refs, structure, comparison, views, palette="teal"):
    return dict(
        field=field,
        name=name,
        refs=refs,
        structure=structure,
        comparison=comparison,
        labels=views,
        palette=palette,
    )


TOPICS = {
    "stomata": case(
        "Biology",
        "Stomatal aperture",
        ["pores"],
        (
            "Guard cells around a stomatal pore",
            "A simplified surface view of a stoma. The cutaway exposes a nucleus and chloroplasts in each guard cell. The epidermal cell outlines are schematic.",
            "叶表皮气孔的示意性剖视图。保卫细胞内示出细胞核和叶绿体。表皮细胞轮廓、细胞器数量和尺寸均为示意。",
        ),
        (
            "Aperture between paired guard cells",
            "The gap between the inner guard-cell walls differs in the two views. The panels illustrate aperture states, not measured changes in turgor or gas exchange.",
            "两幅图以相同视角表示两侧保卫细胞内壁之间的狭缝和开口。开度变化仅作示意，未据此测量膨压或气体交换。",
        ),
        ["Narrow pore", "Open pore"],
    ),
    "axon": case(
        "Biology",
        "Axons and myelin",
        ["axon", "nodes"],
        (
            "Myelin and nodes along a peripheral axon",
            "Successive myelin segments surround a single peripheral axon. The stepped end is a cutaway to reveal the wraps. Layer counts and lengths are illustrative.",
            "同一条外周轴突外包绕着分段的髓鞘。阶梯状断端用于展示包绕层次，层数与长度未按实际比例绘制。",
        ),
        (
            "Action potential propagation along an axon",
            "Arrows indicate successive sites of signal regeneration along an unmyelinated axon and at nodes of a myelinated axon. Channel symbols and distances are conceptual. Other glial structures are omitted.",
            "箭头表示无髓轴突沿膜传播与有髓轴突在郎飞结处再生动作电位的差别。图标不代表真实通道密度或速度，省略部分胶质细胞结构。",
        ),
        ["Unmyelinated", "Myelinated"],
        "blue",
    ),
    "cell": case(
        "Chemistry",
        "Lithium-ion cell",
        ["doe", "foil"],
        (
            "Electrode stack in a lithium-ion cell",
            "Exploded view of an illustrative graphite and metal-oxide cell. Copper and aluminum support the negative and positive coatings, respectively. Gaps reveal the layer order. Pore and particle sizes are schematic.",
            "石墨负极和金属氧化物正极电芯的分层示意。铜箔和铝箔分别支撑负极和正极。图中间距用于分解展示，孔隙与颗粒未按实际比例绘制。",
        ),
        (
            "Charge transport in a lithium-ion cell",
            "The graphite electrode is on the left. During discharge, lithium ions cross the electrolyte-filled separator toward the positive electrode. Electrons travel through the external circuit. Both net directions reverse during charging.",
            "左侧为石墨负极。放电时锂离子经浸有电解液的隔膜向正极迁移，电子通过外电路到达正极。充电时两者净迁移方向反转。球的位置仅为示意。",
        ),
        ["Discharge", "Charge"],
        "copper",
    ),
    "catalysis": case(
        "Chemistry",
        "Surface catalysis",
        ["platinum"],
        (
            "Coadsorption on a platinum surface",
            "Carbon monoxide and an oxygen adatom are drawn on a finite model of Pt(111). The illustration identifies the species. Adsorption geometries and surface coverages are idealized.",
            "在有限尺寸的 Pt(111) 表面模型上示出吸附态一氧化碳和氧原子。吸附位形和覆盖度仅作示意。",
        ),
        (
            "A surface reaction between adsorbed CO and O",
            "The sequence illustrates a Langmuir–Hinshelwood pathway on platinum. The middle view shows proximity of adsorbates, not a calculated transition state. The final view shows carbon dioxide leaving the surface.",
            "铂表面吸附态 CO 与 O 的反应示意。中间一幅表示吸附物相邻的构型，不代表计算得到的过渡态。右侧示出二氧化碳离开表面。",
        ),
        ["Coadsorption", "Adjacent reactants", "Desorption"],
        "blue",
    ),
    "membrane": case(
        "Environment",
        "Membrane separation",
        ["filter"],
        (
            "Layers of a cross-flow filtration module",
            "Exploded view of a flat-sheet module. The feed spacer lies above the membrane and the support opens toward the permeate side. Seals and tubing are omitted.",
            "平板错流膜组件分解示意。进料隔网位于膜上方，支撑层朝向透过液一侧。图中省略密封件和外接管路。",
        ),
        (
            "Feed and permeate paths at a membrane",
            "The main feed travels toward the membrane in dead-end filtration and along it in cross-flow filtration. Both modes admit transmembrane permeate flow. Particle sizes are illustrative.",
            "死端过滤的主进料方向指向膜面，错流过滤的主进料方向平行于膜面。两种模式都有跨膜透过流，颗粒尺寸为示意。",
        ),
        ["Dead-end filtration", "Cross-flow filtration"],
    ),
    "aquifer": case(
        "Environment",
        "Groundwater",
        ["well", "aquifer"],
        (
            "A well in an unconfined aquifer",
            "The water table divides the unsaturated and saturated regions. The well screen lies in the saturated region. Stratigraphy and depths are schematic.",
            "潜水面将包气带和饱和带分开。井的筛管段位于饱和带内。岩性、层厚及深度均为示意。",
        ),
        (
            "Water-table drawdown around a pumping well",
            "Pumping lowers the water table near the well in this idealized unconfined aquifer. The illustrated drawdown is not a field measurement or a hydraulic prediction.",
            "在理想化潜水含水层中，抽水使井附近水位下降，形成降落漏斗。图中降深不代表实测或数值模拟结果。",
        ),
        ["Before pumping", "During pumping"],
        "blue",
    ),
    "laminate": case(
        "Materials",
        "Composite laminates",
        ["plies"],
        (
            "Ply orientation in a composite laminate",
            "Four unidirectional plies are separated for clarity. A common in-plane reference direction defines the angles. Fiber spacing and ply thickness are illustrative.",
            "四层单向复合材料按铺放方向展开。各角度均相对同一面内参考轴。纤维间距与单层厚度仅作示意。",
        ),
        (
            "Two four-ply layups",
            "Fiber orientation changes from ply to ply. The sequences are listed from bottom to top. The comparison does not imply a strength or stiffness ranking.",
            "两种四层铺层方案，顺序自下而上。仅比较纤维方向，不据此判断强度或刚度高低。",
        ),
        ["Cross-ply", "Angle-ply"],
        "blue",
    ),
    "lattice": case(
        "Materials",
        "Cubic crystals",
        ["lattice"],
        (
            "Sites of a face-centered cubic cell",
            "Spheres locate lattice sites in a conventional cubic cell. The lines trace the cell edges and are not chemical bonds. Sphere sizes are reduced for clarity.",
            "球心表示常规面心立方晶胞的格点，连线表示晶胞边界而非化学键。示意球半径已缩小以便观察。",
        ),
        (
            "Body-centered and face-centered cubic cells",
            "The body-centered cell adds one interior site to eight corners. The face-centered cell adds six face sites instead. Corner and face contributions are shared with neighboring cells.",
            "体心立方晶胞包含顶角和体心格点。面心立方晶胞包含顶角和六个面心格点。顶角与面心均与相邻晶胞共用。",
        ),
        ["Body-centered cubic", "Face-centered cubic"],
        "copper",
    ),
    "eye": case(
        "Medicine",
        "Eye accommodation",
        ["lens", "accommodation"],
        (
            "Optical structures of the eye",
            "An idealized sagittal section locates the cornea, iris, lens, vitreous body and retina. Dimensions are illustrative and the surrounding orbital anatomy is omitted.",
            "眼球矢状剖面示意，标示角膜、虹膜、晶状体、玻璃体和视网膜。几何尺寸为示意，省略眼眶周围组织。",
        ),
        (
            "Lens shape during accommodation",
            "For near vision the crystalline lens is drawn thicker and more convex. The incoming rays diverge more than for a distant object. The construction is qualitative and omits pupil adjustment.",
            "近调节时晶状体更厚、曲率更大，入射光束的发散程度增加。光线仅用于定性说明，未进行光学仿真，省略瞳孔调节。",
        ),
        ["Distant object", "Near object"],
        "blue",
    ),
    "ultrasound": case(
        "Medicine",
        "Diagnostic ultrasound",
        ["probe", "echo"],
        (
            "Layers of a piezoelectric ultrasound probe",
            "A simplified linear probe is shown with separate acoustic and electrical layers. The matching layer couples the array toward the lens. The housing and cables are omitted.",
            "线阵压电超声探头分层示意。匹配层位于阵列和声透镜之间。为展示层次而分开绘制，省略外壳与外接线缆。",
        ),
        (
            "Transmission and return of an ultrasound pulse",
            "A pulse travels from the probe through coupling gel to a tissue interface. Part of the acoustic energy returns as an echo. The paths are offset for clarity and do not depict a clinical scan.",
            "脉冲经耦合层传入组织，在声阻抗不同的界面处部分反射。发射与回波路径为便于辨认而错开，不代表临床扫描或诊断结果。",
        ),
        ["Outgoing pulse", "Returning echo"],
    ),
    "droplets": case(
        "Engineering",
        "Microfluidics",
        ["flow", "tee"],
        (
            "Flow focusing in a microchannel",
            "The two side streams confine the dispersed stream as it approaches the constriction. The open view exposes the channel geometry. The illustrated drops are not size measurements.",
            "两侧连续相在收缩段前约束中间的分散相。图中省略顶盖以展示通道结构。液滴大小和间距仅为示意。",
        ),
        (
            "Two geometries for droplet formation",
            "At a T-junction, the dispersed phase enters a transverse stream. In flow focusing, two side streams narrow the central phase before breakup. Arrow colors identify phases, not velocities.",
            "T 形通道中，分散相从支路进入横向连续相。流动聚焦通道中，两侧连续相使中间的分散相变窄。箭头颜色区分流体，不表示流速。",
        ),
        ["T-junction", "Flow focusing"],
    ),
    "mosfet": case(
        "Engineering",
        "Semiconductor devices",
        ["nmos"],
        (
            "Cross section of a planar n-channel MOSFET",
            "Two heavily doped n-type regions sit in a p-type body beneath the source and drain contacts. The gate is separated from the channel region by an insulator. The body contact is out of view.",
            "平面 n 沟道 MOSFET 的剖面示意。源漏接触下的重掺杂 n 型区位于 p 型衬底内，栅极与沟道区由绝缘层隔开。体接触未画出。",
        ),
        (
            "Electron inversion at the gate dielectric",
            "The enhancement-mode device lacks a strong inversion channel at zero gate bias. Above threshold, a conducting electron layer can connect source to drain at small drain bias. Leakage and pinch-off are omitted.",
            "增强型器件在零栅压下没有强反型沟道。栅压超过阈值且漏压较小时，电子反型层连接源漏。未画出漏电和沟道夹断。",
        ),
        ["Zero gate bias", "Above threshold"],
        "blue",
    ),
    "arm": case(
        "Engineering",
        "Robotics",
        ["robot", "axes", "grip"],
        (
            "Six-axis manipulator with a parallel gripper",
            "J1 turns the base. J2 and J3 position the elbow and wrist. J4, J5 and J6 orient the tool. The two fingers translate along a separate gripper rail. The model is schematic, with no manufacturer dimensions.",
            "J1 为基座回转，J2 和 J3 分别对应肩、肘关节。J4 至 J6 控制工具姿态。夹爪沿独立导轨平移，不计入机械臂的六个转动关节。模型未使用厂商尺寸。",
        ),
        (
            "Grasp and lift of a cylindrical workpiece",
            "The open jaws approach a supported workpiece. Both pads then touch the cylinder before the wrist rises. The shoulder, elbow and wrist pitch change while the tool axis remains vertical. The lower row enlarges the same image window in all three states. Three sampled poses illustrate geometry only. They do not establish force closure or continuous-path clearance.",
            "两指先张开，随后两侧指垫同时接触圆柱工件，再随手腕抬升。肩、肘和腕俯仰角改变，工具轴保持竖直。下排为三个状态下同一视野的等倍率局部放大。三个离散姿态仅说明几何关系，未证明力封闭或连续轨迹无碰撞。",
        ),
        ["Open jaws", "Contact", "Lift"],
        "blue",
    ),
    "heatpipe": case(
        "Engineering",
        "Heat transfer",
        ["wick", "capillary"],
        (
            "Liquid and vapor paths in a heat pipe",
            "Inside a sealed heat pipe the vapor travels from the evaporator to the condenser. The wick supports capillary return of the condensate. The shell is cut away for visibility.",
            "热管内蒸气由蒸发段流向冷凝段，冷凝液通过吸液芯毛细回流。外壳已局部剖开，路径用于定性解释。",
        ),
        (
            "Two capillary return structures",
            "Longitudinal grooves and a porous lining are illustrated as alternative wick structures surrounding a vapor space. Material dimensions and pore sizes are not design values.",
            "纵向沟槽和多孔衬层分别表示两种毛细回流结构，内部保留蒸气通道。图示尺寸和孔隙大小不是设计参数。",
        ),
        ["Axial grooves", "Porous lining"],
        "copper",
    ),
    "bearing": case(
        "Engineering",
        "Structural isolation",
        ["bearing"],
        (
            "Steel-reinforced elastomeric bearing",
            "Thin steel shims alternate with elastomer layers between end plates. A section is exposed to show the sequence. Bonding details and protective cover rubber are omitted.",
            "上下端板之间交替布置薄钢板和橡胶层。为显示层次省略外包橡胶和粘接细节。",
        ),
        (
            "Lateral displacement of a laminated bearing",
            "The lower plate remains fixed while the upper plate translates horizontally. Elastomer layers shear between the reinforcing shims. This kinematic sketch is not a structural calculation.",
            "下端板固定，上端板水平平移。中间橡胶层发生剪切，钢板保持平行。仅为运动学示意，不能用来计算结构性能。",
        ),
        ["Aligned", "Laterally displaced"],
        "blue",
    ),
}

LEGENDS = {
    "cell": "Orange arrows show electron flow. Dark arrows show net lithium-ion transport.",
    "membrane": "Dark arrows indicate the feed. Green arrows indicate permeate flow.",
    "droplets": "Orange arrows indicate the dispersed phase. Green arrows indicate the continuous phase.",
    "heatpipe": "Orange marks vapor flow. Blue marks liquid return.",
    "arm": "Lower views enlarge the same region. The jaws make contact before the cylinder lifts.",
    "eye": "The paths illustrate refraction for distant and near objects.",
    "mosfet": "Yellow marks the electron inversion layer beneath the dielectric.",
    "lattice": "Corner sites are shared by eight cells. Each face site is shared by two.",
    "catalysis": "Gray represents platinum, black represents carbon and red represents oxygen.",
    "laminate": "From bottom to top, (a) uses 0° / 90° / 90° / 0° and (b) uses +45° / −45° / −45° / +45°.",
    "axon": "Arrows show propagation along the axon. Purple markers represent membrane channels.",
}

# Stable camera groups. Each comparison uses one camera fitted to the union of its states.
CASES = {
    "stomata": ("life", "anatomy", ("closed", "open"), (2, -9, 24), (0, -2, 24)),
    "axon": ("life", "section", ("bare", "wrapped"), (11, -19, 8), (0, -24, 4)),
    "eye": ("life", "anatomy", ("far", "near"), (3, -24, 6), (0, -25, 0)),
    "ultrasound": ("life", "probe", ("send", "echo"), (6, -19, 10), (0, -21, 3)),
    "cell": ("transport", "stack", ("discharge", "charge"), (7, -21, 10), (3, -22, 5)),
    "membrane": ("transport", "module", ("deadend", "crossflow"), (6, -19, 9.5), (0, -21, 4.3)),
    "droplets": ("transport", "chip", ("tee", "focus"), (4, -11, 19), (0, -4, 23)),
    "heatpipe": ("transport", "section", ("grooves", "porous"), (8, -20, 10), (18, -16, 10)),
    "aquifer": ("earth", "well", ("static", "pumping"), (7, -22, 9), (0, -23, 5)),
    "bearing": ("earth", "section", ("aligned", "shear"), (9, -18, 8), (4, -22, 6)),
    "catalysis": ("materials", "surface", ("adsorption", "adjacent", "release"), (9, -15, 12), (4, -17, 9)),
    "lattice": ("materials", "sites", ("bcc", "fcc"), (5.83, -20.33, 6.06), (5.83, -20.33, 6.06)),
    "laminate": ("materials", "expanded", ("cross", "angle"), (8, -17, 9), (8, -17, 12)),
    "mosfet": ("materials", "structure", ("off", "on"), (7, -20, 10), (0, -20, 3)),
    "arm": ("robot", "arm", ("approach", "grasp", "transfer"), (7, -23, 7), (5, -24, 6)),
}
