# Academic Studio 微信小程序（个人主体原生版）

原生微信小程序源码，**零 npm 依赖、无 `<web-view>`、无虚拟支付**，100% 复用 `https://yzckhub.cn` 后端接口。

## 功能页面
1. **实验台首页 (`pages/index/index`)**：时间感轻问候、每日科研好运签（支持换签）、累计省时徽章与 3 大工具入口。
2. **洗图与组合图拆解 (`pages/washer/index`)**：支持 `wx.chooseMessageFile` 直接从微信聊天选 PDF / 组合图截图，或拍照/相册选图；一键存相册、发给文件传输助手。
3. **ChemDraw 反应与结构式 (`pages/chemdraw/index`)**：支持中文全角括号 `氯苯（c1ccccc1Cl）`、嵌套括号与真实反应条件提取；一键保存高清图或发送 `.cdxml` / `.pdf` / `.pptx` 给电脑。
4. **一键生成科研 PPT (`pages/ppt/index`)**：聊天直选 Word / PDF 或粘贴大纲，免费本地引擎生成可编辑 `.pptx`，预览封面后一键转发给文件传输助手。
5. **科研陪伴与战报 (`pages/companion/index`)**：省时成就徽章、Canvas 2D 今日科研战报图保存相册、审稿意见/导师批注温柔翻译器（免费确定性规则引擎）。

## 微信开发者工具导入与提审步骤
1. 登录微信公众平台（https://mp.weixin.qq.com）注册个人主体小程序并启动 **小程序备案**。
2. 在 **开发管理 → 开发设置 → 服务器域名** 中，将以下三项全部加入：
   - `request 合法域名`：`https://yzckhub.cn`
   - `uploadFile 合法域名`：`https://yzckhub.cn`
   - `downloadFile 合法域名`：`https://yzckhub.cn`
3. 打开 **微信开发者工具 → 导入项目**，目录选择本文件夹 `miniprogram/`，将 `project.config.json` 里的 `appid` 改为你的真实 AppID。
4. 可选：如需启用真实微信 `openid` 跨设备同步省时成就，在服务端 `.env` 中配置 `WX_APPID` 与 `WX_APPSECRET` 并重启容器即可；不配置时自动以访客模式正常运行。
5. 审核类目建议选择：**工具 → 效率**。本小程序主推确定性绘图、拆图、洗图与排版工具，不宣传 AI 对话/生成能力，不接入小程序虚拟支付。
