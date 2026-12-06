import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { StudioSelect } from "./StudioSelect";
import type { TableDataSpec } from "../types/deckSpec";
import {
  detectBestCellKeys,
  parsePastedTabularText,
  SAMPLE_THREE_LINE_TABLES,
  serializeTableToTsv,
} from "../utils/tableParser";

interface ThreeLineTableEditorProps {
  tableData: TableDataSpec | null | undefined;
  accentColor: string;
  onChange: (next: TableDataSpec) => void;
}

const DEFAULT_TABLE: TableDataSpec = {
  headers: SAMPLE_THREE_LINE_TABLES.sota.headers,
  rows: SAMPLE_THREE_LINE_TABLES.sota.rows.map((r) => [...r]),
  caption: SAMPLE_THREE_LINE_TABLES.sota.caption,
  highlight_best: true,
  best_mode: "auto",
  align_significance: false,
};

export const ThreeLineTableEditor: React.FC<ThreeLineTableEditorProps> = ({
  tableData,
  accentColor,
  onChange,
}) => {
  const active: TableDataSpec =
    tableData && tableData.headers?.length
      ? {
          headers: tableData.headers,
          rows: tableData.rows || [],
          caption: tableData.caption || "",
          highlight_best: Boolean(tableData.highlight_best),
          best_mode: tableData.best_mode || "auto",
          align_significance: Boolean(tableData.align_significance),
        }
      : DEFAULT_TABLE;

  const [pasteText, setPasteText] = useState("");
  const [pasteHint, setPasteHint] = useState<string | null>(null);
  const [showGrid, setShowGrid] = useState(false);

  useEffect(() => {
    setPasteHint(null);
  }, [active.headers.length, active.rows.length]);

  const applyPaste = (raw: string) => {
    const parsed = parsePastedTabularText(raw);
    if (!parsed) {
      setPasteHint("至少需要 2 列数据（支持 Excel 制表符、CSV 或 Markdown 表格）");
      return;
    }
    setPasteHint(`已导入 ${parsed.rows.length} 行 × ${parsed.headers.length} 列`);
    setPasteText("");
    onChange({
      ...active,
      headers: parsed.headers,
      rows: parsed.rows,
    });
  };

  const bestKeys = active.highlight_best
    ? detectBestCellKeys(active.headers, active.rows, active.best_mode || "auto")
    : new Set<string>();

  const updateHeader = (ci: number, val: string) => {
    const nextH = active.headers.map((h, i) => (i === ci ? val : h));
    onChange({ ...active, headers: nextH });
  };

  const updateCell = (ri: number, ci: number, val: string) => {
    const nextR = active.rows.map((row, rIdx) =>
      rIdx === ri ? row.map((c, cIdx) => (cIdx === ci ? val : c)) : row,
    );
    onChange({ ...active, rows: nextR });
  };

  const addRow = () => {
    onChange({
      ...active,
      rows: [...active.rows, active.headers.map(() => "")],
    });
  };

  const removeRow = (ri: number) => {
    if (active.rows.length <= 1) return;
    onChange({
      ...active,
      rows: active.rows.filter((_, idx) => idx !== ri),
    });
  };

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 10,
        padding: 10,
        borderRadius: 10,
        border: "1px solid var(--rule-hairline)",
        background: "#FFFFFF",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
        <span style={{ fontSize: 12, fontWeight: 700, color: "var(--ink-primary)" }}>
          学术三线表
        </span>
        <div style={{ display: "inline-flex", gap: 4 }}>
          <button
            type="button"
            className="studio-chip"
            style={{ cursor: "pointer", fontSize: 10.5 }}
            onClick={() =>
              onChange({
                headers: [...SAMPLE_THREE_LINE_TABLES.sota.headers],
                rows: SAMPLE_THREE_LINE_TABLES.sota.rows.map((r) => [...r]),
                caption: SAMPLE_THREE_LINE_TABLES.sota.caption,
                highlight_best: true,
                best_mode: "auto",
                align_significance: false,
              })
            }
          >
            SOTA 示例
          </button>
          <button
            type="button"
            className="studio-chip"
            style={{ cursor: "pointer", fontSize: 10.5 }}
            onClick={() =>
              onChange({
                headers: [...SAMPLE_THREE_LINE_TABLES.econ.headers],
                rows: SAMPLE_THREE_LINE_TABLES.econ.rows.map((r) => [...r]),
                caption: SAMPLE_THREE_LINE_TABLES.econ.caption,
                highlight_best: false,
                best_mode: "auto",
                align_significance: true,
              })
            }
          >
            回归示例
          </button>
        </div>
      </div>

      {/* Ctrl+V Direct Paste Zone */}
      <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
        <textarea
          rows={3}
          className="editorial-textarea font-mono"
          value={pasteText}
          onChange={(e) => setPasteText(e.target.value)}
          onPaste={(e) => {
            const clip = e.clipboardData.getData("text");
            if (clip && (clip.includes("\t") || clip.includes(",") || clip.includes("|"))) {
              e.preventDefault();
              applyPaste(clip);
            }
          }}
          placeholder="Ctrl+V 直接粘贴 Excel / TSV / CSV 数据..."
          style={{ fontSize: 11, lineHeight: 1.45, padding: "6px 8px" }}
        />
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
          <span style={{ fontSize: 10.5, color: pasteHint?.startsWith("已导入") ? "var(--audit-sage)" : "var(--ink-muted)" }}>
            {pasteHint || "原生 PPTX 可编辑表格，零截图"}
          </span>
          {pasteText.trim() && (
            <button
              type="button"
              className="studio-btn-dark"
              style={{ height: 24, fontSize: 11, padding: "0 9px", background: accentColor }}
              onClick={() => applyPaste(pasteText)}
            >
              解析导入
            </button>
          )}
        </div>
      </div>

      {/* Two High-Frequency Academic Switches */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 6,
          padding: "7px 9px",
          borderRadius: 7,
          background: "var(--paper-bg)",
          border: "1px solid var(--rule-hairline)",
          fontSize: 11.5,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
          <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer", fontWeight: 600, color: "var(--ink-primary)" }}>
            <input
              type="checkbox"
              checked={Boolean(active.highlight_best)}
              onChange={(e) => onChange({ ...active, highlight_best: e.target.checked })}
              style={{ accentColor }}
            />
            最优高亮
          </label>
          {active.highlight_best && (
            <StudioSelect
              value={active.best_mode || "auto"}
              onChange={(val) =>
                onChange({ ...active, best_mode: val as "auto" | "max" | "min" })
              }
              options={[
                { value: "auto", label: "自动" },
                { value: "max", label: "最大" },
                { value: "min", label: "最小" },
              ]}
              style={{ height: 25, fontSize: 11, minWidth: 72 }}
            />
          )}
        </div>
        <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer", fontWeight: 600, color: "var(--ink-primary)" }}>
          <input
            type="checkbox"
            checked={Boolean(active.align_significance)}
            onChange={(e) => onChange({ ...active, align_significance: e.target.checked })}
            style={{ accentColor }}
          />
          显著性对齐
          <span style={{ fontSize: 10, fontWeight: 400, color: "var(--ink-muted)" }}>
            * / ** / *** 与 (SE)
          </span>
        </label>
      </div>

      {/* Crisp Live HTML Three-Line Table Preview */}
      <div style={{ overflowX: "auto", padding: "4px 2px" }}>
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontSize: 10.5,
            borderTop: "2px solid #162032",
            borderBottom: "2px solid #162032",
            fontVariantNumeric: "tabular-nums",
          }}
        >
          <thead>
            <tr style={{ borderBottom: "1px solid #162032" }}>
              {active.headers.map((h, ci) => (
                <th
                  key={ci}
                  style={{
                    padding: "4px 5px",
                    fontWeight: 700,
                    color: accentColor,
                    textAlign: ci === 0 ? "left" : active.align_significance ? "right" : "center",
                    whiteSpace: "nowrap",
                  }}
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {active.rows.slice(0, 8).map((row, ri) => (
              <tr key={ri}>
                {active.headers.map((_, ci) => {
                  const val = row[ci] ?? "";
                  const isBest = bestKeys.has(`${ri}:${ci}`);
                  return (
                    <td
                      key={ci}
                      style={{
                        padding: "3.5px 5px",
                        fontWeight: isBest ? 700 : 400,
                        color: isBest ? accentColor : "#162032",
                        textAlign: ci === 0 ? "left" : active.align_significance ? "right" : "center",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {val}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
        {active.rows.length > 8 && (
          <div style={{ fontSize: 10, color: "var(--ink-muted)", marginTop: 3, textAlign: "right" }}>
            共 {active.rows.length} 行（预览前 8 行）
          </div>
        )}
      </div>

      {/* Table Caption / Note */}
      <input
        className="editorial-input"
        value={active.caption || ""}
        onChange={(e) => onChange({ ...active, caption: e.target.value })}
        placeholder="表注（选填，支持 CO_2 / R^2）"
        style={{ height: 27, fontSize: 11 }}
      />

      {/* Toggle Inline Cell Editor / Copy TSV */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
        <button
          type="button"
          className="studio-btn-ghost"
          style={{ height: 25, fontSize: 11, padding: "0 8px" }}
          onClick={() => setShowGrid((v) => !v)}
        >
          {showGrid ? "收起单元格" : "编辑单元格"}
        </button>
        <button
          type="button"
          className="studio-btn-ghost"
          style={{ height: 25, fontSize: 11, padding: "0 8px" }}
          onClick={() => {
            setPasteText(serializeTableToTsv(active.headers, active.rows));
          }}
        >
          载入到文本框
        </button>
      </div>

      {showGrid && (
        <div style={{ overflowX: "auto", display: "flex", flexDirection: "column", gap: 4 }}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: `repeat(${active.headers.length}, minmax(58px, 1fr)) 22px`,
              gap: 3,
            }}
          >
            {active.headers.map((h, ci) => (
              <input
                key={`h-${ci}`}
                value={h}
                onChange={(e) => updateHeader(ci, e.target.value)}
                style={{
                  fontSize: 10.5,
                  fontWeight: 700,
                  padding: "2px 4px",
                  border: "1px solid #CBD5E1",
                  borderRadius: 4,
                  background: "#F8FAFC",
                }}
              />
            ))}
            <span />
          </div>
          {active.rows.map((row, ri) => (
            <div
              key={`r-${ri}`}
              style={{
                display: "grid",
                gridTemplateColumns: `repeat(${active.headers.length}, minmax(58px, 1fr)) 22px`,
                gap: 3,
              }}
            >
              {active.headers.map((_, ci) => (
                <input
                  key={`c-${ri}-${ci}`}
                  value={row[ci] ?? ""}
                  onChange={(e) => updateCell(ri, ci, e.target.value)}
                  style={{
                    fontSize: 10.5,
                    padding: "2px 4px",
                    border: "1px solid #E2E8F0",
                    borderRadius: 4,
                  }}
                />
              ))}
              <button
                type="button"
                onClick={() => removeRow(ri)}
                disabled={active.rows.length <= 1}
                style={{ border: "none", background: "transparent", cursor: "pointer", color: "#94A3B8", padding: 0 }}
                title="删除行"
              >
                <Trash2 size={11} />
              </button>
            </div>
          ))}
          <button
            type="button"
            className="studio-btn-ghost"
            style={{ height: 24, fontSize: 10.5, alignSelf: "flex-start", padding: "0 8px" }}
            onClick={addRow}
          >
            <Plus size={11} /> 添加行
          </button>
        </div>
      )}
    </div>
  );
};
