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
        "5 套学术模板 & 15 套顶刊配色",
        "基础规则排版 & 原生 PPTX 导出",
        "24 种顶刊多形态图表在线预览与标清导出",
        "单图基础裁切 & 自带 API Key（BYOK）免费调用 AI",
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
        "免配 API Key，直接解锁 1 份满血无水印 PPTX",
        "无标题杂乱草稿智能梳理大纲 + 评委高频追问讲稿",
        "3 轮视觉自愈零溢框质检闭环",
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
        "30 天内满血 PPT 生成、深度洗图重标、600 DPI 矢量全开放",
        "防刷配额保障：每日至高 3 次满血生成 + 20 次深度洗图",
        "支持跨设备 .astudio.json 工程文件无限次精修",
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
        style={{ maxWidth: 840, maxHeight: "90vh", height: "auto", background: "#FFFFFF", isolation: "isolate", borderTop: `3px solid ${accentColor}` }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="studio-modal-header">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ width: 30, height: 30, borderRadius: 8, background: accentColor, color: "#FFF", display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Sparkles size={15} />
            </div>
            <div className="font-serif" style={{ fontSize: 17, fontWeight: 700, color: "var(--ink-primary)" }}>
              升级 Pro
            </div>
          </div>
          <button type="button" className="studio-icon-btn" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <div style={{ padding: 20, overflowY: "auto", display: "flex", flexDirection: "column", gap: 18 }}>
          {/* 3-Tier Indie Pricing Cards */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
            {(config?.plans || []).map((plan) => (
              <div
                key={plan.id}
                style={{
                  border: plan.recommended ? `2px solid ${accentColor}` : "1px solid var(--rule-hairline)",
                  borderRadius: 12,
                  padding: 16,
                  background: plan.recommended ? "#FCFBFA" : "#FFFFFF",
                  display: "flex",
                  flexDirection: "column",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                  <span style={{ fontSize: 14, fontWeight: 700, color: "var(--ink-primary)" }}>{plan.name}</span>
                  <span
                    style={{
                      fontSize: 10,
                      fontWeight: 700,
                      padding: "2px 7px",
                      borderRadius: 99,
                      background: plan.recommended ? accentColor : "var(--paper-bg)",
                      color: plan.recommended ? "#FFFFFF" : "var(--ink-muted)",
                    }}
                  >
                    {plan.badge}
                  </span>
                </div>
                <div className="font-serif" style={{ fontSize: 28, fontWeight: 700, color: plan.recommended ? accentColor : "var(--ink-primary)" }}>
                  {plan.price_label}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 7, flex: 1 }}>
                  {plan.features.map((f, i) => (
                    <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 6, fontSize: 11.5, color: "var(--ink-secondary)", lineHeight: 1.5 }}>
                      <Check size={13} color={accentColor} style={{ flexShrink: 0, marginTop: 2 }} />
                      <span>{renderFeatureWithInlineCode(f)}</span>
                    </div>
                  ))}
                </div>
                {plan.id !== "free" && (
                  <button
                    type="button"
                    className={plan.recommended ? "studio-btn-dark" : "studio-btn-ghost"}
                    style={plan.recommended ? { width: "100%", height: 34, background: accentColor } : { width: "100%", height: 34 }}
                    onClick={() => {
                      trackFunnelEvent("click_get_code");
                      setShopOpen(true);
                    }}
                  >
                    获取「{plan.name}」兑换码
                  </button>
                )}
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
              <div style={{ padding: 12, borderRadius: 8, background: "#FFFFFF", border: "1px solid var(--rule-hairline)", fontSize: 12, color: "var(--ink-secondary)", lineHeight: 1.7 }}>
                <div>{config?.shop_note || "支持爱发电 / 面包多 / 小红书自动发码，付款后复制兑换码填入上方输入框即可秒解锁。"}</div>
                {config?.shop_url && (
                  <a href={config.shop_url} target="_blank" rel="noreferrer" style={{ color: accentColor, fontWeight: 700, display: "inline-flex", alignItems: "center", gap: 4, marginTop: 6 }}>
                    前往自动发码小店 <ExternalLink size={12} />
                  </a>
                )}
                {config?.shop_qr_url && (
                  <div style={{ marginTop: 8 }}>
                    <img src={config.shop_qr_url} alt="自动发码二维码" style={{ width: 150, height: 150, objectFit: "contain", borderRadius: 6, border: "1px solid #E2E8F0" }} />
                  </div>
                )}
              </div>
            )}
          </form>
        </div>
      </div>
    </div>
  );
};
