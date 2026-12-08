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


DEMO_09_SCFA_ASTROCYTE = SyntheticDemoDocument(
    doc_id="demo_09_scfa_astrocyte",
    template_pack_id=TemplatePackId.journal_spine_editorial,
    domain_tag="论文精读",
    deck_title="肠道菌群短链脂肪酸调控星形胶质细胞代谢稳态的机制解析",
    deck_subtitle="单细胞多组学与空间代谢成像联合精读 · 原创合成示范",
    author="XX",
    advisor="XX 教授",
    affiliation="星枢神经代谢研究所",
    monogram="XNM",
    major_label="神经药理学与计算化学生物学",
    discipline="bio_life",
    scenario=ScenarioType.literature_review,
    closing_title="代谢重塑与肠脑稳态调控讨论",
    closing_subtitle="敬请各位专家批评指正 · 星枢神经代谢研究所",
    parts=(
        DemoPartMeta("01", "科学假说与背景", "HYPOTHESIS & BACKGROUND", "研究背景", 3),
        DemoPartMeta("02", "多组学与路线设计", "MULTI-OMICS DESIGN", "实验路线", 3),
        DemoPartMeta("03", "核心发现与定量实证", "EVIDENCE & RESULTS", "核心发现", 4),
        DemoPartMeta("04", "机制闭环与展望", "SYNTHESIS & OUTLOOK", "总结展望", 3),
    ),
    slides=(
        # #04 -> fg_spine_research_roadmap
        DemoContentSlideSpec(
            section_name="研究背景",
            eyebrow="HYPOTHESIS · 01",
            title="核心假说：菌群短链脂肪酸经肠脑轴远程稳固胶质代谢",
            takeaway="慢性应激导致丁酸与丙酸水平下降 58%，诱发海马星形胶质细胞能量代谢失衡",
            layout_id=LayoutId.fg_spine_research_roadmap,
            insights=(
                ("菌群代谢耗竭", "慢性模型组粪便及门静脉短链脂肪酸总浓度显著下降至基线 42%", "底物耗竭"),
                ("血脑屏障转运", "单羧酸转运体介导丁酸跨屏障入脑，富集于海马 CA1 胶质微环境", "跨屏障转运"),
                ("表观代谢重塑", "组蛋白乙酰化水平上调激活能量合成基因群，恢复谷氨酸清除功能", "表观重塑"),
            ),
            diagram_data={
                "stages": ["菌群底物耗竭", "跨屏障转运", "表观染色质激活", "神经环路稳态"],
                "questions": [
                    "Q1：内源短链脂肪酸是否存在驱动星形胶质激活的生理浓度阈值？",
                    "Q2：乙酰化修饰与受体信号两条通路何者居于上游主导地位？",
                    "Q3：外源回补干预能否跨越长期应激损伤窗口实现行为学逆转？",
                ],
            },
        ),
        # #05 -> fg_academic_venn_wings
        DemoContentSlideSpec(
            section_name="研究背景",
            eyebrow="BACKGROUND · 02",
            title="研究痛点：外周代谢波动与中枢胶质表型脱节机制不明",
            takeaway="既往研究多孤立观测菌群丰度或神经元放电，缺乏跨尺度定量因果桥接",
            layout_id=LayoutId.fg_academic_venn_wings,
            insights=(
                ("相关性局限于关联层", "传统宏基因组研究仅报告菌属丰度波动，缺乏入脑活性代谢物定量", "相关性局限"),
                ("细胞亚群异质性掩盖", "混合组织匀浆测序抹平了星形胶质与小胶质细胞的反向代谢响应", "亚群异质性"),
                ("多维定量联用缺口", "亟需空间代谢质谱与单细胞核转录组配对追踪同一脑区微环境", "技术联用"),
            ),
            diagram_data={
                "left_title": "外周代谢信号端",
                "right_title": "中枢胶质响应端",
                "venn_left": "外周菌群\nSCFA 供给",
                "venn_right": "中枢星形胶质\n表观重塑",
                "left_rows": [
                    "丁酸与丙酸合成菌群丰度降低 54%",
                    "门静脉与脑脊液底物浓度呈强正相关",
                    "单羧酸转运通道表达在应激下受抑",
                ],
                "right_rows": [
                    "H3K9ac 启动子开放度显著下调",
                    "线粒体氧化磷酸化产能下降 38%",
                    "谷氨酸转运障碍诱发突触兴奋毒性",
                ],
            },
        ),
        # #06 -> fg_radial_6method_hub
        DemoContentSlideSpec(
            section_name="研究背景",
            eyebrow="METHODOLOGY · 03",
            title="总体设计：六维跨尺度联合验证体系锁定关键靶轴",
            takeaway="整合无菌动物定植、单细胞核测序、表观组与电生理构建完整证据闭环",
            layout_id=LayoutId.fg_radial_6method_hub,
            insights=(
                ("单细胞核转录组", "捕获 38,400 个海马细胞核，精准分离 4 个星形胶质功能亚群", "38,400 细胞核"),
                ("靶向代谢组学", "LC-MS/MS 同步定量门静脉、血清与脑组织短链脂肪酸绝对含量", "绝对定量"),
                ("膜片钳电生理", "离体脑片记录 LTP 与兴奋性突触后电流评估功能恢复程度", "电生理"),
            ),
            diagram_data={
                "hub_label": "六维联合\n验证体系",
                "methods": [
                    ("单细胞核转录组", "38,400 个细胞核精准分群"),
                    ("靶向代谢组定量", "门静脉至脑组织梯度质谱"),
                    ("CUT&Tag 表观组", "高灵敏定位 H3K9ac 修饰峰"),
                    ("空间代谢成像", "亚毫米级脑区底物分布图"),
                    ("脑片电生理记录", "LTP 突触可塑性功能评估"),
                    ("条件敲除回补", "GFAP-Cre 特异敲除验证因果"),
                ],
            },
        ),
        # #08 -> fg_swimlane_6stage_exp
        DemoContentSlideSpec(
            section_name="实验路线",
            eyebrow="PIPELINE · 04",
            title="六阶段递进实验泳道：从菌群表型到基因因果验证",
            takeaway="全流程贯穿假说提出、无菌模型构建、多组学筛选与特异性基因敲除验证",
            layout_id=LayoutId.fg_swimlane_6stage_exp,
            insights=(
                ("无菌模型建立", "对照与应激队列菌群移植验证代谢依赖性", "阶段一"),
                ("机制闭环筛选", "多组学交叉锚定核心转录共激活轴", "阶段三"),
                ("受体特异性检验", "细胞特异敲除阻断保护效应确认唯一靶点", "阶段六"),
            ),
            diagram_data={
                "lanes": [
                    ("阶段一", ["无菌小鼠菌群移植", "应激表型行为学基线", "脑脊液短链脂肪酸质谱"]),
                    ("阶段二", ["海马组织单细胞核建库", "胶质亚群拟时序轨迹", "代谢通路 GSEA 富集"]),
                    ("阶段三", ["H3K9ac CUT&Tag 测序", "启动子开放峰值比对", "锁定 PGC-1a 共激活轴"]),
                    ("阶段四", ["原代星形胶质分离培养", "生理浓度丁酸回补梯度", "Seahorse 线粒体耗氧率"]),
                    ("阶段五", ["GFAP-Cre 条件敲除", "海马微注射回补验证", "双光子钙成像动态监测"]),
                    ("阶段六", ["多批次独立队列重复", "交叉盲法统计显著检验", "形成临床转化剂量建议"]),
                ],
            },
        ),
        # #09 -> fg_dual_branch_tree
        DemoContentSlideSpec(
            section_name="实验路线",
            eyebrow="DUAL PATH · 05",
            title="双分支机制拆解：表观组激活与线粒体产能协同路径",
            takeaway="两条分支分别验证染色质开放与氧化磷酸化恢复，共同支撑突触稳态",
            layout_id=LayoutId.fg_dual_branch_tree,
            insights=(
                ("分支 A：表观重塑", "抑制 HDAC3 活性促使 H3K9ac 富集度提升 +68%，激活稳态基因群", "+68% 乙酰化"),
                ("分支 B：线粒体稳态", "线粒体呼吸备用容量恢复至对照组 91%，显著降低 ROS 积累", "91% 呼吸恢复"),
            ),
            diagram_data={
                "branches": [
                    {
                        "root": "分支 A：表观染色质激活路径",
                        "subs": [
                            ("H3K9ac 位点富集", "代谢基因启动子区域乙酰化密度提升 +68% (p < 0.001)"),
                            ("共激活因子募集", "CREB1 与 PGC-1a 蛋白复合体转录绑定强度翻倍"),
                        ],
                        "summary": "实证：乙酰辅酶 A 供体直接驱动能量代谢转录网络重启",
                    },
                    {
                        "root": "分支 B：线粒体呼吸链稳态路径",
                        "subs": [
                            ("ATP 合成速率", "星形胶质最大耗氧速率提升 1.45 倍并稳定膜电位"),
                            ("谷氨酸回收清除", "GLT-1 膜定位恢复 89%，有效阻断突触间隙兴奋毒性"),
                        ],
                        "summary": "实证：代谢能量供给充分支持神经元高频突触可塑性维持",
                    },
                ],
            },
        ),
        # #10 -> fg_semicircle_3sector
        DemoContentSlideSpec(
            section_name="实验路线",
            eyebrow="PARADIGM · 06",
            title="三环联动实验设计：分子、细胞与整体动物尺度耦合",
            takeaway="以单细胞高分辨组学为枢纽，上承代谢微环境测定，下接环路功能验证",
            layout_id=LayoutId.fg_semicircle_3sector,
            insights=(
                ("分子互作层面", "构建同位素标记追踪 13C-丁酸向胶质细胞乙酰辅酶 A 的碳流向比例", "13C 同位素示踪"),
                ("亚细胞器层面", "超高分辨共聚焦定量线粒体嵴密度与融合/分裂关键蛋白平衡", "超微结构重构"),
                ("神经环路层面", "光遗传刺激验证海马-前额叶投射恢复对认知行为学的直接改善", "环路行为逆转"),
            ),
        ),
        # #12 -> fg_spine_multi_panel_data (Matplotlib bio_volcano_plot)
        DemoContentSlideSpec(
            section_name="核心发现",
            eyebrow="OMICS · 07",
            title="关键发现一：单细胞火山图揭示星形胶质代谢基因重编程",
            takeaway="丁酸回补显著上调 428 个氧化代谢与谷氨酸转运基因，逆转应激下调谱",
            layout_id=LayoutId.fg_spine_multi_panel_data,
            fig_kind="origin",
            fig_param="bio_volcano_plot",
            fig_caption="Fig. 12  海马星形胶质亚群差异表达基因火山图（|log2FC| > 1.0, FDR < 0.01）",
            insights=(
                ("上调核心基因群", "Slc1a2 与 Ppargc1a 表达显著回升 2.8 倍，集中于线粒体生物发生通路", "Slc1a2 +2.8x"),
                ("炎症通路同步抑制", "Nlrp3 与反应性胶质标志物 Lcn2 下调超过 64%，微环境炎症消退", "炎症抑制 -64%"),
                ("跨亚群特异性", "该转录重编程主要定位于成熟原浆型星形胶质 Ast-2 亚群 (82%)", "Ast-2 特异性"),
            ),
            kpis=(("显著差异基因", "614 个", "s1"), ("Ast-2 响应占比", "82.4%", "s2")),
        ),
        # #13 -> fg_dual_result_compare (Matplotlib nature_grouped_bar)
        DemoContentSlideSpec(
            section_name="核心发现",
            eyebrow="ASSAY · 08",
            title="关键发现二：定量回补恢复线粒体呼吸产能与突触可塑性",
            takeaway="复合短链脂肪酸干预使行为学识别指数由 46.2% 显著回升至 88.4% (p < 0.001)",
            layout_id=LayoutId.fg_dual_result_compare,
            fig_kind="origin",
            fig_param="nature_grouped_bar",
            fig_data={
                "categories": ["Basal OCR", "Max Resp", "LTP Slope", "Memory Index"],
                "series": [
                    {"name": "Control", "values": [95.0, 96.4, 94.2, 91.8]},
                    {"name": "Stress", "values": [54.2, 48.6, 51.4, 46.2]},
                    {"name": "Stress+SCFA", "values": [88.6, 89.2, 86.8, 88.4]},
                ],
                "ylabel": "Relative Functional Level (%)",
            },
            fig_caption="Fig. 13  三组小鼠能量代谢与突触功能多指标对照（mean ± SD, n = 10）",
            insights=(
                ("细胞耗氧速率跃升", "最大呼吸储备容量较模型组提高 83.5%，彻底缓解能量危机", "+83.5% 呼吸储备"),
                ("突触可塑性逆转", "长时程增强 (LTP) 斜率恢复至对照水平 92%，神经元放电同步性增强", "92% LTP 恢复"),
                ("行为学认知改善", "新物体识别与空间探索正确率达到 88.4%，无明显外周副反应", "88.4% 认知指数"),
            ),
            kpis=(("最大呼吸增益", "+83.5%", "s2"), ("认知指数恢复", "88.4%", "s1")),
        ),
        # #14 -> fg_mechanism_4step_strip (Matplotlib bio_signaling_pathway)
        DemoContentSlideSpec(
            section_name="核心发现",
            eyebrow="PATHWAY · 09",
            title="关键发现三：分子通路图谱锁定 HDAC3–H3K9ac–PGC1a 核心轴",
            takeaway="特异抑制 HDAC3 并保留乙酰化修饰是驱动星形胶质线粒体再生的必要开关",
            layout_id=LayoutId.fg_mechanism_4step_strip,
            fig_kind="mech",
            fig_param="bio_signaling_pathway",
            fig_caption="Fig. 14  短链脂肪酸跨膜进入星形胶质细胞调控基因转录的分子通路示意图",
            insights=(
                ("跨膜转运入胞", "MCT1 介导乙酸与丙酸快速跨膜入胞", "MCT1 转运"),
                ("抑制去乙酰化", "直接结合 HDAC3 催化袋压降其活性 71%", "HDAC3 抑制"),
                ("染色质重塑开放", "靶基因启动子区 H3K9ac 峰密度倍增", "H3K9ac 富集"),
                ("代谢稳态重启", "PGC-1a 与谷氨酸转运蛋白共表达上调", "功能稳态"),
            ),
            diagram_data={"chain": ["MCT1 转运入胞", "HDAC3 活性抑制", "H3K9ac 富集", "PGC-1a 重启"]},
        ),
        # #15 -> fg_spine_three_line_table
        DemoContentSlideSpec(
            section_name="核心发现",
            eyebrow="TABLE · 10",
            title="定量验证表：不同浓度回补与受体阻断对照实验汇总",
            takeaway="条件敲除 Ast-PGC1a 彻底取消 SCFA 保护效应，从遗传学层确立因果必然性",
            layout_id=LayoutId.fg_spine_three_line_table,
            table_headers=("干预分组", "海马 ATP (nmol/mg)", "H3K9ac 富集倍数", "LTP 恢复率", "统计学意义"),
            table_rows=(
                ("空白对照 Vehicle", "42.6 ± 2.4", "1.00 ×", "100.0%", "基准对照"),
                ("慢性应激 Stress", "21.8 ± 1.9", "0.48 ×", "51.4%", "p < 0.001"),
                ("低剂量 SCFA", "31.4 ± 2.1", "0.79 ×", "74.2%", "p < 0.05"),
                ("标准剂量 SCFA", "40.2 ± 2.0", "1.18 ×", "92.1%", "p < 0.001"),
                ("Ast-cKO + SCFA", "23.1 ± 2.2", "0.53 ×", "54.8%", "ns (阻断失效)"),
            ),
            table_caption="Table 1  海马组织生化指标与电生理恢复率三线对照表（最优挽救组加粗高亮）",
            highlight_best=True,
            insights=(
                ("剂量依赖效应", "标准生理剂量即可将组织 ATP 水平回升至基线 94.4%", "94.4% 恢复"),
                ("遗传学必要性", "星形胶质特异敲除后干预完全失效，排除旁路脱靶贡献", "唯一因果轴"),
                ("安全窗口宽泛", "标准干预剂量下肝肾功能及体重参数无异常波动", "良好耐受"),
            ),
        ),
        # #17 -> fg_quadrant_cross_4box
        DemoContentSlideSpec(
            section_name="总结展望",
            eyebrow="SYNTHESIS · 11",
            title="四维机制启示：代谢信号、细胞特异性与干预窗口的协同",
            takeaway="本工作回答了外周菌群代谢如何定量改写中枢胶质表观状态的长期盲区",
            layout_id=LayoutId.fg_quadrant_cross_4box,
            insights=(
                ("代谢即表观信使", "短链脂肪酸不仅充当能量燃料，更是精确调控组蛋白乙酰化的内源开关", "表观信使"),
                ("胶质细胞枢纽作用", "星形胶质作为神经能量守门人，对微环境代谢变化敏感度高于神经元", "胶质枢纽"),
                ("干预时间窗特征", "早期 14 天内介入可获 92% 不可逆损伤预防效率，凸显早期筛查价值", "时间窗"),
                ("跨物种保守基础", "人类人源诱导多能干衍生胶质细胞复现同源通道激活，具备转化潜力", "跨物种保守"),
            ),
        ),
        # #18 -> fg_z_zigzag_route
        DemoContentSlideSpec(
            section_name="总结展望",
            eyebrow="TRANSLATION · 12",
            title="四阶转化研究路线：从生物标志物筛选到精准配方优化",
            takeaway="计划在未来 18 个月推进血浆标志物队列验证与靶向缓释微囊制剂开发",
            layout_id=LayoutId.fg_z_zigzag_route,
            insights=(
                ("生物标志物筛查", "纳入 240 例多中心样本标定外周丁酸/乙酸比值预警阈值", "240 例队列"),
                ("脑靶向递送载体", "开发穿膜肽修饰脂质微囊将脑内生物利用度提升 3.4 倍", "3.4x 递送"),
                ("联合用药协同", "探索 SCFA 缓释制剂与低剂量常规干预方案的减毒增效空间", "联合协同"),
                ("I 期安全验证", "完成大动物药代动力学 PK/PD 建模与毒理安全边缘评估", "PK/PD 建模"),
            ),
            kpis=(("脑组织递送富集倍率", "3.4 倍"), ("多中心队列标志物验证", "240 例")),
        ),
        # #19 -> fg_spine_synthesis_card
        DemoContentSlideSpec(
            section_name="总结展望",
            eyebrow="CONCLUSION · 13",
            title="全文核心闭环与方法学局限反思",
            takeaway="确立菌群短链脂肪酸调控胶质表观能量稳态的完整因果链条并规划临床桥接",
            layout_id=LayoutId.fg_spine_synthesis_card,
            insights=(
                ("底物跨膜转运", "MCT1 通道实现外周代谢底物向海马胶质微环境高效递送", "MCT1 转运"),
                ("表观开关解锁", "HDAC3 抑制直接驱动核心代谢基因 H3K9ac 开放激活", "H3K9ac 开放"),
                ("能量与突触双赢", "线粒体呼吸修复伴随谷氨酸高效清除恢复神经网络稳定", "突触稳态"),
                ("遗传学唯一证伪", "星形胶质特异敲除彻底消除挽救效应完成全链路因果证明", "因果闭环"),
            ),
            diagram_data={
                "loop": ["MCT1 底物入脑", "HDAC3 抑制", "线粒体产能重启", "突触稳态恢复"],
                "limitation": "研究局限：目前主要基于雄性青壮年啮齿类模型，后续需补齐性别差异与老龄队列长程验证。",
                "outlook": "后续方向：引入活体双光子实时代谢传感器，追踪慢性应激复发窗口的动态可逆阈值。",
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
