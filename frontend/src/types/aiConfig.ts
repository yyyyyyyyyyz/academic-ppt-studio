export type AiProviderMode = "hosted" | "local" | "openai" | "gemini" | "anthropic";
export type FigureProviderMode = "local" | "gemini" | "openai";

export interface AiConfig {
  presetId: string;
  provider: AiProviderMode;
  apiKey: string;
  accessCode: string;
  baseUrl: string;
  model: string;
  figureProvider: FigureProviderMode;
  figureApiKey: string;
  figureBaseUrl: string;
  figureModel: string;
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
  allowEmptyKey?: boolean;
}

export const AI_PRESETS: AiPreset[] = [
  {
    id: "local",
    name: "免费本地引擎",
    badge: "离线可用",
    description: "Word / PDF 结构解析、600 DPI 统计绘图与原生 .pptx 编译",
    category: "local",
    provider: "local",
    baseUrl: "",
    model: "",
    keyPlaceholder: "",
  },
  {
    id: "anthropic",
    name: "Anthropic Claude",
    badge: "学术写作强",
    description: "原生 Messages API · Claude 5.5 顶刊逻辑与全学科 SVG 机制图",
    category: "byok",
    provider: "anthropic",
    baseUrl: "https://api.anthropic.com",
    model: "claude-sonnet-5-5",
    recommendedModels: ["claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2", "claude-haiku-5-5"],
    keyPlaceholder: "sk-ant-...",
  },
  {
    id: "deepseek",
    name: "DeepSeek",
    badge: "深度推理",
    description: "DeepSeek V4.1 原生多模态看图 + 1M 上下文机制与实验解析",
    category: "byok",
    provider: "openai",
    baseUrl: "https://api.deepseek.com/v1",
    model: "deepseek-flash",
    recommendedModels: ["deepseek-flash", "deepseek-v4-pro"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "gemini",
    name: "Google Gemini",
    badge: "Gemini 4 多模态",
    description: "Gemini 4 Carbon / Neon / Hydrogen 原生多模态与视觉自检",
    category: "byok",
    provider: "gemini",
    baseUrl: "",
    model: "gemini-4-neon",
    recommendedModels: ["gemini-4-carbon", "gemini-4-neon", "gemini-4-hydrogen"],
    keyPlaceholder: "AIza...",
  },
  {
    id: "qwen",
    name: "通义千问 Qwen",
    badge: "国内直连",
    description: "阿里云百炼兼容模式 · Qwen3.8 Max / Flash 科学推理",
    category: "byok",
    provider: "openai",
    baseUrl: "https://dashscope.aliyuncs.com/compatible-mode/v1",
    model: "qwen3.8-max",
    recommendedModels: ["qwen3.8-max", "qwen3.8-flash", "qwen3.7-plus"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "kimi",
    name: "Kimi / Moonshot",
    badge: "超长文献",
    description: "Kimi K3.1 长篇学位论文全文精读与跨学科结构梳理",
    category: "byok",
    provider: "openai",
    baseUrl: "https://api.moonshot.cn/v1",
    model: "kimi-k3.1-pro",
    recommendedModels: ["kimi-k3.1-pro", "kimi-k3.1-pro-highspeed"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "zhipu",
    name: "智谱 GLM",
    badge: "中文长文",
    description: "智谱开放平台标准接口 · GLM-5.3 长文档解析",
    category: "byok",
    provider: "openai",
    baseUrl: "https://open.bigmodel.cn/api/paas/v4",
    model: "glm-5.3",
    recommendedModels: ["glm-5.3"],
    keyPlaceholder: "API Key",
  },
  {
    id: "doubao",
    name: "豆包 / 火山方舟",
    badge: "高速稳定",
    description: "火山引擎 Ark 兼容接口 · Doubao Seed 2.1（或填入推理接入点）",
    category: "byok",
    provider: "openai",
    baseUrl: "https://ark.cn-beijing.volces.com/api/v3",
    model: "doubao-seed-2-1-pro-260915",
    recommendedModels: ["doubao-seed-2-1-pro-260915", "doubao-seed-evolving"],
    keyPlaceholder: "Ark API Key",
  },
  {
    id: "openrouter",
    name: "OpenRouter 聚合",
    badge: "全模型路由",
    description: "一钥调用 Gemini 4 / Claude 5.5 / GPT-6 / DeepSeek V4",
    category: "byok",
    provider: "openai",
    baseUrl: "https://openrouter.ai/api/v1",
    model: "google/gemini-4-carbon",
    recommendedModels: [
      "google/gemini-4-carbon",
      "anthropic/claude-sonnet-5-5",
      "openai/gpt-6.2-sol",
      "deepseek/deepseek-flash",
    ],
    keyPlaceholder: "sk-or-v1-...",
  },
  {
    id: "siliconflow",
    name: "硅基流动",
    badge: "开源聚合",
    description: "国内高速托管 DeepSeek-V4 / Qwen3.8 开源旗舰",
    category: "byok",
    provider: "openai",
    baseUrl: "https://api.siliconflow.cn/v1",
    model: "deepseek-ai/DeepSeek-V4",
    recommendedModels: ["deepseek-ai/DeepSeek-V4", "Qwen/Qwen3.8-Max"],
    keyPlaceholder: "sk-...",
  },
  {
    id: "ollama",
    name: "Ollama 本地模型",
    badge: "隐私零费用",
    description: "本地部署 Qwen3.8 / DeepSeek-R1 / Llama 私有推理",
    category: "byok",
    provider: "openai",
    baseUrl: "http://127.0.0.1:11434/v1",
    model: "qwen3:14b",
    recommendedModels: ["qwen3:14b", "deepseek-r1:14b", "llama3.2:latest"],
    keyPlaceholder: "本地无需 Key（留空即可）",
    allowEmptyKey: true,
  },
  {
    id: "openai",
    name: "OpenAI / 自定义中转",
    badge: "GPT-6 兼容",
    description: "OpenAI GPT-6 官方或任意兼容格式 API 中转站",
    category: "byok",
    provider: "openai",
    baseUrl: "https://api.openai.com/v1",
    model: "gpt-6.2-sol",
    recommendedModels: ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna"],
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
    keyPlaceholder: "PRO-XXXX-XXXX / PACK-XXXX-XXXX / PASS-XXXX-XXXX",
  },
];

export const DEFAULT_AI_CONFIG: AiConfig = {
  presetId: "local",
  provider: "local",
  apiKey: "",
  accessCode: "",
  baseUrl: "",
  model: "",
  figureProvider: "local",
  figureApiKey: "",
  figureBaseUrl: "",
  figureModel: "",
};

const STORAGE_KEY = "academic_studio_byok_v1";

function isLocalhostUrl(url: string): boolean {
  const low = (url || "").toLowerCase();
  return low.includes("127.0.0.1") || low.includes("localhost");
}

export function loadAiConfig(): AiConfig {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_AI_CONFIG;
    const parsed = JSON.parse(raw) as Partial<AiConfig>;
    const provider: AiProviderMode =
      parsed.provider === "hosted" ||
      parsed.provider === "openai" ||
      parsed.provider === "gemini" ||
      parsed.provider === "anthropic" ||
      parsed.provider === "local"
        ? parsed.provider
        : "local";
    const figureProvider: FigureProviderMode =
      parsed.figureProvider === "gemini" || parsed.figureProvider === "openai" || parsed.figureProvider === "local"
        ? parsed.figureProvider
        : "local";
    return {
      presetId: parsed.presetId || provider,
      provider,
      apiKey: typeof parsed.apiKey === "string" ? parsed.apiKey : "",
      accessCode: typeof parsed.accessCode === "string" ? parsed.accessCode : "",
      baseUrl: typeof parsed.baseUrl === "string" ? parsed.baseUrl : "",
      model: typeof parsed.model === "string" ? parsed.model : "",
      figureProvider,
      figureApiKey: typeof parsed.figureApiKey === "string" ? parsed.figureApiKey : "",
      figureBaseUrl: typeof parsed.figureBaseUrl === "string" ? parsed.figureBaseUrl : "",
      figureModel: typeof parsed.figureModel === "string" ? parsed.figureModel : "",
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
  if (isHostedAiActive(cfg)) return true;
  if (cfg.provider === "local" || cfg.provider === "hosted") return false;
  if (cfg.apiKey.trim().length > 0) return true;
  return cfg.provider === "openai" && isLocalhostUrl(cfg.baseUrl);
}

function attachFigureHeaders(headers: Record<string, string>, active: AiConfig): void {
  const fp = active.figureProvider || "local";
  headers["X-Figure-Provider"] = fp;
  if (fp !== "local") {
    if (active.figureApiKey.trim()) {
      headers["X-Figure-Api-Key"] = active.figureApiKey.trim();
    }
    if (active.figureBaseUrl.trim() && fp === "openai") {
      headers["X-Figure-Base-Url"] = active.figureBaseUrl.trim();
    }
    if (active.figureModel.trim()) {
      headers["X-Figure-Model"] = active.figureModel.trim();
    }
  }
}

export function buildAiHeaders(cfg?: AiConfig): Record<string, string> {
  const active = cfg || loadAiConfig();
  if (active.provider === "hosted") {
    const code = active.accessCode.trim();
    const headers: Record<string, string> = code
      ? { "X-LLM-Provider": "hosted", "X-Access-Code": code }
      : { "X-LLM-Provider": "local" };
    attachFigureHeaders(headers, active);
    return headers;
  }

  const allowNoKey = active.provider === "openai" && isLocalhostUrl(active.baseUrl);
  if (active.provider === "local" || (!active.apiKey.trim() && !allowNoKey)) {
    const headers: Record<string, string> = { "X-LLM-Provider": "local" };
    attachFigureHeaders(headers, active);
    return headers;
  }

  const headers: Record<string, string> = {
    "X-LLM-Provider": active.provider,
  };
  if (active.apiKey.trim()) {
    headers["X-LLM-Api-Key"] = active.apiKey.trim();
  } else if (allowNoKey) {
    headers["X-LLM-Api-Key"] = "ollama";
  }
  if (active.baseUrl.trim() && (active.provider === "openai" || active.provider === "anthropic")) {
    headers["X-LLM-Base-Url"] = active.baseUrl.trim();
  }
  if (active.model.trim()) {
    headers["X-LLM-Model"] = active.model.trim();
  }
  attachFigureHeaders(headers, active);
  return headers;
}
