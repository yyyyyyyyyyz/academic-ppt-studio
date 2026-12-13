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
    deck_title="海屿田野纪实手账：海岸生态观察与研究笔记",
    deck_subtitle="COASTAL FIELD JOURNAL · TIDAL ECOLOGY, HABITAT LOGS & SEASONAL SURVEY 2026",
    author="海屿观察记录组",
    advisor="",
    affiliation="东岸博物田野站",
    monogram="HY",
    major_label="海岸生态观察与田野纪实",
    discipline="bio_life",
    scenario=ScenarioType.group_meeting,
    closing_title="致谢与田野再出发 · Coastal Journal 2026",
    closing_subtitle="汇报人：海屿观察记录组 · 东岸博物田野站 · 清新插画手账",
    parts=(
        DemoPartMeta("01", "山海观察手账首页", "COASTAL NOTEBOOK OVERVIEW", "海岸总览", 3),
        DemoPartMeta("02", "潮间带样方与风物笔记", "TIDAL QUADRAT & FIELD LOG", "田野笔记", 3),
        DemoPartMeta("03", "季风潮汐实测数据对照", "MONSOON & BIO-DIVERSITY", "实测数据", 4),
        DemoPartMeta("04", "物种栖息守护与下季计划", "CONSERVATION & NEXT TRIP", "守护计划", 3),
    ),
    slides=(
        # #04 -> fg_value_creation_matrix (3-pillar field station framework + coastal watercolor)
        DemoContentSlideSpec(
            section_name="海岸总览",
            eyebrow="FIELD NOTE · 01",
            title="东岸礁湾四时田野矩阵：生境采样、气候录影与公众手记",
            takeaway="全年完成 4 个潮汐季风期、18 处潮间带固定样方布设与 140 种底栖植物物种手绘建档",
            layout_id=LayoutId.fg_value_creation_matrix,
            insights=(
                ("生境采样站", "东岸石灰岩礁湾与砂砾滩设 18 组固定潮位观测点", "18 处样方"),
                ("潮汐气象录", "同步记录退潮窗水位、水温、盐度与日照净辐射", "连续日志"),
                ("物种图鉴档", "采集贝类、藻类与耐盐花卉标本 140 种完成压制记录", "140 物种"),
            ),
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["潮上沙丘", "高潮带岩礁", "中潮带池沼", "低潮海草床"],
                "series": [
                    {"name": "早春基线", "values": [22.0, 34.0, 52.0, 48.0], "errors": [2.1, 2.8, 3.4, 3.0], "color": "#8FB7D3"},
                    {"name": "盛夏实测", "values": [38.0, 56.0, 84.0, 78.0], "errors": [2.6, 3.2, 4.1, 3.8], "color": "#1E7CB8"},
                ],
                "ylabel": "Recordable Species Richness",
            },
            fig_caption="Fig. 04  四个典型海岸潮汐带春季与夏季可记录生物物种丰度",
            diagram_data={
                "banner": "FIELD STATION 2026 · 31.2°N 122.4°E · 慢节奏海岛田野长程观察手账",
                "sticky_note": "记录要点：每月大潮退潮后 2 小时为岩礁潮池最佳观察窗",
                "washi_tags": ["潮间带", "手绘标本", "晴雨手账"],
                "columns": [
                    ("岩礁潮池监测", "物种密度最高区段", "48 物种|藤壶与海葵群落最丰富", "固定点位 #01–#06 连续月度摄影比对"),
                    ("砾石海滩断面", "潮汐搬运与漂浮物", "12 条断面|贝壳碎片沉积律追踪", "配合风向玫瑰图记录季风搬运量"),
                    ("海崖草甸带", "耐盐滨海野生植物", "36 植物|海滨木槿与野生菊盛放", "压花制卡录入博物手工日记"),
                ],
            },
        ),
        # #05 -> fg_first_principles_5step (5 steps of coastal notebook workflow)
        DemoContentSlideSpec(
            section_name="海岸总览",
            eyebrow="NOTEBOOK WORKFLOW · 02",
            title="田野观察五步手账流：从黎明潮汐踏勘到深夜水彩归档",
            takeaway="保持轻装纸笔与定量刻度尺并行的观察方式，让科学丈量保留自然诗意",
            layout_id=LayoutId.fg_first_principles_5step,
            insights=(
                ("轻装出海", "核对当日最低潮时刻表与日出方位，带齐纸笔标本夹", "潮表核对"),
                ("网格记数", "使用 50cm×50cm 铝合金样方框完成物种频次登记", "样方定量"),
            ),
            fig_kind="origin",
            fig_param="kinetics_spline",
            fig_data={
                "x": [6, 8, 10, 12, 14, 16, 18],
                "series": [
                    {"name": "Tidal Pool Dissolved O2", "y": [6.4, 7.2, 8.9, 10.4, 10.8, 9.5, 7.8], "marker": "o", "hollow": False, "color": "#1E7CB8"},
                    {"name": "Open Bay Baseline", "y": [7.1, 7.3, 7.6, 8.0, 8.1, 7.7, 7.4], "marker": "s", "hollow": True, "color": "#D8A84E"},
                ],
                "xlabel": "Daytime Observation Hour",
                "ylabel": "Dissolved O2 (mg/L)",
                "peak_note": "10.8 mg/L @ 14:00 sunlight peak",
            },
            fig_caption="Fig. 05  晴日潮池微环境溶解氧昼夜节律实测走势",
            diagram_data={
                "steps": [
                    ("05:30 · 潮表定位", "核查最低潮时刻并抵达 18 号海岬样方点"),
                    ("07:00 · 格网丈量", "测定表层水温、盐度并记录样方内物种数目"),
                    ("10:30 · 水彩速写", "趁清晨柔和散射光用木浆水彩纸描绘潮池生态"),
                    ("15:00 · 标本压制", "筛选自然脱落的海藻与叶片压入硫酸纸夹页"),
                    ("20:30 · 贴士归档", "用牛皮纸胶带黏贴车票、潮表与定量数据图表"),
                ],
                "sticky_note": "贴心提示：水彩上色前先用防水针管笔勾勒贝壳纹理线稿",
            },
        ),
        # #06 -> fg_formula_fraction_card (Sunlit window observation deck & equipment)
        DemoContentSlideSpec(
            section_name="海岸总览",
            eyebrow="WINDOW CORNER · 03",
            title="海边书桌与野外观测角：把微风阳光折进每日记录",
            takeaway="一张面向东南海面的木窗长桌与一套便携水质笔，构成半年海岛驻留的核心工作台",
            layout_id=LayoutId.fg_formula_fraction_card,
            insights=(
                ("自然光画桌", "窗前长桌早晨透光充足，减少人工灯色差干扰", "自然采光"),
                ("野花标本瓶", "玻璃罐保留海岸耐盐菊与狗尾草，对照干燥速率", "鲜活对照"),
                ("手账活页本", "3 孔牛皮活页纸随时插换实地草图与统计折线", "活页归档"),
                ("雨天室内整备", "台风天同步整理标本索引与月度降雨盐度关系", "雨天档案"),
            ),
            diagram_data={
                "lhs": "田野手账\nJOURNAL CORE",
                "numerator": [
                    ("手绘博物插画", "水彩渲染生境轮廓"),
                    ("活页定量记录", "潮位水温日日可查"),
                    ("零散拾遗物袋", "贝壳海玻璃纸袋封存"),
                ],
                "denominator": ("极简便携载荷", "帆布写生包 <= 2.4 kg · 单人可背负全天"),
                "artwork_slot": "window",
            },
        ),
        # #08 -> fg_swot_windmill_4box (4 seasonal coastal field conditions)
        DemoContentSlideSpec(
            section_name="田野笔记",
            eyebrow="SEASONS MATRIX · 04",
            title="海屿四季气象与实地记录条件四象限备忘录",
            takeaway="春雾轻风宜采花叶、夏晴高潮适合潮池潜望、秋清澄澈最宜灯塔测绘、冬风转入室内整备",
            layout_id=LayoutId.fg_swot_windmill_4box,
            insights=(
                ("春 · 海雾新绿：海崖滨海菊与蕨类发芽期，日间平均风力 3 级最宜长时间崖顶写生", "春季适写生"),
                ("夏 · 晴浪昼长：白昼 14.5 小时潮差大，正午紫外线强需避开烈日改抓早晚大潮窗口", "抢抓低潮窗"),
                ("秋 · 澄澈秋潮：海风干爽能见度超 18 km，海湾潮池能见度年度最优适合水下观测", "水下最优"),
                ("冬 · 北风封浪：偶发寒潮涌浪漫过礁滩，转为海角灯塔值守台室内整编年度数据集", "室内整编"),
            ),
            fig_kind="origin",
            fig_param="social_radar_profile",
            fig_data={
                "dimensions": ["能见度", "风速平稳", "潮差窗口", "植物丰度", "日照时长", "出行便利"],
                "series": [
                    {"name": "Autumn Survey", "values": [95, 86, 92, 78, 82, 90], "ls": "-"},
                    {"name": "Spring Mist", "values": [74, 82, 84, 94, 78, 86], "ls": "--"},
                    {"name": "Winter Gale", "values": [68, 42, 65, 38, 52, 58], "ls": ":"},
                ],
                "colors": ["#1E7CB8", "#D8A84E", "#8FB7D3"],
            },
            diagram_data={"sticky_note": "秋季能见度指数达 95 分，列为年度全景航拍与主图绘制黄金月。"},
        ),
        # #09 -> fg_porter_5forces_pentagon (5 coastal field log elements)
        DemoContentSlideSpec(
            section_name="田野笔记",
            eyebrow="FIELD ELEMENTS · 05",
            title="一份有温度的海岸田野手账，由五维观察要素拼贴而成",
            takeaway="经纬度坐标、手写即时体悟、和纸胶带留痕、物候对比与统计柱状图缺一不可",
            layout_id=LayoutId.fg_porter_5forces_pentagon,
            insights=(
                ("地理坐标锚定", "每页右下角统一标注样方编号与海图经纬度坐标", "空间可溯"),
                ("胶带贴士记忆", "采用格纹和纸胶带粘附实体海螺小签与干压花瓣", "触感记忆"),
            ),
            diagram_data={
                "artwork_slot": "sketchbook",
                "forces": [
                    ("1. 海湾物候坐标", "精确标注潮汐时刻、风向与岩石基质类型"),
                    ("2. 水彩即时定影", "趁潮水未涨漫前用 300g 水彩卡定格原始色泽"),
                    ("3. 牛皮清单笔记", "四行固定 Checklist 逐条勾销样方采样任务"),
                    ("4. 定量 Origin 栏", "把肉眼观察转化为严谨的生物量统计图"),
                    ("5. 便签反思复盘", "黄油色便利贴汇总意外发现与下次复勘线索"),
                ],
            },
        ),
        # #10 -> fg_u_shape_thinking (Lighthouse cliff survey & horizon trajectory)
        DemoContentSlideSpec(
            section_name="田野笔记",
            eyebrow="LIGHTHOUSE LOG · 06",
            title="海角灯塔气象哨与潮汐回溯：捕捉百年风暴与海岸线变迁",
            takeaway="比对灯塔百年值守日志与近 20 年实测高潮位线，清晰还原砂砾滩微幅北移趋势",
            layout_id=LayoutId.fg_u_shape_thinking,
            insights=(
                ("百年灯塔守望", "白色石砌灯塔自 1924 年起连续保留每日早八点海面能见度读数", "百年连续数据"),
                ("风暴潮痕迹点", "在崖壁基座高程 4.2m 处识别出三次特大台风冲刷蚀痕", "高程溯源"),
                ("礁盘生态韧性", "尽管遭遇强浪侵蚀，石灰岩裂缝内藤壶群落两个月内即完成再定殖", "自愈韧性"),
                ("绘制海湾护岸线", "结合近岸水流流向建议优先保护东湾天然海草减浪带", "护岸建议"),
            ),
            diagram_data={"artwork_slot": "lighthouse"},
        ),
        # #12 -> fg_kpi_ring_4col (Coastal seasonal OriginPro grouped bar + ringed KPIs)
        DemoContentSlideSpec(
            section_name="实测数据",
            eyebrow="TIDAL METRICS · 07",
            title="四大观测站年度监测 KPI：海草盖度回升至 78.4%",
            takeaway="随着东岸海草床微塑料拦截与休渔保护落实，底层溶解氧与贝类密度同步回暖",
            layout_id=LayoutId.fg_kpi_ring_4col,
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "categories": ["2021", "2022", "2023", "2024", "2025", "2026"],
                "steps": ["2021", "2022", "2023", "2024", "2025", "2026"],
                "values": [24.6, 21.4, 18.2, 14.5, 10.8, 7.2],
                "ylabel": "Floating Debris Index (g/m2)",
                "colors": ["#1E7CB8", "#D8A84E"],
            },
            fig_caption="Fig. 12  2021–2026 年东岸潮间带海漂微垃圾残留密度阶梯下降趋势",
            kpis=(
                ("海草盖度", "78.4%", "s1"),
                ("溶解氧均值", "8.6 mg/L", "s1"),
                ("底栖新记录", "+19 种", "s1"),
                ("滩涂微垃圾", "-70.7%", "s2"),
            ),
            insights=(
                ("海草带生态拦截", "海草叶丛减缓表层流速 38%，成为稚鱼与幼蟹天然庇护所", "庇护所修复"),
                ("滩涂微垃圾降七成", "连续六年海岸清理与源头渔网回收压降垃圾密度 70.7%", "净滩成效"),
                ("潮池物种多样性升", "低潮带珊瑚藻与海兔偶见频次较五年前增长 2.4 倍", "多样性回暖"),
            ),
        ),
        # #13 -> fg_lever_table_savings (Intertidal station metrics table + OriginPro paired gain)
        DemoContentSlideSpec(
            section_name="实测数据",
            eyebrow="STATION TABLE · 08",
            title="六大固定采样点生物量与水质理化参数对照账单",
            takeaway="S3 东湾海草保护区与 S4 灯塔背风湾呈现最高生物密度与最优水体透明度",
            layout_id=LayoutId.fg_lever_table_savings,
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["S1 北礁", "S2 砾石滩", "S3 海草湾", "S4 灯塔湾", "S5 东崖角"],
                "control": [42.0, 28.0, 61.0, 56.0, 39.0],
                "this_work": [64.0, 44.0, 92.0, 86.0, 62.0],
                "control_label": "2022 基线",
                "work_label": "2026 实测",
                "colors": ["#8FB7D3", "#1E7CB8"],
                "ylabel": "Habitat Quality Score (%)",
            },
            fig_caption="Fig. 13  五大监测站点四年生态健康综合评分对比",
            diagram_data={
                "total_savings": "92.0 分",
                "summary": "S3 东湾海草保护区生境综合指数由 61 分跃升至 92 分，居全岸段首位",
                "levers": [
                    ("S3 东湾海草保护区", "细沙底质 · 弱涌浪", "92.0", "透明度 4.2m · 底栖物种 68 种"),
                    ("S4 灯塔背风浅湾", "碎石礁 · 避风", "86.0", "透明度 3.8m · 大潮紫菜带丰茂"),
                    ("S1 北岬角潮池群", "花岗岩 · 强潮差", "64.0", "海葵与石莼群落高度稳定"),
                    ("S5 东崖外侧陡礁", "玄武岩 · 高盐度", "62.0", "耐浪性贝类与笠螺密度突出"),
                    ("S2 西口砾石滩", "鹅卵石 · 高扰动", "44.0", "春季候鸟补给停歇重要廊道"),
                ],
            },
        ),
        # #14 -> fg_butterfly_vs_bars (2025 vs 2026 monthly field observation hours & sightings)
        DemoContentSlideSpec(
            section_name="实测数据",
            eyebrow="MONTHLY LEDGER · 09",
            title="月度野外观测账本：2025 试采基线 vs 2026 系统化全勤记录",
            takeaway="引入双人轮值巡线与固定大潮窗口排期后，年度有效现场手绘与定量采样条目翻番",
            layout_id=LayoutId.fg_butterfly_vs_bars,
            diagram_data={
                "left_head": "2025 试采记录：84 样方",
                "right_head": "2026 全勤归档：168 样方",
                "rows": [
                    ("二月", 8.0, 18.0),
                    ("四月", 12.0, 26.0),
                    ("六月", 16.0, 32.0),
                    ("八月", 18.0, 36.0),
                    ("十月", 19.0, 34.0),
                    ("十二月", 11.0, 22.0),
                ],
            },
        ),
        # #15 -> fg_funnel_aarrr_metrics (Ranked biodiversity chart + 5 habitat preservation layers)
        DemoContentSlideSpec(
            section_name="实测数据",
            eyebrow="HABITAT TIERS · 10",
            title="海岸微生境生态功能分级与标本建档清单",
            takeaway="按潮间带垂直高程分层建档，低潮海草带与中潮水洼贡献全岸 68% 幼体庇护功能",
            layout_id=LayoutId.fg_funnel_aarrr_metrics,
            fig_kind="origin",
            fig_param="nature_horizontal_ranked",
            fig_data={
                "labels": ["Dune Shrub", "Splash Zone", "Upper Rock", "Back Bay", "Mid Pool", "Seagrass Bed"],
                "values": [24.0, 31.0, 46.0, 62.0, 81.0, 92.0],
                "colors": ["#9BC1DC", "#75ACD2", "#5198C8", "#3587BF", "#1E7CB8", "#165E8E"],
                "xlabel": "Habitat Ecological Score (%)",
            },
            diagram_data={
                "tiers": [
                    ("ZONE 01 · 低潮海草带", "92 分 · 全年浸泡仅大潮退水露出 40 分钟，生物庇护之核", "68 种动物", "优先休渔区"),
                    ("ZONE 02 · 中潮石洼池", "81 分 · 天然盐度缓冲水槽，藻类与海兔高发群落", "54 种物种", "日照变化显著"),
                    ("ZONE 03 · 背风碎礁湾", "62 分 · 潮汐搬运温和，幼贝与寄居蟹密集活动区", "39 种物种", "月度样方点"),
                    ("ZONE 04 · 浪溅岩壁带", "46 分 · 耐盐滨海藤壶、笠螺与海蟑螂耐旱分布带", "22 种物种", "耐干耐盐强"),
                    ("ZONE 05 · 潮上沙丘草", "24 分 · 耐盐野菊与海滨蔓荆构筑沙丘防风固沙第一线", "18 种植物", "压花标本来源"),
                ],
            },
        ),
        # #17 -> fg_pyramid_3d_layers (3 tiers of coastal field protection & public notebook)
        DemoContentSlideSpec(
            section_name="守护计划",
            eyebrow="CONSERVATION TIERS · 11",
            title="海屿长期守护三阶愿景：底线零扰动、研究可复现、手账共分享",
            takeaway="坚守非破坏性原位摄影测量原则，只带走水彩线条与定量账单，把每一枚贝壳还给海岸",
            layout_id=LayoutId.fg_pyramid_3d_layers,
            diagram_data={
                "bands": [
                    ("塔尖 · 共生愿景", "建立十年连续可公开查阅的东岸潮间带物候数字手账库，启发公众亲近自然"),
                    ("中层 · 三不原则", "1. 活体零带离：全数原位拍照测绘后放回原石缝\n2. 样方必复原：翻看掩石后 30 秒内按原潮向归位\n3. 净滩顺手行：每次踏勘退潮前顺带清理沿岸漂浮塑料"),
                    ("底层 · 仪器与日志", "双人持证样方框 + 水质多参探头 + 300g 水彩博物志手工归档"),
                ],
                "badges": ["零带离原则", "原位复原", "开源手账"],
            },
        ),
        # #18 -> fg_risk_response_pills (Field safety & inclement weather response pills)
        DemoContentSlideSpec(
            section_name="守护计划",
            eyebrow="SAFETY PROTOCOL · 12",
            title="海岸踏勘安全守则与突发涨潮气象应对清单",
            takeaway="永远预留 45 分钟撤离冗余时间，恶劣风浪一律切换室内标本压制与图表整理日程",
            layout_id=LayoutId.fg_risk_response_pills,
            diagram_data={
                "pairs": [
                    ("外海离岸暗潮涌浪", "低潮尽头返潮流速快且礁石外侧易被水漫隔离", "防滑钉鞋 + 双人哨", "提前 45 分钟撤回高潮线并严禁单人赴外礁"),
                    ("苔藓湿滑岩面摔伤", "中潮带紫菜与硅藻膜湿滑极易导致采样器材受损", "轻装防潮包 + 护膝", "仪器加装硅胶防水罩并走干燥礁脊线"),
                    ("夏秋雷暴突袭停测", "海面突现积雨云阵风导致原定水彩外景无法开展", "室内窗口 B 方案", "即时转入海边书屋整理手稿与定量账本核对"),
                ],
            },
        ),
        # #19 -> fg_6step_chevron_flow (Next season expedition 6-step schedule)
        DemoContentSlideSpec(
            section_name="守护计划",
            eyebrow="NEXT SEASON LOG · 13",
            title="2027 下一潮季远征手账六步筹备清单",
            takeaway="沿东岸线向南延伸 12 公里至黑礁海岬，打通春季海鸟与潮间带联动观察网络",
            layout_id=LayoutId.fg_6step_chevron_flow,
            diagram_data={
                "project_note": "手账远征计划：延续“海角灯塔—东湾海草—黑礁海岬”三站串联走线，在 2027 春夏季节完成第二册田野博物画册编制。",
                "exec_note": "装备核查清单：防水活页手账本 ×3、便携盐度折光仪、全画幅微距镜头与植物压制吸水纸 100 张已备齐。",
                "steps": [
                    ("潮表锁定", "排定 2027 农历大潮窗"),
                    ("海岬踏勘", "新增南段 6 处黑礁样方"),
                    ("海草追踪", "无人机低空航测草床边界"),
                    ("微距图鉴", "补全冬季红藻与螺类线稿"),
                    ("双站合流", "核对百年灯塔连续气温记录"),
                    ("画册印制", "装订限量版东岸博物年鉴"),
                ],
            },
        ),
    ),
)


FLAGSHIP_DEMO_DOCUMENTS: Dict[TemplatePackId, SyntheticDemoDocument] = {
    TemplatePackId.journal_spine_editorial: DEMO_09_SCFA_ASTROCYTE,
    TemplatePackId.consulting_mental_models: DEMO_10_COASTAL_FIELD_JOURNAL,
}
