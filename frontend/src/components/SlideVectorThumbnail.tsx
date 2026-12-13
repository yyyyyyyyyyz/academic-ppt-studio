import React from "react";
import type { CuratedExampleItem, NatureTemplateItem } from "../data/curatedExamples";

const FONT = '"Inter", "Noto Sans SC", sans-serif';

/**
 * Crisp, pure-white (#FFFFFF) 16:9 Nature / NPG-grade inline SVG static vector thumbnails.
 * Zero network lag, zero loading flash, zero dark-bg jarring contrast, 100% matched to content.
 */
export const ExampleVectorThumbnail: React.FC<{
  item: CuratedExampleItem;
  overridePrimary?: string;
  overrideSecondary?: string;
}> = ({ item, overridePrimary, overrideSecondary }) => {
  const c1 = overridePrimary || item.primaryColor;
  const c2 = overrideSecondary || item.secondaryColor;
  const ctrl = "#D1D5DB";
  const ink = "#111111";
  const sub = "#4A4A46";
  const line = "#E5E7EB";
  const totalStr = String(item.pageCount || 12).padStart(2, "0");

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
      <text x="300" y="12" textAnchor="end" fontSize="5" fill="#85857F" fontFamily={FONT}>
        03 / {totalStr}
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
              <rect x={g.gx + 8.5} y={144 - g.h2} width="7.5" height={g.h2} fill={c1 === "#0F0F0F" ? "#4DBBD5" : c1} />
              <rect x={g.gx + 17} y={144 - g.h3} width="7.5" height={g.h3} fill={c2} />
              <text x={g.gx + 12} y="152.5" fontSize="4.8" fill={sub} textAnchor="middle" fontFamily={FONT}>{g.lbl}</text>
            </g>
          ))}
          {/* Legend — strictly 1:1 matched with bar series colors */}
          <rect x="44" y="54" width="5" height="5" fill={ctrl} />
          <text x="51" y="58.5" fontSize="4.6" fill={sub} fontFamily={FONT}>H1 基线</text>
          <rect x="80" y="54" width="5" height="5" fill={c1 === "#0F0F0F" ? "#4DBBD5" : c1} />
          <text x="87" y="58.5" fontSize="4.6" fill={sub} fontFamily={FONT}>次日留存</text>
          <rect x="118" y="54" width="5" height="5" fill={c2} />
          <text x="125" y="58.5" fontSize="4.6" fill={sub} fontFamily={FONT}>30日留存 (H2)</text>

          {/* Right: 3 Attribution Insights with crisp left hairline */}
          <line x1="210" y1="56" x2="210" y2="152" stroke={line} strokeWidth="0.75" />
          <text x="220" y="72" fontSize="16" fontWeight="700" fill={c2} fontFamily={FONT}>+31.6%</text>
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

      {/* 01 Classic: 典藏蓝 · 白框底栏 */}
      {v === "classic_editorial" && (
        <>
          <rect x="0" y="0" width="240" height="106" fill="#FFFFFF" />
          <rect x="8" y="6" width="224" height="94" rx="2" fill="#FFFFFF" stroke="#D6DCE3" strokeWidth="0.8" />
          <rect x="16" y="13" width="12" height="1.2" fill={c1} />
          <rect x="16" y="16" width="12" height="1.2" fill={c1} />
          <circle cx="176" cy="15" r="4.2" fill="none" stroke={c1} strokeWidth="0.8" />
          <rect x="184" y="13" width="36" height="2.6" fill={c1} />
          <rect x="86" y="29" width="68" height="2.6" fill={c2} />
          <rect x="48" y="39" width="144" height="7" fill={c1} />
          <line x1="82" y1="54" x2="158" y2="54" stroke={c2} strokeWidth="0.9" />
          <rect x="70" y="61" width="100" height="2.8" fill={muted} />
          <rect x="0" y="106" width="240" height="2.5" fill={c2} />
          <rect x="0" y="108.5" width="240" height="26.5" fill={c1} />
          {[32, 92, 152].map((x, i) => (
            <g key={i}>
              <rect x={x} y="120" width="44" height="3" fill="rgba(255,255,255,0.88)" />
              {i > 0 && <line x1={x - 10} y1="116" x2={x - 10} y2="127" stroke="rgba(255,255,255,0.35)" strokeWidth="0.6" />}
            </g>
          ))}
        </>
      )}

      {/* 02 Classic: 菱徽极简白 · 菱形双徽 + 圆角白卡 + 居中菱节 */}
      {v === "classic_modular" && (
        <>
          <rect x="0" y="92" width="240" height="43" fill={c1} />
          <rect x="0" y="92" width="240" height="2" fill={c2} />
          <rect x="0" y="-6" width="240" height="101" rx="8" fill="#FFFFFF" stroke={line} strokeWidth="0.7" />
          {/* Dual-diamond emblem + top-right crest matching actual cover */}
          <polygon points="15,10 18.5,13.5 15,17 11.5,13.5" fill={c1} />
          <polygon points="21,11 23.8,13.5 21,16 18.2,13.5" fill="#FFFFFF" stroke={c2} strokeWidth="0.8" />
          <circle cx="176" cy="14" r="4.2" fill="none" stroke={c1} strokeWidth="0.8" />
          <rect x="184" y="12" width="36" height="2.6" fill={c1} />
          <rect x="88" y="31" width="64" height="2.6" fill={c2} />
          <rect x="50" y="42" width="140" height="7" fill={c1} />
          <rect x="74" y="56" width="92" height="2.8" fill={muted} />
          <line x1="66" y1="69" x2="115" y2="69" stroke={c3} strokeWidth="0.8" />
          <polygon points="120,66.2 122.8,69 120,71.8 117.2,69" fill={c1} />
          <line x1="125" y1="69" x2="174" y2="69" stroke={c3} strokeWidth="0.8" />
          {[46, 134].map((mx, i) => (
            <g key={i}>
              <rect x={mx} y="106" width="2" height="6" fill={c3} />
              <rect x={mx + 6} y="107.5" width="52" height="3" fill="rgba(255,255,255,0.88)" />
              <rect x={mx} y="119" width="2" height="6" fill={c3} />
              <rect x={mx + 6} y="120.5" width="46" height="3" fill="rgba(255,255,255,0.72)" />
            </g>
          ))}
        </>
      )}

      {/* 03 Classic: 倒梯形顶栏 · 双框封面 */}
      {v === "classic_executive" && (
        <>
          <rect x="0" y="0" width="240" height="90" fill={c1} />
          <rect x="10" y="7" width="220" height="76" rx="1.5" fill="none" stroke="rgba(255,255,255,0.45)" strokeWidth="0.7" />
          <circle cx="120" cy="22" r="7" fill="none" stroke="rgba(255,255,255,0.8)" strokeWidth="0.8" />
          <rect x="88" y="35" width="64" height="2.6" fill="rgba(255,255,255,0.75)" />
          <rect x="44" y="45" width="152" height="7" fill="#FFFFFF" />
          <rect x="74" y="59" width="92" height="2.6" fill="rgba(255,255,255,0.68)" />
          <rect x="0" y="90" width="240" height="2" fill="#FFFFFF" />
          <rect x="0" y="92" width="240" height="2" fill={c2} />
          <rect x="0" y="94" width="240" height="41" fill="#FFFFFF" />
          {[32, 92, 152].map((cx, i) => (
            <g key={i}>
              <rect x={cx} y="110" width="1.8" height="7" fill={c1} />
              <rect x={cx + 5} y="112" width="44" height="2.8" fill={ink} />
            </g>
          ))}
        </>
      )}

      {/* 04 Classic: 胶囊页签 · 刊印年份色带封面 */}
      {v === "classic_journal_2026" && (
        <>
          <rect x="0" y="0" width="240" height="22" fill="#FFFFFF" />
          <rect x="18" y="10" width="10" height="1.8" fill={c1} />
          <circle cx="176" cy="11" r="4" fill="none" stroke={c1} strokeWidth="0.8" />
          <rect x="184" y="9.5" width="36" height="2.5" fill={c1} />
          <rect x="0" y="22" width="240" height="58" fill={c1} />
          <rect x="18" y="37" width="118" height="6.5" fill="#FFFFFF" />
          <rect x="18" y="49" width="88" height="5" fill="rgba(255,255,255,0.88)" />
          <text x="220" y="69" textAnchor="end" fontSize="21" fontWeight="700" fill="rgba(255,255,255,0.28)" fontFamily={FONT}>2026</text>
          <rect x="0" y="80" width="240" height="2" fill={c2} />
          <rect x="0" y="82" width="240" height="53" fill="#FFFFFF" />
          <rect x="18" y="93" width="2" height="12" fill={c1} />
          <rect x="25" y="95" width="144" height="3" fill={muted} />
          <rect x="25" y="101" width="112" height="2.4" fill={line} />
          <line x1="18" y1="114" x2="222" y2="114" stroke={line} strokeWidth="0.6" />
          {[18, 86, 154].map((x, i) => (
            <rect key={i} x={x} y="121" width="48" height="2.8" fill={c1} />
          ))}
        </>
      )}

      {/* 05 Classic: 拱顶侧栏 · 穹顶弧线 */}
      {v === "classic_sidebar_arch" && (
        <>
          <rect x="0" y="0" width="240" height="135" fill="#FFFFFF" />
          <path d="M 0 0 L 240 0 L 240 68 Q 120 100 0 68 Z" fill={c2} />
          <path d="M 0 0 L 240 0 L 240 65 Q 120 96 0 65 Z" fill={c1} />
          <circle cx="120" cy="20" r="6.5" fill="none" stroke="rgba(255,255,255,0.82)" strokeWidth="0.8" />
          <rect x="86" y="32" width="68" height="2.4" fill="rgba(255,255,255,0.75)" />
          <rect x="48" y="42" width="144" height="7" fill="#FFFFFF" />
          <rect x="78" y="55" width="84" height="2.6" fill="rgba(255,255,255,0.68)" />
          {[36, 98, 160].map((x, i) => (
            <g key={i}>
              <rect x={x} y="106" width="42" height="2.8" fill={ink} />
              {i > 0 && <line x1={x - 10} y1="102" x2={x - 10} y2="113" stroke={line} strokeWidth="0.7" />}
            </g>
          ))}
          <rect x="0" y="122" width="240" height="1" fill={line} />
        </>
      )}

      {/* 06 Bespoke: 玻璃拟态光感风 */}
      {v === "glassmorphism_lumen" && (
        <>
          <defs>
            <linearGradient id="auroraBgThumb" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#EEF4FC" />
              <stop offset="55%" stopColor="#E6EEFA" />
              <stop offset="100%" stopColor="#F6F8FC" />
            </linearGradient>
          </defs>
          <rect x="0" y="0" width="240" height="135" fill="url(#auroraBgThumb)" />
          <circle cx="195" cy="48" r="32" fill="#7E9AC2" fillOpacity="0.18" />
          <circle cx="195" cy="48" r="19" fill="none" stroke="#FFFFFF" strokeWidth="3.5" strokeOpacity="0.88" />
          <rect x="14" y="16" width="144" height="103" rx="8" fill="rgba(255,255,255,0.84)" stroke="#FFFFFF" strokeWidth="1.2" />
          <rect x="24" y="27" width="52" height="8" rx="4" fill="#2B518F" />
          <rect x="24" y="44" width="112" height="7" rx="1.5" fill="#132542" />
          <rect x="24" y="56" width="88" height="4" rx="1" fill="#5D7292" />
          <rect x="24" y="96" width="96" height="3" rx="1" fill="#2B518F" />
          <rect x="166" y="16" width="60" height="31" rx="6" fill="rgba(255,255,255,0.84)" stroke="#FFFFFF" strokeWidth="1.1" />
          <text x="174" y="34" fontSize="9.5" fontWeight="700" fill="#2B518F" fontFamily={FONT}>38 ms</text>
          <rect x="166" y="52" width="60" height="31" rx="6" fill="rgba(255,255,255,0.84)" stroke="#FFFFFF" strokeWidth="1.1" />
          <text x="174" y="70" fontSize="9.5" fontWeight="700" fill="#2B518F" fontFamily={FONT}>-64%</text>
          <rect x="166" y="88" width="60" height="31" rx="6" fill="rgba(231,239,249,0.9)" stroke="#FFFFFF" strokeWidth="1.1" />
          <rect x="174" y="102" width="38" height="3" rx="1" fill="#7E9AC2" />
        </>
      )}

      {/* 07 V8.1: 顶刊论文精读 · 脊柱导览风 */}
      {v === "morandi_atelier" && (
        <>
          <rect x="0" y="0" width="240" height="135" fill="#FAF9F6" />
          <rect x="0" y="0" width="44" height="135" fill="#132C4E" />
          <rect x="44" y="0" width="3" height="135" fill="#C86D51" />
          <text x="14" y="28" fontSize="7" fontWeight="700" fill="#DCE6F3" fontFamily={FONT}>01</text>
          <line x1="12" y1="36" x2="32" y2="36" stroke="#3B5D8F" strokeWidth="1" />
          <text x="14" y="52" fontSize="7" fill="#9BB3D4" fontFamily={FONT}>02</text>
          <text x="14" y="68" fontSize="7" fill="#9BB3D4" fontFamily={FONT}>03</text>
          <rect x="58" y="16" width="54" height="8" rx="4" fill="#C86D51" />
          <text x="64" y="22.5" fontSize="5.5" fontWeight="700" fill="#FFFFFF" fontFamily={FONT}>CELL METAB</text>
          <rect x="58" y="32" width="112" height="7" rx="1" fill="#132C4E" />
          <rect x="58" y="44" width="90" height="4" rx="1" fill="#5D6B7D" />
          <rect x="58" y="58" width="100" height="60" rx="4" fill="#FFFFFF" stroke="#DCE2EC" strokeWidth="0.9" />
          <rect x="65" y="66" width="86" height="4" fill="#132C4E" />
          <rect x="65" y="75" width="76" height="3" fill="#CBD5E1" />
          <rect x="65" y="83" width="68" height="3" fill="#CBD5E1" />
          <rect x="65" y="96" width="42" height="12" rx="2" fill="#F3EAE6" />
          <rect x="166" y="58" width="60" height="60" rx="5" fill="#EEF3FA" stroke="#C8D6EA" strokeWidth="0.9" />
          <circle cx="196" cy="84" r="16" fill="#C86D51" fillOpacity="0.22" stroke="#132C4E" strokeWidth="1.2" />
          <circle cx="196" cy="84" r="6" fill="#132C4E" />
        </>
      )}

      {/* 08 V8.1: 森系油画画册 · 博物杂志风 */}
      {v === "bento_grid_pro" && (
        <>
          <rect x="0" y="0" width="240" height="135" fill="#F5F1E8" />
          <rect x="14" y="14" width="118" height="107" rx="3" fill="#FFFFFF" stroke="#D9D0C1" strokeWidth="0.9" />
          <rect x="20" y="20" width="106" height="68" rx="2" fill="#43785B" />
          <circle cx="52" cy="52" r="22" fill="#8C5620" fillOpacity="0.55" />
          <circle cx="88" cy="48" r="18" fill="#6BA07D" fillOpacity="0.65" />
          <rect x="20" y="95" width="72" height="5" fill="#2A342B" />
          <rect x="20" y="105" width="52" height="3.5" fill="#7D7365" />
          <rect x="142" y="18" width="42" height="8" rx="4" fill="#43785B" />
          <text x="142" y="46" fontSize="11" fontWeight="700" fill="#2A342B" fontFamily='"Noto Serif SC", serif'>本草博物长卷</text>
          <rect x="142" y="55" width="80" height="4" fill="#6F675B" />
          <rect x="142" y="64" width="64" height="3.5" fill="#9A8F7E" />
          <rect x="142" y="88" width="14" height="22" rx="1.5" fill="#43785B" />
          <rect x="160" y="88" width="14" height="22" rx="1.5" fill="#8C5620" />
          <rect x="178" y="88" width="14" height="22" rx="1.5" fill="#A98C62" />
          <rect x="196" y="88" width="14" height="22" rx="1.5" fill="#2A342B" />
        </>
      )}

      {/* 09 V8.1: 硕士开题答辩 · 蓝白学术风 */}
      {v === "journal_spine_editorial" && (
        <>
          <rect x="0" y="0" width="240" height="135" fill="#173459" />
          <polygon points="0,0 120,0 92,135 0,135" fill="#FFFFFF" />
          <polygon points="120,0 123,0 95,135 92,135" fill="#D5E2F1" />
          <circle cx="19" cy="21" r="6" fill="none" stroke="#173459" strokeWidth="1.2" />
          <rect x="30" y="18" width="54" height="5" rx="1" fill="#173459" />
          <rect x="14" y="42" width="66" height="6" rx="1" fill="#173459" />
          <rect x="14" y="54" width="206" height="40" rx="2.5" fill="#2B4C7E" />
          <rect x="14" y="54" width="3" height="40" fill="#90ADD2" />
          <rect x="24" y="64" width="164" height="8" rx="1" fill="#FFFFFF" />
          <rect x="24" y="77" width="128" height="4" rx="1" fill="#D5E2F1" />
          {[0, 1, 2, 3, 4, 5].map((i) => {
            const ramp = ["#DCE8F7", "#B8D0EE", "#87B0DC", "#5589C2", "#2C5E9B", "#15325B"];
            return <rect key={i} x={16 + i * 34} y={106} width={30} height={8} rx={1.5} fill={ramp[i]} />;
          })}
          <circle cx="212" cy="26" r="10" fill="none" stroke="#FFFFFF" strokeOpacity="0.82" strokeWidth="1.2" />
        </>
      )}

      {/* 10 V8.1: 清新插画手账 · 纪实笔记风 */}
      {v === "consulting_mental_models" && (
        <>
          <rect x="0" y="0" width="240" height="135" fill="#FCF9F2" />
          {[32, 67, 102].map((cy) => (
            <circle key={cy} cx="11" cy={cy} r="4.2" fill="#E6DFCF" stroke="#C8BFA8" strokeWidth="0.9" />
          ))}
          <rect x="24" y="12" width="44" height="10" rx="1.5" fill="#1E7CB8" fillOpacity="0.22" transform="rotate(-3 46 17)" />
          <rect x="26" y="30" width="96" height="7" rx="1.5" fill="#1F3A52" />
          <rect x="26" y="42" width="76" height="4" rx="1" fill="#5D7082" />
          <rect x="26" y="56" width="92" height="58" rx="4" fill="#FFF7DF" stroke="#D8A84E" strokeWidth="1" />
          <rect x="34" y="66" width="54" height="4" rx="1" fill="#9E6F1D" />
          <rect x="34" y="76" width="72" height="3" rx="1" fill="#7D6B44" />
          <rect x="34" y="84" width="64" height="3" rx="1" fill="#7D6B44" />
          <rect x="130" y="18" width="94" height="96" rx="4" fill="#FFFFFF" stroke="#D5DEC8" strokeWidth="1" />
          <rect x="136" y="24" width="82" height="62" rx="2.5" fill="#DCEFFB" />
          <path d="M 136 72 Q 162 56 184 68 T 218 62 L 218 86 L 136 86 Z" fill="#1E7CB8" fillOpacity="0.45" />
          <circle cx="198" cy="40" r="8" fill="#D8A84E" fillOpacity="0.85" />
          <rect x="148" y="96" width="58" height="4" rx="1" fill="#1F3A52" />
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

      {tpl.designStyle === "zero_fill_frameless" && (
        <>
          <line x1="16" y1="124" x2="224" y2="124" stroke="#F3F4F6" strokeWidth="0.6" />
          <text x="16" y="130" fontSize="3.8" fill="#85857F" fontFamily={FONT}>PURE WHITE · 16:9</text>
        </>
      )}
    </svg>
  );
};
