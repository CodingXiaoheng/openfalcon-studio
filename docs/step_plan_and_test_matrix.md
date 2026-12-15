# 《移动项目开发》过程性交付材料与验证记录

## 一、分步开发记录表（对应第十二章“分步表”）

| 步骤 | 目标模块 | 让 AI / 工具做什么 | 如何验证与验收 |
| :--- | :--- | :--- | :--- |
| 1 | 笔端 `of-agent` 局域网直连扩展 | 在 `openfalcon-hub` 增加 `DEFAULT_LAN_PORT=18492`、UDP `OF_DISCOVER_V1` 与 PIN 鉴权 WebSocket `TunnelFrame` 服务 | `cargo test --workspace` 全部通过，`./scripts/build-all.sh` 产出 `aarch64` / `x86_64` musl 二进制与 `OpenFalcon-Hub.amr` |
| 2 | 数据库与 JWT 鉴权模块 | 实现 SQLite WAL 表结构、`bcrypt` 密码哈希、PyJWT 鉴权中间件及常用设备簿 CRUD | `pytest` 验证未授权返回 `401`、非法注册返回 `422`、设备增删改查持久化成功 |
| 3 | 局域网通道与虚拟 P5 沙箱 | 实现 Python `TunnelFrame` 客户端、`xrgb8888`/`rgb565` 帧缓冲转 PNG、以及 `000000` 虚拟 P5 沙箱 | `pytest` 实测启动真实 `x86_64` `of-agent` 验证 UDP 发现、`Exec`、`FileGet` 及沙箱 PNG 回传 |
| 4 | Gemini Neon 许愿编译闭环 | 封装 `gemini-4-neon` 后端代理、预热 `@openfalcon/sdk` 编译池与最多 2 轮自愈循环 | `POST /api/wishes?wait=true` 实测生成 `index.vue` 并通过 `falcon build` + `falcon verify`，推笔返回 PNG |
| 5 | 微信小程序 6 页面与 Docker 部署 | 构建 5 Tab + 详情页共 6 个原生页面、封装 `wx.request` 拦截与 Docker Compose | `docker compose up -d --build` 一键启动，Mac 局域网 `curl` 与微信开发者工具联调通过 |

---

## 二、硬性指标与四类边界测试验证记录表

### 1. 硬性指标 R1–R6 自查
- **R1（页面数量 ≥ 5）**：`dashboard`（看板）、`terminal`（终端）、`files`（文件与包管理）、`wish`（许愿工坊）、`wish-detail`（许愿详情，URL `?id=` 传参）、`profile`（个人中心与设备簿），共 **6 页**。
- **R2（自建 FastAPI 接口 ≥ 1）**：全量业务接口由 FastAPI 提供，前端全部经 `utils/request.js` 调用 `wx.request`。
- **R3（数据展示 ≥ 1）**：`GET /api/stats/overview` 动态汇总 SQLite 指令数、护栏拦截数、AI 编译成功率、自愈次数及笔端 RAM/存储占比。
- **R4（登录注册或本地数据管理）**：JWT 注册/登录/鉴权 + 常用词典笔设备簿增删改查 + `wx.setStorageSync` 持久化。
- **R5（可部署运行）**：根目录 `docker-compose.yml` + `backend/Dockerfile` + `./backend/data:/app/data` 数据卷。
- **R6（大模型密钥安全）**：`GEMINI_API_KEY` 仅存于后端 `.env`（`.gitignore` 忽略），通过请求头 `x-goog-api-key` 发送，前端代码无任何密钥。

### 2. 四类边界测试实测结果
| 边界类别 | 测试路径 / 操作 | 预期行为 | 实测结果 |
| :--- | :--- | :--- | :--- |
| **空输入** | 在终端提交纯空格命令 `""` / 许愿页提交空描述 | 前端拦截提示或后端返回 HTTP `400` | 返回 `400`（`命令不能为空`），页面正常提示且不白屏 |
| **网络失败 / 超时** | 连接不可达 IP `192.0.2.1:18492` 或关闭后端请求 | 触发超时保护并返回 `502`/`504` | 返回 `502`/`504` 与重试提示，不长时间卡死 |
| **非法输入 / 危险指令** | 提交超长 600 字符命令或 `rm -rf /` | 参数校验返回 `422`；高危指令返回 `400` 并记入护栏拦截统计 | `rm -rf /` 被拦截返回 `400`，`command_logs.blocked=1` |
| **重复提交防抖** | 连续快速点击“执行”或“开始 AI 许愿构建” | `busy`/`submitting` 锁拦截并发请求 | 仅触发一次请求，按钮进入禁用态直到响应返回 |

---

## 三、AI 协作记录表（可附于开发文档附录）

| 序号 | Prompt 要点（摘要） | AI 输出存在的问题 | 你如何验证并修正 |
| :--- | :--- | :--- | :--- |
| 1 | 实现 `of-agent` 局域网 WebSocket 服务 | 初期需复用现有 `remote.rs` 流控逻辑避免代码重复 | 将 `StreamSink` 与 `handle_incoming_frame` 抽为 `pub(crate)` 并经 `cargo test` 验证 |
| 2 | 设计 Gemini 许愿生成 OpenFalcon `.vue` 源码 | 模型偶尔会输出带复合 CSS 选择器或裸文本的节点 | 在后端加入 `falcon build` + `falcon verify` 真实编译器校验及 2 轮诊断回喂自愈 |
| 3 | 构建 Docker Compose 局域网直连环境 | 宿主代理环境变量若全局注入容器会阻断局域网 `192.168.x.x` 访问 | 仅在 `wish_agent.py` 请求 Gemini 时显式使用 `GEMINI_PROXY`，LAN 通信强制直连 |
| 4 | 编写微信小程序 `request.js` 与 `401` 处理 | 默认未区分 `401`、`4xx` 和 `5xx` 状态码语义 | 按状态码分级提示并在 `401` 时自动清理本地过期 Token |
| 5 | 编写离线虚拟 P5 沙箱截图渲染 | 需要贴合真实 P5 `960×266` 纯黑条形屏比例 | 使用 `Pillow` 按 `960×266` 动态渲染当前激活 `.amr` 状态并经 `pytest` 验证 PNG 魔数 |
