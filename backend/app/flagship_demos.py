"""1:1 Original Synthetic 20-Page Demo Documents for Flagship Suites 09 & 10.

Compliance & Copyright Guarantees:
- 100% fictional synthetic research & business cases (`is_synthetic_demo=True`).
- Zero real universities, zero real paper titles, zero trademarks, zero fabricated names.
- Zero Unicode sub/superscript glyphs (uses ASCII or XML-safe _{}/^{} notation).
"""

from __future__ import annotations

from typing import Dict

from .demo_documents import DemoContentSlideSpec, DemoPartMeta, SyntheticDemoDocument
from .schemas.deck_spec import LayoutId, ScenarioType, TemplatePackId


_XS14_SMILES = "O=C(Nc1ccc(F)cc1N)c1ccc(-c2nc3ccccc3c(=O)[nH]2)cc1"

DEMO_09_SCFA_ASTROCYTE = SyntheticDemoDocument(
    doc_id="demo_09_scfa_astrocyte",
    template_pack_id=TemplatePackId.journal_spine_editorial,
    domain_tag="开题答辩",
    deck_title="硕士学位论文开题答辩",
    deck_subtitle="Structure-Guided Design of Brain-Penetrant HDAC3 Inhibitors Modulating Astrocytic Neuroinflammation",
    author="XX",
    advisor="XX 教授",
    affiliation="星枢药学研究院",
    monogram="XS",
    major_label="药物化学",
    discipline="chem_pharma",
    scenario=ScenarioType.defense,
    closing_title="悬请各位老师批评指正！",
    closing_subtitle="Structure-Guided Design of Brain-Penetrant HDAC3 Inhibitors Modulating Astrocytic Neuroinflammation",
    parts=(
        DemoPartMeta("01", "研究背景与目的", "BACKGROUND & OBJECTIVES", "研究背景", 3),
        DemoPartMeta("02", "研究内容与方案", "CONTENT & ROADMAP", "研究内容", 3),
        DemoPartMeta("03", "预实验结果实证", "PRELIMINARY RESULTS", "研究进度", 4),
        DemoPartMeta("04", "核心问题与展望", "ISSUES & OUTLOOK", "成果展望", 3),
    ),
    slides=(
        # #04 -> fg_spine_research_roadmap (临床疾病研究背景 + OriginPro 表达谱 + ChemDraw 2D)
        DemoContentSlideSpec(
            section_name="研究背景",
            eyebrow="BACKGROUND · 01",
            title="临床疾病研究背景与课题切入",
            takeaway="HDAC3 在神经炎症病灶星形胶质细胞中特异性高表达，是兼具机制明确性与成药可及性的关键干预靶点",
            layout_id=LayoutId.fg_spine_research_roadmap,
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "categories": ["HDAC3 (Ast)", "HDAC2 (Neu)", "HDAC6 (Cyt)", "HDAC1 (Ubq)", "HDAC8 (Low)"],
                "values": [4.28, 2.64, 1.92, 1.48, 0.86],
                "colors": ["#15325B", "#2F5688", "#5B7FAE", "#8BA8CE", "#B8CCE4"],
                "xlabel": "Fold Enrichment in Reactive Astrocytes",
            },
            extra_figs=(("chem2d", _XS14_SMILES, None, "XS-14 · ChemDraw ACS-1996 2D"),),
            fig_caption="Fig. 04  反应性胶质细胞中 HDAC 亚型表达谱（OriginPro）及候选先导结构",
            insights=(
                ("临床治疗痛点", "中枢神经退行病变早期隐匿且现有抗炎小分子难以穿透血脑屏障，亟需高选择性表观抑制剂", "BBB 痛点"),
                ("现有研究空白", "既往泛 HDAC 抑制剂因兼顾抑制 HDAC1/2 导致血液毒性突出，且缺少胶质能源代谢下游验证", "亚型脱靶"),
                ("课题切入价值", "基于共晶口袋差异构筑高选择性脑渗透先导物 XS-14，实现表观重塑与突触稳态双维逆转", "精准干预"),
            ),
            diagram_data={
                "lead_tag": "先导设计：XS-14 喹唑啉酮苯胺骨架（MW 394.4, cLogP 2.86, TPSA 78.4 A2）",
            },
        ),
        # #05 -> fg_academic_venn_wings (研究目的：2x2 无框图标卡 + 双环 Venn)
        DemoContentSlideSpec(
            section_name="研究现状",
            eyebrow="OBJECTIVES · 02",
            title="研究目的与科学意义",
            takeaway="面向脑渗透选择性与能量表观偶联机制开展从分子设计、合成筛选到神经环路保护的全链路研究",
            layout_id=LayoutId.fg_academic_venn_wings,
            insights=(
                ("构效选择性定量解析", "系统测定脑靶向候选抑制剂在神经炎症胶质微环境中的亚型结合选择性与构效规律", "构效解析"),
                ("表观能量重塑评估", "阐明 HDAC3 催化袋抑制在原代星形胶质细胞增殖、线粒体产能与抗凋亡方面的调控效能", "能量稳态"),
                ("级联调控轴确认", "揭示小分子经 H3K9ac-PGC1a 轴调控星形胶质能量代谢并阻断兴奋毒性的核心级联链路", "轴线验证"),
                ("候选先导分子优选", "获得兼具优异血脑屏障穿透力（Kp > 0.6）与抗神经炎症活性的先导化合物 XS-14", "先导优选"),
            ),
            diagram_data={
                "left_title": "理论意义",
                "right_title": "实践意义",
                "venn_left": "药物化学\n骨架重构",
                "venn_right": "星形胶质\n表观药理",
                "left_points": [
                    ("01", "补充并完善小分子调控星形胶质表观修饰与代谢重编程的基础理论框架"),
                    ("02", "揭示脑渗透抑制剂与胞内能量稳态偶联的特异位点，填补现有机制空白"),
                    ("03", "为中枢神经退行病变的多靶点表观干预提供可验证的新假说范式"),
                ],
                "right_points": [
                    ("01", "筛选得到可跨越血脑屏障的高活性先导物，提供潜在的早期治疗候选分子"),
                    ("02", "明确关键药效基团及毒理安全窗，加速后续结构优化与成药前临床评估"),
                    ("03", "有望延缓神经元突触退行性病变进程，具备明确转化前景与临床应用潜力"),
                ],
            },
        ),
        # #06 -> fg_radial_6method_hub (研究方法：六维圆形辐射 + 细虚线卡)
        DemoContentSlideSpec(
            section_name="方案路线",
            eyebrow="METHODS · 03",
            title="研究方法",
            takeaway="整合文献计量、诱导契合对接、不对称合成、亚型酶活测试、胶质共培养与脑药代评价六大研究方法",
            layout_id=LayoutId.fg_radial_6method_hub,
            insights=(
                ("文献研究法", "系统检索 PubMed 与 Reaxys 中 HDAC3 晶体构效数据库，梳理血脑屏障通透性与 CNS MPO 评分基线参数，奠定设计依据", "01"),
                ("分子对接法", "依托共晶结构开展诱导契合对接与分子动力学模拟，定量预测氢键网络及疏水口袋占容比以优选候选骨架", "02"),
                ("有机合成法", "围绕喹唑啉酮母核执行 4 步汇聚式合成路线，经 1H/13C NMR 及高分辨质谱确认构型并制备克级纯品", "03"),
                ("酶活抑制法", "采用荧光底物动力学实验测定候选物对 HDAC1/2/3/6 亚型的 IC50 值及选择性倍数，筛选高专一性先导物", "04"),
                ("细胞功能法", "建立原代星形胶质细胞 LPS 炎症激活模型，检测线粒体膜电位、ATP 生成与炎性因子 IL-1b 释放抑制率", "05"),
                ("药代统计法", "测定小鼠脑浆/血浆分配比 Kp,brain 验证入脑暴露量，所有计量数据经单因素方差检验确立统计显著性", "06"),
            ),
        ),
        # #08 -> fg_swimlane_6stage_exp (实验路线：六阶段渐进色带 + 虚线流程泳道)
        DemoContentSlideSpec(
            section_name="方案路线",
            eyebrow="PIPELINE · 04",
            title="实验路线",
            takeaway="按靶点构象准备、虚拟筛选、合成纯化、细胞验证、表观药代到答辩总结递进推进",
            layout_id=LayoutId.fg_swimlane_6stage_exp,
            diagram_data={
                "stages": [
                    ("阶段一 · M1–M2", ["靶点文献系统检索与 HDAC3 共晶蛋白构象准备"], "M1–M2", "文献图谱 + 晶体靶袋"),
                    ("阶段二 · M3–M4", ["分子对接筛选", "药效团构筑", "骨架跃迁设计", "ADMET 成药预测"], "M3–M4", "候选库 >= 24 分子"),
                    ("阶段三 · M5–M7", ["四步汇聚合成", "NMR 结构确证", "手性液相纯化", "亚型酶活测定"], "M5–M7", "IC50 < 25 nM 优选"),
                    ("阶段四 · M8–M10", ["星形胶质建模", "炎症梯度刺激", "线粒体 ATP 检测", "突触保护验证"], "M8–M10", "ATP 恢复 >= 85%"),
                    ("阶段五 · M11–M12", ["ChIP 表观分析", "血脑屏障药代验证", "多尺度数据统计"], "M11–M12", "Kp,brain > 0.60"),
                    ("阶段六 · 收官", ["调控机理凝练与结论总结", "开题报告整理及答辩"], "M13+", "学位论文 + 核心专利"),
                ],
                "milestones": [
                    ("周期跨度", "18 个月全周期闭环"),
                    ("定量门槛", "HDAC3 > 40x | Kp > 0.6"),
                    ("核心交付", "发明专利 1–2 项 + 论文 2 篇"),
                ],
            },
        ),
        # #09 -> fg_dual_branch_tree (技术路线：双分支对比推导树状架构)
        DemoContentSlideSpec(
            section_name="方案路线",
            eyebrow="TECH TREE · 05",
            title="技术路线",
            takeaway="体外构效与代谢筛选和体内穿透与环路验证双线并行，构建严密因果闭环",
            layout_id=LayoutId.fg_dual_branch_tree,
            insights=(
                ("合成与筛选分支", "围绕药效团设计 24 个衍生物，完成纯度标定、酶活选择性与体外肝微粒体稳定性初筛", "合成筛选"),
                ("机制与体内分支", "优选先导物 XS-14 开展原代胶质细胞线粒体能量检测、ChIP 测序及小鼠血脑穿透实验", "体内验证"),
            ),
            diagram_data={
                "branches": [
                    {
                        "root": "路线一：分子设计与构效筛选",
                        "cols": [
                            ("骨架设计", ["分子对接筛选", "药效团优化", "ADMET 预测"]),
                            ("合成表征", ["汇聚式合成", "NMR/HRMS 确证", "HDAC3 酶活筛选"]),
                        ],
                        "summary": "输出高选择性脑渗透先导候选化合物（目标 IC50 < 25 nM）",
                    },
                    {
                        "root": "路线二：表观重塑与动物实证",
                        "cols": [
                            ("细胞表观", ["LPS 炎症造模", "H3K9ac ChIP 峰", "ATP 产能测定"]),
                            ("脑渗透 PK", ["Kp,brain 测定", "脑片 LTP 记录", "行为学认知评分"]),
                        ],
                        "summary": "确证 HDAC3-H3K9ac-PGC1a 信号轴对认知功能逆转的因果贡献",
                    },
                ],
            },
        ),
        # #10 -> fg_semicircle_3sector (研究内容：真实 ChemDraw 2D + Studio PBR 3D + 三扇区半圆环)
        DemoContentSlideSpec(
            section_name="研究内容",
            eyebrow="CONTENT · 06",
            title="研究内容",
            takeaway="聚焦分子设计、细胞验证与通路解析三大核心模块，构建从结构到功能的完整研究体系",
            layout_id=LayoutId.fg_semicircle_3sector,
            fig_kind="chem2d",
            fig_param=_XS14_SMILES,
            extra_figs=(("chem3d", _XS14_SMILES, None, "XS-14 · ETKDGv3 Studio PBR 3D"),),
            fig_caption="XS-14 · ChemDraw ACS-1996 2D & Studio PBR 3D Conformer",
            insights=(
                ("靶点设计与合成优化", "基于 Co-Crystal 催化口袋开展虚拟筛选与母核重构|设计合成 24 个脑靶向小分子并测定 CNS MPO 指标|确立极性表面积与血脑屏障 Kp,brain 构效定量方程", "分子设计"),
                ("体外细胞功能与构效关系验证", "构建原代小胶质与星形胶质共培养体系，标定先导物剂量梯度抑制曲线|对比不同卤代及吲哚取代衍生物的 HDAC3 亚型选择性与半衰期差异|量化检测线粒体复合物耗氧率、ATP 水平与活性氧清除稳态改善幅度|明确先导物对谷氨酸转运体 GLT-1 重激活及神经元突触可塑性的保护效能", "细胞验证"),
                ("信号通路与机制解析", "ChIP-seq 定量测定启动子区 H3K9ac 表观修饰峰变化|验证 PGC-1a 敲低条件下化合物护脑效应的依赖性|绘制配体-表观重塑-代谢稳态三维因果调控网络图谱", "通路解析"),
            ),
        ),
        # #12 -> fg_spine_multi_panel_data (预实验结果：ChemDraw 2D + Blender PBR 3D + OriginPro 600 DPI)
        DemoContentSlideSpec(
            section_name="研究进度",
            eyebrow="RESULTS · 07",
            title="预实验结果",
            takeaway="XS-14 兼具纳摩尔级 HDAC3 抑制活性、高血脑屏障渗透力及显著星形胶质产能修复效应",
            layout_id=LayoutId.fg_spine_multi_panel_data,
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["HDAC3 Inh.", "ATP Level", "GLT-1 Expr.", "LTP Slope"],
                "series": [
                    {"name": "Control", "values": [95.0, 96.2, 94.0, 93.5], "color": "#8FAAC9"},
                    {"name": "LPS Model", "values": [24.0, 48.5, 42.8, 45.2], "color": "#B8CCE4"},
                    {"name": "XS-14 (1 uM)", "values": [91.4, 88.6, 86.2, 87.8], "color": "#15325B"},
                ],
                "ylabel": "Relative Response (%)",
            },
            extra_figs=(
                ("chem2d", _XS14_SMILES, None, "XS-14 · ChemDraw ACS-1996 2D"),
                ("chem3d", _XS14_SMILES, None, "XS-14 · MMFF94 Studio PBR 3D"),
            ),
            fig_caption="Fig. 1  XS-14 对星形胶质线粒体产能与突触可塑性逆转效应（OriginPro 风格，mean ± SD）",
            kpis=(("HDAC3 IC50", "18.4 nM"), ("选择性提升", "42.8 ×")),
            insights=(
                ("先导化合物关键成药参数", "HDAC3 催化抑酶 IC50 = 18.4 nM，对 HDAC1/2 选择性倍数超过 42 倍|小鼠脑浆/血浆分配比 Kp,brain 达 0.68，CNS MPO 成药性评分 5.2|经结构警示过滤器复核零 PAINS 亚结构，微粒体半衰期 t1/2 > 68 min", "成药参数"),
                ("定量结论与显著性分析", "1 uM XS-14 将应激组细胞 ATP 生成率由 48.5% 显著拉升至 88.6%（p < 0.001）|海马脑片 LTP 长时程增强斜率恢复至正常基线的 87.8%，证实突触稳态重塑效应", "显著恢复"),
            ),
        ),
        # #13 -> fg_dual_result_compare (预实验结果二：OriginPro 600 DPI 火山图 + 三卡分析)
        DemoContentSlideSpec(
            section_name="研究进度",
            eyebrow="OMICS · 08",
            title="预实验结果：转录组火山图与通路上调谱",
            takeaway="XS-14 处理显著上调 412 个线粒体与转运相关基因并逆转反应性炎症表型",
            layout_id=LayoutId.fg_dual_result_compare,
            fig_kind="origin",
            fig_param="bio_volcano_plot",
            fig_caption="Fig. 2  XS-14 处理组原代星形胶质细胞差异基因火山图（OriginPro，|log2FC| > 1.0, FDR < 0.01）",
            insights=(
                ("核心能量基因显著回升", "Slc1a2 与 Ppargc1a 表达较模型组提升 2.9 倍，直接支撑线粒体呼吸链稳态重构", "+2.9x"),
                ("神经炎症因子谱同步下调", "Nlrp3、Il1b 与反应性胶质标志 Lcn2 下调幅度达 67%，微环境炎症显著平息", "-67%"),
                ("高度聚焦星形胶质 Ast-2", "单细胞分群定位显示 83.6% 表观开放峰集中在海马成熟原浆型胶质细胞亚群", "83.6%"),
            ),
            kpis=(("显著上调差异基因", "412 个"), ("Ast-2 响应占比", "83.6%")),
        ),
        # #14 -> fg_mechanism_4step_strip (预实验结果三：四步渐进流 + OriginPro 配对增益对比图)
        DemoContentSlideSpec(
            section_name="研究进度",
            eyebrow="SAR · 09",
            title="预实验结果：构效迭代优化与对比增益",
            takeaway="相比经典对照骨架，母核氟代与邻位氨基优化使跨膜渗透与认知保护同步提升",
            layout_id=LayoutId.fg_mechanism_4step_strip,
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["HDAC3 Sel.", "Kp,brain", "ATP Resc.", "LTP Slope"],
                "control": [18.5, 22.0, 48.5, 45.2],
                "this_work": [86.4, 68.0, 88.6, 87.8],
                "control_label": "原型对照物 Ref",
                "work_label": "优化先导物 XS-14",
                "colors": ["#95B3D6", "#15325B"],
                "ylabel": "Normalized Score (%)",
            },
            fig_caption="Fig. 3  原型物 Ref 与优化先导物 XS-14 多维活性与脑渗透对比（OriginPro）",
            insights=(
                ("氟代苯环阻断代谢", "C-5 位引入氟原子抑制 CYP 羟化清除，延缓血浆半衰期", "代谢阻断"),
                ("分子内氢键锁构", "邻氨基苯甲酰胺形成刚性平面，提升 HDAC3 口袋契合度", "构象锁定"),
                ("低极性表面优化", "控制 TPSA = 78.4 A2 显著改善被动扩散跨膜能力", "低 TPSA"),
                ("功能指标全面领先", "酶选择性、入脑比、ATP 及 LTP 斜率四项指标同步优胜", "综合最优"),
            ),
            diagram_data={"chain": ["氟代阻断", "氢键锁构", "低极性优化", "多维增效"]},
        ),
        # #15 -> fg_spine_three_line_table (定量对照三线表)
        DemoContentSlideSpec(
            section_name="研究进度",
            eyebrow="TABLE · 10",
            title="预实验结果：不同系列衍生物关键参数三线汇总表",
            takeaway="先导物 XS-14 在亚型选择性、脑渗透性与安全指数上表现最优（最优组加粗标识）",
            layout_id=LayoutId.fg_spine_three_line_table,
            table_headers=("化合物编号", "HDAC3 IC50 (nM)", "HDAC1/3 选择性", "Kp,brain", "细胞 ATP 恢复率"),
            table_rows=(
                ("对照化合物 SAHA", "142.0 ± 8.5", "1.4 ×", "0.11", "56.4%"),
                ("原型物 Ref-01", "86.5 ± 6.2", "12.6 ×", "0.24", "64.8%"),
                ("衍生物 XS-08", "34.0 ± 3.1", "26.4 ×", "0.49", "79.2%"),
                ("先导物 XS-14", "18.4 ± 1.5", "42.8 ×", "0.68", "88.6%"),
                ("消旋对映 XS-14R", "192.0 ± 14.5", "6.2 ×", "0.38", "61.2%"),
            ),
            table_caption="Table 1  代表性小分子化合物酶活选择性、入脑分布及细胞功能指标对照表（最优指标加粗高亮）",
            highlight_best=True,
            insights=(
                ("亚型选择性突破", "XS-14 对 HDAC3 的 IC50 达 18.4 nM，对 HDAC1 选择性高达 42.8 倍", "42.8x"),
                ("血脑穿透显著改善", "脑/血浆分配比达 0.68，较临床泛抑制剂 SAHA 提高 6 倍以上", "Kp 0.68"),
                ("立体构型专一性", "手性对映体对照验证催化口袋识别具备高度空间立体特异性", "手性专一"),
            ),
        ),
        # #17 -> fg_quadrant_cross_4box (拟解决关键问题：四象限无框卡)
        DemoContentSlideSpec(
            section_name="核心问题",
            eyebrow="KEY ISSUES · 11",
            title="拟解决关键问题",
            takeaway="聚焦机制精准拆分、模型稳定性、选择性脱靶排除与个体代谢误差四大核心难点",
            layout_id=LayoutId.fg_quadrant_cross_4box,
            insights=(
                ("解决“相关性明确、机制模糊”的问题", "突破既往泛抑制剂研究停留在炎性因子观测的局限，利用单细胞表观峰值精确定位上游靶轴", "机制明晰"),
                ("解决实验稳定性与重复性问题", "标准化原代胶质分选纯化与低代次接种条件，结合多批次双盲测定降低个体离散度", "稳定重复"),
                ("解决亚型交叉脱靶与微环境干扰问题", "采用多梯度竞争结合曲线与条件敲低对照验证，彻底排除旁路组蛋白去乙酰化酶干扰", "特异排除"),
                ("解决体外与体内药代动力学桥接问题", "将体外 Caco-2/PAMPA 渗透模型与小鼠脑微透析动态采样联动，精确拟合血脑暴露曲线", "PK 桥接"),
            ),
        ),
        # #18 -> fg_z_zigzag_route (预期研究成果 + 未来研究展望)
        DemoContentSlideSpec(
            section_name="成果展望",
            eyebrow="OUTCOMES · 12",
            title="预期研究成果与展望",
            takeaway="系统产出高选择性先导物专利、高质量学术论文、表观机理图谱与完整硕士学位论文",
            layout_id=LayoutId.fg_z_zigzag_route,
            insights=(
                ("先导物与专利", "获得 1–2 个高成药性脑渗透 HDAC3 抑制剂并申报核心发明专利", "发明专利"),
                ("高水平学术论文", "整理体外构效及在体机理数据，力争发表 1–2 篇药化期刊论文", "学术成果"),
                ("机理调控图谱", "阐明表观乙酰化修复与线粒体代谢重启之间的跨尺度定量关联", "机制图谱"),
                ("硕士学位论文", "完成一篇数据翔实、论证严密且具备转化参考价值的学位论文", "学位论文"),
            ),
            diagram_data={
                "summary_points": [
                    ("01", "完成体外分子对接、有机合成、细胞表观及动物模型跨尺度验证闭环。"),
                    ("02", "预期产出先导候选分子与核心专利，兼顾理论创新价值与神经药物转化潜力。"),
                ],
                "outlook_points": [
                    "拓展至多神经退行模型长期给药毒性与脑内代谢组追踪验证",
                    "探索缓释靶向制剂协同增效方案，推进中枢递送稳定化",
                    "建立标准化化合物库筛选与表观评价流程，支撑后续管线延伸",
                ],
            },
        ),
        # #19 -> fg_spine_synthesis_card (创新总结：顶导总览 + 三排胶囊对比条带)
        DemoContentSlideSpec(
            section_name="特色创新",
            eyebrow="INNOVATION · 13",
            title="课题创新与综合评估",
            takeaway="本研究聚焦分子-细胞-环路全链路，由宏观药效表型升级至“知道为何有效”的定量表观机制",
            layout_id=LayoutId.fg_spine_synthesis_card,
            insights=(
                ("方案设计", "设置多梯度浓度、共培养及条件敲低对照，系统揭示剂量-时间依赖性表观规律，显著提高结论可信度。", "多维设计|梯度验证|因果严密"),
                ("临床价值", "为血脑屏障难穿透型神经炎症疾病提供全新表观靶向先导物，加速早期干预候选药物研发。", "入脑高效|安全窗宽|转化潜力"),
                ("研究体系", "贯通“计算辅助设计-有机不对称合成-单细胞表观验证-脑渗透 PK 评价”完整研究闭环。", "四位一体|链条完整|体系闭环"),
            ),
            diagram_data={
                "banner": "本研究聚焦神经炎症分子调控机制，由表型相关性研究跃升至“知道为什么调控”的因果级验证",
                "tags": [
                    ("实验方案", "梯度浓度", "因果严密", "机制阐释", "获得多尺度量化实验证据，结论可信度更高"),
                    ("临床价值", "高入脑比", "低毒安全", "靶向可控", "为神经退行病变提供新型非激素抗炎候选骨架"),
                    ("研究体系", "三位一体", "链条完整", "多维验证", "层层递进搭建从计算设计到整体药效的完整闭环"),
                ],
            },
        ),
    ),
)


