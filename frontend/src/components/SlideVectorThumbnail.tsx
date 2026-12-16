import React from "react";
import type { NatureTemplateItem } from "../data/curatedExamples";

const FONT = '"Inter", "Noto Sans SC", sans-serif';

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
