import { buildAiHeaders, loadAiConfig } from "../types/aiConfig";

export type CompanionMilestoneKind = "pptx" | "mechanism" | "split" | "chemdraw" | "wash";

export interface FortuneSlip {
  id: string;
  rank: string;
  title: string;
  suitable: string[];
  avoid: string[];
  blessing: string;
}

export interface CompanionDailyPayload {
  date: string;
  greeting: string;
  sub_greeting: string;
  is_late_night: boolean;
  fortune: FortuneSlip;
  loading_quips: string[];
}

export interface CompanionRecentWork {
  id: string;
  kind: CompanionMilestoneKind;
  title: string;
  savedMinutes: number;
  at: string;
  previewUrl?: string;
  fileUrl?: string;
}

export interface CompanionStats {
  counts: Record<CompanionMilestoneKind, number>;
  savedMinutes: number;
  recentWorks: CompanionRecentWork[];
}

export interface ReviewTranslateResult {
  comfort_summary: string;
  core_points: Array<{
    tag: string;
    raw_concern: string;
    gentle_decode: string;
    action_item: string;
  }>;
  reply_en: string;
  reply_zh_tip: string;
  engine: string;
}

export interface AcademicBadge {
  id: string;
  name: string;
  desc: string;
  unlocked: boolean;
}

const STATS_KEY = "academic_studio_companion_v1";
const FORTUNE_KEY = "academic_studio_fortune_v1";

const ACTION_META: Record<CompanionMilestoneKind, { label: string; minutes: number }> = {
  pptx: { label: "学术 PPT", minutes: 45 },
  mechanism: { label: "机制图", minutes: 35 },
  split: { label: "组合图拆解", minutes: 20 },
  chemdraw: { label: "ChemDraw 结构", minutes: 15 },
  wash: { label: "荧光洗图", minutes: 15 },
};

const LOADING_QUIPS = [
  "正在帮你的数据穿上顶刊西装…",
  "正在给分子寻找最优雅的键角…",
  "正在消除 Reviewer 2 可能挑刺的像素…",
  "正在整理页边距，强迫症看了都说稳…",
  "排版交给我，待会早点回宿舍休息…",
  "正在校准图注与字体层次，汇报气场拉满…",
];

const LOCAL_FORTUNES: FortuneSlip[] = [
  {
    id: "f01",
    rank: "上上签",
    title: "过柱一次纯",
    suitable: ["跑 TLC 点板", "投递初稿", "组会先讲结论"],
    avoid: ["不标比例尺", "把图命名为最终版_终极版"],
    blessing: "你熬过的夜，都会变成色谱柱里那道干干净净的主峰。",
  },
  {
    id: "f02",
    rank: "大吉签",
    title: "外审零大修",
    suitable: ["整理三线表", "润色摘要", "复核对照组"],
    avoid: ["熬夜硬改参考文献", "忽略误差棒定义"],
    blessing: "审稿意见再尖锐，拆开看也就那几个补实验的小问题，稳住就能过。",
  },
  {
    id: "f03",
    rank: "稳过签",
    title: "组会零卡壳",
    suitable: ["先跑一版 PPT 框架", "检查 p 值星号", "喝杯温水"],
    avoid: ["一页塞满 300 字", "临时才发现缺致谢页"],
    blessing: "今天的汇报重点清晰、逻辑闭环，导师大概率点头说“继续往下做”。",
  },
  {
    id: "f04",
    rank: "灵感签",
    title: "图表零噪点",
    suitable: ["洗净暗底荧光图", "重绘机理箭头", "统一字体字号"],
    avoid: ["截图拉伸变形", "用高饱和红绿撞色"],
    blessing: "一张干净高级的主图，胜过三段费力解释的结果描述。",
  },
  {
    id: "f05",
    rank: "安心签",
    title: "早睡不掉发",
    suitable: ["把排版交给工具", "定好明早闹钟", "散步十分钟"],
    avoid: ["凌晨三点改字号", "空腹灌第三杯冰美式"],
    blessing: "科研是长跑不是冲刺，保存好工程文件，今晚允许自己准时关机。",
  },
  {
    id: "f06",
    rank: "顺遂签",
    title: "反应高收率",
    suitable: ["画 ChemDraw 路线", "核对核磁归属", "检查当量比"],
    avoid: ["心急升温过头", "跳过干燥除水步骤"],
    blessing: "条件调对以后，产物自然会来见你。祝今天收率飘红。",
  },
];

