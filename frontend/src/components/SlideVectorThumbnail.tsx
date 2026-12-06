import React from "react";
import type { CuratedExampleItem, NatureTemplateItem } from "../data/curatedExamples";

const FONT = '"Inter", "PingFang SC", "Microsoft YaHei", sans-serif';

/**
 * Crisp, pure-white (#FFFFFF) 16:9 Nature / NPG-grade inline SVG static vector thumbnails.
 * Zero network lag, zero loading flash, zero dark-bg jarring contrast, 100% matched to content.
 */
export const ExampleVectorThumbnail: React.FC<{ item: CuratedExampleItem }> = ({ item }) => {
  const c1 = item.primaryColor;
  const c2 = item.secondaryColor;
  const ctrl = "#D1D5DB";
  const ink = "#111111";
  const sub = "#6B7280";
  const line = "#E5E7EB";

  return (
    <svg
      viewBox="0 0 320 180"
      width="100%"
      height="100%"
      style={{ display: "block", background: "#FFFFFF" }}
      aria-hidden="true"
    >
      <rect width="320" height="180" fill="#FFFFFF" />
      {/* Ultra-thin top Nature accent bar (2px segment + hairline) */}
      <rect x="20" y="14" width="24" height="2" fill={c1} />
      <line x1="44" y1="15" x2="300" y2="15" stroke={line} strokeWidth="0.75" />
      <text x="300" y="12" textAnchor="end" fontSize="5" fill="#9CA3AF" fontFamily={FONT}>
        03 / 07
      </text>

      {item.id === "quarterly_report" && (
        <>
          <text x="20" y="29" fontSize="9.5" fontWeight="700" fill={ink} fontFamily={FONT}>
            智能客服 Q4 自动解决率达 90%（+42%）
          </text>
          <text x="20" y="38.5" fontSize="5.5" fill={sub} fontFamily={FONT}>
            首次响应延迟降至 240ms，单次调用成本压降至 0.08元，连续 6 周零事故
          </text>
          <line x1="20" y1="45" x2="300" y2="45" stroke={line} strokeWidth="0.75" />

          {/* Top 3 numeric KPI anchors (frameless hairlines only) */}
          {[
            { x: 20, val: "90%", lbl: "自动解决率", col: c1 },
            { x: 114, val: "240ms", lbl: "平均首次延迟", col: "#00A087" },
            { x: 208, val: "0.08元", lbl: "单次调用成本", col: c2 },
          ].map((k, i) => (
            <g key={i}>
              <line x1={k.x} y1="53" x2={k.x + 14} y2="53" stroke={k.col} strokeWidth="1.6" />
              <text x={k.x} y="70" fontSize="15" fontWeight="700" fill={k.col} fontFamily={FONT}>
                {k.val}
              </text>
              <text x={k.x} y="78" fontSize="5.2" fill={sub} fontFamily={FONT}>
                {k.lbl}
              </text>
            </g>
          ))}

          {/* Left: Clean frameless Gantt timeline */}
          <text x="20" y="96" fontSize="5.8" fontWeight="600" fill={ink} fontFamily={FONT}>
            季度迭代甘特
          </text>
          <line x1="20" y1="100" x2="152" y2="100" stroke={ink} strokeWidth="0.75" />
          {[
            { y: 108, lbl: "路由分层", bx: 58, bw: 44, col: "#4DBBD5" },
            { y: 123, lbl: "增量索引", bx: 80, bw: 46, col: c1 },
            { y: 138, lbl: "灰度回滚", bx: 108, bw: 40, col: c2 },
          ].map((g, i) => (
            <g key={i}>
              <text x="20" y={g.y + 6.5} fontSize="5" fill={sub} fontFamily={FONT}>
                {g.lbl}
              </text>
              <line x1="56" y1={g.y + 4.5} x2="152" y2={g.y + 4.5} stroke="#F3F4F6" strokeWidth="6" strokeLinecap="round" />
              <rect x={g.bx} y={g.y + 1.5} width={g.bw} height="6" rx="3" fill={g.col} />
            </g>
          ))}

          {/* Right: Pure three-line version comparison table */}
          <text x="168" y="96" fontSize="5.8" fontWeight="600" fill={ink} fontFamily={FONT}>
            核心版本性能对比
          </text>
          <line x1="168" y1="100" x2="300" y2="100" stroke={ink} strokeWidth="0.9" />
          <text x="170" y="108" fontSize="4.8" fontWeight="600" fill={ink} fontFamily={FONT}>版本</text>
          <text x="225" y="108" fontSize="4.8" fontWeight="600" fill={ink} textAnchor="end" fontFamily={FONT}>解决率</text>
          <text x="262" y="108" fontSize="4.8" fontWeight="600" fill={ink} textAnchor="end" fontFamily={FONT}>延迟</text>
          <text x="298" y="108" fontSize="4.8" fontWeight="600" fill={ink} textAnchor="end" fontFamily={FONT}>成本</text>
          <line x1="168" y1="111.5" x2="300" y2="111.5" stroke={ink} strokeWidth="0.5" />
          {[
            { y: 121, v: "规则引擎", r: "48%", d: "800ms", c: "0.21元", hi: false },
            { y: 133, v: "RAG v1", r: "69%", d: "460ms", c: "0.12元", hi: false },
            { y: 145, v: "路由 v2", r: "90%", d: "240ms", c: "0.08元", hi: true },
          ].map((row, i) => (
            <g key={i}>
              {row.hi && <rect x="168" y={row.y - 6.5} width="132" height="10" fill="#F3F4F6" />}
              <text x="170" y={row.y} fontSize="4.8" fontWeight={row.hi ? "700" : "400"} fill={row.hi ? c1 : sub} fontFamily={FONT}>{row.v}</text>
              <text x="225" y={row.y} fontSize="4.8" fontWeight={row.hi ? "700" : "400"} fill={row.hi ? c2 : ink} textAnchor="end" fontFamily={FONT}>{row.r}</text>
              <text x="262" y={row.y} fontSize="4.8" fill={ink} textAnchor="end" fontFamily={FONT}>{row.d}</text>
              <text x="298" y={row.y} fontSize="4.8" fontWeight={row.hi ? "700" : "400"} fill={ink} textAnchor="end" fontFamily={FONT}>{row.c}</text>
            </g>
          ))}
          <line x1="168" y1="150" x2="300" y2="150" stroke={ink} strokeWidth="0.9" />
        </>
      )}

      {item.id === "business_review" && (
        <>
          <text x="20" y="29" fontSize="9.5" fontWeight="700" fill={ink} fontFamily={FONT}>
            2026 H2 30日留存升至 46.8%（+8.6pp）
          </text>
          <text x="20" y="38.5" fontSize="5.5" fill={sub} fontFamily={FONT}>
            SEO 与社区口碑贡献 64% 优质新增，首日完成导出用户留存高出 2.7 倍
          </text>
          <line x1="20" y1="45" x2="300" y2="45" stroke={line} strokeWidth="0.75" />

          {/* Left: Pure NPG grouped bar chart on white background (no enclosing gray frame!) */}
          <line x1="40" y1="62" x2="40" y2="144" stroke={ink} strokeWidth="0.8" />
          <line x1="40" y1="144" x2="196" y2="144" stroke={ink} strokeWidth="0.8" />
          {[82, 102, 123].map((gy) => (
            <line key={gy} x1="40" y1={gy} x2="196" y2={gy} stroke="#F3F4F6" strokeWidth="0.6" />
          ))}
          {[
            { gx: 52, lbl: "信息流", h1: 38, h2: 26, h3: 20 },
            { gx: 88, lbl: "合作", h1: 48, h2: 36, h3: 32 },
            { gx: 124, lbl: "SEO", h1: 58, h2: 49, h3: 52 },
            { gx: 160, lbl: "口碑", h1: 65, h2: 56, h3: 68 },
          ].map((g, i) => (
            <g key={i}>
              <rect x={g.gx} y={144 - g.h1} width="7.5" height={g.h1} fill={ctrl} />
              <rect x={g.gx + 8.5} y={144 - g.h2} width="7.5" height={g.h2} fill="#4DBBD5" />
              <rect x={g.gx + 17} y={144 - g.h3} width="7.5" height={g.h3} fill={i === 3 ? "#E64B35" : "#3C5488"} />
              <text x={g.gx + 12} y="152.5" fontSize="4.8" fill={sub} textAnchor="middle" fontFamily={FONT}>{g.lbl}</text>
            </g>
          ))}
          {/* Legend */}
          <rect x="44" y="54" width="5" height="5" fill={ctrl} />
          <text x="51" y="58.5" fontSize="4.6" fill={sub} fontFamily={FONT}>H1 基线</text>
          <rect x="80" y="54" width="5" height="5" fill="#4DBBD5" />
          <text x="87" y="58.5" fontSize="4.6" fill={sub} fontFamily={FONT}>次日留存</text>
          <rect x="118" y="54" width="5" height="5" fill="#E64B35" />
          <text x="125" y="58.5" fontSize="4.6" fill={sub} fontFamily={FONT}>30日留存 (H2)</text>

          {/* Right: 3 Attribution Insights with crisp left hairline */}
          <line x1="210" y1="56" x2="210" y2="152" stroke={line} strokeWidth="0.75" />
          <text x="220" y="72" fontSize="16" fontWeight="700" fill="#E64B35" fontFamily={FONT}>+31.6%</text>
          <text x="220" y="80" fontSize="5" fill={sub} fontFamily={FONT}>新增有效注册 18.4 万</text>
          {[
            { y: 98, n: "01", t: "首日导出驱动留存", b: "完成导出组 30日留存 2.7x" },
            { y: 120, n: "02", t: "引导缩短至 1 步", b: "首屏跳出率下降 22.4%" },
            { y: 142, n: "03", t: "获客成本优化", b: "CAC 下降 19.2%，ROI 1.84x" },
          ].map((ins, i) => (
            <g key={i}>
              <text x="220" y={ins.y} fontSize="5.2" fontWeight="700" fill={ink} fontFamily={FONT}>
                {ins.n}  {ins.t}
              </text>
              <text x="220" y={ins.y + 8} fontSize="4.7" fill={sub} fontFamily={FONT}>
                {ins.b}
              </text>
            </g>
          ))}
        </>
      )}

      {item.id === "tech_architecture" && (
        <>
          <text x="20" y="29" fontSize="9.5" fontWeight="700" fill={ink} fontFamily={FONT}>
            无状态分层渲染架构：P99 延迟下降 84.7%
          </text>
          <text x="20" y="38.5" fontSize="5.5" fill={sub} fontFamily={FONT}>
            解析与渲染彻底解耦，纯内存流式编译零落盘，单机吞吐达 135 QPS
          </text>
          <line x1="20" y1="45" x2="300" y2="45" stroke={line} strokeWidth="0.75" />

          {/* Clean frameless horizontal architecture flow (thin 0.75pt strokes, no thick arrows) */}
          {[
            { x: 20, w: 58, tag: "01", t: "接入校验", s: "SHA-256 去重", col: "#111111" },
            { x: 94, w: 58, tag: "02", t: "文档解析", s: "AST / 表格提取", col: "#3C5488" },
            { x: 168, w: 58, tag: "03", t: "增量渲染", s: "按页并发重绘", col: "#00A087" },
            { x: 242, w: 58, tag: "04", t: "内存编译", s: "零落盘流输出", col: "#E64B35" },
          ].map((nd, i) => (
            <g key={i}>
              <rect x={nd.x} y="56" width={nd.w} height="34" rx="3" fill="#FFFFFF" stroke={line} strokeWidth="0.85" />
              <rect x={nd.x} y="56" width={nd.w} height="2.2" fill={nd.col} />
              <text x={nd.x + 7} y="67" fontSize="4.6" fontWeight="700" fill={nd.col} fontFamily={FONT}>{nd.tag}</text>
              <text x={nd.x + 7} y="76" fontSize="6" fontWeight="700" fill={ink} fontFamily={FONT}>{nd.t}</text>
              <text x={nd.x + 7} y="84" fontSize="4.5" fill={sub} fontFamily={FONT}>{nd.s}</text>
              {i < 3 && (
                <g>
                  <line x1={nd.x + nd.w + 2} y1="73" x2={nd.x + nd.w + 13} y2="73" stroke="#9CA3AF" strokeWidth="0.85" />
                  <polygon points={`${nd.x + nd.w + 14},73 ${nd.x + nd.w + 11},71 ${nd.x + nd.w + 11},75`} fill="#9CA3AF" />
                </g>
              )}
            </g>
          ))}

          {/* Full-width minimalist benchmark three-line table */}
          <line x1="20" y1="106" x2="300" y2="106" stroke={ink} strokeWidth="0.95" />
          <text x="24" y="114.5" fontSize="5" fontWeight="700" fill={ink} fontFamily={FONT}>压测指标</text>
          <text x="128" y="114.5" fontSize="5" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>单机 v1</text>
          <text x="184" y="114.5" fontSize="5" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>缓存 v2</text>
          <text x="240" y="114.5" fontSize="5" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>隔离 v3</text>
          <text x="296" y="114.5" fontSize="5" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>收益</text>
          <line x1="20" y1="118" x2="300" y2="118" stroke={ink} strokeWidth="0.5" />
          {[
            { y: 127.5, m: "P99 响应耗时", a: "4850ms", b: "1620ms", c: "740ms", d: "-84.7%" },
            { y: 139.5, m: "单机最大 QPS", a: "18", b: "62", c: "135", d: "+6.5x" },
            { y: 151.5, m: "内存峰值占用", a: "3.6GB", b: "1.8GB", c: "1.1GB", d: "-69.4%" },
          ].map((r, i) => (
            <g key={i}>
              <text x="24" y={r.y} fontSize="4.9" fill={ink} fontFamily={FONT}>{r.m}</text>
              <text x="128" y={r.y} fontSize="4.9" fill={sub} textAnchor="end" fontFamily={FONT}>{r.a}</text>
              <text x="184" y={r.y} fontSize="4.9" fill={sub} textAnchor="end" fontFamily={FONT}>{r.b}</text>
              <text x="240" y={r.y} fontSize="4.9" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>{r.c}</text>
              <text x="296" y={r.y} fontSize="4.9" fontWeight="700" fill="#00A087" textAnchor="end" fontFamily={FONT}>{r.d}</text>
            </g>
          ))}
          <line x1="20" y1="157" x2="300" y2="157" stroke={ink} strokeWidth="0.95" />
        </>
      )}

      {item.id === "lab_meeting" && (
        <>
          <text x="20" y="29" fontSize="9.5" fontWeight="700" fill={ink} fontFamily={FONT}>
            双功能配体 L2 催化产率达 94.5%（FE 99.1%）
          </text>
          <text x="20" y="38.5" fontSize="5.5" fill={sub} fontFamily={FONT}>
            -0.78 V vs. RHE 条件下连续电解 24h 保持率 96.3%，能垒降至 0.68 eV
          </text>
          <line x1="20" y1="45" x2="300" y2="45" stroke={line} strokeWidth="0.75" />

          {/* Bar + scatter error bars + CLD letters (a, b, c, d) */}
          <line x1="42" y1="58" x2="42" y2="144" stroke={ink} strokeWidth="0.8" />
          <line x1="42" y1="144" x2="188" y2="144" stroke={ink} strokeWidth="0.8" />
          {[
            { x: 56, h: 10, col: ctrl, lbl: "Blank", cld: "d" },
            { x: 88, h: 48, col: "#4DBBD5", lbl: "L1", cld: "c" },
            { x: 120, h: 62, col: "#3C5488", lbl: "L2", cld: "b" },
            { x: 152, h: 74, col: "#00A087", lbl: "L2 Opt.", cld: "a" },
          ].map((b, i) => (
            <g key={i}>
              <rect x={b.x} y={144 - b.h} width="20" height={b.h} fill={b.col} />
              <line x1={b.x + 10} y1={144 - b.h - 4} x2={b.x + 10} y2={144 - b.h + 3} stroke={ink} strokeWidth="0.7" />
              <line x1={b.x + 7} y1={144 - b.h - 4} x2={b.x + 13} y2={144 - b.h - 4} stroke={ink} strokeWidth="0.7" />
              <circle cx={b.x + 7} cy={144 - b.h + 2} r="1.2" fill="#FFFFFF" stroke={ink} strokeWidth="0.5" />
              <circle cx={b.x + 13} cy={144 - b.h - 1} r="1.2" fill="#FFFFFF" stroke={ink} strokeWidth="0.5" />
              <text x={b.x + 10} y={144 - b.h - 7} fontSize="5" fontWeight="600" fill={ink} textAnchor="middle" fontFamily={FONT}>{b.cld}</text>
              <text x={b.x + 10} y="152.5" fontSize="4.8" fill={sub} textAnchor="middle" fontFamily={FONT}>{b.lbl}</text>
            </g>
          ))}
          <text x="27" y="102" fontSize="4.8" fill={sub} textAnchor="middle" transform="rotate(-90 27 102)" fontFamily={FONT}>Yield (%)</text>

          {/* Right: 24h kinetics line + takeaway */}
          <text x="206" y="64" fontSize="5.5" fontWeight="600" fill={ink} fontFamily={FONT}>24h 恒电位稳定性</text>
          <line x1="206" y1="69" x2="206" y2="112" stroke={ink} strokeWidth="0.7" />
          <line x1="206" y1="112" x2="298" y2="112" stroke={ink} strokeWidth="0.7" />
          <polyline points="208,76 228,77 248,77.5 268,78.5 294,79.5" fill="none" stroke="#00A087" strokeWidth="1.5" />
          <polyline points="208,82 228,87 248,93 268,99 294,104" fill="none" stroke={ctrl} strokeWidth="1.2" strokeDasharray="2 1.5" />
          <text x="206" y="128" fontSize="13" fontWeight="700" fill="#00A087" fontFamily={FONT}>99.1%</text>
          <text x="252" y="128" fontSize="5" fill={sub} fontFamily={FONT}>选择性 (p&lt;0.001)</text>
          <text x="206" y="140" fontSize="4.8" fill={sub} fontFamily={FONT}>下周：补充 ¹³CO₂ 标记 GC-MS 与</text>
          <text x="206" y="148" fontSize="4.8" fill={sub} fontFamily={FONT}>4 cm² 流动池放大稳定性验证</text>
        </>
      )}

      {item.id === "thesis_defense" && (
        <>
          <text x="20" y="29" fontSize="9.5" fontWeight="700" fill={ink} fontFamily={FONT}>
            稀疏跨模态门控使准确率达 94.6%
          </text>
          <text x="20" y="38.5" fontSize="5.5" fill={sub} fontFamily={FONT}>
            32K 长序列显存压缩 48.2%，3 中心 1,840 例外部验证队列敏感度 93.4%
          </text>
          <line x1="20" y1="45" x2="300" y2="45" stroke={line} strokeWidth="0.75" />

          {/* Clean academic three-line ablation table */}
          <text x="20" y="57" fontSize="5.4" fontWeight="700" fill={ink} fontFamily={FONT}>
            Table 1  消融实验与外部队列定量对比
          </text>
          <line x1="20" y1="62" x2="300" y2="62" stroke={ink} strokeWidth="1" />
          <text x="24" y="70.5" fontSize="4.9" fontWeight="700" fill={ink} fontFamily={FONT}>模型配置</text>
          <text x="148" y="70.5" fontSize="4.9" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>Accuracy</text>
          <text x="198" y="70.5" fontSize="4.9" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>F1-Score</text>
          <text x="248" y="70.5" fontSize="4.9" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>AUROC</text>
          <text x="296" y="70.5" fontSize="4.9" fontWeight="700" fill={ink} textAnchor="end" fontFamily={FONT}>显存峰值</text>
          <line x1="20" y1="74" x2="300" y2="74" stroke={ink} strokeWidth="0.5" />
          {[
            { y: 83.5, m: "Dense Baseline", a: "81.2%", f: "79.5", u: "0.864", v: "22.8 GB", hi: false },
            { y: 94.5, m: "+ 稀疏门控", a: "86.8%", f: "85.1", u: "0.908", v: "14.2 GB", hi: false },
            { y: 105.5, m: "+ 跨模态对齐", a: "90.4%", f: "88.9", u: "0.935", v: "13.4 GB", hi: false },
            { y: 116.5, m: "Ours (Full)", a: "94.6%", f: "92.8", u: "0.962", v: "11.8 GB", hi: true },
          ].map((r, i) => (
            <g key={i}>
              {r.hi && <rect x="20" y={r.y - 6.5} width="280" height="9.5" fill="#F3F4F6" />}
              <text x="24" y={r.y} fontSize="4.9" fontWeight={r.hi ? "700" : "400"} fill={r.hi ? c1 : ink} fontFamily={FONT}>{r.m}</text>
              <text x="148" y={r.y} fontSize="4.9" fontWeight={r.hi ? "700" : "400"} fill={r.hi ? "#E64B35" : sub} textAnchor="end" fontFamily={FONT}>{r.a}</text>
              <text x="198" y={r.y} fontSize="4.9" fontWeight={r.hi ? "700" : "400"} fill={ink} textAnchor="end" fontFamily={FONT}>{r.f}</text>
              <text x="248" y={r.y} fontSize="4.9" fontWeight={r.hi ? "700" : "400"} fill={r.hi ? c2 : ink} textAnchor="end" fontFamily={FONT}>{r.u}</text>
              <text x="296" y={r.y} fontSize="4.9" fill={ink} textAnchor="end" fontFamily={FONT}>{r.v}</text>
            </g>
          ))}
          <line x1="20" y1="122" x2="300" y2="122" stroke={ink} strokeWidth="1" />

          {/* Bottom 3 clean frameless conclusions */}
          {[
            { x: 20, n: "01", t: "稀疏门控筛选", b: "仅 Top-15% 高价值 token 交互" },
            { x: 118, n: "02", t: "单卡临床部署", b: "推理延迟降低 56.8% (<500ms)" },
            { x: 216, n: "03", t: "外部多中心验证", b: "3 中心 1,840 例敏感度 93.4%" },
          ].map((c, i) => (
            <g key={i}>
              <rect x={c.x} y="133" width="12" height="1.5" fill={i === 0 ? c1 : i === 1 ? c2 : "#E64B35"} />
              <text x={c.x} y="143" fontSize="5.2" fontWeight="700" fill={ink} fontFamily={FONT}>{c.n}  {c.t}</text>
              <text x={c.x} y="151" fontSize="4.6" fill={sub} fontFamily={FONT}>{c.b}</text>
            </g>
          ))}
        </>
      )}

      {item.id === "literature_reading" && (
        <>
          <text x="20" y="29" fontSize="9.5" fontWeight="700" fill={ink} fontFamily={FONT}>
            联合干预逆转 CD8⁺ T 细胞耗竭表型（+128%）
          </text>
          <text x="20" y="38.5" fontSize="5.5" fill={sub} fontFamily={FONT}>
            Nat. Med. (2025) 多面板 2×2 组合图自动切分 · 原图数据交叉印证
          </text>
          <line x1="20" y1="45" x2="300" y2="45" stroke={line} strokeWidth="0.75" />

          {/* Left: Clean 2x2 white-background multi-panel split diagram (NO black-bg cards!) */}
          {[
            { x: 20, y: 54, tag: "a", title: "浸润比例" },
            { x: 112, y: 54, tag: "b", title: "效应分布" },
            { x: 20, y: 108, tag: "c", title: "生存曲线" },
            { x: 112, y: 108, tag: "d", title: "相关矩阵" },
          ].map((pan, pi) => (
            <g key={pi}>
              <rect x={pan.x} y={pan.y} width="84" height="47" rx="2" fill="#FFFFFF" stroke={line} strokeWidth="0.75" />
              <text x={pan.x + 5} y={pan.y + 8.5} fontSize="5.5" fontWeight="700" fill={ink} fontFamily={FONT}>{pan.tag}</text>
              <text x={pan.x + 12} y={pan.y + 8.5} fontSize="4.4" fill={sub} fontFamily={FONT}>{pan.title}</text>
              {pi === 0 && (
                <g>
                  <line x1={pan.x + 12} y1={pan.y + 39} x2={pan.x + 76} y2={pan.y + 39} stroke={ink} strokeWidth="0.6" />
                  <rect x={pan.x + 17} y={pan.y + 29} width="10" height="10" fill={ctrl} />
                  <rect x={pan.x + 31} y={pan.y + 23} width="10" height="16" fill="#4DBBD5" />
                  <rect x={pan.x + 45} y={pan.y + 18} width="10" height="21" fill="#3C5488" />
                  <rect x={pan.x + 59} y={pan.y + 13} width="10" height="26" fill="#00A087" />
                </g>
              )}
              {pi === 1 && (
                <g>
                  <line x1={pan.x + 12} y1={pan.y + 39} x2={pan.x + 76} y2={pan.y + 39} stroke={ink} strokeWidth="0.6" />
                  <ellipse cx={pan.x + 28} cy={pan.y + 29} rx="5" ry="7" fill={ctrl} opacity="0.7" />
                  <ellipse cx={pan.x + 46} cy={pan.y + 24} rx="5.5" ry="9" fill="#4DBBD5" opacity="0.75" />
                  <ellipse cx={pan.x + 64} cy={pan.y + 19} rx="5.5" ry="8" fill="#E64B35" opacity="0.8" />
                </g>
              )}
              {pi === 2 && (
                <g>
                  <line x1={pan.x + 12} y1={pan.y + 14} x2={pan.x + 12} y2={pan.y + 39} stroke={ink} strokeWidth="0.6" />
                  <line x1={pan.x + 12} y1={pan.y + 39} x2={pan.x + 76} y2={pan.y + 39} stroke={ink} strokeWidth="0.6" />
                  <polyline points={`${pan.x + 12},${pan.y + 16} ${pan.x + 36},${pan.y + 16} ${pan.x + 36},${pan.y + 19} ${pan.x + 74},${pan.y + 21}`} fill="none" stroke="#00A087" strokeWidth="1.2" />
                  <polyline points={`${pan.x + 12},${pan.y + 16} ${pan.x + 28},${pan.y + 22} ${pan.x + 46},${pan.y + 30} ${pan.x + 74},${pan.y + 36}`} fill="none" stroke="#E64B35" strokeWidth="1" strokeDasharray="2 1" />
                </g>
              )}
              {pi === 3 && (
                <g>
                  {[0, 1, 2, 3].map((r) =>
                    [0, 1, 2, 3].map((c) => {
                      const cols = ["#E64B35", "#F39B7F", "#4DBBD5", "#3C5488"];
                      const col = r === c ? "#3C5488" : cols[(r + c) % 4];
                      return (
                        <rect
                          key={`${r}_${c}`}
                          x={pan.x + 24 + c * 11}
                          y={pan.y + 13 + r * 6.5}
                          width="9.5"
                          height="5.3"
                          fill={col}
                          opacity={r === c ? 0.92 : 0.35 + ((r * c) % 3) * 0.2}
                        />
                      );
                    }),
                  )}
                </g>
              )}
            </g>
          ))}

          {/* Right: Structured findings */}
          <line x1="208" y1="54" x2="208" y2="155" stroke={line} strokeWidth="0.75" />
          <text x="218" y="68" fontSize="14" fontWeight="700" fill="#00A087" fontFamily={FONT}>+128%</text>
          <text x="218" y="76" fontSize="4.8" fill={sub} fontFamily={FONT}>CD8⁺ T 细胞浸润 (n=12)</text>
          {[
            { y: 95, t: "Fig. 1a-b 效应重编程", b: "GZMB / IFN-γ 同步显著上调" },
            { y: 117, t: "Fig. 1c 中位生存期", b: "联合组 78 天 vs 对照 28 天" },
            { y: 139, t: "Fig. 1d 预测标志物", b: "CXCL9⁺ 亚群跨队列复现" },
          ].map((f, i) => (
            <g key={i}>
              <text x="218" y={f.y} fontSize="5" fontWeight="700" fill={ink} fontFamily={FONT}>{f.t}</text>
              <text x="218" y={f.y + 8} fontSize="4.6" fill={sub} fontFamily={FONT}>{f.b}</text>
            </g>
          ))}
        </>
      )}

      {/* Clean minimalist footer hairline */}
      <line x1="20" y1="166" x2="300" y2="166" stroke={line} strokeWidth="0.6" />
      <text x="20" y="173" fontSize="4.3" fill="#9CA3AF" fontFamily={FONT}>{item.deckTitle}</text>
      <text x="300" y="173" fontSize="4.3" fill="#9CA3AF" textAnchor="end" fontFamily={FONT}>{item.affiliation}</text>
    </svg>
  );
};

