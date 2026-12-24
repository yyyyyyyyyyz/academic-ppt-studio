import React, { useEffect, useState } from "react";
import {
  checkAccessCode,
  fetchBillingStatus,
  fetchProviderModels,
  testAiConnection,
} from "../api/client";
import type { BillingStatus, RedeemCheckResult } from "../api/client";
import { trackFunnelEvent } from "../api/v6Client";
import { AI_PRESETS, DEFAULT_AI_CONFIG } from "../types/aiConfig";
import type { AiConfig, FigureProviderMode } from "../types/aiConfig";

interface ModelSettingsModalProps {
  open: boolean;
  initialConfig: AiConfig;
  initialModeTab?: "local" | "byok" | "hosted";
  accentColor?: string;
  onClose: () => void;
  onSaved: (cfg: AiConfig) => void;
  onCreditsUpdated?: (credits: number | null) => void;
}

type ModeTab = "local" | "byok" | "hosted";

export const ModelSettingsModal: React.FC<ModelSettingsModalProps> = ({
  open,
  initialConfig,
  initialModeTab,
  accentColor = "var(--nature-crimson)",
  onClose,
  onSaved,
  onCreditsUpdated,
}) => {
  const [draft, setDraft] = useState<AiConfig>(initialConfig);
  const [showKey, setShowKey] = useState(false);
  const [showFigKey, setShowFigKey] = useState(false);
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
  const [liveTextModels, setLiveTextModels] = useState<string[]>([]);
  const [loadingTextModels, setLoadingTextModels] = useState(false);
  const [textModelsMsg, setTextModelsMsg] = useState<string | null>(null);
  const [liveFigureModels, setLiveFigureModels] = useState<string[]>([]);
  const [loadingFigureModels, setLoadingFigureModels] = useState(false);
  const [figureModelsMsg, setFigureModelsMsg] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      let nextDraft = initialConfig;
      if (initialModeTab === "byok" && (initialConfig.provider === "local" || initialConfig.provider === "hosted")) {
        const firstByok = AI_PRESETS.find((p) => p.category === "byok");
        if (firstByok) {
          nextDraft = {
            ...initialConfig,
            presetId: firstByok.id,
            provider: firstByok.provider,
            baseUrl: firstByok.baseUrl,
            model: firstByok.model,
          };
        }
      } else if (initialModeTab === "hosted" && initialConfig.provider !== "hosted") {
        nextDraft = { ...initialConfig, presetId: "hosted", provider: "hosted", baseUrl: "", model: "官方 Pro" };
      }
      setDraft(nextDraft);
      setTestResult(null);
      setRedeemResult(null);
      setLiveTextModels([]);
      setTextModelsMsg(null);
      setLiveFigureModels([]);
      setFigureModelsMsg(null);
      setShowKey(false);
      fetchBillingStatus()
        .then((st) => setBillingStatus(st))
        .catch(() => setBillingStatus(null));
      if (nextDraft.provider === "hosted" && nextDraft.accessCode.trim()) {
        checkAccessCode(nextDraft.accessCode.trim())
          .then((res) => {
            setRedeemResult(res);
            onCreditsUpdated?.(res.valid ? res.credits_left : 0);
          })
          .catch(() => {});
      }
    }
  }, [open, initialConfig, initialModeTab]);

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
    setLiveTextModels([]);
    setTextModelsMsg(null);
    setDraft((prev) => ({
      ...prev,
      presetId: p.id,
      provider: p.provider,
      baseUrl: p.baseUrl,
      model: p.model,
      apiKey: prev.provider === p.provider ? prev.apiKey : "",
    }));
  };

  const handleFetchModels = async (forFigure: boolean) => {
    if (forFigure) {
      setLoadingFigureModels(true);
      setFigureModelsMsg(null);
    } else {
      setLoadingTextModels(true);
      setTextModelsMsg(null);
    }
    try {
      const res = await fetchProviderModels(draft, forFigure);
      if (forFigure) {
        setLiveFigureModels(res.models || []);
        setFigureModelsMsg(res.ok ? `已拉取 ${res.models.length} 个可用模型` : res.message);
      } else {
        setLiveTextModels(res.models || []);
        setTextModelsMsg(res.ok ? `已拉取 ${res.models.length} 个可用模型` : res.message);
      }
    } catch (err) {
      const msg = String(err);
      if (forFigure) setFigureModelsMsg(msg);
      else setTextModelsMsg(msg);
    } finally {
      if (forFigure) setLoadingFigureModels(false);
      else setLoadingTextModels(false);
    }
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
        zIndex: 90,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 20,
      }}
    >
      <div
        className="studio-modal-shell"
        style={{
          width: "100%",
          maxWidth: 720,
          maxHeight: "88vh",
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
          background: "#FFFFFF",
          isolation: "isolate",
          borderRadius: 20,
          border: "1px solid rgba(15, 23, 42, 0.09)",
          boxShadow: "var(--shadow-lg)",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "14px 20px",
            borderBottom: "1px solid #E5E7EB",
            flexShrink: 0,
            background: "#FFFFFF",
          }}
        >
          <div style={{ fontSize: 15.5, fontWeight: 600, color: "#111827", letterSpacing: "-0.015em" }}>
            模型与 API 设置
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

        <form onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
          <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: "18px 20px 36px", display: "flex", flexDirection: "column", gap: 15 }}>
          <div
            className="mobile-stack-grid"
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
                { id: "local", title: "基础版", sub: "本地绘图与模板，免费使用" },
                { id: "hosted", title: "Pro 兑换码", sub: "解锁 Word 成稿与深度洗图" },
                { id: "byok", title: "自带 API", sub: "填入自有 Key 直接调用" },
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
                    padding: "9px 12px",
                    borderRadius: 6,
                    border: selected ? `1.5px solid ${accentColor}` : "1px solid transparent",
                    background: selected ? "#FFFFFF" : "transparent",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ fontSize: 13, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)" }}>
                    {tab.title}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--ink-muted)", marginTop: 2, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {tab.sub}
                  </div>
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
                gap: 10,
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 600, color: "var(--ink-primary)" }}>
                本地绘图与模板，免费使用
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {["10 套纯白模板", "24 种统计图表", "原生 PPTX 导出"].map((tag) => (
                  <span
                    key={tag}
                    style={{
                      fontSize: 11.5,
                      padding: "4px 10px",
                      borderRadius: 6,
                      background: "#FFFFFF",
                      border: "1px solid var(--rule-hairline)",
                      color: "var(--ink-secondary)",
                      fontWeight: 500,
                    }}
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </div>
          )}

          {activeMode === "byok" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ fontSize: 11.5, fontWeight: 700, color: "var(--ink-secondary)" }}>
                选择模型服务商（Key 仅存本地）
              </div>
              <div className="mobile-stack-grid" style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 8 }}>
                {byokPresets.map((preset) => {
                  const selected = activePreset.id === preset.id;
                  return (
                    <button
                      key={preset.id}
                      type="button"
                      title={preset.description}
                      onClick={() => handleSelectByokPreset(preset.id)}
                      style={{
                        minWidth: 0,
                        textAlign: "left",
                        padding: "9px 12px",
                        borderRadius: 8,
                        cursor: "pointer",
                        background: selected ? "#F9FAFB" : "#FFFFFF",
                        border: selected ? "1.5px solid #0F0F0F" : "1px solid #E5E7EB",
                        display: "flex",
                        flexDirection: "column",
                        justifyContent: "flex-start",
                        gap: 2,
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4, minWidth: 0 }}>
                        <span style={{ fontSize: 12, fontWeight: 700, color: selected ? accentColor : "var(--ink-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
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
                      <div
                        style={{
                          fontSize: 10.5,
                          color: "var(--ink-muted)",
                          marginTop: 3,
                          lineHeight: 1.38,
                          whiteSpace: "normal",
                          wordBreak: "break-word",
                          display: "-webkit-box",
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: "vertical",
                          overflow: "hidden",
                        }}
                      >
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
                  className="mobile-stack-grid"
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
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                      <span style={{ fontWeight: 600, color: "var(--ink-secondary)" }}>模型名称</span>
                      <button
                        type="button"
                        onClick={() => handleFetchModels(false)}
                        disabled={loadingTextModels}
                        style={{
                          fontSize: 10.5,
                          padding: "1px 7px",
                          borderRadius: 4,
                          border: "1px solid #DCD8CF",
                          background: "#FAFAF8",
                          color: "var(--ink-secondary)",
                          cursor: loadingTextModels ? "wait" : "pointer",
                        }}
                      >
                        {loadingTextModels ? "拉取中..." : "拉取最新模型"}
                      </button>
                    </div>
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
                {(textModelsMsg || liveTextModels.length > 0) && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                    {textModelsMsg && (
                      <div style={{ fontSize: 11, color: liveTextModels.length > 0 ? "#166534" : "#9A3412" }}>
                        {textModelsMsg}
                      </div>
                    )}
                    {liveTextModels.length > 0 && (
                      <div style={{ display: "flex", alignItems: "center", gap: 5, flexWrap: "wrap", maxHeight: 84, overflowY: "auto" }}>
                        {liveTextModels.slice(0, 24).map((mName) => {
                          const active = draft.model.trim() === mName;
                          return (
                            <button
                              key={`live-${mName}`}
                              type="button"
                              onClick={() => setDraft({ ...draft, model: mName })}
                              className="font-mono"
                              style={{
                                fontSize: 10.5,
                                padding: "2px 7px",
                                borderRadius: 4,
                                cursor: "pointer",
                                border: active ? `1px solid ${accentColor}` : "1px solid #C8D6CE",
                                background: active ? accentColor : "#F5FAF7",
                                color: active ? "#FFFFFF" : "#1F4D37",
                              }}
                            >
                              {mName}
                            </button>
                          );
                        })}
                      </div>
                    )}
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
                  <div style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>
                    独立生图通道（Seedream 5.5 / Nano Banana 3 / GPT-Image 2.6）
                  </div>
                </div>

                <div className="mobile-stack-grid" style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: 6 }}>
                  {(
                    [
                      {
                        key: "local",
                        provider: "local",
                        title: "未启用云端生图",
                        sub: "仅开放本地统计图 / ChemDraw",
                        baseUrl: "",
                        model: "",
                      },
                      {
                        key: "volc_seedream",
                        provider: "openai",
                        title: "火山方舟 Seedream 5.5",
                        sub: "doubao-seedream-5-5-261028",
                        baseUrl: "https://ark.cn-beijing.volces.com/api/v3",
                        model: "doubao-seedream-5-5-261028",
                      },
                      {
                        key: "gemini",
                        provider: "gemini",
                        title: "Gemini Nano Banana 3",
                        sub: "gemini-nano-banana-3",
                        baseUrl: "",
                        model: "gemini-nano-banana-3",
                      },
                      {
                        key: "openai",
                        provider: "openai",
                        title: "OpenAI GPT-Image 2.6",
                        sub: "gpt-image-2.6-sunburst / 中转站",
                        baseUrl: "https://api.openai.com/v1",
                        model: "gpt-image-2.6-sunburst",
                      },
                    ] as Array<{
                      key: string;
                      provider: FigureProviderMode;
                      title: string;
                      sub: string;
                      baseUrl: string;
                      model: string;
                    }>
                  ).map((fp) => {
                    const isVolcSelected =
                      draft.figureProvider === "openai" &&
                      (draft.figureBaseUrl.includes("volces.com") || draft.figureModel.toLowerCase().includes("seedream"));
                    const active =
                      fp.key === "local"
                        ? (draft.figureProvider || "local") === "local"
                        : fp.key === "volc_seedream"
                          ? isVolcSelected
                          : fp.key === "gemini"
                            ? draft.figureProvider === "gemini"
                            : draft.figureProvider === "openai" && !isVolcSelected;
                    return (
                      <button
                        key={fp.key}
                        type="button"
                        onClick={() => {
                          setLiveFigureModels([]);
                          setFigureModelsMsg(null);
                          setDraft((prev) => ({
                            ...prev,
                            figureProvider: fp.provider,
                            figureModel: fp.model,
                            figureBaseUrl: fp.baseUrl,
                          }));
                        }}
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
                          placeholder={draft.figureProvider === "gemini" ? "AIza...（选填）" : "sk- / Ark API Key（选填）"}
                          autoComplete="off"
                          style={{ flex: 1, fontFamily: "var(--font-mono)", fontSize: 11.5 }}
                        />
                        <button type="button" className="btn-editorial-ghost" onClick={() => setShowFigKey((v) => !v)} style={{ fontSize: 11 }}>
                          {showFigKey ? "隐藏" : "显示"}
                        </button>
                      </div>
                    </label>
                    <div className="mobile-stack-grid" style={{ display: "grid", gridTemplateColumns: draft.figureProvider === "openai" ? "1.3fr 1fr" : "1fr", gap: 8 }}>
                      {draft.figureProvider === "openai" && (
                        <label style={{ fontSize: 11.5 }}>
                          <div style={{ fontWeight: 600, marginBottom: 3, color: "var(--ink-secondary)" }}>生图 Base URL</div>
                          <input
                            className="editorial-input"
                            value={draft.figureBaseUrl}
                            onChange={(e) => setDraft({ ...draft, figureBaseUrl: e.target.value })}
                            placeholder="https://ark.cn-beijing.volces.com/api/v3"
                            style={{ fontFamily: "var(--font-mono)", fontSize: 11.5 }}
                          />
                        </label>
                      )}
                      <label style={{ fontSize: 11.5 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 3 }}>
                          <span style={{ fontWeight: 600, color: "var(--ink-secondary)" }}>生图模型名</span>
                          <button
                            type="button"
                            onClick={() => handleFetchModels(true)}
                            disabled={loadingFigureModels}
                            style={{
                              fontSize: 10,
                              padding: "1px 6px",
                              borderRadius: 4,
                              border: "1px solid #DCD8CF",
                              background: "#FAFAF8",
                              color: "var(--ink-secondary)",
                              cursor: loadingFigureModels ? "wait" : "pointer",
                            }}
                          >
                            {loadingFigureModels ? "拉取中..." : "拉取生图模型"}
                          </button>
                        </div>
                        <input
                          className="editorial-input"
                          value={draft.figureModel}
                          onChange={(e) => setDraft({ ...draft, figureModel: e.target.value })}
                          placeholder={draft.figureProvider === "gemini" ? "gemini-nano-banana-3" : "doubao-seedream-5-5-261028"}
                          style={{ fontFamily: "var(--font-mono)", fontSize: 11.5 }}
                        />
                      </label>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 5, flexWrap: "wrap" }}>
                      <span style={{ fontSize: 10.5, color: "var(--ink-muted)" }}>推荐生图模型：</span>
                      {(draft.figureProvider === "gemini"
                        ? ["gemini-nano-banana-3", "imagen-4.0-generate-001"]
                        : [
                            "doubao-seedream-5-5-261028",
                            "dola-seedream-5-0-pro-260628",
                            "dola-seedream-5-0-flash-260915",
                            "gpt-image-2.6-sunburst",
                            "gpt-image-2.6-flare",
                          ]
                      ).map((mName) => {
                        const active = draft.figureModel.trim() === mName;
                        return (
                          <button
                            key={`fig-${mName}`}
                            type="button"
                            onClick={() => setDraft({ ...draft, figureModel: mName })}
                            className="font-mono"
                            style={{
                              fontSize: 10,
                              padding: "2px 6px",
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
                    {(figureModelsMsg || liveFigureModels.length > 0) && (
                      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                        {figureModelsMsg && (
                          <div style={{ fontSize: 10.5, color: liveFigureModels.length > 0 ? "#166534" : "#9A3412" }}>
                            {figureModelsMsg}
                          </div>
                        )}
                        {liveFigureModels.length > 0 && (
                          <div style={{ display: "flex", alignItems: "center", gap: 5, flexWrap: "wrap", maxHeight: 72, overflowY: "auto" }}>
                            {liveFigureModels.slice(0, 20).map((mName) => {
                              const active = draft.figureModel.trim() === mName;
                              return (
                                <button
                                  key={`live-fig-${mName}`}
                                  type="button"
                                  onClick={() => setDraft({ ...draft, figureModel: mName })}
                                  className="font-mono"
                                  style={{
                                    fontSize: 10,
                                    padding: "2px 6px",
                                    borderRadius: 4,
                                    cursor: "pointer",
                                    border: active ? `1px solid ${accentColor}` : "1px solid #C8D6CE",
                                    background: active ? accentColor : "#F5FAF7",
                                    color: active ? "#FFFFFF" : "#1F4D37",
                                  }}
                                >
                                  {mName}
                                </button>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    )}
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
                    placeholder="PRO-XXXX-XXXX / PACK-XXXX-XXXX / PASS-XXXX-XXXX"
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
                    onClick={() => {
                      trackFunnelEvent("click_get_code");
                      setShopTipOpen((v) => !v);
                    }}
                  >
                    获取兑换码
                  </button>
                </div>

                {shopTipOpen && (
                  <div style={{ padding: 10, borderRadius: 6, background: "#FFFFFF", border: "1px solid var(--rule-hairline)", fontSize: 11.5, color: "var(--ink-secondary)", lineHeight: 1.6 }}>
                    单次省心包（¥4.9，PACK 码）或 30 天畅用码（¥19.9，PASS 码）及通用次数码（PRO 码）：付款后填入上方输入框即秒激活。
                  </div>
                )}

                {redeemResult && (
                  <div style={{ fontSize: 12, fontWeight: 600, color: redeemResult.valid ? "var(--audit-sage)" : "var(--nature-crimson)" }}>
                    {redeemResult.message}
                  </div>
                )}
              </div>

              <div
                style={{
                  padding: "12px 14px",
                  background: "#FFFFFF",
                  border: "1px solid var(--rule-hairline)",
                  borderRadius: 8,
                  display: "flex",
                  flexDirection: "column",
                  gap: 8,
                }}
              >
                <div style={{ fontSize: 12.5, fontWeight: 600, color: "var(--ink-primary)" }}>
                  Word / PDF 本地解析永久免费，Pro 解锁云端 AI 增强
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {["AI 智能提炼与润色", "深度洗图重标 Pro", "答辩追问与讲稿"].map((tag) => (
                    <span
                      key={tag}
                      style={{
                        fontSize: 11.5,
                        padding: "4px 10px",
                        borderRadius: 6,
                        background: "var(--paper-bg)",
                        border: "1px solid var(--rule-hairline)",
                        color: "var(--ink-secondary)",
                        fontWeight: 500,
                      }}
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeMode !== "local" && testResult && (
            <div
              style={{
                fontSize: 12,
                fontWeight: 500,
                padding: "7px 11px",
                borderRadius: 8,
                background: testResult.ok ? "#ECFDF5" : "#FEF2F2",
                color: testResult.ok ? "#047857" : "#B91C1C",
                border: `1px solid ${testResult.ok ? "#A7F3D0" : "#FECACA"}`,
              }}
            >
              {testResult.message}
              {testResult.ok && testResult.latency_ms > 0 ? ` · ${testResult.latency_ms} ms` : ""}
            </div>
          )}

          </div>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
              padding: "12px 20px",
              borderTop: "1px solid #E5E7EB",
              background: "#FFFFFF",
              flexShrink: 0,
              flexWrap: "wrap",
            }}
          >
            <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
              <button
                type="button"
                className="studio-btn-ghost"
                style={{ height: 32, fontSize: 12, padding: "0 11px" }}
                onClick={() => {
                  setDraft(DEFAULT_AI_CONFIG);
                  setTestResult(null);
                  setRedeemResult(null);
                }}
              >
                恢复本地
              </button>
              {activeMode !== "local" && (
                <button
                  type="button"
                  className="studio-btn-ghost"
                  disabled={testDisabled}
                  onClick={handleTest}
                  style={{ height: 32, fontSize: 12, padding: "0 12px" }}
                >
                  {testing ? "测试中…" : "测试模型连接"}
                </button>
              )}
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button type="button" className="studio-btn-ghost" style={{ height: 32, fontSize: 12 }} onClick={onClose}>
                取消
              </button>
              <button type="submit" className="studio-btn-dark" style={{ height: 32, fontSize: 12, padding: "0 16px" }}>
                保存设置
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};
