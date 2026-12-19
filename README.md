# OpenFalcon Studio

**词典笔开发者移动调试与 AI 轻应用工坊**（《移动项目开发》期末项目）。

## 核心特性

1. **纯局域网直连调试（免中转）**：通过 UDP 广播自动发现局域网内运行 `of-agent` 的词典笔（支持 Youdao P5 原厂系统与 OpenPenOS），基于 6 位 PIN 码与 9 字节二进制 `TunnelFrame` WebSocket 直连执行 Shell 诊断、文件/包管理与实时条形屏截图抓取。
2. **离线沙箱保底 (`000000`)**：内置虚拟 Youdao P5 (`960×266`) 沙箱设备，支持在无真机条件下完整体验指令执行、文件管理、`.amr` 安装启动与纯黑条形屏渲染截图。
3. **Gemini Neon 编译器闭环许愿工坊**：后端代理调用 `gemini-4-neon` 生成符合 OpenFalcon `240spx` / Pure-Black / Strip-CSS 规范的 Vue 2 SFC，通过预热 `@openfalcon/sdk` 编译池执行 `falcon build` + `falcon verify`，失败自动回喂编译器诊断至多 2 轮自愈后产出可安装 `.amr`，一键推笔点亮并抓图回显。
4. **微信小程序 + Docker Compose FastAPI 全栈**：5 个核心 Tab 页面 + 许愿详情页（共 6 页），包含 JWT 登录注册、常用设备簿 CRUD、数据聚合看板与四类边界防护。

## 快速启动

```bash
# 1. 生成本地 .env（自动从 gcloud 拉取密钥并配置随机 JWT_SECRET，不回显终端）
./scripts/init_local_env.sh

# 2. Docker Compose 一键启动后端
docker compose up -d --build

# 3. 验证服务健康状态
curl -sS http://127.0.0.1:8000/api/health
```

## 微信小程序联调

使用微信开发者工具打开 `miniprogram/` 目录，在「我的 / 个人中心」页可将后端服务地址设为局域网笔记本 IP（当前宿主示例：`http://192.168.9.103:8000`），真机/模拟器联调时请开启开发者工具右上角「不校验合法域名」选项。

## 课程交付文档索引

- [十章完整《开发文档》初稿（含附录）](docs/development_report.md)
- [《附录 C 功能核验表》（答辩核验对照）](docs/appendix_c_function_checklist.md)
- [现场答辩汇报指南（PPT 提纲、5 分钟逐字稿与现场改代码预案）](docs/defense_presentation_guide.md)
- [过程性开发分步表、边界测试矩阵与 AI 协作记录](docs/step_plan_and_test_matrix.md)

## 生成本地交付包与 Word 文档（个人信息不入 Git）

通过命令行参数将班级、学号、姓名注入本地忽略目录 `dist/`（包含纯净源码 `.zip` 与宋体小四 1.5 倍行距排版 `.docx`）：

```bash
./scripts/package_submission.sh \
  --class-name "数科24X" \
  --student-id "2024XXXXXXXXX" \
  --student-name "姓名" \
  --repo-url "https://github.com/CodingXiaoheng/openfalcon-studio"
```