function emptyStats(): CompanionStats {
  return {
    counts: { pptx: 0, mechanism: 0, split: 0, chemdraw: 0, wash: 0 },
    savedMinutes: 0,
    recentWorks: [],
  };
}

export function loadCompanionStats(): CompanionStats {
  try {
    const raw = window.localStorage.getItem(STATS_KEY);
    if (!raw) return emptyStats();
    const parsed = JSON.parse(raw) as Partial<CompanionStats>;
    return {
      counts: {
        pptx: Number(parsed.counts?.pptx || 0),
        mechanism: Number(parsed.counts?.mechanism || 0),
        split: Number(parsed.counts?.split || 0),
        chemdraw: Number(parsed.counts?.chemdraw || 0),
        wash: Number(parsed.counts?.wash || 0),
      },
      savedMinutes: Number(parsed.savedMinutes || 0),
      recentWorks: Array.isArray(parsed.recentWorks) ? parsed.recentWorks.slice(0, 12) : [],
    };
  } catch {
    return emptyStats();
  }
}

export function getUnlockedBadges(stats: CompanionStats): AcademicBadge[] {
  const total =
    stats.counts.pptx +
    stats.counts.mechanism +
    stats.counts.split +
    stats.counts.chemdraw +
    stats.counts.wash;
  return [
    { id: "first_step", name: "顺利开张", desc: "完成任意 1 次科研操作", unlocked: total >= 1 },
    { id: "chemdraw_fast", name: "ChemDraw 极速手", desc: "生成 ≥ 2 次结构/反应式", unlocked: stats.counts.chemdraw >= 2 },
    { id: "washer_clean", name: "荧光图洁癖", desc: "洗图或拆图 ≥ 2 次", unlocked: stats.counts.wash + stats.counts.split >= 2 },
    { id: "group_ready", name: "组会稳过达人", desc: "制作 ≥ 2 份汇报 PPT", unlocked: stats.counts.pptx >= 2 },
    { id: "time_saver", name: "科研效率大师", desc: "累计省下 ≥ 120 分钟", unlocked: stats.savedMinutes >= 120 },
  ];
}

export function getLabTimeGreeting(): { greeting: string; subGreeting: string; isLateNight: boolean } {
  const h = new Date().getHours();
  if (h >= 0 && h < 5) {
    return { greeting: "深夜实验台模式已开启", subGreeting: "先把排版交给我，早点回宿舍休息。", isLateNight: true };
  }
  if (h >= 5 && h < 9) {
    return { greeting: "早安，科研人", subGreeting: "趁清晨专注，先拿下今天最关键的一张图。", isLateNight: false };
  }
  if (h >= 9 && h < 12) {
    return { greeting: "上午好", subGreeting: "实验稳步推进中，图表和 PPT 随时交给我。", isLateNight: false };
  }
  if (h >= 12 && h < 14) {
    return { greeting: "午间小憩一下", subGreeting: "吃顿好的再战，别让饥饿影响你判断 p 值。", isLateNight: false };
  }
  if (h >= 14 && h < 18) {
    return { greeting: "下午好", subGreeting: "高效收拾图表与版式，把时间留给思考。", isLateNight: false };
  }
  if (h >= 18 && h < 23) {
    return { greeting: "晚上好，辛苦了", subGreeting: "收尾这波排版就早点收工，明早汇报稳的。", isLateNight: false };
  }
  return { greeting: "夜深了，注意护眼", subGreeting: "繁琐格式交给工具处理，留点精力给自己。", isLateNight: true };
}

