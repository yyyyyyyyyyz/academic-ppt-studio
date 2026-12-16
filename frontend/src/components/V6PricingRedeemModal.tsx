/**
 * Indie Zero-Gateway Pricing, Redeem Code Activation & Before/After Pro Preview Modal (Academic Studio v6.0).
 */

import React, { useEffect, useState } from "react";
import { Check, ExternalLink, Sparkles, X } from "lucide-react";
import { checkAccessCode } from "../api/client";
import { fetchV6BillingPlans, trackFunnelEvent } from "../api/v6Client";
import type { V6IndiePricingConfig } from "../api/v6Client";

interface V6PricingRedeemModalProps {
  open: boolean;
  accentColor: string;
  initialAccessCode?: string;
  onClose: () => void;
  onActivateCode: (code: string, creditsLeft: number) => void;
}

const DEFAULT_PRICING_CONFIG: V6IndiePricingConfig = {
  currency: "¥",
  shop_url: "",
  shop_qr_url: "",
  shop_note: "支持爱发电 / 面包多 / 小红书自动发码，付款即得 PRO / PACK / PASS 兑换码，填入此处秒解锁。",
  coffee_tip_text: "小作坊独立维护，如果帮你省了时间，欢迎请作者喝杯咖啡",
  coffee_tip_qr_url: "",
  daily_limits: { full_deck: 3, deep_wash: 20 },
  plans: [
    {
      id: "free",
      name: "免费体验版",
      price: "0",
      price_label: "¥0",
      badge: "零门槛使用",
      recommended: false,
      features: [
        "5 套经典模板 + 5 套纯白无框模板 & NPG / 顶刊配色",
        "本地规则排版 & 原生 PPTX 导出",
        "24 种统计图表预览与标清下载",
        "单图基础裁切 & 自带 API Key 免费调用 AI",
      ],
    },
    {
      id: "single_pack",
      name: "单次省心包",
      price: "4.9",
      price_label: "¥4.9",
      badge: "主推 · 极低门槛",
      recommended: true,
      features: [
        "免配 API Key，直接解锁 1 份完整无水印 PPTX",
        "杂乱草稿智能梳理大纲 + 汇报讲稿与提问准备",
        "自动防重叠排版与字号对齐检查",
        "含 5 次深度洗图重标 + 600 DPI 全格式图包（PNG/SVG/PDF/PPTX）",
      ],
    },
    {
      id: "pass_30d",
      name: "30 天畅用码",
      price: "19.9",
      price_label: "¥19.9",
      badge: "答辩季性价比",
      recommended: false,
      features: [
        "30 天内智能 PPT 生成、深度洗图重标、600 DPI 矢量全开放",
        "每日配额保障：至高 3 次智能生成 + 20 次深度洗图",
        "支持跨设备工程文件导出与无限次精修",
        "优先体验后续全学科新图表与新模板更新",
      ],
    },
  ],
};

let CACHED_PRICING_CONFIG: V6IndiePricingConfig | null = null;

