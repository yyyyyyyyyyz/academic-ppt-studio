import React, { useEffect, useRef, useState } from "react";
import { Coffee, Download, CheckCircle2, AlertTriangle, FileJson, FileText, Loader2, Upload, X } from "lucide-react";
import { exportDeckWordOutline } from "../api/client";
import { fetchV6BillingPlans, trackFunnelEvent } from "../api/v6Client";
import type { V6IndiePricingConfig } from "../api/v6Client";
import type { AuditReport, DeckSpec } from "../types/deckSpec";

interface ExportPanelProps {
  open: boolean;
  deck: DeckSpec;
  accentColor?: string;
  buildResult: {
    pptx_url: string;
    pptx_filename?: string;
    is_memory_blob?: boolean;
    deck_spec_url: string;
    preview_urls: string[];
    audit_report: AuditReport;
  } | null;
  syncedUrl: string | null;
  busy: boolean;
  exportError?: string | null;
  isFreeUser?: boolean;
  onClose: () => void;
  onBuildPptx: (runQaLoop?: boolean) => Promise<void>;
  onSyncWord: (file: File) => Promise<void>;
  onSaveProjectFile?: () => void;
  onExportDownloaded?: () => void;
  onJumpToSlide?: (slideNo: number) => void;
}

export const ExportPanel: React.FC<ExportPanelProps> = ({
  open,
  deck,
  accentColor = "var(--nature-crimson)",
  buildResult,
  syncedUrl,
  busy,
  exportError = null,
  isFreeUser = true,
  onClose,
  onBuildPptx,
  onSyncWord,
  onSaveProjectFile,
  onExportDownloaded,
  onJumpToSlide,
}) => {
  const docxRef = useRef<HTMLInputElement | null>(null);
  const [tipCfg, setTipCfg] = useState<V6IndiePricingConfig | null>(null);
  const [showTipQr, setShowTipQr] = useState(false);
  const [wordModalOpen, setWordModalOpen] = useState(false);
  const [wordBusy, setWordBusy] = useState(false);
  const [wordMsg, setWordMsg] = useState<string | null>(null);
  const [compileSlideStep, setCompileSlideStep] = useState(0);

  useEffect(() => {
    if (!open) return;
    fetchV6BillingPlans()
      .then(setTipCfg)
      .catch(() => {});
  }, [open]);

  useEffect(() => {
    if (!busy) {
      setCompileSlideStep(0);
      return;
    }
    const total = Math.max(1, deck.slides.length);
    setCompileSlideStep(1);
    const id = window.setInterval(() => {
      setCompileSlideStep((cur) => (cur < total ? cur + 1 : total));
    }, 260);
    return () => window.clearInterval(id);
  }, [busy, deck.slides.length]);

  if (!open) return null;

  const downloadDeckJson = () => {
    const blob = new Blob([JSON.stringify(deck, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${deck.meta.deck_id}_spec_v5.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(23, 23, 23, 0.48)",
        backdropFilter: "blur(4px)",
        zIndex: 90,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 24,
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: 680,
          background: "#FFFFFF",
          isolation: "isolate",
          borderRadius: 20,
          border: "1px solid rgba(15, 23, 42, 0.09)",
          boxShadow: "var(--shadow-lg)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            padding: "14px 22px",
            borderBottom: "1px solid #E5E7EB",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            background: "#FFFFFF",
          }}
        >
          <div style={{ fontSize: 15.5, fontWeight: 600, color: "#111827", letterSpacing: "-0.015em" }}>
            导出 PPTX
          </div>
          <button
            type="button"
            onClick={onClose}
            style={{ border: "none", background: "transparent", cursor: "pointer", color: "var(--ink-secondary)", padding: 4 }}
          >
            <X size={20} />
          </button>
        </div>

        <div style={{ padding: 22, display: "flex", flexDirection: "column", gap: 14 }}>
          <div style={{ display: "flex", gap: 8 }}>
            <button
              type="button"
              className="btn-editorial-primary"
              disabled={busy}
              onClick={() => {
                trackFunnelEvent("click_export");
                void onBuildPptx(false);
              }}
              style={{ flex: 1, padding: "10px 16px", background: accentColor, borderColor: accentColor }}
            >
              {busy ? (
                <>
                  <Loader2 size={14} className="spin" />
                  编译中 {compileSlideStep || 1}/{deck.slides.length}
                </>
              ) : (
                "导出 PPTX"
              )}
            </button>
            <button
              type="button"
              className="btn-editorial-ghost"
              disabled={busy}
              onClick={() => {
                trackFunnelEvent("click_export");
                void onBuildPptx(true);
              }}
              style={{ padding: "10px 16px" }}
            >
              导出并质检
            </button>
            <button type="button" className="btn-editorial-ghost" onClick={onSaveProjectFile || downloadDeckJson}>
              <FileJson size={14} /> 保存工程
            </button>
            <button
              type="button"
              className="btn-editorial-ghost"
              disabled={busy || wordBusy}
              onClick={() => {
                setWordMsg(null);
                setWordModalOpen((v) => !v);
              }}
            >
              <FileText size={14} /> Word 同步
            </button>
          </div>

          {/* 2-Choice Lightweight Word Sync Panel */}
          {wordModalOpen && (
            <div
              style={{
                padding: 13,
                borderRadius: 10,
                background: "var(--paper-bg)",
                border: `1px solid ${accentColor}55`,
                display: "flex",
                flexDirection: "column",
                gap: 10,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)" }}>
                  Word 同步
                </span>
                <button
                  type="button"
                  onClick={() => setWordModalOpen(false)}
                  style={{ border: "none", background: "transparent", color: "var(--ink-muted)", cursor: "pointer", padding: 2 }}
                  aria-label="关闭 Word 同步面板"
                >
                  <X size={14} />
                </button>
              </div>
              <div className="mobile-stack-grid" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 9 }}>
                <button
                  type="button"
                  disabled={busy || wordBusy}
                  onClick={() => docxRef.current?.click()}
                  className="studio-card"
                  style={{
                    padding: "11px 12px",
                    textAlign: "left",
                    cursor: "pointer",
                    display: "flex",
                    flexDirection: "column",
                    gap: 4,
                    background: "#FFFFFF",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12.5, fontWeight: 700, color: accentColor }}>
                    <Upload size={13} /> 回写原稿
                  </div>
                  <div style={{ fontSize: 11, color: "var(--ink-muted)", lineHeight: 1.45 }}>
                    上传原 .docx，保留 Run 级样式同步更新 PPTX
                  </div>
                </button>
                <button
                  type="button"
                  disabled={wordBusy}
                  onClick={async () => {
                    setWordBusy(true);
                    setWordMsg(null);
                    try {
                      await exportDeckWordOutline(deck);
                      setWordMsg("已导出规范 Word 大纲（含三线表与引文汇总）");
                    } catch (ex) {
                      setWordMsg(String(ex));
                    } finally {
                      setWordBusy(false);
                    }
                  }}
                  className="studio-card"
                  style={{
                    padding: "11px 12px",
                    textAlign: "left",
                    cursor: "pointer",
                    display: "flex",
                    flexDirection: "column",
                    gap: 4,
                    background: "#FFFFFF",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)" }}>
                    <Download size={13} /> {wordBusy ? "导出中..." : "导出大纲"}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--ink-muted)", lineHeight: 1.45 }}>
                    汇总章节、核心结论与数据表导出 .docx
                  </div>
                </button>
              </div>
              {wordMsg && (
                <div style={{ fontSize: 11.5, color: wordMsg.startsWith("已导出") ? "var(--audit-sage)" : "var(--nature-crimson)", fontWeight: 600 }}>
                  {wordMsg}
                </div>
              )}
              {syncedUrl && (
                <a
                  href={syncedUrl}
                  download={`${deck.meta.deck_id}_synced.pptx`}
                  style={{ fontSize: 12, color: accentColor, fontWeight: 700, textDecoration: "none" }}
                >
                  下载回写同步后的 .pptx →
                </a>
              )}
            </div>
          )}
          <input
            ref={docxRef}
            type="file"
            accept=".docx"
            hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.currentTarget.value = "";
              if (f) {
                setWordMsg(null);
                void onSyncWord(f);
              }
            }}
          />

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8, fontSize: 11.5, color: "var(--ink-muted)" }}>
            <span>100% 原生可编辑矢量、三线表与双字体</span>
            <a
              href="/api/sample/pptx"
              download="Academic_Studio_2Page_Sample.pptx"
              style={{ color: accentColor, fontWeight: 600, textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 4 }}
            >
              <Download size={12} /> 下载 2 页示例
            </a>
          </div>

          {busy && (
            <div style={{ padding: "8px 12px", borderRadius: 8, background: "var(--paper-bg)", border: "1px solid var(--rule-hairline)", display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, fontWeight: 600, color: accentColor }}>
                <span>编译第 {compileSlideStep || 1}/{deck.slides.length} 页原生矢量与三线表（45s 超时自动兜底）</span>
                <span className="font-mono">{Math.min(96, Math.round(((compileSlideStep || 1) / Math.max(1, deck.slides.length)) * 100))}%</span>
              </div>
              <div style={{ height: 4, borderRadius: 99, background: "#E2E8F0", overflow: "hidden" }}>
                <div
                  style={{
                    width: `${Math.min(96, Math.round(((compileSlideStep || 1) / Math.max(1, deck.slides.length)) * 100))}%`,
                    height: "100%",
                    background: accentColor,
                    transition: "width 200ms ease",
                  }}
                />
              </div>
            </div>
          )}

          {exportError && (
            <div style={{ padding: "10px 12px", borderRadius: 8, background: "#FDF2F2", border: "1px solid #E5B4B4", color: "#991B1B", fontSize: 12, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
              <span>{exportError}</span>
              <button
                type="button"
                className="btn-editorial-ghost"
                style={{ padding: "4px 10px", fontSize: 11.5, flexShrink: 0 }}
                onClick={() => void onBuildPptx(false)}
              >
                重试极速导出
              </button>
            </div>
          )}

          {buildResult && (
            <div
              style={{
                borderRadius: 2,
                border: buildResult.audit_report.passed ? "1px solid #9EC5B2" : "1px solid #E5B4B4",
                background: buildResult.audit_report.passed ? "#F3F9F6" : "#FDF2F2",
                padding: 16,
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  paddingBottom: 10,
                  marginBottom: 12,
                  borderBottom: "1px solid var(--rule-hairline)",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  {buildResult.audit_report.passed ? (
                    <CheckCircle2 size={18} color="var(--audit-sage)" />
                  ) : (
                    <AlertTriangle size={18} color="var(--nature-crimson)" />
                  )}
                  <span
                    style={{
                      fontWeight: 700,
                      fontSize: 14.5,
                      color: buildResult.audit_report.passed ? "#15803D" : "#B45309",
                    }}
                  >
                    导出质量检查：{buildResult.audit_report.passed ? "全部通过（0 项问题）" : `发现 ${buildResult.audit_report.violations?.length || 1} 项待优化`}
                  </span>
                </div>
                <span
                  style={{
                    fontSize: 11,
                    fontWeight: 600,
                    padding: "2px 8px",
                    borderRadius: 99,
                    background: buildResult.audit_report.passed ? "#DCFCE7" : "#FEF3C7",
                    color: buildResult.audit_report.passed ? "#15803D" : "#B45309",
                  }}
                >
                  {buildResult.audit_report.passed ? "已通过" : "待优化"}
                </span>
              </div>

              {/* Auto-Fixed Sub/Superscript Notice */}
              {(buildResult.audit_report.auto_fixed_sub_sup_count || 0) > 0 && (
                <div
                  style={{
                    marginBottom: 10,
                    padding: "6px 10px",
                    borderRadius: 6,
                    background: "#ECFDF5",
                    border: "1px solid #A7F3D0",
                    color: "#065F46",
                    fontSize: 11.5,
                    fontWeight: 600,
                  }}
                >
                  已自动修正 {buildResult.audit_report.auto_fixed_sub_sup_count} 处上下标为 PowerPoint 原生 XML 上下标
                </div>
              )}

              {/* Swiss 2-Column Metric Grid (highlights offending metrics in crimson) */}
              <div
                className="mobile-stack-grid"
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 1fr",
                  background: "var(--surface-pure)",
                  border: "1px solid var(--rule-hairline)",
                  fontSize: 12,
                }}
              >
                {([
                  ["总页数 / 正文页", `${buildResult.audit_report.total_slides} / ${buildResult.audit_report.content_slides} 页`, false],
                  ["填色正文文本框", `${buildResult.audit_report.filled_body_boxes}`, buildResult.audit_report.filled_body_boxes > 0],
                  ["最小正文字号", `${buildResult.audit_report.min_body_pt_observed} pt`, buildResult.audit_report.min_body_pt_observed < 17.95],
                  ["最小元素字号", `${buildResult.audit_report.min_any_pt_observed} pt`, buildResult.audit_report.min_any_pt_observed < 13.95],
                  [
                    "假上下标符号",
                    buildResult.audit_report.unicode_sub_sup_count > 0
                      ? `${buildResult.audit_report.unicode_sub_sup_count}`
                      : (buildResult.audit_report.auto_fixed_sub_sup_count || 0) > 0
                        ? `0（已自动修正 ${buildResult.audit_report.auto_fixed_sub_sup_count} 处）`
                        : "0",
                    buildResult.audit_report.unicode_sub_sup_count > 0,
                  ],
                  ["双字体未绑定", `${buildResult.audit_report.missing_xml_font_runs}`, buildResult.audit_report.missing_xml_font_runs > 0],
                  ["重叠 / 越界元素", `${buildResult.audit_report.overlap_count} / ${buildResult.audit_report.out_of_bounds_count}`, buildResult.audit_report.overlap_count > 0 || buildResult.audit_report.out_of_bounds_count > 0],
                  ["缺失配图页", `${buildResult.audit_report.slides_missing_figure.length}`, buildResult.audit_report.slides_missing_figure.length > 0],
                ] as Array<[string, string, boolean]>).map(([label, val, isBad], idx) => (
                  <div
                    key={label}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      padding: "7px 12px",
                      background: isBad ? "#FEF2F2" : "transparent",
                      borderBottom: idx < 6 ? "1px solid var(--rule-hairline)" : "none",
                      borderRight: idx % 2 === 0 ? "1px solid var(--rule-hairline)" : "none",
                    }}
                  >
                    <span style={{ color: isBad ? "#991B1B" : "var(--ink-secondary)", fontWeight: isBad ? 600 : 400 }}>{label}</span>
                    <span className="font-mono" style={{ fontWeight: 700, color: isBad ? "#B91C1C" : "var(--ink-primary)" }}>
                      {val}
                    </span>
                  </div>
                ))}
              </div>

              {/* Clickable Plain-Chinese Slide Issue List (strips raw English rule & shape IDs) */}
              {buildResult.audit_report.violations && buildResult.audit_report.violations.length > 0 && (
                <div
                  style={{
                    marginTop: 10,
                    maxHeight: 148,
                    overflowY: "auto",
                    background: "#FFFFFF",
                    border: "1px solid #FDE68A",
                    borderRadius: 8,
                    padding: "8px 10px",
                    display: "flex",
                    flexDirection: "column",
                    gap: 6,
                  }}
                >
                  {buildResult.audit_report.violations.slice(0, 20).map((v, vi) => {
                    const ruleKey = String(v.rule || "").toLowerCase();
                    const cleanMsg = ruleKey.includes("overlap")
                      ? "部分版式元素存在轻微重叠，建议微调字号或切换版式"
                      : ruleKey.includes("bound")
                        ? "个别元素接近或超出画布安全边距"
                        : ruleKey.includes("body") && ruleKey.includes("font")
                          ? "部分正文字号偏小，建议适当精简或放大字号"
                          : ruleKey.includes("font")
                            ? "部分标签字号偏小或字体未统一"
                            : ruleKey.includes("sub") || ruleKey.includes("sup") || ruleKey.includes("unicode")
                              ? "存在未转换的上下标符号（如 ²、₃），建议自动修正"
                              : ruleKey.includes("figure")
                                ? "当前内容页缺少配图，可按需插入图表或切换纯文字版式"
                                : ruleKey.includes("fill")
                                  ? "正文文本框存在冗余底色填充"
                                  : ruleKey.includes("xml")
                                    ? "部分中英文字体属性待统一绑定"
                                    : String(v.message || "存在待优化排版细节")
                                        .replace(/\bL[123]_[A-Za-z0-9_]+\b/g, "页面元素")
                                        .replace(/\b[a-z]+_[a-z0-9_]+\b/g, "")
                                        .replace(/\s{2,}/g, " ")
                                        .trim() || "存在待优化排版细节";
                    return (
                      <div
                        key={`${v.slide_no}_${v.rule}_${vi}`}
                        style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, fontSize: 11.5, color: "#78350F" }}
                      >
                        <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          第 {v.slide_no} 页：{cleanMsg}
                        </span>
                        <button
                          type="button"
                          onClick={() => {
                            onJumpToSlide?.(v.slide_no);
                            onClose();
                          }}
                          style={{
                            flexShrink: 0,
                            border: "1px solid #FCD34D",
                            background: "#FFFBEB",
                            color: "#92400E",
                            borderRadius: 5,
                            padding: "2px 7px",
                            fontSize: 10.5,
                            fontWeight: 600,
                            cursor: onJumpToSlide ? "pointer" : "default",
                          }}
                        >
                          定位 →
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}

              <div style={{ marginTop: 14, display: "flex", flexWrap: "wrap", alignItems: "center", gap: 10 }}>
                <a
                  href={buildResult.pptx_url}
                  download={buildResult.pptx_filename || `${deck.meta.deck_id}.pptx`}
                  onClick={() => onExportDownloaded?.()}
                  className="studio-btn-dark"
                  style={{ textDecoration: "none", background: accentColor, height: 36, padding: "0 16px" }}
                >
                  <Download size={14} /> 下载 PPTX
                </a>

                {!buildResult.audit_report.passed && (
                  <button
                    type="button"
                    className="studio-btn-ghost"
                    disabled={busy}
                    onClick={() => void onBuildPptx(true)}
                    style={{ height: 36, padding: "0 14px", borderColor: "#F59E0B", color: "#B45309", fontWeight: 600 }}
                  >
                    {busy ? "修复中..." : "一键自动修复"}
                  </button>
                )}

                {buildResult.is_memory_blob && (
                  <span style={{ fontSize: 11.5, color: "#15803D", fontWeight: 600 }}>
                    含校徽 · 纯内存编译未落盘
                  </span>
                )}
              </div>

              {syncedUrl && (
                <div style={{ marginTop: 10 }}>
                  <a
                    href={syncedUrl}
                    download
                    style={{ fontSize: 13, color: "var(--oxford-navy)", fontWeight: 600 }}
                  >
                    下载 Word 同步后的 .pptx →
                  </a>
                </div>
              )}

              {isFreeUser && (
                <div
                  style={{
                    marginTop: 14,
                    paddingTop: 12,
                    borderTop: "1px dashed var(--rule-hairline)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 10,
                    flexWrap: "wrap",
                  }}
                >
                  <div style={{ display: "inline-flex", alignItems: "center", gap: 7, fontSize: 12, color: "var(--ink-secondary)" }}>
                    <Coffee size={14} color={accentColor} />
                    <span>{tipCfg?.coffee_tip_text || "小作坊独立维护，如果帮你省了时间，欢迎请作者喝杯咖啡"}</span>
                  </div>
                  <button
                    type="button"
                    className="btn-editorial-ghost"
                    style={{ fontSize: 11.5, padding: "4px 10px" }}
                    onClick={() => setShowTipQr((v) => !v)}
                  >
                    {showTipQr ? "收起赞赏码" : "请喝咖啡"}
                  </button>
                  {showTipQr && (
                    <div style={{ width: "100%", padding: 10, background: "#FFFFFF", border: "1px solid var(--rule-hairline)", borderRadius: 8, fontSize: 11.5, color: "var(--ink-muted)" }}>
                      {tipCfg?.coffee_tip_qr_url ? (
                        <img src={tipCfg.coffee_tip_qr_url} alt="赞赏码" style={{ width: 140, height: 140, objectFit: "contain" }} />
                      ) : (
                        <span>赞赏码可在服务端环境变量 COFFEE_TIP_QR_URL 中配置（感谢您的支持与鼓励）。</span>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