DEMO_10_COASTAL_FIELD_JOURNAL = SyntheticDemoDocument(
    doc_id="demo_10_coastal_field_journal",
    template_pack_id=TemplatePackId.consulting_mental_models,
    domain_tag="手账纪实",
    deck_title="海屿田野纪实手账：海岸漫游与水彩笔记",
    deck_subtitle="COASTAL FIELD JOURNAL · WATERCOLOR SKETCHES & SEASONAL TRAVELOGUE 2026",
    author="海屿观察记录组",
    advisor="",
    affiliation="东岸博物田野站",
    monogram="HY",
    major_label="海岸自然观察与水彩手账漫记",
    discipline="general",
    scenario=ScenarioType.group_meeting,
    closing_title="致谢与田野再出发 · Coastal Journal 2026",
    closing_subtitle="汇报人：海屿观察记录组 · 东岸博物田野站 · 清新插画手账",
    parts=(
        DemoPartMeta("01", "山海观察手账首页", "COASTAL NOTEBOOK OVERVIEW", "海岸总览", 3),
        DemoPartMeta("02", "窗边书桌与四时风物", "WINDOW CORNER & FOUR SEASONS", "风物笔记", 3),
        DemoPartMeta("03", "东岸漫步与拾遗清单", "COASTAL WALK & FIELD SKETCHES", "漫步手记", 4),
        DemoPartMeta("04", "轻装约定与下一场潮汐", "LOW-IMPACT PLEDGE & NEXT TRIP", "下一潮季", 3),
    ),
    slides=(
        # #04 -> fg_value_creation_matrix (Main Window Sketch + Sticky Note Overlay matching 10_03_window_notes aesthetic!)
        DemoContentSlideSpec(
            section_name="海岸总览",
            eyebrow="NOTEBOOK · 01",
            title="01 · 窗边画桌与海岸漫游手账首页",
            takeaway="把每日清晨的盐味海风、野花剪影与随手涂鸦贴进同一页暖奶油活页纸",
            layout_id=LayoutId.fg_value_creation_matrix,
            insights=(
                ("时空双轨慢记", "早晨趁散射光临摹浪花与野菊，傍晚用毛笔记录风向潮信", "慢光速写"),
                ("胶带拾遗存根", "格纹和纸胶带顺手粘住旧船票、干燥海藻与小小贝壳标签", "纸间记忆"),
                ("黄油高亮便签", "将难忘的海岸日落与偶然邂逅写上便签贴在画角旁注", "手账便签"),
            ),
            fig_kind="none",
            diagram_data={
                "spread_mode": "window_sticky_spread",
                "heading_two_line": "01 · 窗边画桌与\n海岸漫游手账首页",
                "artwork_slot": "window",
                "log_title": "FIELD LOG · 追踪节奏",
                "field_log": [
                    ("DAY 01", "东岸石屋安顿 · 绘第一张窗花水彩"),
                    ("DAY 07", "灯塔悬崖散步 · 捡到蓝色海玻璃"),
                    ("DAY 14", "整理四季手账本 · 盖下东岸纪念戳"),
                ],
                "log_pills": ["清晨写生", "晴雨手账"],
                "sticky_title": "手账批注 · FIELD NOTE #01",
                "sticky_body": "推开木窗即可望见海湾起伏的蓝，采几枝野菊插进透明玻璃罐，连风吹翻书页的声音都变得温柔慢下来。",
                "sticky_badge": "东岸驻留 · 第 14 天",
            },
        ),
        # #05 -> fg_first_principles_5step (5-Stop Coastal Day Itinerary Trail)
        DemoContentSlideSpec(
            section_name="海岸总览",
            eyebrow="DAY TRAIL · 02",
            title="02 · 东岸一日慢行手账路线：从晨光礁滩到灯塔落日",
            takeaway="带着帆布写生包沿着海岸线不紧不慢走过五个钟点站点，记录光影变幻",
            layout_id=LayoutId.fg_first_principles_5step,
            fig_kind="none",
            diagram_data={
                "spread_mode": "day_itinerary_journal",
                "itinerary": [
                    ("05:30", "石屋起身", "核查早潮退水时刻，带好水彩本与热美式小保温杯"),
                    ("07:15", "东礁拾遗", "在浅水石洼辨认海星、蓝紫贻贝并压平两枚海草叶"),
                    ("10:30", "窗前静写", "趁上午天光澄澈在 300g 水彩卡铺上一层晴空蓝底色"),
                    ("15:40", "灯塔小径", "沿着石砌白灯塔草坡写生，顺路捡回三颗磨圆海玻璃"),
                    ("19:30", "灯下贴士", "用天蓝与奶油胶带黏贴车票并记下本日海风心情"),
                ],
                "artwork_slot": "cover",
                "memo": "贴心提示：上色前先用防水细针管笔勾勒石屋与礁石边线，湿润水彩不易晕糊墨迹。",
            },
        ),
        # #06 -> fg_formula_fraction_card (4 Coastal Postcards Gallery)
        DemoContentSlideSpec(
            section_name="海岸总览",
            eyebrow="POSTCARDS · 03",
            title="03 · 贴进手账里的四幅海岛风景明信片",
            takeaway="石屋、木窗、白灯塔与摊开的写生簿，构成本趟海岛慢游最明亮的视觉章节",
            layout_id=LayoutId.fg_formula_fraction_card,
            fig_kind="none",
            diagram_data={
                "spread_mode": "postcard_gallery_4spot",
                "postcards": [
                    ("cover", "01 · 礁崖旧石屋", "晨雾中守望东湾的百年玄武岩小石屋", "SKY ARCHIVE"),
                    ("window", "02 · 迎风木窗花瓶", "早八点阳光正好落在玻璃杯与滨海野菊上", "MORNING LIGHT"),
                    ("lighthouse", "03 · 白塔守望角", "浪花轻拍石阶，远处白色灯塔静静伫立蓝天", "CAPE VIEW"),
                    ("sketchbook", "04 · 摊开的画本", "贝壳、罗盘与刚刚调好的蓝色水彩盘留白页", "SKETCHBOOK"),
                ],
                "tags": ["和纸胶带", "300g 水彩卡", "晴朗海岸日记"],
            },
        ),
        # #08 -> fg_swot_windmill_4box (4 Seasonal Watercolor Notebook Grid - NO Origin Radar!)
        DemoContentSlideSpec(
            section_name="风物笔记",
            eyebrow="FOUR SEASONS · 04",
            title="04 · 四季海屿手账备忘：春风野菊、夏潮水洼与秋日灯塔",
            takeaway="每个季节都有适合摊开画本的角落与气候节奏，风大便退回木窗后泡一杯热茶整编旧稿",
            layout_id=LayoutId.fg_swot_windmill_4box,
            fig_kind="none",
            diagram_data={
                "spread_mode": "four_seasons_notes",
                "artwork_slot": "window",
                "seasons": [
                    ("春 · 海雾新绿", "三月滨海野菊与蕨芽吐翠，日间清风徐徐最宜崖顶铺毯长时段写生", "#E2F0FA", "#1E7CB8"),
                    ("夏 · 晴浪昼长", "正午避开海面强紫外线晒伤，抓清晨六点退潮窗口去潮池寻找海兔小贝", "#FFF4D9", "#B47B1B"),
                    ("秋 · 澄澈秋潮", "十月海风干爽极度通透，远眺白灯塔与跨海弧线色彩饱满如油画明信片", "#E8F4ED", "#2E7D5B"),
                    ("冬 · 室内整编", "北风起浪漫过低礁时安心守在海边书桌旁，用牛皮纸信封按月封存整套手稿", "#F4EFE2", "#7D6A4E"),
                ],
                "sticky_note": "秋高气爽的十月被圈定为全年全景手绘与胶片明信片补拍黄金周。",
            },
        ),
        # #09 -> fg_porter_5forces_pentagon (5 Sketchbook Kit Collage - Replaced Porter Pentagon!)
        DemoContentSlideSpec(
            section_name="风物笔记",
            eyebrow="SKETCHBOOK KIT · 05",
            title="05 · 打开一只轻便海岛写生包的五件心头好小物",
            takeaway="不用沉重三脚架，一本 A5 水彩本、几卷格纹胶带与黄油便利贴就能写满整季记忆",
            layout_id=LayoutId.fg_porter_5forces_pentagon,
            fig_kind="none",
            diagram_data={
                "spread_mode": "gear_collage_spread",
                "artwork_slot": "sketchbook",
                "gear_items": [
                    ("A5 300g 纯棉活页本", "厚实纸肌吞吐大水彩不褶皱，随时拆下装入透明档案袋"),
                    ("便携 12 色矿石水彩盘", "特意多配两格晴空钴蓝与暖砂黄土，刚好画尽海岸天空与沙滩"),
                    ("天蓝 & 奶油格纹和纸胶带", "温和低粘性不伤纸面，把海风吹干的花瓣与旧船票牢牢贴上书页"),
                    ("0.3mm 防水墨水针管笔", "海边湿气重也不晕染，干后即可放心叠涂多层透明水彩阴影"),
                    ("铜制小怀表指南针", "不看手机地图时也能对照日影与罗盘方位标出写生草图朝向"),
                ],
            },
        ),
        # #10 -> fg_u_shape_thinking (Cape Lighthouse Horizon Panorama Spread)
        DemoContentSlideSpec(
            section_name="风物笔记",
            eyebrow="LIGHTHOUSE · 06",
            title="06 · 海角白色灯塔散步笔记：浪花、峭壁与百年航海铃声",
            takeaway="沿着海角野草小路走二十分钟便到石砌老灯塔，风铃声伴着蓝色大西洋海雾久久回荡",
            layout_id=LayoutId.fg_u_shape_thinking,
            fig_kind="none",
            diagram_data={
                "spread_mode": "window_sticky_spread",
                "heading_two_line": "06 · 海角灯塔漫记：\n浪花峭壁与旧日志",
                "artwork_slot": "lighthouse",
                "log_title": "LIGHTHOUSE STOPS",
                "field_log": [
                    ("STOP A", "1924 老石塔底座 · 刻有早期航标风向记号"),
                    ("STOP B", "北侧玄武岩阶梯 · 傍晚常有白鸥低掠盘旋"),
                    ("STOP C", "草甸长椅休息点 · 极佳写生全景视角"),
                ],
                "log_pills": ["海角步道", "白塔风铃"],
                "sticky_title": "守塔人茶室笔记",
                "sticky_body": "老值守员在风雪夜依然用钢笔在泛黄对开本里记下每一次潮峰与雾笛回响，翻看纸页犹如触摸一段百年前的海风。",
                "sticky_badge": "灯塔南坡 · 必停点",
            },
        ),
        # #12 -> fg_kpi_ring_4col (Pure Coastal Field Visual Moodboard - ZERO Origin Charts!)
        DemoContentSlideSpec(
            section_name="漫步手记",
            eyebrow="TIDAL POOLS · 07",
            title="07 · 退潮后的玻璃潮池图鉴：小蟹、海葵与斑斓卵石",
            takeaway="每次大潮退去留在礁盘里的透明水洼，都是微缩版安静海滨水族馆",
            layout_id=LayoutId.fg_kpi_ring_4col,
            fig_kind="none",
            diagram_data={
                "spread_mode": "postcard_gallery_4spot",
                "postcards": [
                    ("cover", "红瓦岩岬湾", "退潮时露出整片温和光滑海藻台阶与潮沟", "POOL #01"),
                    ("lighthouse", "灯塔背风凹槽", "海水清澈见底，阳光穿过水面照亮彩色细砂", "POOL #02"),
                    ("window", "滨海花与风铃草", "紧贴砾石坡迎风盛开的淡紫小花与狗尾草", "FLORA #03"),
                    ("sketchbook", "速写本拾遗页", "把刚临摹好的贝壳花纹加上日期印章细心收纳", "JOURNAL #04"),
                ],
                "tags": ["潮池观察", "不碰触生物", "原位拍画留念"],
            },
        ),
        # #13 -> fg_lever_table_savings (Replaced Table with Paired Illustrated Diary Notes!)
        DemoContentSlideSpec(
            section_name="漫步手记",
            eyebrow="WALK NOTES · 08",
            title="08 · 海岸沿途三处写生停脚点风物摘要卡",
            takeaway="每个弯道和石阶都对应独特的光影与风声节奏，按脚程轻重搭配不同写生时长",
            layout_id=LayoutId.fg_lever_table_savings,
            fig_kind="none",
            diagram_data={
                "spread_mode": "memo_pairs_and_checklist",
                "artwork_slot": "cover",
                "pairs": [
                    ("北岬角石阶", "早七点晨光斜照海草带，适合用湿画法快速铺开远景冷蓝轮廓", "停留 35 min", "携带小折叠画架与 12 号扁头水彩刷"),
                    ("东湾旧石屋", "门前石墙攀满野花与风信子，色彩温暖明丽最适合细部铅笔速写", "停留 50 min", "备好淡黄土与暖绿叠涂草坪光影"),
                    ("西口长堤", "海面辽阔且常停靠木质旧渔船，退潮后倒影如同天然镜面画布", "停留 25 min", "适合站姿完成两张掌心大小明信片速写"),
                ],
            },
        ),
        # #14 -> fg_butterfly_vs_bars (2025 Trial vs 2026 Full Sketchbook Mood Compare - No Consulting!)
        DemoContentSlideSpec(
            section_name="漫步手记",
            eyebrow="SKETCH ARCHIVE · 09",
            title="09 · 写生手账的两种打开方式：独行速写 vs 双人博物共创",
            takeaway="单人出行捕捉转瞬即逝的灵感光影，双人结伴则一份专注画景、一份细写当地风物对白",
            layout_id=LayoutId.fg_butterfly_vs_bars,
            insights=(
                ("轻装独行速写本", "随时停在海边石墙边五分钟铺完冷暖大调子，只求当刻海风直觉", "自由即兴"),
                ("晨昏随手胶带记", "睡前在床头小台灯下用几行简短日记收尾，像寄给自己的轻薄家书", "轻松零负担"),
                ("一人水彩定格远景", "专心经营海岸天空云彩与远山蓝绿渐层，留出大块舒适白纸空白", "画面纯粹"),
                ("一人字迹整理物候", "同步抄录潮水涨落时分与沿途渔夫口述旧故事，令手账图文共生", "图文共生"),
            ),
            fig_kind="none",
            diagram_data={
                "spread_mode": "journal_two_ways",
                "left_head": "独行漫步 · 随性捕捉灵光",
                "right_head": "双人同行 · 图文博物共创",
            },
        ),
        # #15 -> fg_funnel_aarrr_metrics (Coastal Tide Zone Illustrated Walk - No Funnel Data!)
        DemoContentSlideSpec(
            section_name="漫步手记",
            eyebrow="COASTAL ZONES · 10",
            title="10 · 从沙丘野花到礁盘浪花：海岸五重自然风光带",
            takeaway="从干燥微温的沙丘草甸步步下行直至微凉浪花拍岸处，沿途色调由暖杏缓缓过渡至澄蓝",
            layout_id=LayoutId.fg_funnel_aarrr_metrics,
            fig_kind="none",
            diagram_data={
                "spread_mode": "day_itinerary_journal",
                "itinerary": [
                    ("带 01", "潮上沙丘", "耐盐黄花与滨海苇草随海风摇曳，适合用暖麦黄色勾出柔和边界线"),
                    ("带 02", "碎石小径", "被岁月磨圆的灰青鹅卵石与零星漂木，点缀些许焦糖橘干苔藓"),
                    ("带 03", "石屋草坡", "野花与松林交界处阳光斑驳温柔，是本手账画风最浓墨重彩的章节"),
                    ("带 04", "平缓潮池", "阳光晒得微暖的清澈岩石浅洼，映出头顶流云与摇晃草影"),
                    ("带 05", "浪溅外礁", "白浪翻卷击石溅起清凉细雾，水彩上色留足白纸飞白营造动感"),
                ],
                "artwork_slot": "lighthouse",
                "memo": "调色小秘诀：沿沙丘走向海面，纸上水彩色调由赭黄逐步混入天青与钴蓝。",
            },
        ),
        # #17 -> fg_pyramid_3d_layers (TRUE Stepped Trapezoid Coastal Pledge Pyramid!)
        DemoContentSlideSpec(
            section_name="下一潮季",
            eyebrow="LOW-IMPACT PLEDGE · 11",
            title="11 · 海屿漫步三阶小公约：不带走一只贝壳，只留存满册色彩",
            takeaway="坚守非破坏性原位拍照与写生约定，把每一枚贝壳和海星原封不动还给蔚蓝海岸",
            layout_id=LayoutId.fg_pyramid_3d_layers,
            fig_kind="none",
            diagram_data={
                "spread_mode": "coastal_pyramid_pledge",
                "pledge_tiers": [
                    ("塔尖 · 共生心意", "只用画笔与水彩留驻瞬间光影，让海湾的静谧保持百年模样", "#1E7CB8", "#FFFFFF"),
                    ("中层 · 三项温柔约定", "1. 活体不触碰惊扰   2. 翻看掩石原位放回   3. 顺手捡回沿途漂浮塑料袋", "#D8A84E", "#2C2312"),
                    ("底层 · 轻装纸笔行囊", "纯棉水彩卡  +  便携固体颜料盒  +  格纹和纸胶带  ·  零塑料随行包装", "#E6F1FA", "#1F3A52"),
                ],
                "badges": ["只带走画作与风声", "石头贝壳原位归还", "公开分享自然手账"],
            },
        ),
        # #18 -> fg_risk_response_pills (3 Paired Sticky Notes: Weather & Tide Reminders)
        DemoContentSlideSpec(
            section_name="下一潮季",
            eyebrow="GENTLE REMINDERS · 12",
            title="12 · 海岸写生贴心防风防水与气象变天应对便签",
            takeaway="海边天气变幻似孩童脾气，画包角落永远多放一件防风亚麻开衫与透明文件夹",
            layout_id=LayoutId.fg_risk_response_pills,
            fig_kind="none",
            diagram_data={
                "spread_mode": "memo_pairs_and_checklist",
                "artwork_slot": "window",
                "pairs": [
                    ("外海起风浪花溅高", "下午三点后海雾渐起、浪花偶尔溅上岸边较低石阶", "早 45 分返程", "听到风声变大立刻收笔退回高草坪小路，安全永远在画作之前"),
                    ("湿滑青苔礁石路面", "刚退潮石面上仍有薄层水膜，普通球鞋极易打滑湿身", "防滑帆布鞋", "随身帆布包换成防水内胆袋护住画本，走干燥浅灰色干礁脊"),
                    ("午后突降一阵阵雨", "夏季海岛常飘来十五分钟过云雨，原定外景必须暂停", "木窗室内 B 案", "撑伞躲进海边木屋咖啡角，泡杯洋甘菊茶安静补完和纸拼贴"),
                ],
            },
        ),
        # #19 -> fg_6step_chevron_flow (Next Tide Season 6-Stop Sketchbook Checklist!)
        DemoContentSlideSpec(
            section_name="下一潮季",
            eyebrow="NEXT SEASON · 13",
            title="13 · 2027 下一潮季远征手账六步筹备小清单",
            takeaway="来年春季沿着东岸向南继续漫行 12 公里至黑礁海岬，与归巢海鸟和野玫瑰并肩写生",
            layout_id=LayoutId.fg_6step_chevron_flow,
            fig_kind="none",
            diagram_data={
                "spread_mode": "next_trip_checklist",
                "artwork_slot": "sketchbook",
                "checklist": [
                    ("01 · 挑两本空白活页", "准备 300g 新棉浆纸与牛皮纸隔页本"),
                    ("02 · 备齐海水蓝新颜料", "添补群青、松石绿与暖砂土黄色块"),
                    ("03 · 查好四月大潮汐表", "圈定早六点至八点最佳浅滩步行时段"),
                    ("04 · 约上两位同行好友", "一名负责水彩风景，一名收集植物小签"),
                    ("05 · 提前联络灯塔小栈", "预订靠窗带宽木桌的海边二楼写生小屋"),
                    ("06 · 开印首版纸质明信片", "把 2026 手账精选装成牛皮信封互赠纪念"),
                ],
            },
        ),
    ),
)


FLAGSHIP_DEMO_DOCUMENTS: Dict[TemplatePackId, SyntheticDemoDocument] = {
    TemplatePackId.journal_spine_editorial: DEMO_09_SCFA_ASTROCYTE,
    TemplatePackId.consulting_mental_models: DEMO_10_COASTAL_FIELD_JOURNAL,
}
