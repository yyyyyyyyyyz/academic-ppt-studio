"""Indie Zero-Gateway Monetization & Redeem Code Store (Academic Studio v6.0).

Implements Spec Section 5 verbatim:
- Env-configurable pricing table:
  - Free Experience (`¥0`): 5 Morandi templates, 15 palettes, 20+ chart preview & standard export, BYOK free AI
  - Single-Pack (`¥4.9`, default featured): 1 full adversarial PPTX + 5 deep washes + 600 DPI full bundle
  - 30-Day Pass (`¥19.9`): 30-day unlimited full-power access with daily anti-abuse caps (3 full decks/day, 20 washes/day)
- Zero payment SDK integration: configurable external shop / QR code URL (`REDEEM_SHOP_URL`, `REDEEM_SHOP_QR_URL`)
  + free-export restrained coffee tip QR (`COFFEE_TIP_QR_URL`)
- Thread-safe SQLite store extending existing `billing.db` seamlessly (zero data loss!).
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.billing import BillingError, BillingStore, normalize_access_code


def get_indie_pricing_config() -> Dict[str, Any]:
    """Read configurable pricing, daily anti-abuse caps, shop link & coffee tip QR from env."""
    single_price = os.environ.get("V6_SINGLE_PACK_PRICE", "4.9").strip() or "4.9"
    pass_price = os.environ.get("V6_PASS_30D_PRICE", "19.9").strip() or "19.9"
    daily_deck_cap = int(os.environ.get("V6_DAILY_PRO_DECK_LIMIT", "3") or "3")
    daily_wash_cap = int(os.environ.get("V6_DAILY_WASH_LIMIT", "20") or "20")
    shop_url = os.environ.get("REDEEM_SHOP_URL", "").strip()
    shop_qr = os.environ.get("REDEEM_SHOP_QR_URL", "").strip()
    tip_qr = os.environ.get("COFFEE_TIP_QR_URL", "").strip()

    return {
        "currency": "¥",
        "shop_url": shop_url,
        "shop_qr_url": shop_qr,
        "shop_note": os.environ.get("REDEEM_SHOP_NOTE", "支持爱发电 / 面包多 / 小红书自动发码，付款即得 PRO / PACK / PASS 兑换码，填入此处秒解锁。"),
        "coffee_tip_text": "小作坊独立维护，如果帮你省了时间，欢迎请作者喝杯咖啡",
        "coffee_tip_qr_url": tip_qr,
        "daily_limits": {
            "full_deck": daily_deck_cap,
            "deep_wash": daily_wash_cap,
        },
        "plans": [
            {
                "id": "free",
                "name": "免费体验版",
                "price": "0",
                "price_label": "¥0",
                "badge": "零门槛使用",
                "recommended": False,
                "features": [
                    "5 套学术模板 & 15 套顶刊配色",
                    "基础规则排版 & 原生 PPTX 导出",
                    "24 种顶刊多形态图表在线预览与标清导出",
                    "单图基础裁切 & 自带 API Key（BYOK）免费调用 AI",
                ],
            },
            {
                "id": "single_pack",
                "name": "单次省心包",
                "price": single_price,
                "price_label": f"¥{single_price}",
                "badge": "主推 · 极低门槛",
                "recommended": True,
                "code_prefix": "PACK",
                "default_credits": 6,
                "valid_days": None,
                "features": [
                    "免配 API Key，直接解锁 1 份满血无水印 PPTX",
                    "无标题杂乱草稿智能梳理大纲 + 评委高频追问讲稿",
                    "3 轮视觉自愈零溢框质检闭环",
                    "含 5 次深度洗图重标 + 600 DPI 全格式图包（PNG/SVG/PDF/PPTX）",
                ],
            },
            {
                "id": "pass_30d",
                "name": "30 天畅用码",
                "price": pass_price,
                "price_label": f"¥{pass_price}",
                "badge": "答辩季性价比",
                "recommended": False,
                "code_prefix": "PASS",
                "default_credits": 999,
                "valid_days": 30,
                "features": [
                    "30 天内满血 PPT 生成、深度洗图重标、600 DPI 矢量全开放",
                    f"防刷配额保障：每日至高 {daily_deck_cap} 次满血生成 + {daily_wash_cap} 次深度洗图",
                    "支持跨设备 .astudio.json 工程文件无限次精修",
                    "优先体验后续全学科新图表与新模板更新",
                ],
            },
        ],
    }


class RedeemCodeManager:
    """Wrapper over BillingStore adding 30-day pass daily anti-abuse quota enforcement."""

    def __init__(self, store: BillingStore) -> None:
        self.store = store

    def _today_usage_count(self, code: str, action_prefix: str) -> int:
        day_start = time.time() - 86400.0
        with self.store._lock:
            row = self.store._conn.execute(
                """
                SELECT COUNT(*) AS cnt FROM usage_logs
                WHERE code = ? AND action LIKE ? AND delta < 0 AND created_at >= ?
                """,
                (normalize_access_code(code), f"{action_prefix}%", day_start),
            ).fetchone()
            return int(row["cnt"]) if row else 0

    def check_and_consume_v6(
        self,
        raw_code: str,
        *,
        action: str = "v6_full_deck",
        cost: int = 1,
        detail: str = "",
    ) -> Dict[str, Any]:
        """Validate redeem code + enforce daily anti-abuse caps on PASS-30D codes before consuming."""
        code = normalize_access_code(raw_code)
        info = self.store.validate_for_use(code, amount=cost)
        cfg = get_indie_pricing_config()

        # Apply daily rate limits for 30-day pass codes (`PASS-*` or credits_total >= 500)
        is_pass = code.startswith("PASS") or info["credits_total"] >= 500
        if is_pass:
            if "wash" in action:
                cap = int(cfg["daily_limits"]["deep_wash"])
                used = self._today_usage_count(code, "v6_wash")
                if used >= cap:
                    raise BillingError("daily_limit", f"30 天畅用码今日深度洗图已达防刷上限（{cap} 次/天），明日自动恢复。")
            else:
                cap = int(cfg["daily_limits"]["full_deck"])
                used = self._today_usage_count(code, "v6_full")
                if used >= cap:
                    raise BillingError("daily_limit", f"30 天畅用码今日满血生成已达防刷上限（{cap} 次/天），明日自动恢复。")

        return self.store.consume(code, amount=cost, action=action, detail=detail)

    def batch_generate_for_tier(self, tier_id: str, count: int = 5, label: str = "") -> List[Dict[str, Any]]:
        cfg = get_indie_pricing_config()
        plan = next((p for p in cfg["plans"] if p["id"] == tier_id), None)
        if not plan or tier_id == "free":
            return self.store.create_codes(count=count, credits=5, prefix="PRO", label=label or "标准兑换码")
        return self.store.create_codes(
            count=count,
            credits=int(plan.get("default_credits", 6)),
            prefix=str(plan.get("code_prefix", "PRO")),
            label=label or plan["name"],
            valid_days=plan.get("valid_days"),
        )