function renderFeatureWithInlineCode(text: string): React.ReactNode {
  const parts = String(text || "").split(/(`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length >= 2) {
      return (
        <code
          key={idx}
          className="font-mono"
          style={{
            fontSize: "0.92em",
            padding: "0 4px",
            borderRadius: 4,
            background: "var(--paper-bg)",
            border: "1px solid var(--rule-hairline)",
            color: "var(--ink-primary)",
          }}
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export const V6PricingRedeemModal: React.FC<V6PricingRedeemModalProps> = ({
  open,
  accentColor,
  initialAccessCode = "",
  onClose,
  onActivateCode,
}) => {
  const [config, setConfig] = useState<V6IndiePricingConfig>(
    () => CACHED_PRICING_CONFIG || DEFAULT_PRICING_CONFIG,
  );
  const [code, setCode] = useState(initialAccessCode);
  const [checking, setChecking] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [shopOpen, setShopOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    setCode(initialAccessCode);
    setMsg(null);
    fetchV6BillingPlans()
      .then((res) => {
        if (res?.plans?.length) {
          CACHED_PRICING_CONFIG = res;
          setConfig(res);
        }
      })
      .catch(() => {});
  }, [open, initialAccessCode]);

  if (!open) return null;

  const handleRedeem = async (e: React.FormEvent) => {
    e.preventDefault();
    const clean = code.trim().toUpperCase();
    if (!clean) return;
    setChecking(true);
    setMsg(null);
    try {
      const res = await checkAccessCode(clean);
      if (res.valid) {
        setMsg({ ok: true, text: `激活成功：剩余 ${res.credits_left} 次满血额度` });
        onActivateCode(clean, res.credits_left);
      } else {
        setMsg({ ok: false, text: res.message || "兑换码无效或已过期" });
      }
    } catch (err) {
      setMsg({ ok: false, text: String(err) });
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="studio-modal-backdrop" style={{ zIndex: 90 }} onClick={onClose}>
      <div
        className="studio-modal-shell"
        style={{
          maxWidth: 860,
          maxHeight: "90vh",
          height: "auto",
          background: "#FFFFFF",
          isolation: "isolate",
          border: "1px solid rgba(15, 23, 42, 0.09)",
          borderRadius: 20,
          boxShadow: "var(--shadow-lg)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="studio-modal-header">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ width: 28, height: 28, borderRadius: 2, background: "#0F0F0F", color: "#FFF", display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Sparkles size={14} />
            </div>
            <div style={{ fontSize: 15.5, fontWeight: 600, color: "#111827", letterSpacing: "-0.015em" }}>
              方案与兑换码
            </div>
          </div>
          <button type="button" className="studio-icon-btn" onClick={onClose} aria-label="关闭">
            <X size={16} />
          </button>
        </div>

        <div style={{ padding: 20, overflowY: "auto", display: "flex", flexDirection: "column", gap: 18 }}>
          {/* 3-Tier Indie Pricing Cards — all bottom action buttons strictly aligned */}
          <div className="mobile-stack-grid" style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 14, alignItems: "stretch" }}>
            {(config?.plans || []).map((plan) => (
              <div
                key={plan.id}
                style={{
                  height: "100%",
                  border: plan.recommended ? "1.5px solid #0F0F0F" : "1px solid rgba(15,15,15,0.16)",
                  borderRadius: 3,
                  padding: 16,
                  background: plan.recommended ? "#F6F6F3" : "#FFFFFF",
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                  <span style={{ fontSize: 14, fontWeight: 600, color: "#111827" }}>{plan.name}</span>
                  <span
                    style={{
                      fontSize: 10,
                      fontWeight: 600,
                      padding: "2px 7px",
                      borderRadius: 2,
                      background: plan.recommended ? "#0F0F0F" : "#ECECE8",
                      color: plan.recommended ? "#FFFFFF" : "#4A4A46",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {plan.badge}
                  </span>
                </div>
                <div style={{ fontSize: 28, fontWeight: 700, color: "#111827", letterSpacing: "-0.025em", fontVariantNumeric: "tabular-nums" }}>
                  {plan.price_label}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8, flex: 1 }}>
                  {plan.features.map((f, i) => (
                    <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 6, fontSize: 12, color: "#4B5563", lineHeight: 1.5 }}>
                      <Check size={13} color="#0F0F0F" style={{ flexShrink: 0, marginTop: 3 }} />
                      <span>{renderFeatureWithInlineCode(f.replace(/\.astudio\.json/g, "本地工程"))}</span>
                    </div>
                  ))}
                </div>
                <div style={{ marginTop: "auto", paddingTop: 8 }}>
                  {plan.id === "free" ? (
                    <button
                      type="button"
                      disabled
                      className="studio-btn-ghost"
                      style={{ width: "100%", height: 34, fontSize: 12, color: "#6B7280", background: "#F9FAFB", cursor: "default", justifyContent: "center" }}
                    >
                      当前免费方案
                    </button>
                  ) : (
                    <button
                      type="button"
                      className={plan.recommended ? "studio-btn-dark" : "studio-btn-ghost"}
                      style={{ width: "100%", height: 34, fontSize: 12, justifyContent: "center" }}
                      onClick={() => {
                        trackFunnelEvent("click_get_code");
                        setShopOpen(true);
                      }}
                    >
                      获取 {plan.name}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Redeem Code Input + External Auto-Delivery Shop Link/QR */}
          <form
            onSubmit={handleRedeem}
            style={{
              padding: 14,
              background: "var(--paper-bg)",
              border: "1px solid var(--rule-hairline)",
              borderRadius: 10,
              display: "flex",
              flexDirection: "column",
              gap: 10,
            }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
              <span style={{ fontSize: 12.5, fontWeight: 700, color: "var(--ink-primary)" }}>
                已有兑换码？填入此处即刻激活
              </span>
              <span style={{ fontSize: 11, color: "#64748B" }}>
                支持格式：PRO（通用次数）/ PACK（单次包）/ PASS（30 天畅用）
              </span>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                className="editorial-input"
                value={code}
                onChange={(e) => setCode(e.target.value.toUpperCase())}
                placeholder="输入 PRO-XXXX-XXXX / PACK-XXXX-XXXX / PASS-XXXX-XXXX"
                style={{ flex: 1, fontFamily: "var(--font-mono)" }}
              />
              <button type="submit" disabled={checking || !code.trim()} className="studio-btn-dark" style={{ background: accentColor, padding: "0 18px", whiteSpace: "nowrap" }}>
                {checking ? "核验中..." : "立即激活"}
              </button>
            </div>
            {msg && (
              <div style={{ fontSize: 12, fontWeight: 600, color: msg.ok ? "var(--audit-sage)" : "#B91C1C" }}>
                {msg.text}
              </div>
            )}
            {shopOpen && (
              <div
                style={{
                  padding: 14,
                  borderRadius: 10,
                  background: "#FFFFFF",
                  border: "1px solid #E5E7EB",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 16,
                  flexWrap: "wrap",
                }}
              >
                <div style={{ flex: "1 1 260px", display: "flex", flexDirection: "column", gap: 8, fontSize: 12, color: "#4B5563", lineHeight: 1.6 }}>
                  <div style={{ fontWeight: 600, color: "#111827" }}>自助获取兑换码</div>
                  <div>{config?.shop_note || "支持爱发电 / 面包多 / 小红书自动发码，付款后复制兑换码填入此处即可秒解锁。"}</div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", paddingTop: 2 }}>
                    <a
                      href={config?.shop_url || "https://afdian.com/"}
                      target="_blank"
                      rel="noreferrer"
                      className="studio-btn-dark"
                      style={{ height: 32, padding: "0 14px", fontSize: 12, textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 6 }}
                    >
                      前往自动发码通道 <ExternalLink size={12} />
                    </a>
                    <span style={{ fontSize: 11, color: "#9CA3AF" }}>
                      {config?.shop_url ? "付款后自动展示兑换码" : "也可使用自带 API Key 免费调用"}
                    </span>
                  </div>
                </div>
                <div style={{ flexShrink: 0, display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
                  {config?.shop_qr_url ? (
                    <img
                      src={config.shop_qr_url}
                      alt="自动发码二维码"
                      style={{ width: 108, height: 108, objectFit: "contain", borderRadius: 8, border: "1px solid #E5E7EB", background: "#FFFFFF" }}
                    />
                  ) : (
                    <div
                      style={{
                        width: 108,
                        height: 108,
                        borderRadius: 8,
                        border: "1px solid #E5E7EB",
                        background: "#F9FAFB",
                        display: "flex",
                        flexDirection: "column",
                        alignItems: "center",
                        justifyContent: "center",
                        gap: 4,
                        padding: 8,
                        textAlign: "center",
                      }}
                    >
                      <svg viewBox="0 0 44 44" width="44" height="44" aria-hidden="true">
                        <rect x="2" y="2" width="14" height="14" rx="2" fill="none" stroke="#0F0F0F" strokeWidth="2.5" />
                        <rect x="6" y="6" width="6" height="6" fill="#0F0F0F" />
                        <rect x="28" y="2" width="14" height="14" rx="2" fill="none" stroke="#0F0F0F" strokeWidth="2.5" />
                        <rect x="32" y="6" width="6" height="6" fill="#0F0F0F" />
                        <rect x="2" y="28" width="14" height="14" rx="2" fill="none" stroke="#0F0F0F" strokeWidth="2.5" />
                        <rect x="6" y="32" width="6" height="6" fill="#0F0F0F" />
                        <rect x="20" y="20" width="5" height="5" fill="#0F0F0F" />
                        <rect x="29" y="22" width="5" height="5" fill="#0F0F0F" />
                        <rect x="22" y="30" width="5" height="5" fill="#0F0F0F" />
                        <rect x="34" y="31" width="6" height="6" fill="#0F0F0F" />
                      </svg>
                      <span style={{ fontSize: 10, color: "#6B7280", lineHeight: 1.2 }}>扫码或点左侧链接</span>
                    </div>
                  )}
                </div>
              </div>
            )}
          </form>
        </div>
      </div>
    </div>
  );
};
