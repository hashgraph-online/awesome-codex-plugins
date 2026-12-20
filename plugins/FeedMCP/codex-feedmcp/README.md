# codex-feedmcp — FeedMCP OpenAI Codex 插件

**在 OpenAI Codex 中一键接入小红书、抖音、微信公众号/视频号、微博、B站、知乎、快手以及 TikTok、YouTube、X、Instagram、Reddit 等 21 个平台 193 个公开数据接口。**

> [English README](./README.en.md) · [官网中文文档](https://feedmcp.com/zh/?utm_source=codex_plugin) · [获取 API Key（送 $0.10 试用额度）](https://feedmcp.com/console/keys/?utm_source=codex_plugin) · [FeedMCP 主仓库](https://github.com/FeedMCP/feedmcp)

---

## 插件包含内容

- **远程 MCP 配置**（`plugins/feedmcp/.mcp.json`）：直连 `https://api.feedmcp.com/mcp`（Streamable HTTP + OAuth 2.1 DCR），零本地爬虫、免平台 Cookie。
- **Codex 市场清单**（`.agents/plugins/marketplace.json` & `plugins/feedmcp/.codex-plugin/plugin.json`）：符合 Codex 官方插件目录规范。
- **专用数据技能**（`plugins/feedmcp/skills/feedmcp-data/SKILL.md`）：引导 Codex 先用免费 `find` / `describe` 查接口和报价，再安全执行 `call`。

---

## 安装与使用

1. 将本仓库加入 Codex 插件源，或直接将 `plugins/feedmcp` 安装到 Codex 插件目录。
2. 首次使用时 Codex 会通过 OAuth 2.1 引导登录 FeedMCP 账号（邮箱注册即送 **$0.10 免费试用金**，无需绑卡），也可配置 Bearer `FEEDMCP_API_KEY`。
3. 试试直接向 Codex 提问：
   - *"用 FeedMCP 搜一下小红书上最近讨论露营装备的热门笔记，取第一页，先告诉我预估费用"*
   - *"用 FeedMCP 看看这条抖音视频评论区大家都在吐槽什么"*
   - *"用 FeedMCP 拉取这个微信公众号最近 10 篇文章的标题与阅读互动数据"*

---

## 价格与安全边界

- **只读公开数据**：不碰用户私有账号，不发帖、不点赞、不写入任何平台。
- **探索免费**：`find` / `describe` 免鉴权免费调用。
- **按次付费，失败免费**：单次调用低至 **$0.0003**，支持 `max_price` 预算限制，报错不扣费。

---

## 本地自检

```bash
node test.mjs
```

验证 Codex 市场清单、插件元数据、`.mcp.json`、Skill frontmatter，并对 `https://api.feedmcp.com/mcp` 发起免 Key 真实连通性测试。
