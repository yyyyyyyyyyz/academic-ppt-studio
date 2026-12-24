import React, { useEffect, useState } from "react";
import { Award, Check, Copy, Download, HeartHandshake, RefreshCw, Smartphone, Sparkles, X } from "lucide-react";
import {
  fetchDailyCompanion,
  getLocalDailyFortune,
  getUnlockedBadges,
  loadCompanionStats,
  renderShareReportDataUrl,
  translateReviewFeedback,
} from "../utils/researchCompanion";
import type { CompanionDailyPayload, CompanionStats, FortuneSlip, ReviewTranslateResult } from "../utils/researchCompanion";

interface ResearchCompanionModalProps {
  open: boolean;
  initialTab?: "fortune" | "review" | "wx";
  onClose: () => void;
}

const REVIEW_EXAMPLES = [
  {
    label: "审稿人 · 缺对照与统计",
    text: "The conclusions are overclaimed and lack proper vehicle/positive controls. Sample size and statistical test methods are unclear, and Figure 3 labels are too small to read.",
  },
  {
    label: "导师 · 组会追问机理",
    text: "这组结果只能看出相关性，为什么会有效还没讲清楚。图表字号太小，下周组会把对照和重复次数补齐再讲一遍。",
  },
];

export const ResearchCompanionModal: React.FC<ResearchCompanionModalProps> = ({
  open,
  initialTab = "fortune",
  onClose,
}) => {
  const [tab, setTab] = useState<"fortune" | "review" | "wx">(initialTab);
  const [daily, setDaily] = useState<CompanionDailyPayload | null>(null);
  const [fortune, setFortune] = useState<FortuneSlip>(getLocalDailyFortune());
  const [redrawCount, setRedrawCount] = useState(0);
  const [drawing, setDrawing] = useState(false);
  const [stats, setStats] = useState<CompanionStats>(loadCompanionStats());
  const [reportUrl, setReportUrl] = useState<string | null>(null);

  const [reviewText, setReviewText] = useState("");
  const [translating, setTranslating] = useState(false);
  const [reviewRes, setReviewRes] = useState<ReviewTranslateResult | null>(null);
  const [reviewErr, setReviewErr] = useState<string | null>(null);
  const [copiedReply, setCopiedReply] = useState(false);

  useEffect(() => {
    if (!open) return;
    setTab(initialTab);
    setStats(loadCompanionStats());
    setReportUrl(null);
    fetchDailyCompanion(0).then((d) => {
      setDaily(d);
      setFortune(d.fortune);
    });
  }, [open, initialTab]);

  if (!open) return null;

  const badges = getUnlockedBadges(stats);

  const handleRedraw = async () => {
    const next = redrawCount + 1;
    setRedrawCount(next);
    setDrawing(true);
    try {
      const d = await fetchDailyCompanion(next);
      setDaily(d);
      setFortune(d.fortune);
    } finally {
      setDrawing(false);
    }
  };

  const handleBuildReport = () => {
    const freshStats = loadCompanionStats();
    setStats(freshStats);
    setReportUrl(renderShareReportDataUrl(freshStats, fortune));
  };

  const handleTranslate = async () => {
    if (!reviewText.trim()) return;
    setTranslating(true);
    setReviewErr(null);
    try {
      const res = await translateReviewFeedback(reviewText.trim());
      setReviewRes(res);
    } catch (err) {
      setReviewErr(String(err));
    } finally {
      setTranslating(false);
    }
  };

  const handleCopyReply = () => {
    if (!reviewRes?.reply_en) return;
    navigator.clipboard?.writeText(reviewRes.reply_en).catch(() => {});
    setCopiedReply(true);
    window.setTimeout(() => setCopiedReply(false), 1800);
  };

  return (
    <div
      className="studio-modal-backdrop"
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        zIndex: 90,
        background: "rgba(15, 23, 42, 0.42)",
        backdropFilter: "blur(6px)",
        WebkitBackdropFilter: "blur(6px)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 20,
      }}
    >
      <div
        className="studio-modal-shell"
        onClick={(e) => e.stopPropagation()}
        style={{
          width: "100%",
          maxWidth: 680,
          maxHeight: "88dvh",
          background: "#FFFFFF",
          borderRadius: 20,
          border: "1px solid rgba(15, 23, 42, 0.10)",
          boxShadow: "0 24px 64px -16px rgba(15, 23, 42, 0.28)",
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
        }}
      >
        {/* Header */}
        <div
          style={{
            padding: "14px 18px",
            borderBottom: "1px solid rgba(15, 23, 42, 0.08)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 10,
            flexShrink: 0,
          }}
        >
          <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: 15.5, fontWeight: 700, color: "#0F172A" }}>
              {daily?.greeting || "科研陪伴实验台"}
            </div>
            <div style={{ fontSize: 11.5, color: "#64748B", marginTop: 2 }}>
              {daily?.sub_greeting || "排版与琐事交给工具，留点精力给自己。"}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="关闭"
            style={{
              width: 30,
              height: 30,
              borderRadius: 99,
              border: "none",
              background: "#F1F5F9",
              color: "#334155",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              cursor: "pointer",
              flexShrink: 0,
            }}
          >
            <X size={16} />
          </button>
        </div>

        {/* Tab Strip */}
        <div style={{ padding: "10px 18px 0", flexShrink: 0 }}>
          <div className="workbench-subtabs" style={{ width: "100%", display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))" }}>
            {[
              { id: "fortune" as const, label: "好运签 & 战报", icon: Sparkles },
              { id: "review" as const, label: "审稿翻译", icon: HeartHandshake },
              { id: "wx" as const, label: "微信小程序", icon: Smartphone },
            ].map((item) => {
              const Icon = item.icon;
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id)}
                  style={{
                    height: 32,
                    borderRadius: 8,
                    border: "none",
                    background: active ? "#111827" : "transparent",
                    color: active ? "#FFFFFF" : "#475569",
                    fontSize: 11.5,
                    fontWeight: 600,
                    padding: "0 4px",
                    whiteSpace: "nowrap",
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                    gap: 4,
                    cursor: "pointer",
                  }}
                >
                  <Icon size={13} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Body */}
        <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: "14px 18px 20px", display: "flex", flexDirection: "column", gap: 14 }}>
          {tab === "fortune" && (
            <>
              {/* Academic Fortune Card */}
              <div
                style={{
                  borderRadius: 16,
                  padding: "18px 20px",
                  background: "linear-gradient(135deg, #0F172A 0%, #1E293B 100%)",
                  color: "#FFFFFF",
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                  <span
                    style={{
                      fontSize: 11,
                      fontWeight: 700,
                      padding: "2px 9px",
                      borderRadius: 99,
                      background: "rgba(253, 230, 138, 0.18)",
                      color: "#FDE68A",
                      border: "1px solid rgba(253, 230, 138, 0.35)",
                    }}
                  >
                    今日科研签 · {fortune.rank}
                  </span>
                  <button
                    type="button"
                    disabled={drawing}
                    onClick={handleRedraw}
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 4,
                      fontSize: 11.5,
                      padding: "3px 9px",
                      borderRadius: 99,
                      border: "1px solid rgba(255,255,255,0.22)",
                      background: "rgba(255,255,255,0.08)",
                      color: "#F8FAFC",
                      cursor: "pointer",
                    }}
                  >
                    <RefreshCw size={11} className={drawing ? "spin" : ""} />
                    <span>换一签</span>
                  </button>
                </div>

                <div style={{ fontSize: 26, fontWeight: 700, letterSpacing: "-0.02em" }}>{fortune.title}</div>
                <div style={{ fontSize: 13, color: "#CBD5E1", lineHeight: 1.55 }}>{fortune.blessing}</div>

                <div className="mobile-stack-grid" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginTop: 4 }}>
                  <div style={{ background: "rgba(16, 185, 129, 0.14)", borderRadius: 10, padding: "8px 10px", fontSize: 11.5, color: "#D1FAE5" }}>
                    <strong>宜：</strong>{fortune.suitable.join(" · ")}
                  </div>
                  <div style={{ background: "rgba(248, 113, 113, 0.14)", borderRadius: 10, padding: "8px 10px", fontSize: 11.5, color: "#FEE2E2" }}>
                    <strong>忌：</strong>{fortune.avoid.join(" · ")}
                  </div>
                </div>
              </div>

              {/* Saved Time & Badges */}
              <div
                style={{
                  borderRadius: 14,
                  border: "1px solid #E2E8F0",
                  background: "#F8FAFC",
                  padding: "13px 15px",
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                  <div>
                    <div style={{ fontSize: 11.5, color: "#64748B", fontWeight: 600 }}>累计为你省下排版与绘图时间</div>
                    <div style={{ fontSize: 24, fontWeight: 700, color: "#0F172A", marginTop: 2 }}>
                      {stats.savedMinutes} <span style={{ fontSize: 13, fontWeight: 500, color: "#64748B" }}>分钟</span>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={handleBuildReport}
                    className="studio-btn-dark"
                    style={{ height: 34, fontSize: 12 }}
                  >
                    生成科研战报图
                  </button>
                </div>

                <div className="mobile-2col-grid" style={{ display: "grid", gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: 6 }}>
                  {badges.map((b) => (
                    <div
                      key={b.id}
                      title={b.desc}
                      style={{
                        borderRadius: 10,
                        padding: "8px 6px",
                        textAlign: "center",
                        background: b.unlocked ? "#FFFFFF" : "#F1F5F9",
                        border: b.unlocked ? "1px solid #CBD5E1" : "1px dashed #CBD5E1",
                        opacity: b.unlocked ? 1 : 0.58,
                      }}
                    >
                      <Award size={15} style={{ color: b.unlocked ? "#D97706" : "#94A3B8", margin: "0 auto 3px", display: "block" }} />
                      <div style={{ fontSize: 11, fontWeight: 700, color: "#0F172A" }}>{b.name}</div>
                    </div>
                  ))}
                </div>

                {reportUrl && (
                  <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8, paddingTop: 6 }}>
                    <img src={reportUrl} alt="今日科研战报卡" style={{ maxWidth: 260, width: "100%", borderRadius: 12, border: "1px solid #CBD5E1" }} />
                    <a
                      href={reportUrl}
                      download={`academic_report_${new Date().toISOString().slice(0, 10)}.png`}
                      className="studio-btn-ghost"
                      style={{ textDecoration: "none", fontSize: 12, height: 32 }}
                    >
                      <Download size={13} /> 保存战报图 (PNG)
                    </a>
                  </div>
                )}
              </div>

              {stats.recentWorks.length > 0 && (
                <div
                  style={{
                    borderRadius: 14,
                    border: "1px solid #E2E8F0",
                    background: "#FFFFFF",
                    padding: "12px 14px",
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                  }}
                >
                  <div style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>
                    最近作品记录（共 {stats.recentWorks.length} 条）
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 200, overflowY: "auto" }}>
                    {stats.recentWorks.map((w) => (
                      <div
                        key={w.id}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          gap: 8,
                          padding: "7px 10px",
                          borderRadius: 9,
                          background: "#F8FAFC",
                          border: "1px solid #E2E8F0",
                          fontSize: 12,
                        }}
                      >
                        <div style={{ minWidth: 0, flex: 1 }}>
                          <div style={{ fontWeight: 600, color: "#0F172A", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                            {w.title}
                          </div>
                          <div style={{ fontSize: 10.5, color: "#64748B" }}>
                            {w.kind.toUpperCase()} · {w.at} · 省 {w.savedMinutes} min
                          </div>
                        </div>
                        {(w.fileUrl || w.previewUrl) && (
                          <a
                            href={w.fileUrl || w.previewUrl}
                            target="_blank"
                            rel="noreferrer"
                            style={{
                              fontSize: 11,
                              fontWeight: 600,
                              padding: "3px 8px",
                              borderRadius: 6,
                              border: "1px solid #CBD5E1",
                              background: "#FFFFFF",
                              color: "#0F172A",
                              textDecoration: "none",
                              flexShrink: 0,
                            }}
                          >
                            下载/查看
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}

          {tab === "review" && (
            <>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {REVIEW_EXAMPLES.map((ex) => (
                  <button
                    key={ex.label}
                    type="button"
                    onClick={() => {
                      setReviewText(ex.text);
                      setReviewRes(null);
                      setReviewErr(null);
                    }}
                    style={{
                      fontSize: 11.5,
                      padding: "4px 10px",
                      borderRadius: 99,
                      border: "1px solid #CBD5E1",
                      background: "#F8FAFC",
                      color: "#334155",
                      cursor: "pointer",
                    }}
                  >
                    {ex.label}
                  </button>
                ))}
              </div>

              <textarea
                value={reviewText}
                onChange={(e) => setReviewText(e.target.value)}
                rows={4}
                placeholder="粘贴导师批注或 Reviewer 2 的锐评（免费本地解析，不会外泄；若已配模型则自动增强语义理解）"
                style={{
                  width: "100%",
                  borderRadius: 10,
                  border: "1px solid #CBD5E1",
                  padding: "10px 12px",
                  fontSize: 13,
                  lineHeight: 1.55,
                  resize: "vertical",
                }}
              />

              <button
                type="button"
                disabled={translating || !reviewText.trim()}
                onClick={handleTranslate}
                className="studio-btn-dark"
                style={{ width: "100%", height: 38 }}
              >
                {translating ? "正在帮你去情绪化拆解…" : "温柔翻译并生成回复模板"}
              </button>

              {reviewErr && (
                <div style={{ fontSize: 12, color: "#991B1B", background: "#FEF2F2", padding: "8px 11px", borderRadius: 8 }}>
                  {reviewErr}
                </div>
              )}

              {reviewRes && (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  <div style={{ background: "#ECFDF5", border: "1px solid #A7F3D0", borderRadius: 12, padding: "10px 13px", fontSize: 12.5, color: "#065F46", lineHeight: 1.55 }}>
                    {reviewRes.comfort_summary}
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
                    {reviewRes.core_points.map((pt, idx) => (
                      <div key={idx} style={{ background: "#F8FAFC", border: "1px solid #E2E8F0", borderRadius: 10, padding: "10px 12px", fontSize: 12 }}>
                        <div style={{ fontWeight: 700, color: "#0F172A", marginBottom: 3 }}>
                          {idx + 1}. {pt.tag}
                        </div>
                        <div style={{ color: "#475569", marginBottom: 2 }}>解读：{pt.gentle_decode}</div>
                        <div style={{ color: "#1D4ED8", fontWeight: 600 }}>行动：{pt.action_item}</div>
                      </div>
                    ))}
                  </div>
                  <div style={{ background: "#FFFFFF", border: "1px solid #CBD5E1", borderRadius: 10, padding: "10px 12px" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                      <span style={{ fontSize: 12, fontWeight: 700, color: "#0F172A" }}>礼貌英文回复模板</span>
                      <button
                        type="button"
                        onClick={handleCopyReply}
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 4,
                          fontSize: 11,
                          padding: "3px 9px",
                          borderRadius: 6,
                          border: "1px solid #CBD5E1",
                          background: "#F8FAFC",
                          cursor: "pointer",
                        }}
                      >
                        {copiedReply ? <Check size={12} /> : <Copy size={12} />}
                        <span>{copiedReply ? "已复制" : "复制"}</span>
                      </button>
                    </div>
                    <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 11.5, color: "#334155", lineHeight: 1.55, fontFamily: "var(--font-mono)" }}>
                      {reviewRes.reply_en}
                    </pre>
                    <div style={{ fontSize: 11, color: "#64748B", marginTop: 6 }}>{reviewRes.reply_zh_tip}</div>
                  </div>
                </div>
              )}
            </>
          )}

          {tab === "wx" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ background: "#F8FAFC", border: "1px solid #E2E8F0", borderRadius: 14, padding: 14, fontSize: 12.5, color: "#334155", lineHeight: 1.65 }}>
                <div style={{ fontSize: 14, fontWeight: 700, color: "#0F172A", marginBottom: 6 }}>
                  个人主体原生微信小程序已同步就绪
                </div>
                <div>仓库根目录 <code>miniprogram/</code> 已包含可直接导入微信开发者工具的原生小程序源码，100% 复用当前 <code>https://yzckhub.cn</code> 后端接口，无需 <code>&lt;web-view&gt;</code>、无需额外构建依赖：</div>
                <ul style={{ margin: "8px 0 0", paddingLeft: 18 }}>
                  <li><strong>微信聊天直选文件</strong>：群里收到的 Word / PDF / 截图，直接拆图、洗图或转成 10 页科研 PPT；</li>
                  <li><strong>一键发给文件传输助手</strong>：手机生成的 <code>.pptx</code>、<code>.cdxml</code>、<code>.pdf</code> 直接转发回电脑打开；</li>
                  <li><strong>ChemDraw 免费本地引擎</strong>：支持中文全角括号 SMILES 反应式与真实条件标注；</li>
                  <li><strong>科研陪伴页</strong>：今日好运签、省时成就徽章、Canvas 战报卡与审稿意见温柔翻译器。</li>
                </ul>
              </div>
              <div style={{ fontSize: 11.5, color: "#64748B", lineHeight: 1.55 }}>
                上架提示：在微信公众平台配置 <code>request / uploadFile / downloadFile</code> 合法域名 <code>https://yzckhub.cn</code>，并将 <code>miniprogram/project.config.json</code> 中的 <code>appid</code> 替换为你的个人小程序 AppID 即可真机预览与提审。
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