/**
 * Pure-white (#FFFFFF) 16:9 static vector thumbnail for each of the 10 Nature templates.
 * Instant open, dynamically reflects active palette when user toggles sync mode.
 */
export const TemplateVectorThumbnail: React.FC<{
  tpl: NatureTemplateItem;
  overridePrimary?: string;
  overrideSecondary?: string;
}> = ({ tpl, overridePrimary, overrideSecondary }) => {
  const c1 = overridePrimary || tpl.primary;
  const c2 = overrideSecondary || tpl.secondary;
  const c3 = overridePrimary ? "#D1D5DB" : tpl.tertiary;
  const ink = "#111111";
  const line = "#E5E7EB";
  const muted = "#9CA3AF";
  const v = tpl.thumbVariant;

  return (
    <svg viewBox="0 0 240 135" width="100%" height="100%" style={{ display: "block", background: "#FFFFFF" }} aria-hidden="true">
      <rect width="240" height="135" fill="#FFFFFF" />

      {v === "nature_mono" && (
        <>
          <line x1="18" y1="18" x2="54" y2="18" stroke={c1} strokeWidth="2.5" />
          <line x1="54" y1="18" x2="222" y2="18" stroke={line} strokeWidth="0.7" />
          <text x="18" y="54" fontSize="11" fontWeight="700" fill={ink} fontFamily={FONT}>Nature Minimal</text>
          <text x="18" y="66" fontSize="5.5" fill="#6B7280" fontFamily={FONT}>纯白无框 · 0.75pt 极细标尺</text>
          <line x1="18" y1="80" x2="128" y2="80" stroke={line} strokeWidth="0.7" />
          <line x1="18" y1="112" x2="222" y2="112" stroke={ink} strokeWidth="0.7" />
          {/* Tiny right sparkline */}
          <line x1="146" y1="98" x2="218" y2="98" stroke={ink} strokeWidth="0.6" />
          <rect x="154" y="82" width="10" height="16" fill="#E5E7EB" />
          <rect x="170" y="72" width="10" height="26" fill="#9CA3AF" />
          <rect x="186" y="62" width="10" height="36" fill={c1} />
          <rect x="202" y="52" width="10" height="46" fill={c2} />
        </>
      )}

      {v === "npg_data" && (
        <>
          <rect x="16" y="13" width="20" height="1.8" fill={c1} />
          <line x1="36" y1="14" x2="224" y2="14" stroke={line} strokeWidth="0.7" />
          <rect x="16" y="21" width="96" height="5" rx="1" fill={ink} />
          <rect x="16" y="29" width="68" height="2.8" rx="1" fill={muted} />
          <line x1="24" y1="45" x2="24" y2="108" stroke={ink} strokeWidth="0.7" />
          <line x1="24" y1="108" x2="142" y2="108" stroke={ink} strokeWidth="0.7" />
          {[36, 62, 88, 114].map((x, i) => (
            <g key={i}>
              <rect x={x} y={108 - 20 - i * 8} width="6.5" height={20 + i * 8} fill="#D1D5DB" />
              <rect x={x + 8} y={108 - 28 - i * 9} width="6.5" height={28 + i * 9} fill={i === 3 ? c1 : i === 2 ? c2 : c3} />
            </g>
          ))}
          <line x1="156" y1="46" x2="156" y2="112" stroke={line} strokeWidth="0.7" />
          <text x="166" y="64" fontSize="14" fontWeight="700" fill={c1} fontFamily={FONT}>94.6%</text>
          <rect x="166" y="72" width="48" height="3" rx="1" fill={muted} />
          <rect x="166" y="84" width="52" height="2.6" rx="1" fill={line} />
          <rect x="166" y="92" width="44" height="2.6" rx="1" fill={line} />
          <rect x="166" y="100" width="49" height="2.6" rx="1" fill={line} />
        </>
      )}

      {v === "deep_navy" && (
        <>
          <line x1="16" y1="15" x2="224" y2="15" stroke={line} strokeWidth="0.7" />
          {[16, 62, 108, 154].map((x, i) => (
            <rect key={i} x={x} y="14" width="32" height="2" fill={i === 1 ? c1 : "transparent"} />
          ))}
          <rect x="16" y="25" width="82" height="5" rx="1" fill={c1} />
          <line x1="16" y1="36" x2="224" y2="36" stroke={line} strokeWidth="0.6" />
          <polyline points="22,98 52,88 82,82 112,64 142,50" fill="none" stroke={c1} strokeWidth="1.6" />
          <polyline points="22,102 52,98 82,95 112,89 142,84" fill="none" stroke={c2} strokeWidth="1.2" strokeDasharray="3 2" />
          <line x1="20" y1="108" x2="146" y2="108" stroke={ink} strokeWidth="0.6" />
          <rect x="162" y="50" width="2" height="16" fill={c1} />
          <rect x="169" y="51" width="46" height="3.2" fill={ink} />
          <rect x="169" y="58" width="38" height="2.4" fill={muted} />
          <rect x="162" y="78" width="2" height="16" fill={c2} />
          <rect x="169" y="79" width="44" height="3.2" fill={ink} />
          <rect x="169" y="86" width="36" height="2.4" fill={muted} />
        </>
      )}

      {v === "emerald_teal" && (
        <>
          <circle cx="20" cy="14" r="2.2" fill={c1} />
          <line x1="28" y1="14" x2="224" y2="14" stroke={line} strokeWidth="0.7" />
          <rect x="16" y="24" width="90" height="4.8" rx="1" fill={ink} />
          <line x1="16" y1="35" x2="224" y2="35" stroke={line} strokeWidth="0.6" />
          {[0, 1, 2].map((i) => (
            <g key={i}>
              <line x1={16 + i * 71} y1="48" x2={34 + i * 71} y2="48" stroke={i === 0 ? c1 : i === 1 ? c2 : c3} strokeWidth="1.8" />
              <ellipse cx={48 + i * 71} cy="78" rx="11" ry={14 + i * 3} fill={i === 0 ? c1 : i === 1 ? c2 : c3} opacity="0.24" />
              <line x1={38 + i * 71} y1="78" x2={58 + i * 71} y2="78" stroke={i === 0 ? c1 : i === 1 ? c2 : c3} strokeWidth="1.4" />
              <rect x={24 + i * 71} y="104" width="46" height="2.8" fill={muted} />
            </g>
          ))}
        </>
      )}

      {v === "warm_slate" && (
        <>
          <rect x="16" y="16" width="3" height="18" fill={c2} />
          <rect x="25" y="18" width="76" height="5" rx="1" fill={c1} />
          <rect x="25" y="27" width="54" height="2.6" rx="1" fill={muted} />
          <line x1="16" y1="42" x2="224" y2="42" stroke={line} strokeWidth="0.7" />
          <rect x="16" y="54" width="96" height="56" rx="3" fill="#FFFFFF" stroke={line} strokeWidth="0.75" />
          <rect x="128" y="54" width="96" height="56" rx="3" fill="#FFFFFF" stroke={line} strokeWidth="0.75" />
          <line x1="26" y1="68" x2="48" y2="68" stroke={c1} strokeWidth="1.5" />
          <rect x="26" y="76" width="68" height="3" fill={muted} />
          <rect x="26" y="84" width="56" height="2.5" fill={line} />
          <rect x="26" y="91" width="62" height="2.5" fill={line} />
          <line x1="138" y1="68" x2="160" y2="68" stroke={c2} strokeWidth="1.5" />
          <rect x="138" y="76" width="66" height="3" fill={muted} />
          <rect x="138" y="84" width="58" height="2.5" fill={line} />
          <rect x="138" y="91" width="50" height="2.5" fill={line} />
        </>
      )}

      {v === "project_brief" && (
        <>
          <rect x="16" y="14" width="28" height="2" fill={c1} />
          <line x1="44" y1="15" x2="224" y2="15" stroke={line} strokeWidth="0.7" />
          {[
            { x: 16, v: "90%", col: c1 },
            { x: 88, v: "240ms", col: c2 },
            { x: 160, v: "+42%", col: c3 },
          ].map((k, i) => (
            <g key={i}>
              <text x={k.x} y="44" fontSize="13" fontWeight="700" fill={k.col} fontFamily={FONT}>{k.v}</text>
              <rect x={k.x} y="49" width="38" height="2.4" fill={muted} />
            </g>
          ))}
          <line x1="16" y1="62" x2="224" y2="62" stroke={line} strokeWidth="0.7" />
          {[74, 90, 106].map((y, i) => (
            <g key={i}>
              <rect x="16" y={y} width="32" height="3.2" fill={muted} />
              <rect x="58" y={y - 1.5} width="166" height="6" rx="3" fill="#F3F4F6" />
              <rect x={62 + i * 38} y={y - 1.5} width={64 - i * 6} height="6" rx="3" fill={i === 2 ? c2 : c1} />
            </g>
          ))}
        </>
      )}

      {v === "tech_paper" && (
        <>
          <line x1="54" y1="12" x2="54" y2="122" stroke={line} strokeWidth="0.75" />
          {[26, 40, 54, 68].map((y, i) => (
            <rect key={i} x="14" y={y} width="30" height="3" rx="1" fill={i === 1 ? c1 : line} />
          ))}
          <rect x="68" y="20" width="84" height="5" rx="1" fill={ink} />
          {[68, 122, 176].map((x, i) => (
            <g key={i}>
              <rect x={x} y="42" width="44" height="26" rx="2.5" fill="#FFFFFF" stroke={i === 1 ? c1 : line} strokeWidth="0.8" />
              <rect x={x} y="42" width="44" height="2" fill={i === 1 ? c2 : c1} />
              <rect x={x + 7} y="52" width="26" height="3" fill={muted} />
              {i < 2 && <line x1={x + 45} y1="55" x2={x + 53} y2="55" stroke={muted} strokeWidth="0.75" />}
            </g>
          ))}
          <line x1="68" y1="84" x2="220" y2="84" stroke={ink} strokeWidth="0.8" />
          <line x1="68" y1="93" x2="220" y2="93" stroke={ink} strokeWidth="0.4" />
          <rect x="68" y="99" width="152" height="2.4" fill={line} />
          <rect x="68" y="106" width="152" height="2.4" fill={line} />
          <line x1="68" y1="114" x2="220" y2="114" stroke={ink} strokeWidth="0.8" />
        </>
      )}

      {v === "thesis_classic" && (
        <>
          <rect x="18" y="16" width="204" height="84" rx="2" fill="#FFFFFF" stroke={line} strokeWidth="0.75" />
          <line x1="88" y1="42" x2="152" y2="42" stroke={c1} strokeWidth="1.8" />
          <rect x="52" y="52" width="136" height="6.5" rx="1" fill={c1} />
          <rect x="76" y="64" width="88" height="3.2" rx="1" fill={muted} />
          <line x1="98" y1="76" x2="142" y2="76" stroke={c2} strokeWidth="1" />
          {[32, 82, 132, 182].map((x, i) => (
            <rect key={i} x={x} y="110" width="28" height="2.8" rx="1" fill={muted} />
          ))}
          <line x1="18" y1="104" x2="222" y2="104" stroke={c1} strokeWidth="1.2" />
        </>
      )}

      {v === "lit_multipanel" && (
        <>
          <rect x="16" y="14" width="76" height="4.8" rx="1" fill={ink} />
          <line x1="16" y1="24" x2="224" y2="24" stroke={line} strokeWidth="0.6" />
          {[
            { x: 16, y: 32, l: "a", col: c1 },
            { x: 90, y: 32, l: "b", col: c2 },
            { x: 16, y: 74, l: "c", col: c3 },
            { x: 90, y: 74, l: "d", col: c1 },
          ].map((p) => (
            <g key={p.l}>
              <rect x={p.x} y={p.y} width="68" height="36" rx="1.5" fill="#FFFFFF" stroke={line} strokeWidth="0.75" />
              <text x={p.x + 4} y={p.y + 8} fontSize="5" fontWeight="700" fill={ink} fontFamily={FONT}>{p.l}</text>
              <line x1={p.x + 12} y1={p.y + 28} x2={p.x + 56} y2={p.y + 14} stroke={p.col} strokeWidth="1.2" />
            </g>
          ))}
          <line x1="168" y1="32" x2="168" y2="110" stroke={line} strokeWidth="0.7" />
          {[42, 62, 82, 102].map((y, i) => (
            <g key={i}>
              <rect x="176" y={y} width="38" height="3" fill={i === 0 ? c1 : ink} />
              <rect x="176" y={y + 6} width="44" height="2.2" fill={muted} />
            </g>
          ))}
        </>
      )}

      {v === "three_line_focus" && (
        <>
          <rect x="16" y="16" width="86" height="5" rx="1" fill={ink} />
          <rect x="16" y="25" width="120" height="2.6" rx="1" fill={muted} />
          <line x1="16" y1="40" x2="224" y2="40" stroke={ink} strokeWidth="1.2" />
          <rect x="20" y="45" width="34" height="3" fill={ink} />
          <rect x="88" y="45" width="24" height="3" fill={ink} />
          <rect x="142" y="45" width="24" height="3" fill={ink} />
          <rect x="196" y="45" width="24" height="3" fill={ink} />
          <line x1="16" y1="53" x2="224" y2="53" stroke={ink} strokeWidth="0.55" />
          {[63, 75, 87, 99].map((y, i) => (
            <g key={i}>
              {i === 3 && <rect x="16" y={y - 5.5} width="208" height="11" fill="#F3F4F6" />}
              <rect x="20" y={y - 1.5} width="42" height="2.6" fill={i === 3 ? c1 : muted} />
              <rect x="92" y={y - 1.5} width="18" height="2.6" fill={i === 3 ? c2 : line} />
              <rect x="146" y={y - 1.5} width="18" height="2.6" fill={i === 3 ? c3 : line} />
              <rect x="198" y={y - 1.5} width="20" height="2.6" fill={i === 3 ? c1 : line} />
            </g>
          ))}
          <line x1="16" y1="108" x2="224" y2="108" stroke={ink} strokeWidth="1.2" />
        </>
      )}

      {/* Subtle page footer hairline */}
      <line x1="16" y1="124" x2="224" y2="124" stroke="#F3F4F6" strokeWidth="0.6" />
      <text x="16" y="130" fontSize="3.8" fill="#D1D5DB" fontFamily={FONT}>PURE WHITE · 16:9</text>
    </svg>
  );
};
