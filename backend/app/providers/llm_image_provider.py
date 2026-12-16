"""Pluggable Multi-Model Provider Architecture for LLM Word Analysis, Image Generation & VLM Critique.

Supports:
1. Native Anthropic Claude Messages API (`anthropic` — claude-sonnet-4-5, claude-3-7-sonnet, etc.)
2. Native Google Gemini REST API (`gemini` — gemini-2.5-pro / flash + Nano Banana / Imagen image gen)
3. OpenAI-Compatible REST API (`openai` — OpenAI, DeepSeek-V3/R1, Qwen-Max/QwQ, Kimi, GLM-4,
   Doubao/Volcengine, OpenRouter, SiliconFlow, Ollama & custom relays)
4. Independent Cloud Image Generation Routing (`X-Figure-Provider`, `X-Figure-Api-Key`, `X-Figure-Model`)
5. Deterministic Local Studio Fallback (`local` or automatic fallback on any transient failure)
"""

from __future__ import annotations

import base64
from dataclasses import replace
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, Mapping, Optional
from urllib.parse import urlparse

import httpx

from ..config import Settings, get_settings

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", flags=re.DOTALL | re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", flags=re.IGNORECASE)


def _clean_http_url(raw: str) -> Optional[str]:
    val = (raw or "").strip().rstrip("/")
    if not val:
        return None
    parsed = urlparse(val)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return val
    return None


def extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """Resiliently parse JSON from reasoning models (<think> blocks, markdown fences, prose wrappers)."""
    if not raw_text:
        return None
    cleaned = _THINK_BLOCK_RE.sub("", str(raw_text)).strip()
    if not cleaned:
        return None

    # 1. Direct parse
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass

    # 2. Extract fenced ```json ... ``` block
    for m in _CODE_FENCE_RE.finditer(cleaned):
        candidate = m.group(1).strip()
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                return obj
        except Exception:
            continue

    # 3. Scan for outermost balanced {...} object
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(cleaned[start : end + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def _is_reasoning_model(model_name: str) -> bool:
    low = (model_name or "").lower()
    return any(tok in low for tok in ("reasoner", "deepseek-r1", "deepseek-v4-pro", "qwq", "o1", "o3", "o4-mini"))


def settings_from_request_headers(base: Settings, headers: Mapping[str, str]) -> Settings:
    """Create an isolated per-request Settings copy from BYOK HTTP headers without mutating global config."""
    lowered = {str(k).lower(): str(v).strip() for k, v in headers.items()}
    hdr_provider = lowered.get("x-llm-provider", "").lower()
    hdr_key = lowered.get("x-llm-api-key", "")
    hdr_base = lowered.get("x-llm-base-url", "")
    hdr_model = lowered.get("x-llm-model", "")

    hdr_fig = lowered.get("x-figure-provider", "").lower()
    hdr_fig_key = lowered.get("x-figure-api-key", "")
    hdr_fig_base = lowered.get("x-figure-base-url", "")
    hdr_fig_model = lowered.get("x-figure-model", "")

    if not hdr_provider and not hdr_key and not hdr_fig and not hdr_fig_key:
        return base

    allowed_text_modes = {"local", "openai", "gemini", "anthropic", "auto"}
    allowed_fig_modes = {"local", "openai", "gemini", "auto"}

    if hdr_provider in allowed_text_modes:
        provider_mode = hdr_provider
    elif hdr_key:
        provider_mode = "anthropic" if hdr_key.startswith("sk-ant-") else "openai"
    else:
        provider_mode = base.llm_provider_mode

    fig_mode = hdr_fig if hdr_fig in allowed_fig_modes else base.figure_provider_mode
    if hdr_fig_key and fig_mode == "local":
        fig_mode = "gemini" if hdr_fig_key.startswith("AIza") else "openai"
    updates: Dict[str, Any] = {
        "llm_provider_mode": provider_mode,
        "figure_provider_mode": fig_mode,
    }

    if provider_mode == "gemini":
        if hdr_key:
            updates["gemini_api_key"] = hdr_key
        if hdr_model:
            updates["gemini_text_model"] = hdr_model
    elif provider_mode == "anthropic":
        if hdr_key:
            updates["anthropic_api_key"] = hdr_key
        safe_url = _clean_http_url(hdr_base)
        if safe_url:
            updates["anthropic_base_url"] = safe_url
        if hdr_model:
            updates["anthropic_text_model"] = hdr_model
    elif provider_mode in {"openai", "auto"}:
        if hdr_key:
            updates["openai_api_key"] = hdr_key
        safe_url = _clean_http_url(hdr_base)
        if safe_url:
            updates["openai_base_url"] = safe_url
        if hdr_model:
            updates["openai_text_model"] = hdr_model

    # Independent cloud image generation configuration
    if hdr_fig_key:
        updates["figure_api_key"] = hdr_fig_key
    safe_fig_url = _clean_http_url(hdr_fig_base)
    if safe_fig_url:
        updates["figure_base_url"] = safe_fig_url
    if hdr_fig_model:
        updates["figure_model"] = hdr_fig_model

    return replace(base, **updates)


class ModelProvider:
    """Unified pluggable text / vision / image generation provider."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    def active_text_backend(self) -> str:
        mode = self.settings.llm_provider_mode
        if mode == "local":
            return "local"
        if mode == "anthropic" and self.settings.anthropic_api_key:
            return "anthropic"
        if mode == "gemini" and self.settings.gemini_api_key:
            return "gemini"
        if mode == "openai" and (self.settings.openai_api_key or "localhost" in self.settings.openai_base_url or "127.0.0.1" in self.settings.openai_base_url):
            return "openai"
        if mode == "auto":
            if self.settings.anthropic_api_key:
                return "anthropic"
            if self.settings.gemini_api_key:
                return "gemini"
            if self.settings.openai_api_key:
                return "openai"
        return "local"

    def active_image_backend(self) -> str:
        mode = self.settings.figure_provider_mode
        if mode == "local":
            return "local"
        fig_key = self.settings.figure_api_key
        if mode == "gemini" and (fig_key or self.settings.gemini_api_key):
            return "gemini"
        if mode == "openai" and (fig_key or self.settings.openai_api_key):
            return "openai"
        if mode == "auto":
            if fig_key or self.settings.gemini_api_key:
                return "gemini" if (self.settings.gemini_api_key and not self.settings.figure_base_url) else "openai"
            if self.settings.openai_api_key:
                return "openai"
        return "local"

    def active_text_model_name(self) -> str:
        backend = self.active_text_backend()
        if backend == "anthropic":
            return self.settings.anthropic_text_model
        if backend == "gemini":
            return self.settings.gemini_text_model
        if backend == "openai":
            return self.settings.openai_text_model
        return "local"

    def active_image_model_name(self) -> str:
        backend = self.active_image_backend()
        if backend == "gemini":
            return self.settings.figure_model or self.settings.gemini_image_model
        if backend == "openai":
            return self.settings.figure_model or self.settings.openai_image_model
        return "local"

    def supports_vision_critique(self) -> bool:
        backend = self.active_text_backend()
        if backend == "local":
            return False
        if backend in ("gemini", "anthropic"):
            return True
        low = self.active_text_model_name().lower()
        if any(t in low for t in ("deepseek-chat", "deepseek-reasoner", "deepseek-v4-pro")):
            return False
        return any(
            t in low
            for t in (
                "gpt-6",
                "gpt-5",
                "gpt-4o",
                "deepseek-flash",
                "qwen3.8",
                "qwen3.7",
                "qwen3-vl",
                "qwen2.5-vl",
                "glm-5",
                "glm-4v",
                "kimi-k3",
                "doubao-seed",
                "gemini",
                "claude",
                "vision",
                "-vl",
            )
        )

    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8192,
        temperature: float = 0.25,
        timeout: float = 75.0,
    ) -> Optional[str]:
        """Generate free-form text (such as clean raw SVG) via active cloud backend."""
        backend = self.active_text_backend()
        if backend == "local":
            return None

        try:
            if backend == "anthropic":
                url = f"{self.settings.anthropic_base_url.rstrip('/')}/messages"
                headers = {
                    "x-api-key": self.settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }
                payload: Dict[str, Any] = {
                    "model": self.settings.anthropic_text_model,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    parts = [b.get("text", "") for b in (data.get("content") or []) if isinstance(b, dict) and b.get("type") == "text"]
                    return "\n".join(parts).strip()

            if backend == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.settings.gemini_text_model}:generateContent?key={self.settings.gemini_api_key}"
                )
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    parts = data["candidates"][0]["content"]["parts"]
                    return "\n".join(str(p.get("text") or "") for p in parts).strip()

            if backend == "openai":
                url = f"{self.settings.openai_base_url.rstrip('/')}/chat/completions"
                headers = {}
                if self.settings.openai_api_key:
                    headers["Authorization"] = f"Bearer {self.settings.openai_api_key}"
                is_reasoner = _is_reasoning_model(self.settings.openai_text_model)
                payload = {
                    "model": self.settings.openai_text_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                }
                if not is_reasoner:
                    payload["temperature"] = temperature
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    return str(data["choices"][0]["message"]["content"] or "").strip()
        except Exception:
            return None

        return None

    def generate_json(self, system_prompt: str, user_prompt: str, timeout: float = 55.0) -> Optional[Dict[str, Any]]:
        """Attempt structured JSON generation via Anthropic, Gemini, or OpenAI-compatible LLM; returns None on fallback."""
        backend = self.active_text_backend()
        if backend == "local":
            return None

        try:
            if backend == "anthropic":
                url = f"{self.settings.anthropic_base_url.rstrip('/')}/messages"
                headers = {
                    "x-api-key": self.settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }
                payload = {
                    "model": self.settings.anthropic_text_model,
                    "max_tokens": 4096,
                    "temperature": 0.25,
                    "system": f"{system_prompt}\n\nIMPORTANT: Return ONLY a valid raw JSON object without markdown prose.",
                    "messages": [{"role": "user", "content": user_prompt}],
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    parts = [b.get("text", "") for b in (data.get("content") or []) if isinstance(b, dict) and b.get("type") == "text"]
                    return extract_json_object("\n".join(parts))

            if backend == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.settings.gemini_text_model}:generateContent?key={self.settings.gemini_api_key}"
                )
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.25},
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    txt = data["candidates"][0]["content"]["parts"][0]["text"]
                    return extract_json_object(txt)

            if backend == "openai":
                url = f"{self.settings.openai_base_url.rstrip('/')}/chat/completions"
                headers = {}
                if self.settings.openai_api_key:
                    headers["Authorization"] = f"Bearer {self.settings.openai_api_key}"
                is_reasoner = _is_reasoning_model(self.settings.openai_text_model)
                payload: Dict[str, Any] = {
                    "model": self.settings.openai_text_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                }
                if not is_reasoner:
                    payload["response_format"] = {"type": "json_object"}
                    payload["temperature"] = 0.25

                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    if resp.status_code == 400 and "response_format" in payload:
                        # Retry without response_format for relays / models that forbid json_object mode
                        payload.pop("response_format", None)
                        resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    txt = data["choices"][0]["message"]["content"]
                    return extract_json_object(txt)
        except Exception:
            return None

        return None

    def generate_image(
        self,
        prompt: str,
        output_png: Path,
        timeout: float = 75.0,
        aspect_ratio: str = "16:9",
        reference_image_path: Optional[Path] = None,
        transparent_bg: bool = False,
    ) -> bool:
        """Generate a raw studio-white scientific illustration via configured cloud backend.

        Supports:
        - Gemini Nano Banana 3 / Gemini image endpoints (with optional native transparency & inlineData edits)
        - ByteDance Volcengine Ark Seedream 5.5 / 5.0 Pro / 5.0 Flash (2K resolution + image-to-image refine)
        - OpenAI GPT-Image 2.6 Sunburst / Flare / compatible relays (/images/generations & /images/edits)
        """
        backend = self.active_image_backend()
        if backend == "local":
            return False

        output_png.parent.mkdir(parents=True, exist_ok=True)
        has_ref = bool(reference_image_path and Path(reference_image_path).is_file())

        try:
            if backend == "gemini":
                api_key = self.settings.figure_api_key or self.settings.gemini_api_key
                model_id = self.settings.figure_model or self.settings.gemini_image_model
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model_id}:generateContent?key={api_key}"
                )
                eff_prompt = prompt
                if transparent_bg and "transparent" not in eff_prompt.lower():
                    eff_prompt = f"{eff_prompt}\nBackground: clean isolated transparent background."
                parts: list[Dict[str, Any]] = []
                if has_ref and reference_image_path is not None:
                    ref_b64 = base64.b64encode(Path(reference_image_path).read_bytes()).decode("ascii")
                    parts.append({"inlineData": {"mimeType": "image/png", "data": ref_b64}})
                    parts.append({"text": f"Refine this scientific schematic while keeping structural layout consistent:\n{eff_prompt}"})
                else:
                    parts.append({"text": eff_prompt})
                payload = {
                    "contents": [{"parts": parts}],
                    "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    for cand in data.get("candidates", []):
                        for part in cand.get("content", {}).get("parts", []):
                            inline = part.get("inlineData") or part.get("inline_data")
                            if inline and inline.get("data"):
                                output_png.write_bytes(base64.b64decode(inline["data"]))
                                return True

            if backend == "openai":
                api_key = self.settings.figure_api_key or self.settings.openai_api_key
                base_url = (self.settings.figure_base_url or self.settings.openai_base_url).rstrip("/")
                model_id = self.settings.figure_model or self.settings.openai_image_model
                headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

                low_m = model_id.lower()
                is_seedream = "seedream" in low_m
                is_gpt_image = "gpt-image" in low_m

                if is_seedream:
                    size_str = {"16:9": "2048x1152", "4:3": "2048x1536", "1:1": "2048x2048", "3:4": "1536x2048"}.get(
                        aspect_ratio, "2048x1152"
                    )
                elif is_gpt_image:
                    size_str = {"16:9": "1536x1024", "4:3": "1536x1024", "1:1": "1024x1024", "3:4": "1024x1536"}.get(
                        aspect_ratio, "1536x1024"
                    )
                else:
                    size_str = "1024x1024"

                with httpx.Client(timeout=timeout) as client:
                    if has_ref and reference_image_path is not None and is_gpt_image:
                        try:
                            edit_url = f"{base_url}/images/edits"
                            with Path(reference_image_path).open("rb") as fp:
                                resp_edit = client.post(
                                    edit_url,
                                    headers=headers,
                                    data={"model": model_id, "prompt": prompt, "size": size_str},
                                    files={"image": ("base.png", fp, "image/png")},
                                )
                            if resp_edit.status_code == 200:
                                data = resp_edit.json()
                                item = data["data"][0]
                                if "b64_json" in item:
                                    output_png.write_bytes(base64.b64decode(item["b64_json"]))
                                    return True
                                if "url" in item:
                                    img_resp = client.get(item["url"])
                                    img_resp.raise_for_status()
                                    output_png.write_bytes(img_resp.content)
                                    return True
                        except Exception:
                            pass

                    url = f"{base_url}/images/generations"
                    payload: Dict[str, Any] = {
                        "model": model_id,
                        "prompt": prompt,
                        "n": 1,
                        "size": size_str,
                    }
                    if is_seedream:
                        payload["response_format"] = "b64_json"
                        if has_ref and reference_image_path is not None:
                            ref_b64 = base64.b64encode(Path(reference_image_path).read_bytes()).decode("ascii")
                            payload["image"] = f"data:image/png;base64,{ref_b64}"
                    elif is_gpt_image and transparent_bg:
                        payload["background"] = "transparent"

                    resp = client.post(url, headers=headers, json=payload)
                    if resp.status_code == 400:
                        payload.pop("background", None)
                        if is_seedream:
                            payload.pop("response_format", None)
                        if payload.get("size") != "1024x1024":
                            payload["size"] = "1024x1024"
                        resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    item = data["data"][0]
                    if "b64_json" in item:
                        output_png.write_bytes(base64.b64decode(item["b64_json"]))
                        return True
                    if "url" in item:
                        img_resp = client.get(item["url"])
                        img_resp.raise_for_status()
                        output_png.write_bytes(img_resp.content)
                        return True
        except Exception:
            return False

        return False

    def critique_image(self, image_path: Path, rubric_prompt: str, timeout: float = 35.0) -> Optional[Dict[str, Any]]:
        """Evaluate an image with VLM (OCR zero-text & aesthetic score). Returns None if offline/fallback."""
        backend = self.active_text_backend()
        if backend == "local" or not image_path.exists():
            return None

        b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
        try:
            if backend == "anthropic":
                url = f"{self.settings.anthropic_base_url.rstrip('/')}/messages"
                headers = {
                    "x-api-key": self.settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }
                payload = {
                    "model": self.settings.anthropic_text_model,
                    "max_tokens": 1024,
                    "temperature": 0.1,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": b64}},
                                {"type": "text", "text": f"{rubric_prompt}\nReturn valid JSON only."},
                            ],
                        }
                    ],
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    parts = [b.get("text", "") for b in (data.get("content") or []) if isinstance(b, dict) and b.get("type") == "text"]
                    return extract_json_object("\n".join(parts))

            if backend == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.settings.gemini_text_model}:generateContent?key={self.settings.gemini_api_key}"
                )
                payload = {
                    "contents": [
                        {
                            "parts": [
                                {"text": rubric_prompt},
                                {"inlineData": {"mimeType": "image/png", "data": b64}},
                            ]
                        }
                    ],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    txt = data["candidates"][0]["content"]["parts"][0]["text"]
                    return extract_json_object(txt)

            if backend == "openai":
                url = f"{self.settings.openai_base_url.rstrip('/')}/chat/completions"
                headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"} if self.settings.openai_api_key else {}
                payload = {
                    "model": self.settings.openai_text_model,
                    "response_format": {"type": "json_object"},
                    "temperature": 0.1,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": rubric_prompt},
                                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                            ],
                        }
                    ],
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    return extract_json_object(data["choices"][0]["message"]["content"])
        except Exception:
            return None

        return None

    def _scrub_secrets(self, text: str) -> str:
        cleaned = text
        for secret in (
            self.settings.gemini_api_key,
            self.settings.openai_api_key,
            self.settings.anthropic_api_key,
            self.settings.figure_api_key,
        ):
            if secret:
                cleaned = cleaned.replace(secret, "***")
        return cleaned

    def test_connection(self, timeout: float = 15.0) -> Dict[str, Any]:
        """Verify LLM connectivity for current settings (local deterministic, Anthropic, Gemini, or OpenAI-compatible)."""
        t0 = time.perf_counter()
        backend = self.active_text_backend()
        if backend == "local":
            return {
                "ok": True,
                "backend": "local",
                "model": "deterministic-local",
                "latency_ms": 0,
                "message": "本地确定性引擎已就绪（OriginPro 600 DPI / Blender PBR 3D / RDKit 与原生 PPTX 无需 API Key）",
            }

        active_model = (
            self.settings.anthropic_text_model
            if backend == "anthropic"
            else (self.settings.gemini_text_model if backend == "gemini" else self.settings.openai_text_model)
        )
        try:
            if backend == "anthropic":
                url = f"{self.settings.anthropic_base_url.rstrip('/')}/messages"
                headers = {
                    "x-api-key": self.settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }
                payload = {
                    "model": self.settings.anthropic_text_model,
                    "max_tokens": 32,
                    "messages": [{"role": "user", "content": 'Reply with JSON only: {"pong": true}'}],
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    _ = resp.json()
            elif backend == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.settings.gemini_text_model}:generateContent?key={self.settings.gemini_api_key}"
                )
                payload = {
                    "contents": [{"role": "user", "parts": [{"text": 'Return JSON: {"pong": true}'}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.0},
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    _ = data["candidates"][0]["content"]["parts"][0]["text"]
            elif backend == "openai":
                url = f"{self.settings.openai_base_url.rstrip('/')}/chat/completions"
                headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"} if self.settings.openai_api_key else {}
                payload = {
                    "model": self.settings.openai_text_model,
                    "max_tokens": 32,
                    "messages": [{"role": "user", "content": "Reply with OK"}],
                }
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    _ = data["choices"][0]["message"]["content"]
            latency = int((time.perf_counter() - t0) * 1000)
            img_info = (
                f" · 独立生图通道: {self.active_image_backend()} ({self.settings.figure_model or 'default'})"
                if self.active_image_backend() != "local"
                else " · 绘图通道: OriginPro 600 DPI + Blender PBR 本地引擎"
            )
            return {
                "ok": True,
                "backend": backend,
                "model": active_model,
                "latency_ms": latency,
                "message": f"连接成功！模型 {active_model} 响应耗时 {latency} ms{img_info}",
            }
        except Exception as exc:
            latency = int((time.perf_counter() - t0) * 1000)
            return {
                "ok": False,
                "backend": backend,
                "model": active_model,
                "latency_ms": latency,
                "message": f"连接失败：{self._scrub_secrets(str(exc))[:180]}",
            }

    def list_available_models(self, *, for_figure: bool = False, timeout: float = 15.0) -> Dict[str, Any]:
        """Fetch live model IDs from the configured provider's /models endpoint."""
        backend = self.active_image_backend() if for_figure else self.active_text_backend()
        if backend == "local":
            return {"ok": False, "provider": "local", "models": [], "message": "未配置 API Key"}

        try:
            models: list[str] = []
            with httpx.Client(timeout=timeout) as client:
                if backend == "gemini":
                    api_key = (self.settings.figure_api_key or self.settings.gemini_api_key) if for_figure else self.settings.gemini_api_key
                    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
                    resp = client.get(url)
                    resp.raise_for_status()
                    data = resp.json()
                    for m in data.get("models") or []:
                        name = str(m.get("name") or "").replace("models/", "").strip()
                        if name:
                            models.append(name)
                elif backend == "anthropic":
                    url = f"{self.settings.anthropic_base_url.rstrip('/')}/models"
                    headers = {
                        "x-api-key": self.settings.anthropic_api_key,
                        "anthropic-version": "2023-06-01",
                    }
                    resp = client.get(url, headers=headers)
                    resp.raise_for_status()
                    data = resp.json()
                    for m in data.get("data") or []:
                        mid = str(m.get("id") or "").strip()
                        if mid:
                            models.append(mid)
                elif backend == "openai":
                    api_key = (self.settings.figure_api_key or self.settings.openai_api_key) if for_figure else self.settings.openai_api_key
                    base_url = ((self.settings.figure_base_url or self.settings.openai_base_url) if for_figure else self.settings.openai_base_url).rstrip("/")
                    url = f"{base_url}/models"
                    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
                    resp = client.get(url, headers=headers)
                    resp.raise_for_status()
                    data = resp.json()
                    for m in data.get("data") or []:
                        mid = str(m.get("id") or "").strip()
                        if mid:
                            models.append(mid)

            deduped = list(dict.fromkeys(models))
            return {
                "ok": True,
                "provider": backend,
                "models": deduped,
                "message": f"已实时获取 {len(deduped)} 个可用模型",
            }
        except Exception as exc:
            return {
                "ok": False,
                "provider": backend,
                "models": [],
                "message": f"拉取模型列表失败：{self._scrub_secrets(str(exc))[:160]}",
            }
