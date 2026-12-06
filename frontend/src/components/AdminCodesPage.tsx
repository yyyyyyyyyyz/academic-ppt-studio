import React, { useState } from "react";
import { KeyRound, Lock, RefreshCw, ShieldCheck } from "lucide-react";
import { StudioSelect } from "./StudioSelect";
import {
  adminGenerateCodes,
  adminListCodes,
  adminSetCodeActive,
  fetchAdminFunnel,
} from "../api/client";
import type { AdminCodeItem, FunnelDailyRow } from "../api/client";

export const AdminCodesPage: React.FC = () => {
  const [adminSecret, setAdminSecret] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [codes, setCodes] = useState<AdminCodeItem[]>([]);
  const [funnelTotals, setFunnelTotals] = useState<{
    home_visit: number;
    open_studio_or_import: number;
    click_export: number;
    click_get_code: number;
  } | null>(null);
  const [funnelDaily, setFunnelDaily] = useState<FunnelDailyRow[]>([]);

  const [newPrefix, setNewPrefix] = useState("PRO");
  const [newCount, setNewCount] = useState(5);
  const [newCredits, setNewCredits] = useState(5);
  const [newLabel, setNewLabel] = useState("单次省心包");
  const [newValidDays, setNewValidDays] = useState("30");
  const [lastCreated, setLastCreated] = useState<string[]>([]);
  const [copied, setCopied] = useState(false);

  const loadAll = async () => {
    if (!adminSecret.trim()) {
      setErr("请输入服务器环境变量配置的 ADMIN_SECRET");
      return;
    }
    setBusy(true);
    setErr(null);
    try {
      const [cRes, fRes] = await Promise.all([
        adminListCodes(adminSecret.trim()),
        fetchAdminFunnel(adminSecret.trim(), 14),
      ]);
      setCodes(cRes.codes || []);
      setFunnelTotals(fRes.totals);
      setFunnelDaily(fRes.daily || []);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const handleGenerate = async () => {
    if (!adminSecret.trim()) {
      setErr("请输入管理员密钥");
      return;
    }
    setBusy(true);
    setErr(null);
    setCopied(false);
    try {
      const validDaysNum = newValidDays.trim() ? Number(newValidDays.trim()) : null;
      const res = await adminGenerateCodes(adminSecret.trim(), {
        count: Math.max(1, Math.min(100, newCount || 1)),
        credits: Math.max(1, Math.min(10000, newCredits || 1)),
        prefix: newPrefix || "PRO",
        label: newLabel.trim(),
        valid_days: validDaysNum && validDaysNum > 0 ? validDaysNum : null,
      });
      setLastCreated(res.codes.map((c) => `${c.code} (${c.credits_left}次)`));
      await loadAll();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const handleToggle = async (code: string, active: boolean) => {
    if (!adminSecret.trim()) return;
    setBusy(true);
    setErr(null);
    try {
      await adminSetCodeActive(adminSecret.trim(), code, active);
      await loadAll();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ minHeight: "100vh", background: "var(--paper-bg)", padding: "28px 20px" }}>
      <div style={{ maxWidth: 960, margin: "0 auto", display: "flex", flexDirection: "column", gap: 18 }}>
        <div
          className="studio-card"
          style={{ padding: "16px 20px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <ShieldCheck size={20} color="var(--morandi-slate)" />
            <div>
              <div className="font-serif" style={{ fontSize: 18, fontWeight: 700, color: "var(--ink-primary)" }}>
                Academic Studio 独立管理台（/admin/codes）
              </div>
              <div style={{ fontSize: 11.5, color: "var(--ink-muted)" }}>
                需服务器环境变量 ADMIN_SECRET 校验 · 兑换码签发与 4 节点转化漏斗监控
              </div>
            </div>
          </div>
          <a href="/" className="studio-btn-ghost" style={{ textDecoration: "none", fontSize: 12 }}>
            返回工作台首页
          </a>
        </div>

        {/* Auth Bar */}
        <div className="studio-card" style={{ padding: 16, display: "flex", gap: 10, alignItems: "center" }}>
          <Lock size={15} color="var(--ink-muted)" />
          <input
            className="editorial-input font-mono"
            type="password"
            value={adminSecret}
            onChange={(e) => setAdminSecret(e.target.value)}
            placeholder="输入服务器 ADMIN_SECRET..."
            style={{ flex: 1 }}
          />
          <button type="button" className="studio-btn-dark" disabled={busy} onClick={loadAll}>
            <RefreshCw size={13} /> 校验并加载数据
          </button>
        </div>

        {err && (
          <div style={{ padding: "10px 14px", borderRadius: 8, background: "#FDF2F2", border: "1px solid #E5B4B4", color: "#991B1B", fontSize: 12.5 }}>
            {err}
          </div>
        )}

        {/* 4-Stage Conversion Funnel */}
        {funnelTotals && (
          <div className="studio-card" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ fontSize: 13.5, fontWeight: 700, color: "var(--ink-primary)" }}>
              近 14 天核心转化漏斗统计
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10 }}>
              {[
                { label: "① 首页访问", val: funnelTotals.home_visit },
                { label: "② 打开导入 / 绘图工坊", val: funnelTotals.open_studio_or_import },
                { label: "③ 点击导出 PPTX", val: funnelTotals.click_export },
                { label: "④ 点击获取兑换码", val: funnelTotals.click_get_code },
              ].map((m) => (
                <div key={m.label} style={{ padding: 12, borderRadius: 8, background: "var(--paper-bg)", border: "1px solid var(--rule-hairline)" }}>
                  <div style={{ fontSize: 11, color: "var(--ink-muted)" }}>{m.label}</div>
                  <div className="font-mono" style={{ fontSize: 22, fontWeight: 700, color: "var(--morandi-slate)", marginTop: 4 }}>
                    {m.val}
                  </div>
                </div>
              ))}
            </div>

            {funnelDaily.length > 0 && (
              <div style={{ overflowX: "auto", border: "1px solid var(--rule-hairline)", borderRadius: 8 }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 11.5 }}>
                  <thead>
                    <tr style={{ background: "var(--paper-bg)", textAlign: "left" }}>
                      <th style={{ padding: "6px 10px" }}>日期</th>
                      <th style={{ padding: "6px 10px" }}>首页访问</th>
                      <th style={{ padding: "6px 10px" }}>导入/绘图</th>
                      <th style={{ padding: "6px 10px" }}>点击导出</th>
                      <th style={{ padding: "6px 10px" }}>获取兑换码</th>
                    </tr>
                  </thead>
                  <tbody>
                    {funnelDaily.map((r) => (
                      <tr key={r.date} style={{ borderTop: "1px solid var(--rule-hairline)" }}>
                        <td className="font-mono" style={{ padding: "6px 10px" }}>{r.date}</td>
                        <td className="font-mono" style={{ padding: "6px 10px" }}>{r.home_visit}</td>
                        <td className="font-mono" style={{ padding: "6px 10px" }}>{r.open_studio_or_import}</td>
                        <td className="font-mono" style={{ padding: "6px 10px" }}>{r.click_export}</td>
                        <td className="font-mono" style={{ padding: "6px 10px" }}>{r.click_get_code}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* Code Generator & List */}
        <div className="studio-card" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 7, fontSize: 13.5, fontWeight: 700, color: "var(--ink-primary)" }}>
            <KeyRound size={15} color="var(--morandi-slate)" /> 批量签发与管理兑换码
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: 8 }}>
            <div style={{ fontSize: 11 }}>
              <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>前缀</div>
              <StudioSelect
                value={newPrefix}
                onChange={(val) => setNewPrefix(val)}
                options={[
                  { value: "PRO", label: "PRO · 标准 Pro" },
                  { value: "PACK", label: "PACK · 单次省心包" },
                  { value: "PASS", label: "PASS · 30天畅用码" },
                  { value: "XHS", label: "XHS · 小红书引流" },
                  { value: "LAB", label: "LAB · 课题组团购" },
                ]}
                style={{ width: "100%", height: 34 }}
              />
            </div>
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
              <input className="editorial-input" value={newLabel} onChange={(e) => setNewLabel(e.target.value)} />
            </label>
            <label style={{ fontSize: 11 }}>
              <div style={{ color: "var(--ink-muted)", marginBottom: 3 }}>有效天数</div>
              <input className="editorial-input" type="number" min={1} value={newValidDays} onChange={(e) => setNewValidDays(e.target.value)} />
            </label>
          </div>

          <div style={{ display: "flex", gap: 8 }}>
            <button type="button" className="studio-btn-primary" disabled={busy} onClick={handleGenerate}>
              生成兑换码
            </button>
            {lastCreated.length > 0 && (
              <button
                type="button"
                className="studio-btn-ghost"
                onClick={() => {
                  navigator.clipboard?.writeText(lastCreated.join("\n"));
                  setCopied(true);
                }}
              >
                {copied ? "已复制全部" : "复制本次生成"}
              </button>
            )}
          </div>

          {lastCreated.length > 0 && (
            <pre className="font-mono" style={{ margin: 0, padding: 10, background: "var(--paper-bg)", border: "1px solid var(--rule-hairline)", borderRadius: 6, fontSize: 11.5 }}>
              {lastCreated.join("\n")}
            </pre>
          )}

          {codes.length > 0 && (
            <div style={{ maxHeight: 320, overflowY: "auto", border: "1px solid var(--rule-hairline)", borderRadius: 8 }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 11.5 }}>
                <thead>
                  <tr style={{ background: "var(--paper-bg)", textAlign: "left" }}>
                    <th style={{ padding: "7px 10px" }}>兑换码</th>
                    <th style={{ padding: "7px 10px" }}>标签</th>
                    <th style={{ padding: "7px 10px" }}>余 / 总</th>
                    <th style={{ padding: "7px 10px" }}>状态</th>
                    <th style={{ padding: "7px 10px" }}>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {codes.map((row) => (
                    <tr key={row.code} style={{ borderTop: "1px solid var(--rule-hairline)" }}>
                      <td className="font-mono" style={{ padding: "7px 10px" }}>{row.code}</td>
                      <td style={{ padding: "7px 10px" }}>{row.label || "—"}</td>
                      <td className="font-mono" style={{ padding: "7px 10px" }}>{row.credits_left} / {row.credits_total}</td>
                      <td style={{ padding: "7px 10px" }}>{!row.active ? "停用" : row.expired ? "过期" : row.credits_left <= 0 ? "用尽" : "有效"}</td>
                      <td style={{ padding: "7px 10px" }}>
                        <button type="button" className="studio-btn-ghost" style={{ height: 24, fontSize: 11, padding: "0 8px" }} onClick={() => handleToggle(row.code, !row.active)}>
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
      </div>
    </div>
  );
};
