# 附录 C 功能核验表（提交时自查，答辩时对照）

> **课程名称**：《移动项目开发》（2026—2027-1）  
> **项目名称**：OpenFalcon Studio：词典笔开发者移动调试与 AI 轻应用工坊  
> **班级 / 学号 / 姓名**：数科 24X / 【请填写学号】 / 【请填写姓名】  
> **Git 公开仓库地址**：https://github.com/CodingXiaoheng/openfalcon-studio  
> **代码存档包命名**：`【班级】-【学号】-【姓名】.zip`（已剔除 `node_modules`、`.venv`、`.env`、`.DS_Store`）

---

## 一、MVP 功能核验表（与《开发文档》第 2 节 `F1`—`F10` 一一对应）

| 编号 | 功能（与文档第 2 节对应） | 验收标准 | 结果 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| **F1** | 局域网词典笔自动发现与离线沙箱双模连接 | 点击扫描可经 UDP 探测发现局域网 P5 真机并返回虚拟 P5 沙箱选项；错误 PIN 返回 401；正确 PIN 或 `000000` 建立会话并展示硬件元信息 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/dashboard/index`；后端 `POST /api/devices/discover`、`connect`（用例 TC-01） |
| **F2** | 词典笔条形屏实时抓图与双运行时画面自适应 | 连接与刷新能回传 960×266 正向 PNG 截图，自动裁切旋转原厂 Weston `480×960` 竖向缓冲或直出 OpenFalcon 原生画面；支持运行时一键切换 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/dashboard/index`；后端 `POST /api/devices/screenshot`、`runtime-switch`（用例 TC-02） |
| **F3** | 远程 Shell 诊断终端与快捷指令集 | 终端支持点击快捷诊断芯片或输入合法命令执行，实时显示输出、退出码与毫秒级耗时，执行记录持久化至历史列表 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/terminal/index`；后端 `POST /api/debug/exec`、`GET /api/debug/history`（用例 TC-03） |
| **F4** | 高危破坏性指令安全护栏与输入边界防护 | 拦截空输入、超长 512+ 字符及空字节注入；正则安全护栏阻断 `rm -rf /`、`mkfs`、`dd of=/dev/` 等破坏指令返回 400 并记入审计；提交按钮防连点 | ☑ 完整  ☐ 部分  ☐ 未实现 | `debug_router.DANGEROUS_PATTERNS` + 前端 `busy`/`submitting` 锁（用例 TC-04, BC-01~04） |
| **F5** | 笔端文件系统浏览、在线文本读写与 `.amr` 应用包管控 | 支持目录浏览与返回上级并显示权限/大小；可阅读 ≤256 KB 文本及 SHA-256 摘要并编辑写回；可查看已装 `.amr` 列表并启动/停止/卸载 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/files/index`；后端 `/api/fs/list, read, write, apps, apps/action`（用例 TC-05） |
| **F6** | Gemini Neon 编译器闭环的 AI 许愿轻应用生成 | 后端代理 `gemini-4-neon` 生成遵循 `240spx` 纯黑规范的 Vue 2 SFC，经预热 `@openfalcon/sdk` 编译池执行 `falcon build/verify`，失败最多自动回喂自愈 2 轮并产出 `.amr` | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/wish/index`；后端 `POST /api/wishes` + `wish_agent.py`（用例 TC-06） |
| **F7** | 许愿作品集详情检视、一键隔空装机亮屏与 `.amr` 归档下载 | 点击列表项带 `?id=` 参入详情页查看自愈轮次、校验报告与源码；支持一键推笔安装点亮并回显新截图；支持 `.amr` 流式下载 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/wish-detail/index`；后端 `GET /api/wishes/{id}`、`download`、`POST deploy`（用例 TC-07） |
| **F8** | 研发遥测与系统数据聚合统计看板 | 动态汇总 SQLite 中累计指令、护栏拦截数、平均耗时、Top 5 命令、AI 编译成功率、自愈数、机型分布与在线笔端 RAM/存储占比 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/dashboard/index`；后端 `GET /api/stats/overview`（用例 TC-08） |
| **F9** | 基于 bcrypt 与 JWT 的开发者注册、登录与登录态管理 | 注册格式校验、重复用户名拦截（409）、bcrypt 哈希存储；登录签发 Bearer JWT 并持久化；`401` 自动清理本地过期凭证 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/profile/index` + `utils/request.js`；后端 `/api/auth/*`（用例 TC-09） |
| **F10** | 常用词典笔设备簿增删改查与本地配置持久化 | 登录态下设备档案增删改查持久化不丢失；支持最近连接时间更新；支持后端 `apiBaseUrl` 本地持久化保存 | ☑ 完整  ☐ 部分  ☐ 未实现 | 前端 `pages/profile/index`；后端 `/api/saved-devices/*`（用例 TC-10） |

---

## 二、功能完成度自算说明

按课程评分公式 $S_B = 16 \times \frac{a + 0.6b}{n}$：

- MVP 功能总条数：$n = 10$（`F1`—`F10`）
- 完整实现条数：$a = 10$
- 部分实现条数：$b = 0$
- 功能完成度预计得分：$S_B = 16 \times \frac{10 + 0.6 \times 0}{10} = 16.0$（满分）

---

## 三、硬性指标 `R1`—`R6` 现场快速核验索引（供答辩对照）

| 编号 | 指标要求 | 本项目快速核验证据位置 |
| :--- | :--- | :--- |
| **R1** | 页面数量 ≥ 5 且每页可达正常渲染 | `miniprogram/app.json`（5 Tab + `pages/wish-detail/index` 共 **6 页**，逐一点击 Tab 与“查看详情/源码”可达） |
| **R2** | 前端实际调用自建 FastAPI 接口 | 微信开发者工具 Network 面板实时抓包（所有请求经 `miniprogram/utils/request.js` 调用 `http://<LAN-IP>:8000/api/*`） |
| **R3** | 数据来自接口或存储而非 WXML 写死 | 首页看板统计来自 `GET /api/stats/overview` 实时 SQLite 聚合；设备簿、终端历史与许愿作品集均动态持久化落库 |
| **R4** | 登录校验与本地/数据库增删改查 | `pages/profile/index` 注册/登录/注销（JWT `HS256`）+ 常用设备簿 CRUD + `wx.setStorageSync` 持久化，刷新不丢失 |
| **R5** | 可部署运行 | 根目录 `docker-compose.yml` 执行 `docker compose up -d --build` 一键拉起全环境，同时提供虚拟沙箱 `000000` 离线兜底 |
| **R6** | 代码与 Git 历史无 API Key 泄露 | `GEMINI_API_KEY` 仅存于被 `.gitignore` 忽略的 `.env`，后端通过 `x-goog-api-key` 请求头转发；全库及提交历史无密钥残留 |
