import React, { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Check, ChevronDown } from "lucide-react";

export interface StudioSelectOption {
  value: string;
  label: string;
  group?: string;
  disabled?: boolean;
}

interface StudioSelectProps {
  value: string;
  options: StudioSelectOption[];
  onChange: (value: string) => void;
  placeholder?: string;
  title?: string;
  disabled?: boolean;
  size?: "xs" | "sm" | "md";
  accentColor?: string;
  style?: React.CSSProperties;
  menuMinWidth?: number;
  align?: "left" | "right";
  ariaLabel?: string;
}

/**
 * Unified modern custom dropdown menu replacing native OS <select> elements everywhere.
 * Renders its popup in a portal so it is never clipped inside overflow:auto modals or sidebars.
 */
export const StudioSelect: React.FC<StudioSelectProps> = ({
  value,
  options,
  onChange,
  placeholder = "请选择",
  title,
  disabled = false,
  size = "sm",
  accentColor = "#18181B",
  style,
  menuMinWidth,
  align = "left",
  ariaLabel,
}) => {
  const [open, setOpen] = useState(false);
  const [menuPos, setMenuPos] = useState<{ top: number; left: number; width: number; openUp: boolean } | null>(null);
  const btnRef = useRef<HTMLButtonElement | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);

  const selectedOpt = useMemo(
    () => options.find((o) => o.value === value) || null,
    [options, value],
  );

  const grouped = useMemo(() => {
    const groups: Array<{ name: string | null; items: StudioSelectOption[] }> = [];
    for (const opt of options) {
      const gName = opt.group || null;
      const last = groups[groups.length - 1];
      if (last && last.name === gName) {
        last.items.push(opt);
      } else {
        groups.push({ name: gName, items: [opt] });
      }
    }
    return groups;
  }, [options]);

  const computePos = () => {
    const el = btnRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const width = Math.max(rect.width, menuMinWidth || 152);
    const spaceBelow = window.innerHeight - rect.bottom - 12;
    const spaceAbove = rect.top - 12;
    const estHeight = Math.min(280, Math.max(88, options.length * 32 + 16));
    const openUp = spaceBelow < estHeight && spaceAbove > spaceBelow;
    let left = align === "right" ? rect.right - width : rect.left;
    left = Math.max(8, Math.min(window.innerWidth - width - 8, left));
    const top = openUp ? Math.max(8, rect.top - Math.min(estHeight, spaceAbove) - 4) : rect.bottom + 4;
    setMenuPos({ top, left, width, openUp });
  };

  useEffect(() => {
    if (!open) return;
    computePos();
    const onDocDown = (ev: MouseEvent) => {
      const t = ev.target as Node;
      if (btnRef.current?.contains(t) || menuRef.current?.contains(t)) return;
      setOpen(false);
    };
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setOpen(false);
    };
    const onScrollOrResize = (ev: Event) => {
      if (ev.target && menuRef.current?.contains(ev.target as Node)) return;
      computePos();
    };
    document.addEventListener("mousedown", onDocDown);
    window.addEventListener("keydown", onKey);
    window.addEventListener("resize", onScrollOrResize);
    window.addEventListener("scroll", onScrollOrResize, true);
    return () => {
      document.removeEventListener("mousedown", onDocDown);
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("resize", onScrollOrResize);
      window.removeEventListener("scroll", onScrollOrResize, true);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, options.length]);

  const height = size === "xs" ? 26 : size === "md" ? 34 : 30;
  const fontSize = size === "xs" ? 11 : size === "md" ? 12.5 : 12;
  const padX = size === "xs" ? 8 : 10;

  return (
    <>
      <button
        ref={btnRef}
        type="button"
        disabled={disabled}
        title={title || selectedOpt?.label || placeholder}
        aria-label={ariaLabel || title || placeholder}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => !disabled && setOpen((v) => !v)}
        className="studio-custom-select-btn"
        style={{
          height,
          padding: `0 ${padX}px`,
          borderRadius: 8,
          border: `1px solid ${open ? accentColor : "#E2E8F0"}`,
          background: disabled ? "#F8FAFC" : "#FFFFFF",
          color: selectedOpt ? "#0F172A" : "#64748B",
          fontSize,
          fontWeight: 500,
          fontFamily: "var(--font-sans)",
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 6,
          cursor: disabled ? "not-allowed" : "pointer",
          minWidth: 0,
          maxWidth: "100%",
          whiteSpace: "nowrap",
          boxShadow: open ? `0 0 0 2px ${accentColor}1F` : "0 1px 2px rgba(15, 23, 42, 0.03)",
          transition: "border-color 140ms ease, box-shadow 140ms ease, background-color 140ms ease",
          opacity: disabled ? 0.6 : 1,
          ...style,
        }}
      >
        <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", textAlign: "left", flex: 1 }}>
          {selectedOpt ? selectedOpt.label : placeholder}
        </span>
        <ChevronDown
          size={size === "xs" ? 12 : 13}
          style={{
            flexShrink: 0,
            color: "#64748B",
            transform: open ? "rotate(180deg)" : "rotate(0deg)",
            transition: "transform 140ms ease",
          }}
        />
      </button>

      {open &&
        menuPos &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            ref={menuRef}
            role="listbox"
            style={{
              position: "fixed",
              top: menuPos.top,
              left: menuPos.left,
              width: menuPos.width,
              maxHeight: 280,
              overflowY: "auto",
              background: "#FFFFFF",
              border: "1px solid #E2E8F0",
              borderRadius: 10,
              boxShadow: "0 14px 36px rgba(15, 23, 42, 0.14), 0 2px 8px rgba(15, 23, 42, 0.06)",
              padding: 4,
              zIndex: 9999,
              fontFamily: "var(--font-sans)",
            }}
          >
            {grouped.map((grp, gi) => (
              <div key={grp.name || `g_${gi}`} style={{ paddingTop: gi > 0 && grp.name ? 4 : 0 }}>
                {grp.name && (
                  <div
                    style={{
                      fontSize: 10.5,
                      fontWeight: 600,
                      color: "#64748B",
                      padding: "4px 8px 3px",
                      borderTop: gi > 0 ? "1px solid #F1F5F9" : "none",
                      marginTop: gi > 0 ? 3 : 0,
                    }}
                  >
                    {grp.name}
                  </div>
                )}
                {grp.items.map((opt) => {
                  const isSel = opt.value === value;
                  return (
                    <button
                      key={opt.value}
                      type="button"
                      role="option"
                      aria-selected={isSel}
                      disabled={opt.disabled}
                      onClick={() => {
                        if (opt.disabled) return;
                        onChange(opt.value);
                        setOpen(false);
                      }}
                      className="studio-custom-select-item"
                      style={{
                        width: "100%",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 8,
                        padding: "6px 9px",
                        borderRadius: 6,
                        border: "none",
                        background: isSel ? `${accentColor}12` : "transparent",
                        color: isSel ? accentColor : "#0F172A",
                        fontSize: 12,
                        fontWeight: isSel ? 600 : 400,
                        cursor: opt.disabled ? "not-allowed" : "pointer",
                        textAlign: "left",
                        lineHeight: 1.35,
                        opacity: opt.disabled ? 0.45 : 1,
                      }}
                    >
                      <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {opt.label}
                      </span>
                      {isSel && <Check size={12} style={{ flexShrink: 0, color: accentColor }} />}
                    </button>
                  );
                })}
              </div>
            ))}
          </div>,
          document.body,
        )}
    </>
  );
};
