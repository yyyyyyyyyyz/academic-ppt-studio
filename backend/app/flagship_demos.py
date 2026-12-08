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
                    ("阶段一", ["靶点文献系统检索与 HDAC3 共晶蛋白构象准备"]),
                    ("阶段二", ["分子对接筛选", "药效团构筑", "骨架跃迁设计", "ADMET 成药预测"]),
                    ("阶段三", ["四步汇聚合成", "NMR 结构确证", "手性液相纯化", "亚型酶活测定"]),
                    ("阶段四", ["星形胶质建模", "炎症梯度刺激", "线粒体 ATP 检测", "突触保护验证"]),
                    ("阶段五", ["ChIP 表观分析", "血脑屏障药代验证", "多尺度数据统计"]),
                    ("阶段六", ["调控机理凝练与结论总结", "开题报告整理及答辩"]),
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
                    {"name": "Control", "values": [95.0, 96.2, 94.0, 93.5]},
                    {"name": "LPS Model", "values": [24.0, 48.5, 42.8, 45.2]},
                    {"name": "XS-14 (1 uM)", "values": [91.4, 88.6, 86.2, 87.8]},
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


DEMO_10_HENGYUAN_STRATEGY = SyntheticDemoDocument(
    doc_id="demo_10_hengyuan_strategy",
    template_pack_id=TemplatePackId.consulting_mental_models,
    domain_tag="战略思维",
    deck_title="2026–2030 精密仪器企业全球化与运营提效战略蓝图",
    deck_subtitle="衡远精工五年价值创造规划、思维模型诊断与闭环落地路径",
    author="衡远战略分析部",
    advisor="",
    affiliation="衡远精工研究院",
    monogram="HYI",
    major_label="高端制造与全球运营战略",
    discipline="social_econ",
    scenario=ScenarioType.midterm,
    closing_title="笃行结构化增长 · 落地全球精益运营",
    closing_subtitle="汇报人：衡远战略分析部 · 衡远精工研究院",
    parts=(
        DemoPartMeta("01", "价值创造与破局点", "VALUE CREATION", "战略总纲", 3),
        DemoPartMeta("02", "行业格局与思维诊断", "COMPETITIVE MODELS", "竞争诊断", 3),
        DemoPartMeta("03", "增长指标与降本杠杆", "LEVERS & FUNNEL", "运营指标", 4),
        DemoPartMeta("04", "金字塔落地与风控", "EXECUTION & RISK", "落地风控", 3),
    ),
    slides=(
        # #04 -> fg_value_creation_matrix
        DemoContentSlideSpec(
            section_name="战略总纲",
            eyebrow="STRATEGY MATRIX · 01",
            title="五年价值创造矩阵：三支柱并举实现利润率与出海双跃升",
            takeaway="到 2030 年实现营收 CAGR 15.8%、营业利润率 +4.2pp 与自由现金流转换 > 88%",
            layout_id=LayoutId.fg_value_creation_matrix,
            insights=(
                ("增长支柱", "高毛利分析仪器出海推动海外占比从 28% 升至 46%", "+15.8% CAGR"),
                ("盈利杠杆", "核心光学/质谱部件自研率升至 82%，综合毛利率提升 4.2 个百分点", "+4.2pp 毛利"),
                ("资本纪律", "自由现金流稳定维持 88% 转换率，支持高确定性研发投入", "88% FCF"),
            ),
            diagram_data={
                "banner": "VALUE CREATION 2030：以高确定性盈利增长驱动行业前 1/3 回报表现",
                "rows": ["增长引擎", "现金创造", "资本配置"],
                "columns": [
                    ("中高速内生增长", "2026–2030 CAGR +15.8%", "产品高端化|产品矩阵向高端质谱跃迁", "必赢战役 #1：欧美科研高校大客户直销体系突破"),
                    ("毛利与费率双优", "净利率由 14.2% 抬升至 18.4%", "部件全自研|供应链自研部件替代进口", "必赢战役 #2：苏州与德国双中心核心模组敏捷制造"),
                    ("高质量资本回报", "FCF 现金转换率稳居 >= 88%", "高强度研发|每年维持 14% 研发强度", "必赢战役 #3：开放式设备运维与分析软件生态"),
                ],
            },
        ),
        # #05 -> fg_first_principles_5step
        DemoContentSlideSpec(
            section_name="战略总纲",
            eyebrow="FIRST PRINCIPLES · 02",
            title="第一性原理：剥离传统整机代工包袱，重构精密光学成本方程",
            takeaway="回归光学探测器物理精度与模块化装配本源，单台整机 BOM 成本压缩 38%",
            layout_id=LayoutId.fg_first_principles_5step,
            insights=(
                ("打破惯性", "跳出局部零件降价博弈，审视整体系统光路设计冗杂问题", "归零思维"),
                ("架构重构", "将 18 个分散光学夹具整合为 3 个一体成型预准直模块", "模块集成"),
            ),
            diagram_data={
                "steps": [
                    ("行业惯性", "传统整机依赖多国散件采购，装配校准工时长达 72 小时"),
                    ("归零追问", "决定检测灵敏度的物理核心仅为激光稳频与温控精度"),
                    ("BOM 解构", "识别出占成本 61% 但可标准化合并的 5 类机械校准件"),
                    ("架构重构", "推出一体压铸恒温腔体，整机组件数量锐减 44%"),
                    ("商业检验", "量产单位成本压降 38%，出厂一次校准通过率达 99.2%"),
                ],
            },
        ),
        # #06 -> fg_formula_fraction_card
        DemoContentSlideSpec(
            section_name="战略总纲",
            eyebrow="VALUE FORMULA · 03",
            title="客户总价值公式：将隐性运维损耗纳入分母进行体系化压降",
            takeaway="只有同步拉高检测可靠性、交付速度与生态兼容，并削减运维停机，才能锁定续购",
            layout_id=LayoutId.fg_formula_fraction_card,
            insights=(
                ("硬件可靠度", "关键光源无故障连续运行时间突破 12,000 小时", "12,000 小时"),
                ("交付敏捷度", "标准机台从下单到实验室验收周期由 8 周缩至 3 周", "3 周交付"),
                ("软件生态度", "原生兼容 Python 与标准化色谱格式，告别封闭锁死", "开放接口"),
                ("隐性成本分母", "预测性维护将年度非计划停机工时压缩 76%", "-76% 停机"),
            ),
            diagram_data={
                "lhs": "客户净价值\nNET VALUE",
                "numerator": [
                    ("测量精度", "连续稳定免复校"),
                    ("交付响应", "3 周极速部署"),
                    ("数据开放", "标准接口零壁垒"),
                ],
                "denominator": ("总拥有成本 (TCO)", "采购成本 + 耗材维护 + 停机损失"),
            },
        ),
        # #08 -> fg_swot_windmill_4box
        DemoContentSlideSpec(
            section_name="竞争诊断",
            eyebrow="SWOT WINDMILL · 04",
            title="风车式 SWOT 诊断：依托核心部件壁垒攻克海外高端市场",
            takeaway="将自研高精探测优势转化为海外学术标杆突破力，同时对冲本地合规周期风险",
            layout_id=LayoutId.fg_swot_windmill_4box,
            insights=(
                ("核心光源专利与 38% 成本优势稳居细分第一梯队，交付响应快于传统巨头", "自研壁垒"),
                ("海外直销工程师密度偏低，欧美头部药企长周期准入认证经验尚待补齐", "渠道短板"),
                ("海外生物医药研发实验室降本增效潮带来高性价比国产精密仪器替代机遇", "出海窗口"),
                ("海外竞争对手发起局部价格战及潜在跨境关键零部件出口管制不确定性", "合规风险"),
            ),
        ),
        # #09 -> fg_porter_5forces_pentagon
        DemoContentSlideSpec(
            section_name="竞争诊断",
            eyebrow="FIVE FORCES · 05",
            title="波特五力结构评估：中高端平台凭借工艺壁垒维持 46% 行业毛利",
            takeaway="行业最大压力来自同业中低端价格战与上游激光器交期，需加速自研与差异化",
            layout_id=LayoutId.fg_porter_5forces_pentagon,
            insights=(
                ("同业竞争", "低端常规机价格承压，高精度联用平台具备稀缺壁垒", "差异化竞争"),
                ("上游控制", "核心半导体器件实施双源备货策略消除单点断供", "双源可控"),
            ),
            diagram_data={
                "forces": [
                    ("买方议价 · 中等", "大型研究机构看重长期数据精度，价格敏感度低于稳定性要求"),
                    ("同业竞争 · 偏高", "中低端产品同质化降价明显，高分辨率联用机型仍属蓝海赛道"),
                    ("供应商议价 · 中高", "特制光学镜片与探测器依赖少数精密厂，需长期框架锁价"),
                    ("新进入者 · 偏低", "精密温控算法与海量标定库构成 3 年以上工程门槛"),
                    ("替代威胁 · 极低", "底层物理定量硬件不可被纯软件估算替代，协同需求反增"),
                ],
            },
        ),
        # #10 -> fg_u_shape_thinking
        DemoContentSlideSpec(
            section_name="竞争诊断",
            eyebrow="U-THINKING · 06",
            title="U 型本质思考法：下探停滞根因，重构高净留存产品护城河",
            takeaway="避免在表层促销折扣上打转，从“单次卖设备”深挖转向“全周期实验工作流绑定”",
            layout_id=LayoutId.fg_u_shape_thinking,
            insights=(
                ("表层痛点定界", "海外订单复购周期偏长，老客户耗材与软件续费率仅 41%", "问题定界"),
                ("下探本质根因", "硬件孤岛导致实验前处理、质谱分析与报告导出割裂", "流程割裂"),
                ("锁定破局枢纽", "嵌入自动化标准前处理协议与一键合规报告生成工作台", "工作流枢纽"),
                ("上行形成解法", "耗材与 SaaS 分析订阅捆绑使老客户三年留存跃升至 91%", "91% 留存"),
            ),
        ),
        # #12 -> fg_kpi_ring_4col (Matplotlib nature_step_drop_zoom)
        DemoContentSlideSpec(
            section_name="运营指标",
            eyebrow="KPI DASHBOARD · 07",
            title="经营指标仪表盘：单位运营成本阶梯降幅达 -34.2%（远超预算线）",
            takeaway="模块集成、自研替代与自动化联调三项举措驱动单台费用由基线压降至 65.8%",
            layout_id=LayoutId.fg_kpi_ring_4col,
            fig_kind="origin",
            fig_param="nature_step_drop_zoom",
            fig_data={
                "steps": ["Q1 Base", "+Mod", "+Local", "+Auto", "+Cloud", "Q4 End"],
                "values": [42.0, 34.8, 26.5, 19.2, 12.4, 8.6],
                "ylabel": "Relative Ops Cost (%)",
            },
            fig_caption="Fig. 12  四大降本步骤阶梯式压缩单位运营成本实测图",
            kpis=(
                ("年度营收目标达成", "94.2%", "s1"),
                ("核心器件自研率", "82.4%", "s1"),
                ("综合产品毛利率", "78.6%", "s1"),
                ("单位运营成本率", "65.8%", "s2"),
            ),
            insights=(
                ("模组标准化效应", "压铸一体化腔体减少手工调校工时 52%", "-52% 工时"),
                ("双源集采红利", "核心传感器单价较年初基线压降 14.6%", "-14.6% 单价"),
                ("远端诊断拦截", "81% 软件配置故障实现远程秒级修复，节省现场差旅", "81% 远程解决"),
            ),
        ),
        # #13 -> fg_lever_table_savings (Matplotlib paired_gain_bar)
        DemoContentSlideSpec(
            section_name="运营指标",
            eyebrow="STRUCTURAL LEVERS · 08",
            title="结构性增效杠杆明细：五大抓手合计释放 4.5 亿元利润空间",
            takeaway="组织层级精简与产线自动化合计贡献 62% 降本额度，支撑未来 3 年研发加码",
            layout_id=LayoutId.fg_lever_table_savings,
            fig_kind="origin",
            fig_param="paired_gain_bar",
            fig_data={
                "categories": ["组织扁平", "交付自动", "软件统一", "集采整合", "算力调度"],
                "control": [2.8, 1.5, 1.3, 1.1, 0.7],
                "this_work": [0.9, 0.6, 0.5, 0.5, 0.4],
                "control_label": "优化前",
                "work_label": "优化后",
                "ylabel": "Annual Spend (100M RMB)",
            },
            fig_caption="Fig. 13  五大运营杠杆实施前后年度费用对比",
            diagram_data={
                "total_savings": "4.5 亿元",
                "summary": "五大结构性降本杠杆落地后，集团费用收入比有望于 2028 年压降至 < 62%",
                "levers": [
                    ("组织架构扁平", "压缩跨区审批至 4 层", "1.9", "管理跨度由 1:5 拓展至 1:8"),
                    ("产线标定自动", "部署机器视觉与自动温控", "0.9", "单台设备调试工时降低 38%"),
                    ("软件底座统一", "收拢 6 套散乱测试工具", "0.8", "年维护研发人力释放 24 人"),
                    ("核心器件集采", "Top 20 部件双源长协招标", "0.6", "核心激光器单价压降 14%"),
                    ("集群算力调度", "离线仿真调度至夜间低谷", "0.3", "服务器综合利用率升至 78%"),
                ],
            },
        ),
        # #14 -> fg_butterfly_vs_bars
        DemoContentSlideSpec(
            section_name="运营指标",
            eyebrow="BUTTERFLY VS · 09",
            title="双侧蝴蝶对比：2025 实际基线 vs 2026 分月签约目标跃升",
            takeaway="下半年海外渠道放量推动单季签约较上年同期加速 28.4%，全年破 1,649 万美元",
            layout_id=LayoutId.fg_butterfly_vs_bars,
            diagram_data={
                "left_head": "2025 实绩合计：1,293.2 万",
                "right_head": "2026 目标跃升：1,649.7 万",
                "rows": [
                    ("一月", 87.4, 112.0),
                    ("三月", 92.5, 118.4),
                    ("五月", 98.4, 126.0),
                    ("七月", 109.7, 141.2),
                    ("九月", 138.6, 162.5),
                    ("十一月", 154.3, 181.8),
                ],
            },
        ),
        # #15 -> fg_funnel_aarrr_metrics
        DemoContentSlideSpec(
            section_name="运营指标",
            eyebrow="AARRR FUNNEL · 10",
            title="全漏斗增长指标体系：从学术会议引流到耗材软件复购闭环",
            takeaway="优化首日标定体验使试用激活率提升至 68%，带动净金额留存率 NDR 达 118%",
            layout_id=LayoutId.fg_funnel_aarrr_metrics,
            diagram_data={
                "tiers": [
                    ("ACQUISITION · 获客", "国际学术大会样机实操与标杆论文背书引流", "点击转化 +24%", "获客成本 -17%"),
                    ("ACTIVATION · 激活", "提供零配置云端演示库，支持首日导出标准图谱", "首日激活 68%", "TTV < 3min"),
                    ("RETENTION · 留存", "仪器运维日志与方法包在课题组内共享沉淀", "年留存 91%", "NDR 118%"),
                    ("REVENUE · 变现", "整机销售叠加年度标定服务与数据分析席位增购", "客单价 +36%", "毛利率 78.6%"),
                    ("REFERRAL · 传播", "高水平成果发刊附带致谢模板驱动跨校口碑引荐", "口碑占比 39%", "LTV/CAC 4.6"),
                ],
            },
        ),
        # #17 -> fg_pyramid_3d_layers
        DemoContentSlideSpec(
            section_name="落地风控",
            eyebrow="PYRAMID PRINCIPLE · 11",
            title="金字塔原理落地框架：结论先行、三维归类与底层数据支撑",
            takeaway="以“2030 利润率翻倍”为塔尖结论，向下逐级锁定制造、出海与数智三大抓手",
            layout_id=LayoutId.fg_pyramid_3d_layers,
            diagram_data={
                "bands": [
                    ("塔尖 · 总目标", "五年内完成高端仪器全球市占翻倍，净利润率稳步站上 18% 台阶"),
                    ("中层 · 三支柱", "1. 核心光学与探测部件 82% 自研可控\n2. 德/美/新加坡三大区域本地交付站满编\n3. 软件与耗材订阅营收占比突破 26%"),
                    ("底层 · 硬支撑", "ERP 与研发 PLM 底层全打通，高风险部件建立 90 天双源安全库存"),
                ],
                "badges": ["结论先行", "归类分组", "逻辑递进"],
            },
        ),
        # #18 -> fg_risk_response_pills
        DemoContentSlideSpec(
            section_name="落地风控",
            eyebrow="RISK MITIGATION · 12",
            title="核心经营风险与对称熔断政策：做到事前预警、事中隔离",
            takeaway="围绕供应链交付、海外标准认证与跨端数据质量三条红线建立对称熔断机制",
            layout_id=LayoutId.fg_risk_response_pills,
            diagram_data={
                "pairs": [
                    ("核心器件断供风险", "高敏探测器交期受单一海外供应商波动影响", "安全库存 + 双源备货", "关键器件维持 90 天库存并完成两家备选认证"),
                    ("海外计量认证壁垒", "欧盟 CE/医疗仪器与北美法规周期较长", "认证前置 + 本土分站", "设欧洲预检校准实验室实现出厂即满足当地合规"),
                    ("软件跨端质量风险", "高并发固件或软件升级异常导致客户中断", "灰度熔断 + 热备回滚", "异常监控超 0.5% 自动冻结发布并在 30 秒内回滚"),
                ],
            },
        ),
        # #19 -> fg_6step_chevron_flow
        DemoContentSlideSpec(
            section_name="落地风控",
            eyebrow="6-STEP WORKFLOW · 13",
            title="2027 年度落地六步标准闭环：第 04 步设立强制阶段评审门禁",
            takeaway="以双周迭代和阶段 QA 红牌评审确保各项降本增效措施按季度精准兑现",
            layout_id=LayoutId.fg_6step_chevron_flow,
            diagram_data={
                "project_note": "项目说明：围绕 2027 全年 3 大必赢战役拆解 6 步标准化项目制流转，确保每个动作责任到人与里程碑可核验。",
                "exec_note": "执行要点：重点产线自动化与软件功能单元测试覆盖率 >= 85%；第 04 步检查评审未达标严禁进入批量放大阶段。",
                "steps": [
                    ("启动与目标", "对齐年度战略 KPI；任命战役项目负责人"),
                    ("计划与预算", "拆解 12 个月甘特表；锁定季度资本开支红线"),
                    ("执行与监控", "双周看板追踪偏差；实时上报跨部门卡点"),
                    ("检查与评审", "组织专项 QA 审计；未达预期触发红牌复盘"),
                    ("问题与优化", "吸收一线交付反馈；动态迭代 SOP 与风险清单"),
                    ("收尾与沉淀", "关键成果标准化固化；组织跨团队经验复用"),
                ],
            },
        ),
    ),
)


FLAGSHIP_DEMO_DOCUMENTS: Dict[TemplatePackId, SyntheticDemoDocument] = {
    TemplatePackId.journal_spine_editorial: DEMO_09_SCFA_ASTROCYTE,
    TemplatePackId.consulting_mental_models: DEMO_10_HENGYUAN_STRATEGY,
}
