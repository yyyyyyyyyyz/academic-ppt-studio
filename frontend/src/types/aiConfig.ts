export type AiProviderMode = "hosted" | "local" | "openai" | "gemini";

export interface AiConfig {
  presetId: string;
  provider: AiProviderMode;
  apiKey: string;
  accessCode: string;
  baseUrl: string;
  model: string;
}

export interface AiPreset {
  id: string;
  name: string;
  badge: string;
  description: string;
  category: "local" | "byok" | "hosted";
  provider: AiProviderMode;
  baseUrl: string;
  model: string;
  recommendedModels?: string[];
  keyPlaceholder: string;
}

export const AI_PRESETS: AiPreset[] = [
  {
    id: "local",
    name: "免费本地引擎",
    badge: "离线可用",
    description: "零配置解析 Word/PDF、表格与 6 学科图谱",
    category: "local",
    provider: "local",
    baseUrl: "",
    model: "",
    keyPlaceholder: "",
  },
  {
    id: "deepseek",
    name: "DeepSeek",
    badge: "推理推荐",
    description: "深度学术大纲提炼与架构规划",
    category: "byok",
    provider: "openai",
    baseUrl: "https://api.deepseek.com/v1",
    model: "deepseek-chat",
    recommendedModels: ["deepseek-chat", "deepseek-reasoner"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "qwen",
    name: "通义千问",
    badge: "国内直连",
    description: "阿里云百炼兼容模式",
    category: "byok",
    provider: "openai",
    baseUrl: "https://dashscope.aliyuncs.com/compatible-mode/v1",
    model: "qwen-plus",
    recommendedModels: ["qwen-plus", "qwen-max", "qwen-turbo"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "zhipu",
    name: "智谱 GLM",
    badge: "中文长文",
    description: "智谱开放平台标准接口",
    category: "byok",
    provider: "openai",
    baseUrl: "https://open.bigmodel.cn/api/paas/v4",
    model: "glm-4-plus",
    recommendedModels: ["glm-4-plus", "glm-4-flash"],
    keyPlaceholder: "API Key",
  },
  {
    id: "kimi",
    name: "Kimi / Moonshot",
    badge: "长文献",
    description: "适合长篇 PDF / Word 全文精读",
    category: "byok",
    provider: "openai",
    baseUrl: "https://api.moonshot.cn/v1",
    model: "moonshot-v1-32k",
    recommendedModels: ["moonshot-v1-32k", "moonshot-v1-8k"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "gemini",
    name: "Google Gemini",
    badge: "多模态",
    description: "原生图文与论文结构理解",
    category: "byok",
    provider: "gemini",
    baseUrl: "",
    model: "gemini-2.5-flash",
    recommendedModels: ["gemini-2.5-flash", "gemini-2.5-pro"],
    keyPlaceholder: "AIza...",
  },
  {
    id: "openai",
    name: "OpenAI / 自定义",
    badge: "兼容接口",
    description: "OpenAI / 任意第三方中转站",
    category: "byok",
    provider: "openai",
    baseUrl: "https://api.openai.com/v1",
    model: "gpt-4o-mini",
    recommendedModels: ["gpt-4o-mini", "gpt-4o", "claude-sonnet-4-5"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "hosted",
    name: "官方 Pro 托管",
    badge: "兑换码",
    description: "输入站长兑换码即开即用",
    category: "hosted",
    provider: "hosted",
    baseUrl: "",
    model: "官方 Pro",
    keyPlaceholder: "PRO-XXXX-XXXX",
  },
];

export const DEFAULT_AI_CONFIG: AiConfig = {
  presetId: "local",
  provider: "local",
  apiKey: "",
  accessCode: "",
  baseUrl: "",
  model: "",
};

const STORAGE_KEY = "academic_studio_byok_v1";

export function loadAiConfig(): AiConfig {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_AI_CONFIG;
    const parsed = JSON.parse(raw) as Partial<AiConfig>;
    const provider: AiProviderMode =
      parsed.provider === "hosted" ||
      parsed.provider === "openai" ||
      parsed.provider === "gemini" ||
      parsed.provider === "local"
        ? parsed.provider
        : "local";
    return {
      presetId: parsed.presetId || provider,
      provider,
      apiKey: typeof parsed.apiKey === "string" ? parsed.apiKey : "",
      accessCode: typeof parsed.accessCode === "string" ? parsed.accessCode : "",
      baseUrl: typeof parsed.baseUrl === "string" ? parsed.baseUrl : "",
      model: typeof parsed.model === "string" ? parsed.model : "",
    };
  } catch {
    return DEFAULT_AI_CONFIG;
  }
}

export function saveAiConfig(cfg: AiConfig): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(cfg));
  } catch {
    // Ignore storage quota errors in private browsing modes
  }
}

export function isHostedAiActive(cfg: AiConfig): boolean {
  return cfg.provider === "hosted" && cfg.accessCode.trim().length > 0;
}

export function isCloudAiActive(cfg: AiConfig): boolean {
  return isHostedAiActive(cfg) || (cfg.provider !== "local" && cfg.provider !== "hosted" && cfg.apiKey.trim().length > 0);
}

export function buildAiHeaders(cfg?: AiConfig): Record<string, string> {
  const active = cfg || loadAiConfig();
  if (active.provider === "hosted") {
    const code = active.accessCode.trim();
    if (!code) {
      return {
        "X-LLM-Provider": "local",
        "X-Figure-Provider": "local",
      };
    }
    return {
      "X-LLM-Provider": "hosted",
      "X-Access-Code": code,
      "X-Figure-Provider": "local",
    };
  }
  if (active.provider === "local" || !active.apiKey.trim()) {
    return {
      "X-LLM-Provider": "local",
      "X-Figure-Provider": "local",
    };
  }
  const headers: Record<string, string> = {
    "X-LLM-Provider": active.provider,
    "X-LLM-Api-Key": active.apiKey.trim(),
    "X-Figure-Provider": "local",
  };
  if (active.baseUrl.trim() && active.provider === "openai") {
    headers["X-LLM-Base-Url"] = active.baseUrl.trim();
  }
  if (active.model.trim()) {
    headers["X-LLM-Model"] = active.model.trim();
  }
  return headers;
}
