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
import type { AiConfig, FigureProviderMode } from "../types/aiConfig";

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
  const [showFigKey, setShowFigKey] = useState(false);
  const [byokExpanded, setByokExpanded] = useState(
    initialConfig.provider !== "local" && initialConfig.provider !== "hosted",
  );
  const [shopTipOpen, setShopTipOpen] = useState(false);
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
      const alreadyByok = prevIsByok(draft.provider);
      setDraft((prev) => ({
        ...prev,
        presetId: target.id,
        provider: target.provider,
        baseUrl: alreadyByok ? prev.baseUrl || target.baseUrl : target.baseUrl,
        model: alreadyByok ? prev.model || target.model : target.model,
      }));
    }
  };

  function prevIsByok(p: AiConfig["provider"]): boolean {
    return p === "openai" || p === "gemini" || p === "anthropic";
  }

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
      figureApiKey: draft.figureApiKey.trim(),
      figureBaseUrl: draft.figureBaseUrl.trim(),
      figureModel: draft.figureModel.trim(),
    });
  };

  const isLocalOllama =
    draft.provider === "openai" &&
    (activePreset.allowEmptyKey ||
      draft.baseUrl.toLowerCase().includes("127.0.0.1") ||
      draft.baseUrl.toLowerCase().includes("localhost"));

  const testDisabled =
    testing ||
    activeMode === "local" ||
    (activeMode === "hosted" && !draft.accessCode.trim()) ||
    (activeMode === "byok" && !draft.apiKey.trim() && !isLocalOllama);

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
          maxWidth: 740,
          maxHeight: "90vh",
          overflowY: "auto",
          background: "var(--surface-pure)",
          borderRadius: 12,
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
            padding: "16px 22px",
            borderBottom: "1px solid var(--rule-hairline)",
          }}
        >
          <div>
            <div className="font-serif" style={{ fontSize: 18, fontWeight: 700, color: "var(--ink-primary)", letterSpacing: "-0.01em" }}>
              多模型分析与科研生图引擎设置
            </div>
            <div style={{ fontSize: 11.5, color: "var(--ink-muted)", marginTop: 2 }}>
              支持 Claude · DeepSeek · Gemini · 通义千问 · Kimi · 豆包 · OpenRouter · Ollama 独立路由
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
              borderRadius: 8,
            }}
          >
            {(
              [
                { id: "local", title: "免费基础引擎", sub: "快速本地排布与绘图" },
                { id: "hosted", title: "满血兑换码 (推荐)", sub: "¥4.9 单次 / ¥19.9 畅用" },
                { id: "byok", title: "高级设置", sub: "自带 API Key / 本地模型" },
              ] as Array<{ id: ModeTab; title: string; sub: string }>
            ).map((tab) => {
              const selected = activeMode === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => {
                    handleSelectMode(tab.id);
                    if (tab.id === "byok") setByokExpanded(true);
                  }}
                  style={{
                    textAlign: "left",
                    padding: "9px 12px",
                    borderRadius: 6,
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
                borderRadius: 8,
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 700, color: "var(--ink-primary)" }}>免费基础引擎（快速本地排布与绘图 · 已就绪）</div>
              <div style={{ fontSize: 12, color: "var(--ink-secondary)", lineHeight: 1.75 }}>
                • 4 大科研范式自动适配：无需手动选学科，自动解析 Word/PDF 与无标题杂乱草稿并挖掘实验表格<br />
                • 24 种顶刊多形态图表一键互转：确定性统计检验 + 显著性括号，支持导出科研源码包（含 .svg / .csv / .py）<br />
                • 本地优先处理，文稿不用于模型训练，无需配置任何云端 API Key 即可完整使用
              </div>
              <button
                type="button"
                className="btn-editorial-ghost"
                style={{ alignSelf: "flex-start", fontSize: 11.5, marginTop: 4 }}
                onClick={() => {
                  handleSelectMode("byok");
                  setByokExpanded(true);
                }}
              >
                ▸ 高级设置：自带 API Key / 本地模型
              </button>
            </div>
          )}

          {activeMode === "byok" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: "var(--ink-secondary)" }}>
                  高级设置：自带 API Key / 本地模型（免费使用）
                </div>
                <button
                  type="button"
                  onClick={() => setByokExpanded((v) => !v)}
                  style={{ border: "none", background: "transparent", cursor: "pointer", fontSize: 11, color: "var(--ink-muted)" }}
                >
                  {byokExpanded ? "▾ 收起配置" : "▸ 展开配置"}
                </button>
              </div>
              {byokExpanded && (
                <>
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
                        borderRadius: 7,
                        cursor: "pointer",
                        background: selected ? "#FCFBFA" : "#FFFFFF",
                        border: selected ? `1.5px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
                        <span style={{ fontSize: 12, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)" }}>
                          {preset.name}
                        </span>
                        <span
                          className="font-mono"
                          style={{
                            fontSize: 9.5,
                            padding: "1px 5px",
                            borderRadius: 4,
                            background: selected ? accentColor : "var(--paper-bg)",
                            color: selected ? "#FFFFFF" : "var(--ink-muted)",
                            flexShrink: 0,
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
                  borderRadius: 8,
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <label style={{ fontSize: 12 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                    <span style={{ fontWeight: 600, color: "var(--ink-secondary)" }}>API Key ({activePreset.name})</span>
                    <span style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>
                      {activePreset.allowEmptyKey ? "本地 Ollama 可留空" : "仅保存在当前浏览器本地"}
                    </span>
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

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: draft.provider === "openai" || draft.provider === "anthropic" ? "1.3fr 1fr" : "1fr",
                    gap: 10,
                  }}
                >
                  {(draft.provider === "openai" || draft.provider === "anthropic") && (
                    <label style={{ fontSize: 12 }}>
                      <div style={{ fontWeight: 600, marginBottom: 4, color: "var(--ink-secondary)" }}>
                        {draft.provider === "anthropic" ? "Base URL（官方或 Claude 中转）" : "Base URL"}
                      </div>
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
                            borderRadius: 4,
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

              {/* Independent Scientific Figure & 3D Generation Routing */}
              <div
                style={{
                  padding: 14,
                  background: "#FFFFFF",
                  border: "1px solid var(--rule-hairline)",
                  borderRadius: 8,
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>
                      2. 独立科研生图通道（Word 生图 / 3D 图形摘要）
                    </div>
                    <div style={{ fontSize: 10.5, color: "var(--ink-muted)", marginTop: 2 }}>
                      与文本分析模型解耦：例如用 Claude / DeepSeek 读 Word，同时指定本地 Blender PBR 或云端生图模型
                    </div>
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 6 }}>
                  {(
                    [
                      { id: "local", title: "本地 OriginPro + Blender PBR", sub: "600 DPI 矢量 + Cycles .py" },
                      { id: "gemini", title: "Gemini 图像模型", sub: "Nano Banana / Imagen" },
                      { id: "openai", title: "OpenAI 兼容生图", sub: "gpt-image-1 / 中转站" },
                    ] as Array<{ id: FigureProviderMode; title: string; sub: string }>
                  ).map((fp) => {
                    const active = (draft.figureProvider || "local") === fp.id;
                    return (
                      <button
                        key={fp.id}
                        type="button"
                        onClick={() =>
                          setDraft((prev) => ({
                            ...prev,
                            figureProvider: fp.id,
                            figureModel:
                              fp.id === "gemini"
                                ? prev.figureProvider === "gemini" && prev.figureModel
                                  ? prev.figureModel
                                  : "gemini-2.5-flash-image-preview"
                                : fp.id === "openai"
                                  ? prev.figureProvider === "openai" && prev.figureModel
                                    ? prev.figureModel
                                    : "gpt-image-1"
                                  : "",
                            figureBaseUrl:
                              fp.id === "openai"
                                ? prev.figureBaseUrl || "https://api.openai.com/v1"
                                : "",
                          }))
                        }
                        style={{
                          textAlign: "left",
                          padding: "7px 9px",
                          borderRadius: 6,
                          cursor: "pointer",
                          background: active ? "var(--paper-bg)" : "#FFFFFF",
                          border: active ? `1.5px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                        }}
                      >
                        <div style={{ fontSize: 11.5, fontWeight: 700, color: active ? accentColor : "var(--ink-primary)" }}>
                          {fp.title}
                        </div>
                        <div style={{ fontSize: 10, color: "var(--ink-muted)", marginTop: 2 }}>{fp.sub}</div>
                      </button>
                    );
                  })}
                </div>

                {draft.figureProvider && draft.figureProvider !== "local" && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 8, paddingTop: 4 }}>
                    <label style={{ fontSize: 11.5 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 3 }}>
                        <span style={{ fontWeight: 600, color: "var(--ink-secondary)" }}>
                          生图模型 API Key（留空则复用上方同厂商 Key）
                        </span>
                      </div>
                      <div style={{ display: "flex", gap: 6 }}>
                        <input
                          className="editorial-input"
                          type={showFigKey ? "text" : "password"}
                          value={draft.figureApiKey}
                          onChange={(e) => setDraft({ ...draft, figureApiKey: e.target.value })}
                          placeholder={draft.figureProvider === "gemini" ? "AIza...（选填）" : "sk-...（选填）"}
                          autoComplete="off"
                          style={{ flex: 1, fontFamily: "var(--font-mono)", fontSize: 11.5 }}
                        />
                        <button type="button" className="btn-editorial-ghost" onClick={() => setShowFigKey((v) => !v)} style={{ fontSize: 11 }}>
                          {showFigKey ? "隐藏" : "显示"}
                        </button>
                      </div>
                    </label>
                    <div style={{ display: "grid", gridTemplateColumns: draft.figureProvider === "openai" ? "1.3fr 1fr" : "1fr", gap: 8 }}>
                      {draft.figureProvider === "openai" && (
                        <label style={{ fontSize: 11.5 }}>
                          <div style={{ fontWeight: 600, marginBottom: 3, color: "var(--ink-secondary)" }}>生图 Base URL</div>
                          <input
                            className="editorial-input"
                            value={draft.figureBaseUrl}
                            onChange={(e) => setDraft({ ...draft, figureBaseUrl: e.target.value })}
                            placeholder="https://api.openai.com/v1"
                            style={{ fontFamily: "var(--font-mono)", fontSize: 11.5 }}
                          />
                        </label>
                      )}
                      <label style={{ fontSize: 11.5 }}>
                        <div style={{ fontWeight: 600, marginBottom: 3, color: "var(--ink-secondary)" }}>生图模型名</div>
                        <input
                          className="editorial-input"
                          value={draft.figureModel}
                          onChange={(e) => setDraft({ ...draft, figureModel: e.target.value })}
                          placeholder={draft.figureProvider === "gemini" ? "gemini-2.5-flash-image-preview" : "gpt-image-1"}
                          style={{ fontFamily: "var(--font-mono)", fontSize: 11.5 }}
                        />
                      </label>
                    </div>
                  </div>
                )}
              </div>
                </>
              )}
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
                  <button
                    type="button"
                    className="btn-editorial-ghost"
                    style={{ borderColor: accentColor, color: accentColor }}
                    onClick={() => setShopTipOpen((v) => !v)}
                  >
                    获取兑换码
                  </button>
                </div>

                {shopTipOpen && (
                  <div style={{ padding: 10, borderRadius: 6, background: "#FFFFFF", border: "1px solid var(--rule-hairline)", fontSize: 11.5, color: "var(--ink-secondary)", lineHeight: 1.6 }}>
                    单次省心包（¥4.9，解锁 1 份满血无水印 PPTX + 5 次深度洗图重标）或 30 天畅用码（¥19.9）：支持爱发电 / 面包多 / 小红书自动发卡，付款拿到 PRO-XXXX 填回上方即秒激活。
                  </div>
                )}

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
