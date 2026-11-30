import React, { useEffect, useState } from "react";
import {
  adminGenerateCodes,
  adminListCodes,
  adminSetCodeActive,
  checkAccessCode,
  fetchBillingStatus,
  testAiConnection,
} from "../api/client";
import type { AdminCodeItem, BillingStatus, RedeemCheckResult } from "../api/client";
import { AI_PRESETS, DEFAULT_AI_CONFIG } from "../types/aiConfig";
import type { AiConfig } from "../types/aiConfig";

interface ModelSettingsModalProps {
  open: boolean;
  initialConfig: AiConfig;
  accentColor?: string;
  onClose: () => void;
  onSaved: (cfg: AiConfig) => void;
  onCreditsUpdated?: (credits: number | null) => void;
}

type ModeTab = "local" | "byok" | "hosted";

export const ModelSettingsModal: React.FC<ModelSettingsModalProps> = ({
  open,
  initialConfig,
  accentColor = "var(--nature-crimson)",
  onClose,
  onSaved,
  onCreditsUpdated,
}) => {
  const [draft, setDraft] = useState<AiConfig>(initialConfig);
  const [showKey, setShowKey] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{
    ok: boolean;
    backend: string;
    model: string;
    latency_ms: number;
    message: string;
  } | null>(null);

  const [billingStatus, setBillingStatus] = useState<BillingStatus | null>(null);
  const [checkingCode, setCheckingCode] = useState(false);
  const [redeemResult, setRedeemResult] = useState<RedeemCheckResult | null>(null);

  const [adminOpen, setAdminOpen] = useState(false);
  const [adminSecret, setAdminSecret] = useState("");
  const [adminBusy, setAdminBusy] = useState(false);
  const [adminError, setAdminError] = useState<string | null>(null);
  const [adminCodes, setAdminCodes] = useState<AdminCodeItem[]>([]);
  const [newCount, setNewCount] = useState(5);
  const [newCredits, setNewCredits] = useState(5);
  const [newPrefix, setNewPrefix] = useState("PRO");
  const [newLabel, setNewLabel] = useState("");
  const [newValidDays, setNewValidDays] = useState("");
  const [lastCreatedCodes, setLastCreatedCodes] = useState<string[]>([]);
  const [copiedFlag, setCopiedFlag] = useState(false);

  useEffect(() => {
    if (open) {
      setDraft(initialConfig);
      setTestResult(null);
      setRedeemResult(null);
      setShowKey(false);
      fetchBillingStatus()
        .then((st) => setBillingStatus(st))
        .catch(() => setBillingStatus(null));
      if (initialConfig.provider === "hosted" && initialConfig.accessCode.trim()) {
        checkAccessCode(initialConfig.accessCode.trim())
          .then((res) => {
            setRedeemResult(res);
            onCreditsUpdated?.(res.valid ? res.credits_left : 0);
          })
          .catch(() => {});
      }
    }
  }, [open, initialConfig]);

  if (!open) return null;

  const activeMode: ModeTab = draft.provider === "local" ? "local" : draft.provider === "hosted" ? "hosted" : "byok";
  const byokPresets = AI_PRESETS.filter((p) => p.category === "byok");
  const activePreset = byokPresets.find((p) => p.id === draft.presetId) || byokPresets[0];

  const handleSelectMode = (mode: ModeTab) => {
    setTestResult(null);
    if (mode === "local") {
      setDraft((prev) => ({ ...prev, presetId: "local", provider: "local", baseUrl: "", model: "" }));
    } else if (mode === "hosted") {
      setDraft((prev) => ({ ...prev, presetId: "hosted", provider: "hosted", baseUrl: "", model: "官方 Pro" }));
    } else {
      const target = byokPresets.find((p) => p.id === draft.presetId) || byokPresets[0];
      setDraft((prev) => ({
        ...prev,
        presetId: target.id,
        provider: target.provider,
        baseUrl: prev.provider === "openai" || prev.provider === "gemini" ? prev.baseUrl || target.baseUrl : target.baseUrl,
        model: prev.provider === "openai" || prev.provider === "gemini" ? prev.model || target.model : target.model,
      }));
    }
  };

  const handleSelectByokPreset = (presetId: string) => {
    const p = byokPresets.find((item) => item.id === presetId);
    if (!p) return;
    setTestResult(null);
    setDraft((prev) => ({
      ...prev,
      presetId: p.id,
      provider: p.provider,
      baseUrl: p.baseUrl,
      model: p.model,
      apiKey: prev.provider === p.provider ? prev.apiKey : "",
    }));
  };

  const handleCheckCode = async () => {
    const code = draft.accessCode.trim();
    if (!code) return;
    setCheckingCode(true);
    setRedeemResult(null);
    try {
      const res = await checkAccessCode(code);
      setRedeemResult(res);
      onCreditsUpdated?.(res.valid ? res.credits_left : 0);
    } catch (err) {
      setRedeemResult({
        valid: false,
        code,
        credits_left: 0,
        credits_total: 0,
        active: false,
        expired: false,
        label: "",
        expires_at: null,
        message: String(err),
      });
    } finally {
      setCheckingCode(false);
    }
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await testAiConnection(draft);
      setTestResult(res);
      if (typeof res.credits_left === "number") {
        onCreditsUpdated?.(res.credits_left);
      }
    } catch (err) {
      setTestResult({
        ok: false,
        backend: draft.provider,
        model: draft.model || "unknown",
        latency_ms: 0,
        message: String(err),
      });
    } finally {
      setTesting(false);
    }
  };

  const handleAdminLoad = async () => {
    if (!adminSecret.trim()) {
      setAdminError("请输入管理员密钥");
      return;
    }
    setAdminBusy(true);
    setAdminError(null);
    try {
      const res = await adminListCodes(adminSecret.trim());
      setAdminCodes(res.codes);
    } catch (err) {
      setAdminError(String(err));
    } finally {
      setAdminBusy(false);
    }
  };

  const handleAdminGenerate = async () => {
    if (!adminSecret.trim()) {
      setAdminError("请输入管理员密钥");
      return;
    }
    setAdminBusy(true);
    setAdminError(null);
    setCopiedFlag(false);
    try {
      const validDaysNum = newValidDays.trim() ? Number(newValidDays.trim()) : null;
      const res = await adminGenerateCodes(adminSecret.trim(), {
        count: Math.max(1, Math.min(100, newCount || 1)),
        credits: Math.max(1, Math.min(10000, newCredits || 1)),
        prefix: newPrefix || "PRO",
        label: newLabel.trim(),
        valid_days: validDaysNum && validDaysNum > 0 ? validDaysNum : null,
      });
      setLastCreatedCodes(res.codes.map((c) => `${c.code} (${c.credits_left}次)`));
      const listed = await adminListCodes(adminSecret.trim());
      setAdminCodes(listed.codes);
    } catch (err) {
      setAdminError(String(err));
    } finally {
      setAdminBusy(false);
    }
  };

  const handleToggleCodeActive = async (code: string, nextActive: boolean) => {
    if (!adminSecret.trim()) return;
    setAdminBusy(true);
    setAdminError(null);
    try {
      await adminSetCodeActive(adminSecret.trim(), code, nextActive);
      const listed = await adminListCodes(adminSecret.trim());
      setAdminCodes(listed.codes);
    } catch (err) {
      setAdminError(String(err));
    } finally {
      setAdminBusy(false);
    }
  };

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    onSaved({
      ...draft,
      apiKey: draft.apiKey.trim(),
      accessCode: draft.accessCode.trim().toUpperCase(),
      baseUrl: draft.baseUrl.trim(),
      model: draft.model.trim(),
    });
  };

  const testDisabled =
    testing ||
    activeMode === "local" ||
    (activeMode === "hosted" && !draft.accessCode.trim()) ||
    (activeMode === "byok" && !draft.apiKey.trim());

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(20, 22, 25, 0.48)",
        backdropFilter: "blur(4px)",
        zIndex: 60,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 20,
      }}
    >
      <div
        className="editorial-fade-in"
        style={{
          width: "100%",
          maxWidth: 680,
          maxHeight: "90vh",
          overflowY: "auto",
          background: "var(--surface-pure)",
          borderRadius: 2,
          border: "1px solid var(--rule-hairline)",
          borderTop: `3px solid ${accentColor}`,
          boxShadow: "0 24px 60px rgba(20, 22, 25, 0.22)",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "14px 20px",
            borderBottom: "1px solid var(--rule-strong)",
          }}
        >
          <div>
            <div className="font-serif" style={{ fontSize: 17.5, fontWeight: 700, color: "var(--ink-primary)" }}>
              AI 模型引擎设置
            </div>
            <div style={{ fontSize: 11.5, color: "var(--ink-muted)", marginTop: 2 }}>
              底层排版与图谱渲染规则通用，可随时切换离线引擎或云端大模型
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            style={{ border: "none", background: "transparent", cursor: "pointer", color: "var(--ink-secondary)", fontSize: 20, lineHeight: 1, padding: 4 }}
            aria-label="关闭"
          >
            ×
          </button>
        </div>

        <form onSubmit={handleSave} style={{ padding: 20, display: "flex", flexDirection: "column", gap: 16 }}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(3, 1fr)",
              gap: 4,
              padding: 4,
              background: "var(--paper-bg)",
              border: "1px solid var(--rule-hairline)",
              borderRadius: 2,
            }}
          >
            {(
              [
                { id: "local", title: "免费本地引擎", sub: "零配置离线解析" },
                { id: "byok", title: "自带 API Key", sub: "DeepSeek · 千问 · Gemini" },
                { id: "hosted", title: "官方 Pro 托管", sub: "输入兑换码直连" },
              ] as Array<{ id: ModeTab; title: string; sub: string }>
            ).map((tab) => {
              const selected = activeMode === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => handleSelectMode(tab.id)}
                  style={{
                    textAlign: "left",
                    padding: "9px 11px",
                    borderRadius: 2,
                    border: selected ? `1.5px solid ${accentColor}` : "1px solid transparent",
                    background: selected ? "#FFFFFF" : "transparent",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ fontSize: 12.5, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)" }}>
                    {tab.title}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--ink-muted)", marginTop: 2 }}>{tab.sub}</div>
                </button>
              );
            })}
          </div>

          {activeMode === "local" && (
            <div
              style={{
                padding: 16,
                background: "var(--paper-bg)",
                border: "1px solid var(--rule-hairline)",
                borderRadius: 2,
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 700, color: "var(--ink-primary)" }}>本地科研规划与制图引擎（已就绪）</div>
              <div style={{ fontSize: 12, color: "var(--ink-secondary)", lineHeight: 1.7 }}>
                • 自动识别 6 大学科并提取 Word / PDF 大纲、真实表格与 2D/3D 分子结构<br />
                • 内置 19 类 600 DPI 定量图表、11 类原生矢量机制图与 PDF 多子图裁切<br />
                • 数据完全在当前服务器/本地处理，无需外发云端 API Key
              </div>
            </div>
          )}

          {activeMode === "byok" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 7 }}>
                {byokPresets.map((preset) => {
                  const selected = activePreset.id === preset.id;
                  return (
                    <button
                      key={preset.id}
                      type="button"
                      onClick={() => handleSelectByokPreset(preset.id)}
                      style={{
                        textAlign: "left",
                        padding: "8px 10px",
                        borderRadius: 2,
                        cursor: "pointer",
                        background: selected ? "#FCFBFA" : "#FFFFFF",
                        border: selected ? `1.5px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
                        <span style={{ fontSize: 12.5, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)" }}>
                          {preset.name}
                        </span>
                        <span
                          className="font-mono"
                          style={{
                            fontSize: 9.5,
                            padding: "1px 5px",
                            background: selected ? accentColor : "var(--paper-bg)",
                            color: selected ? "#FFFFFF" : "var(--ink-muted)",
                          }}
                        >
                          {preset.badge}
                        </span>
                      </div>
                      <div style={{ fontSize: 10.5, color: "var(--ink-muted)", marginTop: 3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {preset.description}
                      </div>
                    </button>
                  );
                })}
              </div>

              <div
                style={{
                  padding: 14,
                  background: "var(--paper-bg)",
                  border: "1px solid var(--rule-hairline)",
                  borderRadius: 2,
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <label style={{ fontSize: 12 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                    <span style={{ fontWeight: 600, color: "var(--ink-secondary)" }}>API Key ({activePreset.name})</span>
                    <span style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>仅保存在当前浏览器本地</span>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <input
                      className="editorial-input"
                      type={showKey ? "text" : "password"}
                      value={draft.apiKey}
                      onChange={(e) => setDraft({ ...draft, apiKey: e.target.value })}
                      placeholder={activePreset.keyPlaceholder || "API Key"}
                      autoComplete="off"
                      style={{ flex: 1, fontFamily: "var(--font-mono)" }}
                    />
                    <button type="button" className="btn-editorial-ghost" onClick={() => setShowKey((v) => !v)} style={{ fontSize: 11.5 }}>
                      {showKey ? "隐藏" : "显示"}
                    </button>
                  </div>
                </label>

                <div style={{ display: "grid", gridTemplateColumns: draft.provider === "openai" ? "1.3fr 1fr" : "1fr", gap: 10 }}>
                  {draft.provider === "openai" && (
                    <label style={{ fontSize: 12 }}>
                      <div style={{ fontWeight: 600, marginBottom: 4, color: "var(--ink-secondary)" }}>Base URL</div>
                      <input
                        className="editorial-input"
                        value={draft.baseUrl}
                        onChange={(e) => setDraft({ ...draft, baseUrl: e.target.value })}
                        placeholder={activePreset.baseUrl}
                        style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}
                      />
                    </label>
                  )}
                  <label style={{ fontSize: 12 }}>
                    <div style={{ fontWeight: 600, marginBottom: 4, color: "var(--ink-secondary)" }}>模型名称</div>
                    <input
                      className="editorial-input"
                      value={draft.model}
                      onChange={(e) => setDraft({ ...draft, model: e.target.value })}
                      placeholder={activePreset.model}
                      style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}
                    />
                  </label>
                </div>

                {activePreset.recommendedModels && activePreset.recommendedModels.length > 0 && (
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                    <span style={{ fontSize: 11, color: "var(--ink-muted)" }}>常用模型：</span>
                    {activePreset.recommendedModels.map((mName) => {
                      const active = draft.model.trim() === mName;
                      return (
                        <button
                          key={mName}
                          type="button"
                          onClick={() => setDraft({ ...draft, model: mName })}
                          className="font-mono"
                          style={{
                            fontSize: 10.5,
                            padding: "2px 7px",
                            borderRadius: 2,
                            cursor: "pointer",
                            border: active ? `1px solid ${accentColor}` : "1px solid #DCD8CF",
                            background: active ? accentColor : "#FFFFFF",
                            color: active ? "#FFFFFF" : "var(--ink-secondary)",
                          }}
                        >
                          {mName}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          )}

          {activeMode === "hosted" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div
                style={{
                  padding: 14,
                  background: "var(--paper-bg)",
                  border: "1px solid var(--rule-hairline)",
                  borderRadius: 2,
                  display: "flex",
                  flexDirection: "column",
                  gap: 9,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>官方托管兑换码</span>
                  {billingStatus && (
                    <span className="font-mono" style={{ fontSize: 11, color: billingStatus.hosted_ai_enabled ? "var(--audit-sage)" : "var(--nature-crimson)" }}>
                      {billingStatus.hosted_ai_enabled ? billingStatus.model_label : "服务端未配置官方 Key"}
                    </span>
                  )}
                </div>

                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    className="editorial-input"
                    value={draft.accessCode}
                    onChange={(e) => {
                      setDraft({ ...draft, accessCode: e.target.value.toUpperCase() });
                      setRedeemResult(null);
                    }}
                    placeholder="PRO-XXXX-XXXX"
                    autoComplete="off"
                    style={{ flex: 1, fontFamily: "var(--font-mono)" }}
                  />
                  <button
                    type="button"
                    className="btn-editorial-ghost"
                    disabled={checkingCode || !draft.accessCode.trim()}
                    onClick={handleCheckCode}
                  >
                    {checkingCode ? "查询中..." : "查询余额"}
                  </button>
                </div>

                {redeemResult && (
                  <div style={{ fontSize: 12, fontWeight: 600, color: redeemResult.valid ? "var(--audit-sage)" : "var(--nature-crimson)" }}>
                    {redeemResult.message}
                  </div>
                )}
              </div>

              {/* Free vs Pro Feature Tier Matrix */}
              <div
                style={{
                  padding: 12,
                  background: "#FFFFFF",
                  border: "1px solid var(--rule-hairline)",
                  borderRadius: 6,
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                }}
              >
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>
                  免费基础权益 vs. Pro 专属解锁功能
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                  {(billingStatus?.feature_tiers && billingStatus.feature_tiers.length > 0
                    ? billingStatus.feature_tiers
                    : [
                        { id: "templates_10palettes", name: "三大期刊模板 & 10 大顶刊配色", tier: "free" as const, badge: "免费可用", desc: "纯白刊版骨架与本地规则重排" },
                        { id: "word_pptx_compile", name: "本地大纲解析与原生 PPTX 导出", tier: "free" as const, badge: "免费可用", desc: "含矢量图表、CDXML/SDF 源码与视觉质检" },
                        { id: "lit_splitter", name: "文献 PDF 多面板智能拆图", tier: "free" as const, badge: "免费可用", desc: "自动切分 (a)(b)(c) 子图并一键插页" },
                        { id: "cloud_llm_plan", name: "AI 深度论文总结与多页逻辑规划", tier: "pro" as const, badge: "Pro 解锁", desc: "精准提炼课题机理、数据对照与全套排篇" },
                        { id: "paper_to_figure", name: "论文生成发表级配图 (科研生图)", tier: "pro" as const, badge: "Pro 解锁", desc: "一键产出机制图、600 DPI 统计图与 Prompt" },
                        { id: "ai_3d_art", name: "BioRender / C4D 3D 图形摘要", tier: "pro" as const, badge: "Pro 解锁", desc: "高定微界面 3D 渲染与 Alpha 抠图嵌入" },
                      ]
                  ).map((item) => {
                    const isPro = item.tier === "pro";
                    return (
                      <div
                        key={item.id}
                        style={{
                          padding: "8px 10px",
                          borderRadius: 6,
                          border: `1px solid ${isPro ? "#E2D6B5" : "#E2E8F0"}`,
                          background: isPro ? "#FFFDF7" : "#F8FAFC",
                          display: "flex",
                          flexDirection: "column",
                          gap: 3,
                        }}
                      >
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                          <span style={{ fontSize: 11.5, fontWeight: 700, color: "#0F172A" }}>{item.name}</span>
                          <span
                            className="font-mono"
                            style={{
                              fontSize: 9.5,
                              fontWeight: 700,
                              padding: "1px 5px",
                              borderRadius: 4,
                              background: isPro ? "#FEF3C7" : "#E2E8F0",
                              color: isPro ? "#92400E" : "#334155",
                              flexShrink: 0,
                            }}
                          >
                            {item.badge}
                          </span>
                        </div>
                        <div style={{ fontSize: 10.5, color: "#64748B", lineHeight: 1.4 }}>{item.desc}</div>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div style={{ borderTop: "1px dashed var(--rule-hairline)", paddingTop: 8 }}>
                <button
                  type="button"
                  onClick={() => setAdminOpen((v) => !v)}
                  style={{
                    background: "transparent",
                    border: "none",
                    padding: 0,
                    cursor: "pointer",
                    fontSize: 11.5,
                    fontWeight: 600,
                    color: "var(--ink-muted)",
                  }}
                >
                  {adminOpen ? "▾ 收起站长发码管理" : "▸ 站长发码管理"}
                </button>

                {adminOpen && (
                  <div style={{ marginTop: 10, padding: 12, background: "#FAF8F5", border: "1px solid var(--rule-hairline)", display: "flex", flexDirection: "column", gap: 10 }}>
                    <div style={{ display: "flex", gap: 8 }}>
                      <input
                        className="editorial-input"
                        type="password"
                        value={adminSecret}
                        onChange={(e) => setAdminSecret(e.target.value)}
                        placeholder="ADMIN_SECRET"
                        style={{ flex: 1, fontFamily: "var(--font-mono)" }}
                      />
                      <button type="button" className="btn-editorial-ghost" disabled={adminBusy} onClick={handleAdminLoad} style={{ fontSize: 12 }}>
                        列表
                      </button>
                    </div>

                    <div style={{ display: "grid", gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: 8 }}>
                      <label style={{ fontSize: 11 }}>
                        <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>前缀</div>
                        <select className="editorial-select" value={newPrefix} onChange={(e) => setNewPrefix(e.target.value)}>
                          {(billingStatus?.code_prefixes && billingStatus.code_prefixes.length > 0
                            ? billingStatus.code_prefixes
                            : [
                                { prefix: "PRO", label: "标准 Pro 码", channel: "站内兑换" },
                                { prefix: "XHS", label: "小红书引流码", channel: "小红书" },
                                { prefix: "LAB", label: "课题组团购码", channel: "课题组" },
                              ]
                          ).map((cp) => (
                            <option key={cp.prefix} value={cp.prefix}>
                              {cp.prefix} · {cp.label}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label style={{ fontSize: 11 }}>
                        <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>数量</div>
                        <input className="editorial-input" type="number" min={1} max={100} value={newCount} onChange={(e) => setNewCount(Number(e.target.value))} />
                      </label>
                      <label style={{ fontSize: 11 }}>
                        <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>次数</div>
                        <input className="editorial-input" type="number" min={1} max={10000} value={newCredits} onChange={(e) => setNewCredits(Number(e.target.value))} />
                      </label>
                      <label style={{ fontSize: 11 }}>
                        <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>标签</div>
                        <input className="editorial-input" value={newLabel} onChange={(e) => setNewLabel(e.target.value)} placeholder="5次卡" />
                      </label>
                      <label style={{ fontSize: 11 }}>
                        <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>天数</div>
                        <input className="editorial-input" type="number" min={1} value={newValidDays} onChange={(e) => setNewValidDays(e.target.value)} placeholder="30" />
                      </label>
                    </div>

                    <div style={{ display: "flex", gap: 8 }}>
                      <button type="button" className="btn-editorial-primary" disabled={adminBusy} onClick={handleAdminGenerate} style={{ fontSize: 12 }}>
                        生成兑换码
                      </button>
                      {lastCreatedCodes.length > 0 && (
                        <button
                          type="button"
                          className="btn-editorial-ghost"
                          style={{ fontSize: 12 }}
                          onClick={() => {
                            navigator.clipboard?.writeText(lastCreatedCodes.join("\n"));
                            setCopiedFlag(true);
                          }}
                        >
                          {copiedFlag ? "已复制" : "复制"}
                        </button>
                      )}
                    </div>

                    {adminError && <div style={{ fontSize: 12, color: "var(--nature-crimson)" }}>{adminError}</div>}

                    {lastCreatedCodes.length > 0 && (
                      <div className="font-mono" style={{ padding: 8, background: "#FFF", border: "1px solid var(--rule-hairline)", fontSize: 11, whiteSpace: "pre-wrap" }}>
                        {lastCreatedCodes.join("\n")}
                      </div>
                    )}

                    {adminCodes.length > 0 && (
                      <div style={{ maxHeight: 150, overflowY: "auto", border: "1px solid var(--rule-hairline)", background: "#FFF" }}>
                        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 11 }}>
                          <thead>
                            <tr style={{ background: "var(--paper-bg)", textAlign: "left" }}>
                              <th style={{ padding: "5px 8px" }}>兑换码</th>
                              <th style={{ padding: "5px 8px" }}>余/总</th>
                              <th style={{ padding: "5px 8px" }}>状态</th>
                              <th style={{ padding: "5px 8px" }}>操作</th>
                            </tr>
                          </thead>
                          <tbody>
                            {adminCodes.map((row) => (
                              <tr key={row.code} style={{ borderTop: "1px solid var(--rule-hairline)" }}>
                                <td className="font-mono" style={{ padding: "5px 8px" }}>{row.code}</td>
                                <td className="font-mono" style={{ padding: "5px 8px" }}>{row.credits_left}/{row.credits_total}</td>
                                <td style={{ padding: "5px 8px" }}>{!row.active ? "停用" : row.expired ? "过期" : row.credits_left <= 0 ? "用尽" : "有效"}</td>
                                <td style={{ padding: "5px 8px" }}>
                                  <button type="button" className="btn-editorial-ghost" style={{ padding: "2px 6px", fontSize: 10.5 }} onClick={() => handleToggleCodeActive(row.code, !row.active)}>
                                    {row.active ? "停用" : "启用"}
                                  </button>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {activeMode !== "local" && (
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <button type="button" className="btn-editorial-ghost" disabled={testDisabled} onClick={handleTest} style={{ fontSize: 12 }}>
                {testing ? "正在测试连通性..." : "测试模型连接"}
              </button>
              {testResult && (
                <span
                  style={{
                    fontSize: 11.5,
                    fontWeight: 600,
                    padding: "3px 9px",
                    borderRadius: 2,
                    background: testResult.ok ? "#EBF5F0" : "#FDF2F2",
                    color: testResult.ok ? "var(--audit-sage)" : "var(--nature-crimson)",
                    border: `1px solid ${testResult.ok ? "#B7DEC9" : "#E5B4B4"}`,
                  }}
                >
                  {testResult.message}
                  {testResult.ok && testResult.latency_ms > 0 ? ` · ${testResult.latency_ms} ms` : ""}
                </span>
              )}
            </div>
          )}

          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", paddingTop: 12, borderTop: "1px solid var(--rule-hairline)" }}>
            <button
              type="button"
              className="btn-editorial-ghost"
              style={{ fontSize: 12 }}
              onClick={() => {
                setDraft(DEFAULT_AI_CONFIG);
                setTestResult(null);
                setRedeemResult(null);
              }}
            >
              恢复本地引擎
            </button>
            <div style={{ display: "flex", gap: 8 }}>
              <button type="button" className="btn-editorial-ghost" onClick={onClose}>
                取消
              </button>
              <button type="submit" className="btn-editorial-primary" style={{ background: accentColor, borderColor: accentColor }}>
                保存设置
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};