export function pickLoadingQuip(seed?: number): string {
  const idx = typeof seed === "number" ? Math.abs(seed) % LOADING_QUIPS.length : Math.floor(Date.now() / 1000) % LOADING_QUIPS.length;
  return LOADING_QUIPS[idx];
}

export function getLocalDailyFortune(): FortuneSlip {
  const today = new Date().toISOString().slice(0, 10);
  try {
    const raw = window.localStorage.getItem(FORTUNE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as { date?: string; fortune?: FortuneSlip };
      if (parsed.date === today && parsed.fortune?.title) return parsed.fortune;
    }
  } catch {
    // ignore
  }
  const dayNum = Number(today.replace(/-/g, "")) || 0;
  return LOCAL_FORTUNES[dayNum % LOCAL_FORTUNES.length];
}

export async function fetchDailyCompanion(redraw = 0): Promise<CompanionDailyPayload> {
  const localGreet = getLabTimeGreeting();
  const h = new Date().getHours();
  try {
    const res = await fetch(`/api/companion/daily?hour=${h}&redraw=${redraw}`);
    if (!res.ok) throw new Error("daily fetch failed");
    const data = (await res.json()) as CompanionDailyPayload;
    try {
      window.localStorage.setItem(FORTUNE_KEY, JSON.stringify({ date: data.date, fortune: data.fortune }));
    } catch {
      // ignore
    }
    return data;
  } catch {
    return {
      date: new Date().toISOString().slice(0, 10),
      greeting: localGreet.greeting,
      sub_greeting: localGreet.subGreeting,
      is_late_night: localGreet.isLateNight,
      fortune: LOCAL_FORTUNES[redraw % LOCAL_FORTUNES.length],
      loading_quips: LOADING_QUIPS,
    };
  }
}

export function recordResearchMilestone(
  kind: CompanionMilestoneKind,
  title: string,
  extra?: { previewUrl?: string; fileUrl?: string },
): void {
  const meta = ACTION_META[kind];
  const stats = loadCompanionStats();
  stats.counts[kind] = (stats.counts[kind] || 0) + 1;
  stats.savedMinutes += meta.minutes;
  stats.recentWorks = [
    {
      id: `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
      kind,
      title: (title || meta.label).slice(0, 36),
      savedMinutes: meta.minutes,
      at: new Date().toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" }),
      previewUrl: extra?.previewUrl,
      fileUrl: extra?.fileUrl,
    },
    ...stats.recentWorks,
  ].slice(0, 20);
  try {
    window.localStorage.setItem(STATS_KEY, JSON.stringify(stats));
  } catch {
    // ignore
  }
  const warmNote = `${meta.label}已就绪 · 本次省下约 ${meta.minutes} 分钟（累计 ${stats.savedMinutes} 分钟）`;
  window.dispatchEvent(
    new CustomEvent("academic-milestone", {
      detail: { kind, title, savedDelta: meta.minutes, totalMinutes: stats.savedMinutes, warmNote },
    }),
  );
}

export async function translateReviewFeedback(text: string): Promise<ReviewTranslateResult> {
  const res = await fetch("/api/companion/translate-review", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...buildAiHeaders(loadAiConfig()),
    },
    body: JSON.stringify({ text, tone: "warm" }),
  });
  if (!res.ok) {
    let msg = "解析失败，请稍后重试";
    try {
      const parsed = await res.json();
      if (parsed?.detail) msg = String(parsed.detail);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}

export function renderShareReportDataUrl(stats: CompanionStats, fortune: FortuneSlip): string {
  const canvas = document.createElement("canvas");
  canvas.width = 750;
  canvas.height = 1040;
  const ctx = canvas.getContext("2d");
  if (!ctx) return "";

  // Background
  ctx.fillStyle = "#F7F8FA";
  ctx.fillRect(0, 0, 750, 1040);

  // Outer card
  ctx.fillStyle = "#FFFFFF";
  ctx.strokeStyle = "#E2E8F0";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(44, 44, 662, 952, 28);
  ctx.fill();
  ctx.stroke();

  // Brand header
  ctx.fillStyle = "#111827";
  ctx.font = "700 30px 'Inter', 'Noto Sans SC', sans-serif";
  ctx.fillText("academic", 88, 118);
  ctx.fillStyle = "#111827";
  ctx.beginPath();
  ctx.roundRect(236, 93, 92, 30, 8);
  ctx.fill();
  ctx.fillStyle = "#FFFFFF";
  ctx.font = "700 15px monospace";
  ctx.fillText("STUDIO", 252, 114);

  const today = new Date().toISOString().slice(0, 10);
  ctx.fillStyle = "#64748B";
  ctx.font = "500 20px monospace";
  ctx.textAlign = "right";
  ctx.fillText(today, 662, 116);
  ctx.textAlign = "left";

  ctx.strokeStyle = "#E2E8F0";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(88, 148);
  ctx.lineTo(662, 148);
  ctx.stroke();

  // Fortune banner
  ctx.fillStyle = "#111827";
  ctx.beginPath();
  ctx.roundRect(88, 186, 574, 240, 20);
  ctx.fill();

  ctx.fillStyle = "#FDE68A";
  ctx.font = "700 20px 'Noto Sans SC', sans-serif";
  ctx.fillText(`今日科研签 · ${fortune.rank}`, 124, 236);

  ctx.fillStyle = "#FFFFFF";
  ctx.font = "700 50px 'Noto Sans SC', sans-serif";
  ctx.fillText(fortune.title, 124, 306);

  ctx.fillStyle = "#CBD5E1";
  ctx.font = "400 22px 'Noto Sans SC', sans-serif";
  const bless = fortune.blessing;
  if (bless.length > 21) {
    ctx.fillText(bless.slice(0, 21), 124, 360);
    ctx.fillText(bless.slice(21, 44), 124, 394);
  } else {
    ctx.fillText(bless, 124, 368);
  }

  // Saved minutes hero stat
  ctx.fillStyle = "#0F172A";
  ctx.font = "700 22px 'Noto Sans SC', sans-serif";
  ctx.fillText("累计为你省下排版与绘图时间", 88, 496);

  ctx.fillStyle = "#2563EB";
  ctx.font = "700 84px monospace";
  ctx.fillText(`${stats.savedMinutes}`, 88, 592);
  ctx.fillStyle = "#475569";
  ctx.font = "600 28px 'Noto Sans SC', sans-serif";
  ctx.fillText("分钟", 88 + String(stats.savedMinutes).length * 52 + 12, 588);

  // Metric pills grid
  const items = [
    ["汇报 PPT", `${stats.counts.pptx} 份`],
    ["ChemDraw", `${stats.counts.chemdraw} 次`],
    ["洗图 / 拆图", `${stats.counts.wash + stats.counts.split} 次`],
    ["机制图", `${stats.counts.mechanism} 张`],
  ];
  items.forEach(([lbl, val], idx) => {
    const col = idx % 2;
    const row = Math.floor(idx / 2);
    const bx = 88 + col * 296;
    const by = 640 + row * 102;
    ctx.fillStyle = "#F8FAFC";
    ctx.strokeStyle = "#E2E8F0";
    ctx.beginPath();
    ctx.roundRect(bx, by, 278, 84, 14);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#64748B";
    ctx.font = "500 18px 'Noto Sans SC', sans-serif";
    ctx.fillText(lbl, bx + 22, by + 32);
    ctx.fillStyle = "#0F172A";
    ctx.font = "700 28px 'Noto Sans SC', sans-serif";
    ctx.fillText(val, bx + 22, by + 68);
  });

  // Footer
  ctx.fillStyle = "#64748B";
  ctx.font = "500 19px 'Noto Sans SC', sans-serif";
  ctx.fillText("yzckhub.cn · 科研汇报、洗图拆图与 ChemDraw 工具台", 88, 922);
  ctx.fillStyle = "#94A3B8";
  ctx.font = "400 17px 'Noto Sans SC', sans-serif";
  ctx.fillText("排版交给工具，今晚准时关机早点休息。", 88, 956);

  return canvas.toDataURL("image/png");
}
