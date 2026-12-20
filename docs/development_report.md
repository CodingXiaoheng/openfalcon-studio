# 《OpenFalcon Studio：词典笔开发者移动调试与 AI 轻应用工坊》开发文档

> **课程名称**：《移动项目开发》（2026—2027 学年第一学期期末考核）  
> **项目名称**：OpenFalcon Studio：词典笔开发者移动调试与 AI 轻应用工坊  
> **微信公众平台对标类目**：工具 → 设备管理 / 效率（个人主体可发布范围）  
> **适用专业 / 班级**：数据科学与大数据技术 · 数科 24X  
> **学号 / 姓名**：【请填写学号】 【请填写姓名】  
> **提交日期**：2026 年 12 月  

---

# 一、引言

## （一）项目背景与研究动机

近年来，便携式嵌入式智能硬件在中学生与高校学习者群体中迅速普及，典型代表如搭载 Rockchip RK3566 芯片、aarch64 架构嵌入式 Linux 系统及 960×266 超宽 OLED 纯黑条形屏的有道词典笔 P5。围绕这类硬件，作者前期从零干净室构建了开源轻应用运行时生态 **OpenFalcon** 及其前端工具链 `@openfalcon/sdk` 与 `.amr` 应用包规范。然而，在持续运营和维护该开源社区的过程中，开发者用户群体的真实结构暴露出了传统 PC 调试与裸代码开发难以适配的刚性需求：

其一，**生态使用者中高中生占有相当高的比例，而他们普遍只有“手里的词典笔 + 周末的手机”，却没有个人开发电脑**。中学校园严格禁止学生携带智能手机入校，词典笔往往是学生在教室与宿舍唯一能合法随身携带、具备完整彩色屏幕的 Linux 智能终端。为了满足在校学习查词之外的定制需求（例如课表提醒、公式速查、纯净倒计时番茄钟、便携日程卡片），大量高中生自发参与词典笔轻应用开发与折腾。但受限于高中阶段学业与家庭设备条件，大多数学生直到考入大学后才拥有自己的个人笔记本电脑，此前在周末或假期能够自由支配的个人计算设备几乎只有智能手机。因此，彻底摆脱传统电脑端 USB ADB 线缆、串口与专业 IDE 依赖，直接利用免安装的**微信小程序**在局域网内进行无线调试、目录排查，并结合近年成熟的**大语言模型实现自然语言“许愿式编程”** [1, 7, 8]，已成为降低该生态创作门槛最切合实际的方案。

其二，**高中生开发者缺乏系统的嵌入式工程素养，极易因误操作或直接运行 AI 生成的劣质代码导致设备“变砖”**。词典笔条形屏的设计基准高度固定为 `240spx`（视口比例约 3.6:1），基于 QuickJS 与高度裁剪的 Strip-CSS 引擎渲染，禁用网格、阴影与复合选择器，原生层又运行在共享同一物理存储的嵌入式 Linux Root 环境下。零基础的高中生开发者一方面常常在照搬网络教程时误敲破坏性 Root Shell 指令（如误删系统目录或擦除分区），另一方面若直接把未经过校验的大模型“幻觉代码”推送到笔端，极易引发渲染器死锁、包注册表损坏甚至使一台千元学习设备在返校前“变砖”无法开机。因此，移动调试与 AI 编程工坊必须同时扮演“防变砖安全守门员”的角色 [7]。

## （二）要解决的核心问题

针对上述基于真实社区调研提炼的三大矛盾，本项目设计并实现《OpenFalcon Studio：词典笔开发者移动调试与 AI 轻应用工坊》，重点解决以下三项核心问题：

### 1. 面向“有手机、无电脑”场景的局域网免中转无线直连

在笔端守护进程 `of-agent` 中原生扩展纯局域网监听能力，在后端通过跨网卡广播、ARP 邻居直连及子网单播探测自动发现局域网设备，再经由 6 位动态 PIN 码鉴权并复用 9 字节二进制帧 WebSocket 协议 [3] 直连通信，彻底摆脱 PC ADB 线缆与公网中转服务器依赖，使高中生与极客开发者在周末用手机微信小程序即可完成指令诊断、文件编排、应用启停与实时画面回显。

### 2. 经真实编译器把关的“许愿式编程”与三重防变砖安全机制

为防止无工程经验的开发者因误输高危命令或运行劣质 AI 代码毁损系统，设计贯穿“命令层—编译层—运行时层”的纵深防线：后端对高危破坏性指令实施拦截审计；在服务端构建本地预热的 `@openfalcon/sdk` 编译池 [2, 8]，使 Gemini 大模型生成的 Vue 2 单文件组件（SFC）必须先通过真实的 `falcon build` 与 `falcon verify` Strip-CSS 静态校验方可产包，失败时自动回喂诊断最多 2 轮自愈迭代 [7]；若推笔运行时仍触发异常终止，笔端底座看门狗自动安全回退原厂系统，真正做到“敢于让新手试错，但绝不让设备变砖”。

### 3. 研发过程数据聚合与无真机离线沙箱保底验证

围绕嵌入式调试产生的命令执行记录、安全护栏拦截事件、AI 编译成功率与自愈轮次构建 SQLite 持久化统计看板 [5]；同时内置完整的虚拟 Youdao P5（960×266）离线沙箱传输层实现，保证在脱离实体硬件、校园网隔离或答辩突发断网条件下，系统全部核心链路仍可稳定运行与可复核验收。

## （三）目标用户与微信公众平台类目定位

本系统服务于两类核心人群：第一类是**暂无个人开发电脑的高中生词典笔创客与入门开发者**，周末用手机小程序即可低风险完成设备排障与“许愿生成校内学习工具”；第二类是**高校嵌入式学习者与 OpenFalcon 生态维护者**，利用局域网免线缆调试、原厂/开源双系统抓图对比与 SQLite 遥测看板提升多设备适配效率。为严格符合课程立项与微信公众平台个人主体小程序准入规范 [1]，项目命名为“OpenFalcon Studio：词典笔开发者移动调试与 AI 轻应用工坊”，功能聚焦局域网设备运维看板、配置编辑、构建记录管理与效率工具辅助生成，对标微信公众平台个人主体可发布的 **「工具 → 设备管理 / 效率」** 类目。同时，系统深度融合 SQLite 多维研发遥测聚合统计与后端大模型编译自愈代理，契合数据科学与大数据技术专业实践要求。

---

# 二、系统需求分析

## （一）典型用户故事

### 1. 无线调试与双运行时状态巡检（US-01）

作为一名嵌入式开发者，我希望在手机微信小程序上自动扫描同一 Wi-Fi 下的词典笔并输入笔端动态 6 位 PIN 码建立连接，实时看到词典笔的当前屏幕画面、硬件架构与内存存储占用情况，并在需要时一键切换“原厂系统”与“OpenFalcon 运行时”，从而彻底摆脱携带 USB 数据线与电脑终端的束缚。

### 2. 移动端防变砖安全终端与配置文件热修（US-02）

作为一名周末在家用手机进行调试的高中生玩家，我希望无需电脑数据线即可直接点选快捷诊断芯片或输入 Shell 指令查看笔端状态，同时系统必须在命令下发前强力拦截我误输或误粘的毁灭性磁盘擦除命令以免把词典笔弄成“砖头”；我还希望能像逛手机文件夹一样浏览 `/userdisk` 配置与 `.amr` 应用列表并安全启停。

### 3. 无开发电脑下的一句话“许愿式”定制微应用（US-03）

作为一名校园禁带手机、仅在周末靠家用手机折腾词典笔的轻量创客，我没有个人开发电脑也未曾系统学过嵌入式前端规范，我希望能用自然语言许愿所需工具（如“纯黑背景 25 分钟番茄钟”），由后端大模型与真实编译器自动完成编码、防变砖静态校验、报错自愈与 `.amr` 打包，检视源码后一键推送到词典笔屏幕点亮运行带回学校使用。

### 4. 多设备档案管理与研发质量复盘（US-04）

作为一名长期维护多台测试设备的用户，我希望注册独立账号并将宿舍 P5、实验室测试机与离线沙箱保存在个人常用设备簿中以便随时增删改查和一键重连；同时能在首页看板直观查看近期指令拦截次数、AI 一次编译通过率、自愈贡献率与硬件机型偏好。

## （二）MVP 范围界定与立项约束核对

为确保作品在课程周期内高质量闭环并严格对齐《功能核验表》验收口径，本期最小可行产品（MVP）边界如下：在通信层面聚焦局域网免中转直连与离线虚拟沙箱双模，不涉及公网穿透与多人多租户权限体系；在 AI 构建层面聚焦高成功率的单页面交互式 `.amr` 轻应用自动生成与推送点亮，不引入复杂的多文件原生 C++ 交叉编译；在安全层面强制实施前后端隔离，所有大模型密钥、JWT 签发密钥与危险指令审计均收口于后端容器。

逐条核对课程立项三项核心约束与六项硬性指标：微信类目符合个人主体「工具 → 设备管理 / 效率」规范；系统至少在首页数据统计看板（指令遥测与 AI 构建指标聚合）和 Gemini 轻应用生成代理两处深度结合数据统计与大模型技术；小程序端包含 5 个底部标签页与 1 个参数化详情页共 6 个独立页面（满足 R1）；全量业务数据经 FastAPI 接口通过 `wx.request` 实时获取与提交（满足 R2、R3）；提供 bcrypt 密码校验、JWT 鉴权、常用设备簿 CRUD 与本地存储持久化（满足 R4）；支持 `docker compose up -d --build` 一键容器化部署与离线沙箱演示（满足 R5）；`GEMINI_API_KEY` 仅存于后端 `.env` 并经请求头转发，前端与 Git 提交历史零敏感信息残留（满足 R6 与否决条款 V3）。

## （三）功能需求清单（编号 F1—F10）

基于上述用户故事，确定本期系统 10 项核心功能清单（编号自提交起锁定，全程贯穿设计、实现、测试与《附录 C 功能核验表》）：

| 编号 | 功能名称 | 对应用户故事 | 优先级 | 明确可核验的验收标准 |
| :--- | :--- | :--- | :--- | :--- |
| **F1** | 局域网词典笔自动发现与离线沙箱双模连接 | US-01、US-04 | P0 | 点击扫描可经 UDP 探测发现局域网内 P5 真机并返回虚拟 P5 沙箱选项；输入错误 PIN 返回 401 提示，输入正确 6 位 PIN 或 `000000` 成功建立调试会话并返回设备元信息。 |
| **F2** | 词典笔条形屏实时抓图与双运行时画面自适应 | US-01 | P0 | 连接设备或点击刷新截屏能回传 960×266 正向 PNG 画面（原厂 Weston 竖向缓冲自动裁切旋转，OpenFalcon 直出原生截图）；支持触发原厂系统与 OpenFalcon 运行时热切换。 |
| **F3** | 远程 Shell 诊断终端与快捷指令集 | US-02 | P0 | 终端页支持点选快捷诊断芯片或输入合法 Shell 命令执行，2 秒内展示标准输出、退出码与毫秒耗时；最近执行历史可查询且入库保存。 |
| **F4** | 高危破坏性指令安全护栏与输入边界防护 | US-02 | P0 | 空输入、超长 512+ 字符或含空字节输入被拦截并返回明确错误码；`rm -rf /`、`mkfs`、`dd of=/dev/` 等危险指令被后端护栏拦截返回 400 且阻断计数加一；前端提交按钮具备加载互斥锁防连点重复提交。 |
| **F5** | 笔端文件系统浏览、在线文本读写与 `.amr` 应用包管控 | US-02 | P0 | 支持逐级进入或返回上级目录并展示权限、字节大小与修改时间；可读取 ≤256 KB 文本文件并查看 SHA-256 摘要及编辑写回；可列出已装 `.amr` 应用并执行启动、停止或卸载。 |
| **F6** | Gemini Neon 编译器闭环的 AI 许愿轻应用生成 | US-03 | P0 | 输入自然语言需求并选定机型规格后，后端调用大模型生成 `index.vue` 并执行 `falcon build` 与 `falcon verify`；编译出错时自动回喂诊断最多 2 轮自愈并产出 `.amr` 实体文件与状态流转记录。 |
| **F7** | 许愿作品集详情检视、一键隔空装机亮屏与 `.amr` 归档下载 | US-03 | P0 | 作品列表点击进入带 `?id=` 参数的详情页，可完整查看编译日志、自愈轮次与 Vue 源码；已连接设备时可一键安装并拉起运行，同时自动回显笔端新截图；支持导出下载 `.amr` 文件。 |
| **F8** | 研发遥测与系统数据聚合统计看板 | US-01、US-04 | P1 | 看板实时请求后端聚合接口，展示累计指令数、护栏拦截数、平均耗时、Top 5 高频命令、AI 编译成功率、自愈次数、目标机型分布及在线设备 RAM 与存储占用进度条。 |
| **F9** | 基于 bcrypt 与 JWT 的开发者注册、登录与登录态管理 | US-04 | P1 | 支持账号格式校验、bcrypt 密码加盐哈希入库及重复用户名拦截（409）；登录成功签发 HS256 JWT 并写入本地缓存；`401` 失效凭证自动清除本地登录态并提示重新登录。 |
| **F10** | 常用词典笔设备簿增删改查与本地配置持久化 | US-04 | P1 | 登录状态下可在设备簿中新增、编辑、删除常用词典笔地址与 PIN 提示并即时持久化到 SQLite，刷新与重进不丢失；未登录与已登录均可修改并本地持久化后端服务地址。 |

## （四）非功能性需求与安全边界约束

### 1. 性能与实时性指标

局域网环境下单条轻量 Shell 命令往返耗时应控制在 150 ms 以内，单次 960×266 条形屏抓图传输应在 1.5 s 内完成；借助容器内预置的 `@openfalcon/sdk` 预热模板池，单轮 Vue 2 SFC 编译与 `falcon verify` 校验耗时应控制在 5 s 以内，避免微信客户端请求触发 15 s 默认超时。

### 2. 健壮性与四类边界约束

系统在前端输入校验、网络请求层与后端路由参数模型三处落实以下边界策略：（1）**空输入防护**：终端空白命令、空白文件写入路径、空白许愿词及空主机地址均在提交前提醒或在服务端返回 HTTP 400，页面保持稳定渲染不白屏；（2）**网络与超时降级**：局域网连接 5 s 超时保护与单命令 10～12 s 读流超时保护，目标不可达时快速返回 HTTP 502 或 504 并展示重试按钮；（3）**非法数据防护**：利用 Pydantic 严格限制命令 ≤512 字符、许愿词 ≤1000 字符、文件 ≤256 KB，拒绝空字节注入与高危破坏指令；（4）**防抖与并发保护**：终端提交态 `busy` 锁、许愿提交态 `submitting` 锁与文件加载态 `loading` 锁禁止重入点击，并采用后端单连接协程写入锁保护 WebSocket 帧序完整。

---

# 三、总体设计

## （一）系统总体架构设计

系统采用“移动端表现层—容器化应用编排层—硬件端直连代理层”的三层解耦架构，整体数据流与控制流如图 1 所示：

```mermaid
flowchart LR
    subgraph MP["微信小程序端 (6 个原生页面)"]
        P1["看板 / 终端 / 文件 / 许愿 / 我的"]
        P2["许愿详情页 (?id=)"]
        REQ["utils/request.js (JWT + 错误分级)"]
        P1 --> REQ
        P2 --> REQ
    end

    subgraph BE["FastAPI 后端容器 (Docker · network_mode: host)"]
        API["REST API 路由群 (7 组路由)"]
        SM["SessionManager (会话与传输抽象)"]
        LAN["LanPenClient (UDP探测 + 9B TunnelFrame WS)"]
        MOCK["MockPenSandbox (960x266 离线仿真)"]
        AGENT["WishAgent (gemini-4-neon + 2轮自愈)"]
        POOL["预热编译池 (/opt/of-build-pool/template)"]
        DB[("SQLite WAL 数据库")]
        API --> SM
        SM --> LAN
        SM --> MOCK
        API --> AGENT
        AGENT --> POOL
        API --> DB
    end

    subgraph PEN["有道词典笔 P5 硬件端 (192.168.9.107:18492)"]
        OF["of-agent v0.2.10 (Rust 静态 musl)"]
        SHELL["Shell Exec / FS / miniapp_cli"]
        CAP["截屏引擎 (OpenFalcon / weston-screenshooter)"]
        OF --> SHELL
        OF --> CAP
    end

    REQ -- "HTTPS/HTTP (LAN :8000)" --> API
    LAN <-- "UDP OF_DISCOVER_V1 & WS /ws/lan?pin=" --> OF
    AGENT -. "x-goog-api-key (仅服务端proxy)" .-> GEM["Google Gemini 4 Neon API"]
```

### 1. 三端解耦通信与编译闭环架构

微信小程序端聚焦移动端高可读性交互界面与防呆操作体验，不直接持有硬件长连接也不保存任何大模型私钥；FastAPI 后端容器负责身份认证、SQLite 数据聚合、会话抽象路由、高危命令护栏、Gemini API 代理与 `@openfalcon/sdk` 预热编译构建 [2, 6]；硬件端 `of-agent v0.2.10` 在词典笔后台监听 `0.0.0.0:18492`，提供 UDP 自动发现响应与 WebSocket 二进制流多路复用服务 [3]。

### 2. 前期自研 OpenFalcon 开源底座与本期课程新建工作边界

为严谨界定工程归属，下表将作者前期独立开源的 OpenFalcon 底层生态系统与本次《移动项目开发》课程独立新建交付的全栈系统明确区隔：

| 工程层级 | 所属项目 / 仓库 | 核心内容与交付形态 | 工作归属定位 |
| :--- | :--- | :--- | :--- |
| **底层运行时引擎与工具链底座** | `openfalcon` / `openfalcon-sdk` / `openfalcon-hub` | C++ QuickJS 与 Wayland-GLES2/DRM 条形屏渲染运行时、`240spx` Strip-CSS 编译校验链（`falcon build/verify`）、A/B 槽位安装及异常回退原厂看门狗 | **前期既有多仓库开源底座**（本期作为底层依赖环境与真实编译裁判） |
| **局域网免中转笔端扩展（本期新增）** | `openfalcon-hub` (`v0.2.10`) | `crates/of-agent/src/lan.rs` 局域网 `18492` WebSocket/UDP 服务、原厂 `weston-screenshooter` 抓图降级、`install-hub` 本地原子更新命令 | **本期课程适配新增**（为打通手机/电脑局域网直连专门扩展） |
| **全栈移动调试与 AI 许愿工坊（本期主体）** | **`openfalcon-studio`**（独立新建 Git 仓库） | 微信小程序 6 个原生页面、Docker FastAPI 后端、SQLite WAL 数据统计看板、三级局域网发现与 Weston 裁切旋转、`gemini-4-neon` 2 轮自愈编译池、防变砖护栏与虚拟 P5 沙箱 | **本期《移动项目开发》独立新建核心交付作品** |

## （二）页面与接口模块划分及完成情况

为便于答辩核验展示路径与逐项验收，表 1 与表 2 明确给出前后端模块划分、关联功能编号与完成度：

### 1. 小程序前端页面模块划分表

| 模块名称 | 页面路径 | 核心职责与交互范围 | 关联需求 | 完成状态 |
| :--- | :--- | :--- | :--- | :--- |
| 看板首页 | `pages/dashboard/index` | 局域网设备扫描、IP/PIN 直连与沙箱切换、实时截屏与运行时热切换、聚合统计指标可视化 | F1, F2, F8 | 100% 已完成 |
| 远程终端页 | `pages/terminal/index` | 快捷诊断芯片一键执行、自定义命令输入、护栏拦截提示、历史执行审计回溯 | F3, F4 | 100% 已完成 |
| 文件与包管理页 | `pages/files/index` | 目录层级浏览与返回上级、在线文本阅读与编辑保存、`.amr` 应用列表启停卸载 | F5 | 100% 已完成 |
| AI 许愿工坊页 | `pages/wish/index` | 自然语言许愿提交、机型尺寸规范选择、许愿作品队列轮询与自愈状态追踪 | F4, F6, F7 | 100% 已完成 |
| 许愿详情页 | `pages/wish-detail/index` | 经 `?id=` 参入查看自愈轮次、编译器验证报告、Vue SFC 源码、一键推笔亮屏与图床回显 | F6, F7 | 100% 已完成 |
| 个人中心页 | `pages/profile/index` | 开发者注册登录、JWT 状态展示与注销、常用词典笔设备簿 CRUD、后端地址持久化配置 | F9, F10 | 100% 已完成 |

### 2. 后端路由与核心子系统划分表

| 模块文件 | 路由前缀 / 职责 | 对外暴露接口与内部引擎能力 | 关联需求 | 完成状态 |
| :--- | :--- | :--- | :--- | :--- |
| `auth_router.py` + `auth.py` | `/api/auth` | 注册、登录、JWT `HS256` 校验中间件与 `bcrypt` 密码哈希 | F9 | 100% 已完成 |
| `saved_devices_router.py` | `/api/saved-devices` | 常用词典笔设备档案查询、创建、修改、删除 | F10 | 100% 已完成 |
| `device_router.py` + `lan_client.py` + `mock_pen.py` | `/api/devices` | UDP 多模式探测、WebSocket/Mock 双模会话建立、抓图归一化与运行时切换 | F1, F2 | 100% 已完成 |
| `debug_router.py` | `/api/debug` | 危险指令正则护栏、Shell 命令远程执行、耗时统计与 `command_logs` 入库 | F3, F4 | 100% 已完成 |
| `fs_router.py` | `/api/fs` | `ls -la` 解析列目录、SHA-256 文件读写、`miniapp_cli` 列表与启停控制 | F5 | 100% 已完成 |
| `wish_router.py` + `wish_agent.py` | `/api/wishes` | Gemini Neon 结构化代码生成、`falcon build/verify` 2 轮自愈循环、推笔亮屏与下载 | F6, F7 | 100% 已完成 |
| `stats_router.py` + `database.py` | `/api/stats` | SQLite WAL 初始化、指令与构建多维度 SQL 聚合、在线设备 RAM 与磁盘采集 | F8 | 100% 已完成 |

## （三）关键技术选型及理由

### 1. 前端采用微信小程序原生 MINA 架构

对比 uni-app 或 Taro 等跨端编译框架，本项目界面结构清晰、无复杂第三方图表重度耦合，直接采用微信原生 MINA 双线程架构与 WXML/WXSS 可获得最小包体积、最稳定的 `wx.request` 局域网请求控制权以及零构建缓存故障率，同时也便于现场答辩时在微信开发者工具直接定位并实时微调代码 [1]。

### 2. 后端采用 Python 3.12 + FastAPI + asyncio

相较于同步 WSGI 框架（如 Flask），FastAPI 原生基于 ASGI 异步事件循环，天然适合同时承载 WebSocket 长连接多路复用 I/O、多轮 LLM HTTP 异步调用、子进程异步执行编译器构建以及 Pydantic 自动字段边界校验；其自动生成的 OpenAPI 文档也极大降低了前后端联调成本 [2, 3]。

### 3. 持久化选用内置 SQLite 3（WAL 模式）

作为单节点轻量化本地研发工坊，部署单独的 MySQL 或 PostgreSQL 容器会增加内存开销与答辩现场初始化失败风险。SQLite 3 在启用预写日志（Write-Ahead Logging）模式后允许多个并发读取与后台写入任务（如异步 AI 许愿队列轮询与终端审计写入）安全协同工作，且单文件 `./backend/data/studio.db` 挂载于 Docker 卷即可实现完整状态迁移与备份 [5]。

### 4. 部署架构选用 Docker Compose + Linux Host 网络模式

采用单镜像内集成 Python 3.12、Node 20 与预热 `node_modules` 构建池，配合 `docker-compose.yml` 实现“一条命令拉起全部运行环境” [6]。在 Linux 宿主机上通过 `network_mode: host` 解决容器内无法直接向物理局域网发送和接收子网 UDP 广播发现报文的痛点，并在注释中保留 macOS/Windows `ports: "8000:8000"` 兼容配置。

### 5. 硬件端代理采用 Rust musl 静态二进制

`of-agent` 扩展模块以 `aarch64-unknown-linux-musl` 静态链接编译为单个独立可执行文件，无任何外部共享库（如高版本 GLIBC）依赖，无需刷机或修改系统分区即可安全驻留原厂词典笔 `/userdisk/openfalcon/bin/` 下稳定运行。

## （四）开发进度与迭代里程碑

系统按核心依赖顺序分为六个阶段推进，各阶段均通过独立单元测试后提交版本记录：第一阶段完成笔端 `of-agent` 局域网 WebSocket 服务与 `install-hub` 本地原子更新命令（`cargo test` 14 项全过）；第二阶段搭建 FastAPI 工程骨架、SQLite WAL 模式、JWT 鉴权与设备簿 CRUD；第三阶段实现 `TunnelFrame` 客户端、帧缓冲转码及 `MockPenSandbox` 虚拟 P5 沙箱；第四阶段构建 `@openfalcon/sdk` 预热编译池与 `gemini-4-neon` 两轮自愈闭环，并通过真实 `gemini-4-neon` 调用生成并验证 `org.openpen.wish.w2`；第五阶段完成微信小程序 6 个 Material Design 3 浅蓝色主题原生页面与端到端联调；第六阶段在宿舍与校外两个真实物理网络环境下完成 P5 真机热部署、跨机联调与文档撰写。

---

# 四、详细设计

## （一）小程序前端页面结构与导航状态流设计

小程序全局配置于 `miniprogram/app.json`，采用高对比度的 Material Design 3 浅蓝色主题（导航栏 `#EBF3FC`、页面背景 `#F4F8FD`、主色 `#0277BD`、底部标签栏 `#F8FBFF`），兼具移动端日间阅读清晰度与条形屏截图区域的纯黑 OLED 嵌入式视口反差。五个一级页面通过 `tabBar` 切换：`看板`（`dashboard`）、`终端`（`terminal`）、`文件`（`files`）、`许愿`（`wish`）、`我的`（`profile`）；当用户在许愿列表点击任意作品卡片时，通过 `wx.navigateTo({ url: "/pages/wish-detail/index?id=" + id })` 进入二级详情页 `pages/wish-detail/index`，利用页面 `onLoad(options)` 解析 `options.id` 并请求后端详情接口，实现清晰的层级导航链路 [1]。

全局状态与网络拦截方面，`app.js` 维护 `apiBaseUrl`、`sessionId`、`connectedPen`、`token` 与 `user` 四个核心属性，在 `onLaunch()` 阶段自动从本地缓存 `wx.getStorageSync` 恢复上次后端地址、JWT 令牌及最近会话摘要；所有页面请求统一经过 `miniprogram/utils/request.js` 发往 FastAPI：请求前自动注入 `Authorization: Bearer <token>` 请求头；响应后按状态码分级处理——若收到 `401` 且本地仍存有旧令牌，则自动调用 `app.setAuth("", null)` 清理过期登录态并向下抛出 `{ kind: "auth" }` 错误提示引导重新登录 [4]；对于 `4xx`、`5xx` 与超时断网异常分别标记 `client`、`server`、`network` 类型以便前端精准弹出可恢复提示。

## （二）核心业务数据模型设计

为抹平局域网真机与离线虚拟沙箱差异，后端抽象了 `PenTransport` 统一传输契约协议，核心返回实体包括：`ExecResult(exit_code, output, duration_ms)` 封装命令输出与精确耗时；`FileReadResult(path, size, mode, sha256, data)` 封装二进制安全文件元信息与 SHA-256 摘要；`ScreenshotResult(png_bytes, width, height, source)` 统一承载标准化 PNG 图像字节流与捕获源标记（`openfalcon:/capture`、`weston-screenshooter`、`/dev/fb0` 或 `mock`）。

前端到后端的请求载荷统一由 Pydantic 模型执行强类型与边界校验：例如 `ExecRequest` 限定 `session_id` 非空且默认超时 10 s（上限 15 s）；`WriteFileRequest` 限制写入路径 ≤512 字符与文件内容 ≤262144 字节；`CreateWishRequest` 限制目标机型枚举为 `p5`、`x3s`、`r3`、`x5`、`x7pro` 五类标准屏幕 Profile；`AuthRequest` 约束用户名 3~32 位安全字符与密码 ≥6 位 [2]。

## （三）RESTful 接口详细定义

表 3 汇总系统对外提供的全部核心 RESTful 接口，涵盖路径、HTTP 方法、对应功能编号及输入输出契约：

| 接口路径 | 方法 | 对应功能 | 鉴权 | 核心请求参数 / 请求体 | 典型响应结构与关键状态码 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `/api/health` | GET | 全局 | 公开 | 无 | `200`: `{ ok, gemini_model, gemini_configured, build_pool_ready, lan_default_port }` |
| `/api/auth/register` | POST | F9 | 公开 | `{ username, password }` | `200`: `{ token, user }`; `409`: 用户名已存在; `422`: 格式不合法 |
| `/api/auth/login` | POST | F9 | 公开 | `{ username, password }` | `200`: `{ token, user }`; `401`: 用户名或密码错误 |
| `/api/auth/me` | GET | F9 | Bearer JWT | Header `Authorization` | `200`: `{ user }`; `401`: 未提供或凭证失效 |
| `/api/saved-devices` | GET / POST | F10 | GET 可选 / POST 必选 | `{ name, host, port, pin_hint, model }` | `200`: `{ items }` 或 `{ item }` |
| `/api/saved-devices/{device_id}` | PUT / DELETE | F10 | Bearer JWT | 更新字段或路径 `device_id` | `200`: `{ item }` 或 `{ ok, deleted_id }`; `404`: 记录不存在 |
| `/api/devices/discover` | POST | F1 | 公开 | `{ port: 18492 }` | `200`: `{ devices: [...real_pens, virtual_sandbox] }` |
| `/api/devices/connect` | POST | F1, F2 | 可选 JWT | `{ host, port, pin }` | `200`: `{ session_id, is_mock, device, agent_status, screenshot_b64, screenshot_width, screenshot_height }`; `401/502/504` |
| `/api/devices/screenshot` | POST | F2 | 公开 | `{ session_id }` | `200`: `{ ok, width, height, source, screenshot_b64 }` |
| `/api/devices/runtime-switch` | POST | F2 | 公开 | `{ session_id, target: "openfalcon"\|"stock" }` | `200`: `{ ok, result }` |
| `/api/devices/session/{session_id}` | DELETE | F1 | 公开 | 路径 `session_id` | `200`: `{ ok, closed }` |
| `/api/debug/exec` | POST | F3, F4 | 可选 JWT | `{ session_id, cmd, timeout_sec }` | `200`: `{ id, device_label, cmd, exit_code, duration_ms, output }`; `400`: 空指令或护栏拦截; `422/504` |
| `/api/debug/history` | GET | F3, F4 | 公开 | Query `limit=30` | `200`: `{ items: [...] }` |
| `/api/fs/list` | GET | F5 | 公开 | Query `session_id, path` | `200`: `{ path, entries: [...] }`; `404`: 目录无效 |
| `/api/fs/read` | GET | F5 | 公开 | Query `session_id, path` | `200`: `{ path, size, mode, sha256, is_binary, content }`; `413`: 超过 256 KB |
| `/api/fs/write` | POST | F5 | 公开 | `{ session_id, path, content }` | `200`: `{ ok, path, message }` |
| `/api/fs/apps` | GET | F5 | 公开 | Query `session_id` | `200`: `{ apps: [...], active_app }` |
| `/api/fs/apps/action` | POST | F5 | 公开 | `{ session_id, app_id, action }` | `200`: `{ ok, output, app_id, action }` |
| `/api/wishes` | POST / GET | F6, F7 | POST 可选 JWT | POST `{ prompt, target_profile }` & `?wait=` | `200`: `{ item }` 或 `{ items }`; `400`: 空描述; `422`: 超长 |
| `/api/wishes/{wish_id}` | GET | F6, F7 | 公开 | 路径 `wish_id` | `200`: `{ item }`; `404`: 作品不存在 |
| `/api/wishes/{wish_id}/download` | GET | F7 | 公开 | 路径 `wish_id` | `200`: `application/octet-stream` 下载 `{app_id}.amr` |
| `/api/wishes/{wish_id}/deploy` | POST | F7 | 公开 | `{ session_id, page }` | `200`: `{ ok, app_id, install_output, screenshot_b64, width, height }` |
| `/api/stats/overview` | GET | F8 | 公开 | 可选 Query `session_id` | `200`: `{ commands, wishes, saved_devices_count, pen_telemetry }` |

---

# 五、数据库设计

## （一）存储引擎配置与 ER 关系设计

后端持久化层位于 `backend/app/database.py`，在建立 SQLite 连接时显式激活 `PRAGMA journal_mode=WAL;` 与 `PRAGMA foreign_keys=ON;` [5]，使异步后台编译流水线更新进度字段与前端定时轮询读取之间互不阻塞，彻底消除传统回滚日志模式下的 `database is locked` 异常。所有数据库会话均封装在 `@contextmanager db_session()` 上下文中自动提交并在异常时安全回滚。

数据模型以 `users` 为逻辑中心，通过 `user_id` 字段关联开发者个人常用设备簿 `saved_devices`、命令审计表 `command_logs` 及 AI 许愿任务表 `wish_tasks`（在逻辑上构成“一个用户拥有多条设备档案、多条调试日志与多项许愿作品”的一对多关系；为兼顾未登录用户的离线沙箱无障碍体验，未认证请求默认归属 `user_id = 0` 公共沙箱空间），其概念模型如下：

```mermaid
erDiagram
    users ||--o{ saved_devices : "owns (user_id)"
    users ||--o{ command_logs : "executes (user_id)"
    users ||--o{ wish_tasks : "submits (user_id)"

    users {
        INTEGER id PK
        TEXT username UK
        TEXT password_hash
        INTEGER created_at
    }
    saved_devices {
        INTEGER id PK
        INTEGER user_id
        TEXT name
        TEXT host
        INTEGER port
        TEXT pin_hint
        TEXT model
        INTEGER last_connected_at
        INTEGER created_at
    }
    command_logs {
        INTEGER id PK
        INTEGER user_id
        TEXT device_label
        TEXT cmd
        INTEGER exit_code
        INTEGER duration_ms
        INTEGER blocked
        TEXT output_preview
        INTEGER created_at
    }
    wish_tasks {
        INTEGER id PK
        INTEGER user_id
        TEXT title
        TEXT prompt
        TEXT target_profile
        TEXT app_id
        TEXT status
        TEXT stage_text
        INTEGER heal_rounds
        INTEGER compile_ok
        TEXT verify_report
        TEXT vue_source
        TEXT amr_path
        INTEGER amr_size
        TEXT last_shot_b64
        TEXT error_msg
        INTEGER created_at
        INTEGER updated_at
    }
```

## （二）数据表物理结构详述

### 1. 开发者用户表 `users`（支撑 F9）

存储注册账号与 bcrypt 哈希密码（10 轮加盐），`username` 建立 `UNIQUE` 唯一索引以防止重复注册冲突，明文密码永不落盘。

| 字段名 | 数据类型 | 约束与默认值 | 业务含义 |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 用户唯一主键 |
| `username` | `TEXT` | `NOT NULL UNIQUE` | 登录用户名（3～32 位字母/数字/符号） |
| `password_hash` | `TEXT` | `NOT NULL` | `bcrypt` 加密后的不可逆密码摘要 |
| `created_at` | `INTEGER` | `NOT NULL` | 注册 Unix 秒级时间戳 |

### 2. 常用词典笔设备簿表 `saved_devices`（支撑 F1、F10）

保存用户收藏的真机与虚拟沙箱连接书签；新用户注册与首次建库时均会幂等写入一条 `虚拟 P5 调试沙箱 (host='mock')` 种子记录。每次成功连接时同步更新对应记录的 `last_connected_at` 字段用于排序置顶。

| 字段名 | 数据类型 | 约束与默认值 | 业务含义 |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 设备记录主键 |
| `user_id` | `INTEGER` | `NOT NULL DEFAULT 0` | 归属用户 ID（`0` 为匿名公共沙箱空间） |
| `name` | `TEXT` | `NOT NULL` | 自定义设备备注名称（如“宿舍 P5 真机”） |
| `host` | `TEXT` | `NOT NULL` | 局域网 IP 或 `"mock"` |
| `port` | `INTEGER` | `NOT NULL DEFAULT 18492` | `of-agent` 监听端口 |
| `pin_hint` | `TEXT` | `NOT NULL DEFAULT ''` | 常用 PIN 码提示或沙箱固定 `000000` |
| `model` | `TEXT` | `NOT NULL DEFAULT 'Youdao Dictionary Pen P5'` | 设备型号描述 |
| `last_connected_at` | `INTEGER` | `NOT NULL DEFAULT 0` | 最近一次成功连接时间戳 |
| `created_at` | `INTEGER` | `NOT NULL` | 记录创建时间戳 |

### 3. 命令审计与安全护栏日志表 `command_logs`（支撑 F3、F4、F8）

记录每一条调试命令的执行结果以及高危拦截事件，直接为研发遥测看板提供累计指令数、护栏拦截率、平均毫秒耗时与 Top 5 高频命令分析数据。

| 字段名 | 数据类型 | 约束与默认值 | 业务含义 |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 日志自增主键 |
| `user_id` | `INTEGER` | `NOT NULL DEFAULT 0` | 操作开发者 ID |
| `device_label` | `TEXT` | `NOT NULL` | 目标设备名称或主机标识 |
| `cmd` | `TEXT` | `NOT NULL` | 实际提交的命令文本（截断 ≤512 字符） |
| `exit_code` | `INTEGER` | `NOT NULL DEFAULT 0` | 退出码或 HTTP 拦截/超时状态码 |
| `duration_ms` | `INTEGER` | `NOT NULL DEFAULT 0` | 命令执行耗时（毫秒） |
| `blocked` | `INTEGER` | `NOT NULL DEFAULT 0` | 安全护栏拦截标识（`1` 表示已拦截，`0` 为正常） |
| `output_preview` | `TEXT` | `NOT NULL DEFAULT ''` | 返回摘要或拦截说明（截断 ≤2000 字符） |
| `created_at` | `INTEGER` | `NOT NULL` | 记录创建时间 |

### 4. AI 许愿生成与编译追踪表 `wish_tasks`（支撑 F6、F7、F8）

完整追踪每个许愿从提交、大模型代码生成、预热池构建、多轮自愈、编译产物落盘到推笔截屏回显的全生命周期状态机。

| 字段名 | 数据类型 | 约束与默认值 | 业务含义 |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 许愿任务唯一主键 |
| `user_id` | `INTEGER` | `NOT NULL DEFAULT 0` | 提交者 ID |
| `title` / `prompt` | `TEXT` | `NOT NULL` | AI 生成应用短标题与用户原始需求描述 |
| `target_profile` | `TEXT` | `NOT NULL DEFAULT 'p5'` | 目标条形屏型号规格（`p5/x3s/r3/x5/x7pro`） |
| `app_id` | `TEXT` | `NOT NULL` | 自动分配的标准包名 `org.openpen.wish.w{id}` |
| `status` / `stage_text` | `TEXT` | `DEFAULT 'pending'` | 状态枚举与中文阶段提示（如“第 1 轮自愈中”） |
| `heal_rounds` | `INTEGER` | `NOT NULL DEFAULT 0` | 实际触发编译器回喂自愈轮数（0～2） |
| `compile_ok` | `INTEGER` | `NOT NULL DEFAULT 0` | `falcon build` 与 `verify` 通过标记（`0/1`） |
| `verify_report` / `vue_source` | `TEXT` | `NOT NULL DEFAULT ''` | 编译器校验日志与生成/修复后的最终 `.vue` 源码 |
| `amr_path` / `amr_size` | `TEXT` / `INTEGER` | `DEFAULT ''` / `0` | 磁盘 `.amr` 归档路径及字节大小 |
| `last_shot_b64` | `TEXT` | `NOT NULL DEFAULT ''` | 最近一次推笔点亮后的 PNG 截图 Base64 |
| `error_msg` | `TEXT` | `NOT NULL DEFAULT ''` | 失败终态下的具体诊断错误信息 |
| `created_at` / `updated_at` | `INTEGER` | `NOT NULL` | 创建与状态最后更新时间 |

---

# 六、关键功能实现

本章重点阐述系统核心模块的设计问题、备选方案对比取舍及具体工程实现机制。

## （一）免中转局域网 9 字节二进制帧复用协议与抗广播隔离自动发现（对应 F1、F3、F5）

### 1. 设计问题与挑战

OpenFalcon 生态原有远协架构面向公网设计：笔端 `of-agent` 主动外连公网 `of-relay`，手机与电脑端经过外网中继转发指令，在宿舍与实验室局域网下白白引入公网 RTT 与单点带宽瓶颈。更棘手的是，在实际宿舍及校园网环境下测试时先后遇到两大物理阻碍：其一，Linux 宿主机的 `singbox_tun` 虚拟代理网卡接管默认路由导致单播 `connect("192.168.1.1")` 探测出错误源地址，Docker 默认桥接模式也会截断 UDP 广播；其二，宿舍家用无线路由器出于防泛洪考量直接丢弃了对 `255.255.255.255` 和子网广播地址 `192.168.9.255` 的二层转发包，致使传统纯广播扫描“完全失明”。

### 2. 备选方案对比与取舍理由

对于局域网控制信道，团队对比了两种方案：方案 A 是按操作拆分为多个独立 REST/SSH 短连接，每次列目录或抓图均重新三次握手与认证，耗时高达数百毫秒且极易在笔端低功耗 Wi-Fi 模块上触发并发连接抖动；方案 B 是在笔端 `of-agent` 新增纯局域网服务 `lan.rs`，直接复用既有 `remote.rs` 中的 `StreamSink` 状态机与 9 字节大端序帧头协议 `TunnelFrame`（`>BII`：1 字节 `kind` + 4 字节 `conn_id` + 4 字节 `stream_id`）[3]，在单条 PIN 鉴权的 WebSocket 连接上并发多路复用文本流、字节文件流与二进制截图流。最终选取方案 B，实现了“一份核心流控代码同时服务公网隧道与局域网直连”的低冗余架构，使宿舍网段实测命令往返耗时低至 `49 ms`。

对于设备自动发现，舍弃“仅靠受限广播地址探测”的脆弱方案，选择构建“广播 + 物理 ARP 邻居直连 + 分批 `/24` 单播轻扫描”的三级渐进探测策略，兼顾正常网络下的零延迟与广播隔离路由器的高召回率。

### 3. 实现机制与关键细节

在 `backend/app/lan_client.py` 中，`discover_lan_pens_sync()` 首先通过 Linux `ioctl`（`SIOCGIFADDR` 与 `SIOCGIFBRDADDR`）过滤 `lo`、`docker`、`tun`、`singbox` 等虚拟网卡并提取真实物理无线接口广播地址；接着读取 `/proc/net/arp` 内核邻居表向局域网已知存活主机并发单播发送 `OF_DISCOVER_V1` 探测报文；若 ARP 缓存为空（冷启动首次建连），再对物理网段 `.1～.254` 以每批 32 台主机、间隔 8 ms 的非阻塞节拍发送单播探测包，既防止瞬间塞满内核 ARP 队列丢包，又能在 `~580 ms` 内穿透过路由器的广播隔离收到笔端实时采集当前 `detect_lan_ipv4s()` 返回的 `OF_HERE_V1` JSON 应答。进入 WebSocket 后，通过 `_write_lock` 异步互斥锁保证多流交叉发送二进制帧不破坏帧边界。

## （二）基于预热编译池与编译器反馈自愈的 Gemini Neon 轻应用生成闭环（对应 F6、F7）

### 1. 设计问题与挑战

OpenFalcon 词典笔应用使用基于 QuickJS 与定制化 Strip-CSS 渲染引擎的技术栈：高度基准为 `240spx`，所有文字必须被 `<text>` 包裹，禁止任何 `grid`、`fixed`、`calc()`、复合选择器与 `<img>` 缺省尺寸标签。面对大量毫无开发经验的高中生用户，“许愿式编程”最大的隐患在于：**大语言模型直接生成的常规 Vue/HTML 代码几乎必然触发 Strip-CSS 违规或布局死锁**，如果不经检验就推笔安装，劣质代码不仅会造成笔端应用白屏崩溃，甚至可能写坏包注册状态使设备无法正常使用；同时若每次许愿都在临时目录执行 `npm install`，既耗时 40 s 以上又会在离线答辩场景瘫痪。

### 2. 备选方案对比与取舍理由

针对 AI 代码的**防变砖与可用性把关**，方案 A 是“一次性 Prompt + 正则字符串清洗”，但正则表达式无法替代 TypeScript 类型检查和 Vite/Rollup 的 CSS AST 解析，无法阻止劣质低质量 AI 代码流向真机；方案 B 是将编译校验器作为生成链路不可绕过的“安全闸门”，借鉴 *Teaching Large Language Models to Self-Debug* [7] 的编译器反馈闭环思想，依托自研预热 `@openfalcon/sdk` 执行真实 `falcon build` 与 `falcon verify`，只有编译与静态规范检查全部通过才生成 `.amr` 并解锁推送按钮，否则将真实错误栈回喂 `gemini-4-neon` 进行自愈修正。为解决构建速度瓶颈，在 `backend/Dockerfile` 构建期从本地 `sdk_bundle` `.tgz` 包预暖 `/opt/of-build-pool/template/node_modules`，每次编译通过只读符号链接实现秒级热构建 [6]。

### 3. 实现机制与关键细节

`wish_agent.py` 中的 `run_wish_pipeline(task_id)` 采用状态机驱动：首先将 OpenFalcon 铁律、可编译番茄钟参考示例及目标屏幕尺寸写入 `SYSTEM_PROMPT`，通过 `x-goog-api-key` 请求头调用 `gemini-4-neon`（启用 `responseMimeType: "application/json"` 结构化输出，`temperature = 0.25`）[8] 获取包含 `app_name`、`summary`、`index_vue` 的 JSON 对象。随后将 `index.vue` 写入任务工作区并依次执行 `falcon build` 与 `falcon verify`；若校验失败，则将标准化后的编译器诊断摘录拼入次轮修复 Prompt，自动执行最多 `MAX_HEAL_ROUNDS = 2` 轮自愈迭代并实时更新 `wish_tasks.heal_rounds` 与 `stage_text`。此外，为解决容器代理与局域网直连冲突，仅在 `httpx.AsyncClient(proxy=settings.gemini_proxy, trust_env=False)` 请求 Google API 时按需启用局部代理，全站所有硬件通讯与内网回环调用强制关闭环境代理传递。

## （三）异构运行时条形屏抓图自适应与离线虚拟沙箱双模架构（对应 F1、F2）

### 1. 设计问题与挑战

实地验证有道词典笔 P5 原厂系统（Stock Youdao OS）时发现，原厂并未暴露传统的 Linux `/dev/fb0` 帧缓冲设备，而是运行带旋转变换的 DRM Weston 合成器（`weston.ini` 配置 `[output] name=DSI-1, transform=270`），使得 `/usr/bin/weston-screenshooter` 在 `/var/run/wayland-0` 下截取到的原始 PNG 竟然是一张 **480×960 的竖屏黑边图**（其中实际有效条形屏画布为居中的 `266×960` 区域 `[107:373, 0:960]`）；而切换到 OpenFalcon 运行时后，引擎内置的 `/capture` Unix Socket 又直接输出正向 **960×266** PNG。两套系统画面朝向和像素尺寸完全不同。此外，答辩现场一旦脱离真机，如何无失真演示完整流程也是关键考题。

### 2. 备选方案对比与取舍理由

对于抓图归一化，考虑过在笔端 `of-agent` 引入 `image` 解码重编码库进行裁切旋转，但这会显著膨胀静态 Rust 二进制体积并消耗词典笔有限的 RK3566 CPU 算力；因此决定将耗时极低的原图采集留给笔端（优先探测 OpenFalcon `/capture`，其次调用临时隔离目录中的 `weston-screenshooter`，最后兜底 `/dev/fb0` 并携带 `ShotMeta.source` 元标记），将基于 Pillow 的无损居中裁切与旋转归一计算后置到 Python 后端 `normalize_pen_screenshot()`，实现硬件端零额外依赖、PC/后端算力统一校正的优雅解耦。

针对无真机演练与高可用验收，没有采取“写死静态假 JSON”的做法（违反硬性指标 R3 核验纪律），而是实现了与真机共用同一套 `PenTransport` 接口协议的 `MockPenSandbox`：拥有真实的受控沙箱目录树 `/userdisk`、内置可执行命令模拟、`.amr` ZIP/Manifest 解析器以及基于 Pillow 动态绘制 960×266 纯黑 UI 状态的模拟屏幕渲染引擎。

### 3. 实现机制与关键细节

`normalize_pen_screenshot()` 结合设备握手时 `device_info.screen_hint` 声明的物理规范（例如 `"cfg:960x266"`）判断图像维度：当检测到 `screen_hint` 宽大于高（960 > 266）、原图高度恰好等于目标宽度（960）、且原图宽度大于目标高度（480 ≥ 266）时，精确计算横向居中的对称黑边偏移 `left = (w - target_h) // 2 = 107`，裁切 `(107, 0, 373, 960)` 区域后再执行 `Image.Transpose.ROTATE_270` 顺时针正向旋转，完美输出无任何黑边的 **960×266** 高清条形屏画面；而当 `source == "openfalcon:/capture"` 原生就是 `960×266` 时则零拷贝直通返回。

## （四）面向零基础开发者的三重防变砖安全护栏与防抖鉴权架构（对应 F4、F9、F10）

### 1. 设计问题与挑战

由于目标群体中包含大量不熟悉 Linux 权限边界与嵌入式分区风险的高中生新手开发者，在手机端开放 Root Shell 与应用装机能力面临显著的安全挑战：一方面，初学者误输或从网络帖复制 `rm -rf /`、`dd`、`mkfs`、`flash_erase` 等高危指令一旦直达内核就会彻底损坏 `/userdisk` 乃至系统引导；另一方面，连点按钮导致的并发写入与凭证过期后的异常状态也会引发包目录损坏。

### 2. 备选方案对比与取舍理由

若仅依赖前端表单提示，一旦存在并发绕过或边界遗漏，依然会伤及真机固件。因此设计了**“面向新手的三重防变砖纵深防御体系”**：① **指令与边界层**——后端 Pydantic 参数校验配合 `DANGEROUS_PATTERNS` 正则护栏在指令进入 WebSocket 隧道前实施硬拦截，并将拦截事件写入 `command_logs(blocked=1)` 用于看板风险警示；② **编译闸门层**——所有 AI 许愿代码必经 `falcon build + verify` 确定性把关，劣质代码零概率触达硬件；③ **笔端看门狗兜底层**——即便极端情况下运行异常，底层 `of-agent` 的系统监控看门狗会在异常信号退出时自动触发原厂系统安全回退（已在 P5 真机实测中多次验证触发恢复），形成终极不死机身保障。

在用户身份管理上，对比 Session Cookie 与无状态 JWT，鉴于微信小程序对 Cookie 持久化支持较弱且统一拦截器 `utils/request.js` 对 Header 可控性强，采用标准 Bearer JWT（HS256 算法 + 7 天有效期）配合 `bcrypt` 加盐摘要 [4]，既实现注册登录校验，又与匿名沙箱模式平滑兼容（`get_optional_user` 允许访客体验，`POST/PUT/DELETE /api/saved-devices` 强制要求 `get_current_user`）。

### 3. 实现机制与关键细节

后端 `debug_router.py` 的 `DANGEROUS_PATTERNS` 规则集精准匹配并阻断格式化（`\bmkfs`）、块设备直接写（`dd.*of=/dev/`、`>/dev/mmcblk`）、递归删根（`rm -rf /`）、Fork 炸弹及 Flash 擦除操作，命中即返回 HTTP 400“高危破坏性指令已被安全护栏拦截”；同时在 `/api/devices/connect` 与 `/api/fs/apps/action` 统一使用参数化安全引用 `shlex.quote()` 消除命令拼接注入隐患。小程序端 `terminal/index.js`、`wish/index.js` 与 `files/index.js` 均实现按钮级状态互斥锁（`busy`、`submitting`、`loading`），在请求未返回前锁定交互入口，杜绝连续点击造成的重入错乱。

---

# 七、系统测试

## （一）测试环境与自动化测试体系

系统测试在宿舍真实跨设备局域网（`192.168.9.0/24`）及容器自动化测试双环境下完成，具体配置如下：

1. **后端运行宿主与容器环境**：Linux 开发机（`192.168.9.103:8000`），运行 Docker Compose（Python 3.12-slim、FastAPI、Node.js v20.18.1、预热 `@openfalcon/sdk 0.1.0`）；自动化回归通过 `backend/.venv/bin/pytest -v` 执行 6 组端到端测试用例（含启动真实 `x86_64` 编译出的 `of-agent` 进程对实时 Wire 协议做回路检验、Weston 竖屏裁切与 `.amr` 应用列表格式解析）。
2. **物理硬件端环境**：有道词典笔 P5 真机（ADB 序列号 `2D11000004118617`，Wi-Fi IP `192.168.9.107:18492`，Rockchip RK3566 aarch64，Kernel 4.19.161，glibc 2.29），部署自行编译的 `OpenFalcon Hub v0.2.10` 与 `of-agent v0.2.10`（自身 14 项 Rust 单元测试 `cargo test --workspace` 全通过）。
3. **微信小程序端宿主**：macOS ARM64 主机（`192.168.9.105`），通过微信开发者工具导入工程并跨机直连 Linux 后端 `http://192.168.9.108:8000` 联调。

## （二）功能需求验收测试用例表

表 4 列出覆盖 `F1`—`F10` 全部十项 MVP 功能的系统验收测试记录：

| 用例编号 | 对应需求 | 测试场景与输入操作 | 预期输出 | 实测结果 |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | **F1** | 调用 `/api/devices/discover` 并使用正确 PIN `879635` 连接 P5（`192.168.9.107`）及用 `000000` 连接沙箱 `mock` | 发现列表同时包含真实 P5 与虚拟沙箱；错误 PIN 返回 `401`；正确 PIN 返回 `session_id` 与硬件信息 | **通过**（真机直连与沙箱均成功返回会话） |
| **TC-02** | **F2** | 在原厂 Weston 桌面与 OpenFalcon 运行时分别触发 `/api/devices/screenshot` 与 `/api/devices/runtime-switch` | 两种运行时下均返回清晰无黑边的 `960×266` 正向 PNG；`runtime-switch` 可触发笔端系统切换 | **通过**（实测原厂 480×960 自动裁旋为 960×266） |
| **TC-03** | **F3** | 在终端页点击 `uname -a && id` 快捷诊断与自定义 `hostname` 命令，并刷新历史表 | 返回 `exit_code=0`、`Linux YoudaoDictionaryPen-617 aarch64`，耗时 ≤150 ms；历史表顶部新增记录 | **通过**（宿舍 Wi-Fi 实测耗时 49～81 ms） |
| **TC-04** | **F4** | 分别输入 `""`、`rm -rf /` 与 600 字符命令提交至 `/api/debug/exec` | 空输入与危险指令返回 `400`；超长返回 `422`；看板 `blocked` 拦截计数增加 | **通过**（自动化 pytest 与真机端双重验证通过） |
| **TC-05** | **F5** | 在文件页列出 `/userdisk/openfalcon`，读取文本配置、修改写回 `/tmp` 测试文件，并查询/控制 `.amr` 列表 | 目录准确区分文件夹与文件，阅读显示 SHA-256，写回读取一致，`apps/action` 返回 `ok=true` | **通过**（真机文件列表与沙箱 `.amr` 启停均正常） |
| **TC-06** | **F6** | 在许愿页提交“做一个纯黑底色带开始重置按钮的极简倒计时番茄钟”，目标选 `p5` | 后端调用 `gemini-4-neon` 并经 `falcon build` + `falcon verify` 产出 `.amr`（`compile_ok=true`） | **通过**（真实大模型实测产包 `org.openpen.wish.w2` 6081 B） |
| **TC-07** | **F7** | 在许愿列表点击进入详情页 `wish-detail?id=...`，检视源码并点击“安装并运行在当前词典笔”，点击下载 `.amr` | 详情页完整渲染校验日志与 Vue 代码；推笔成功安装拉起并返回新截图；下载返回二进制流 | **通过**（Mock 与真机 Wire 安装链路验证通过） |
| **TC-08** | **F8** | 已连接 P5 状态下请求 `GET /api/stats/overview?session_id=...` | 返回累计指令数、护栏拦截数、平均耗时、Top 5、AI 成功率、自愈数及真机内存/磁盘实时百分比 | **通过**（JSON 数据全部来自 SQLite 实时聚合） |
| **TC-09** | **F9** | 注册新账号 `stu_dev_01`，重复注册同名账号，登录获取 Token，用有效/失效 Token 访问 `/api/auth/me` | 注册返回 JWT 并种子化设备簿；重名返回 `409`；有效 Token 返回 `200`；无效/过期返回 `401` 并清本地态 | **通过**（`test_auth_and_saved_devices_crud` 通过） |
| **TC-10** | **F10** | 登录后在设备簿新增“宿舍 P5”，修改名称为“宿舍 P5 (已改名)”，随后删除该条目，在个人中心保存后端 URL | 增删改查后列表实时更新且重启后端数据库记录不丢失；本地存储后端地址刷新仍保留 | **通过**（全 CRUD 与持久化均按预期工作） |

## （三）健壮性与四类边界测试结果

对照课程考核要求四类强制边界场景，执行专项异常与压力测试，结果如表 5 所示：

| 边界类别 | 测试用例编号 | 操作步骤与输入数据 | 预期防护行为 | 实测表现 |
| :--- | :--- | :--- | :--- | :--- |
| **空输入边界** | **BC-01** | 终端提交纯空格 `"   "`；许愿页不填内容直接点提交；注册用户名为空 | 请求前拦截弹窗或后端返回 HTTP `400`，页面无报错无白屏 | 终端与许愿返回 `400` 清晰中文提示，页面原态保持完好 |
| **网络失败 / 超时边界** | **BC-02** | 连接不可达文档测试保留地址 `192.0.2.1:18492`；或关闭后端后在小程序触发请求 | WebSocket 连接触发 `5 s` 超时返回 `502`/`504`；前端网络异常分支提示重试 | `192.0.2.1` 按预设超时准确返回 `502`/`504`；前端弹出故障重试提示 |
| **非法输入 / 高危边界** | **BC-03** | 提交 600 字符命令；提交含 `\x00` 控制字符命令；提交 `rm -rf /` 破坏性指令 | 参数模型拒绝返回 `422`；高危指令护栏拦截返回 `400` 并写库审计 | 超长触发 `422`；`rm -rf /` 拦截提示“高危破坏性指令已被安全护栏拦截”且 `blocked=1` |
| **重复提交边界** | **BC-04** | 在终端连续极速点击“执行” 3 次；在许愿页连点“开始 AI 许愿构建” | `busy` / `submitting` 状态锁拦截重入并使按钮进入 `disabled` 禁用态 | Network 监视确认仅发出 1 次 HTTP POST 请求，响应结束后按钮解锁 |

## （四）开发与真机联调中发现并修复的典型问题

1. **WebSocket 协议库升级不兼容导致真机直连崩溃（提交 `f25a676`）**：初版开发时环境引入了 `websockets 14.1`，后端沿用旧版参数 `websockets.connect(url, proxy=None)` 运行触发 `TypeError: BaseEventLoop.create_connection() got an unexpected keyword argument 'proxy'`。通过定位源码与 `pytest` 真实启动 `of-agent` 验证确认 `websockets 14.1` 默认直连无需显式传入 `proxy=None`，移除该参数后跨进程实测立即通过。
2. **宿主与容器全局代理环境变量阻断局域网访问**：开发宿主机配置有本地代理环境变量，导致 Docker 容器或终端 `curl`/`httpx` 默认路由劫持了 `192.168.x.x` 与 `10.234.x.x` 私有网段请求并报错 `Direct IP access is not allowed`。定位问题后强制所有局域网设备访问使用 `httpx.AsyncClient(trust_env=False)`，仅保留 `wish_agent.py` 针对 Google API 单独注入 `settings.gemini_proxy`，彻底解决代理串扰。
3. **路由器广播隔离与 TUN 虚拟网卡导致无法自动扫描设备（提交 `3bb6d85`）**：在宿舍实机环境运行 `/api/devices/discover` 时仅发现虚拟沙箱而未见真机 P5，但直连 IP `192.168.9.107:18492` 正常。通过二分对比 `sendto` 到广播 `.255` 与直发单播 IP 的响应情况，确诊宿主机曾存留 `singbox_tun` 路由优先抢占且宿舍 Wi-Fi 路由丢弃 UDP 广播帧。随即为 `discover_lan_pens_sync()` 补入物理接口枚举、`ARP` 缓存直连与 32 主机节拍 `/24` 子网轻量单播扫描，实机发现耗时稳定在 580 ms 左右。
4. **P5 原厂系统缺少 `/dev/fb0` 且 Weston 缓冲竖屏旋转偏移（提交 `a77fddb`、`3bb6d85`）**：推包至 Stock P5 首次抓图发现原厂无 `/dev/fb0` 返回 0×0 空图；在 Rust 端加入 `weston-screenshooter` 降级采集后，实测抓出 `480×960` 带上下左右对称黑边的竖向画布（因 `/etc/xdg/weston/weston.ini` 声明 `transform=270`）。读取原图像素非黑包围盒确认有效区域为 `(107, 0, 373, 960)` 后，在后端实现基于 `screen_hint` 的居中裁切 + 270 度旋转归一，使原厂与 OpenFalcon 运行时均无黑边输出正向 `960×266` 画面。
5. **同步等待模式许愿返回布尔字段类型不一致（提交 `5fde074`）**：运行端到端 `POST /api/wishes?wait=true` 测试时，发现 SQLite 直接查询映射字典返回的 `compile_ok` 为整数 `1` 而非布尔 `true`，导致前端强类型判断歧义。已在 `wish_router.py` 同步返回路径显式转为 `bool(d["compile_ok"])`，统一同步与异步接口数据契约。

---

# 八、总结与心得

## （一）项目完成度总结

本项目历时六天高强度迭代，按预定规划完成了《OpenFalcon Studio：词典笔开发者移动调试与 AI 轻应用工坊》从笔端守护进程、容器化 FastAPI 后端到微信小程序前端的全栈交付。对照第 2 节锁定的 `F1`—`F10` 十项功能清单，全部 10 项均已完成代码实现并在有道词典笔 P5 真机与虚拟沙箱双环境下验收通过（功能完成度 10/10）；6 项硬性指标 `R1`—`R6`、4 类健壮性边界检查及多提交规范 Git 工程纪律全部对齐考核锚点。

## （二）现存局限与后续演进方向

在充分实现既定目标的同时，也需客观看待当前系统的工程边界：第一，目前 AI 许愿工坊聚焦单个 `index.vue` 页面轻应用生成，暂未支持多页面路由配置自动拆分与复杂音频游戏多媒体资源生成；第二，文件在线编辑考虑到移动端输入体验及文本编码安全，刻意限制预览与保存上限为 256 KB 纯文本；第三，P5 在原厂桌面深度熄屏休眠期间调用 `weston-screenshooter` 偶发需要等待下次帧提交才返回屏幕内容。后续可沿三个方向深化演进：一是支持许愿工程生成含多个独立子页与 Canvas 2D 动效的完整多页 `.amr` 模板；二是在小程序终端页接入 WebSocket 流式 PTY 伪终端以支持 `top`、`htop` 等持续刷新交互指令；三是在笔端引入增量热更机制以进一步缩短较大应用的调试部署周期。

## （三）AI 协作工作流的实践得失与验证体会

在结合课程第十二章“AI 协作工作流”进行全栈研发的过程中，深刻体会到“AI 是极强的高速执行加速器，但工程确定性与系统架构边界必须掌握在开发者手中”。一方面，遵循 **Prompt 三要素（明确技术栈上下文 + 严格工程约束 + 可量化的验收标准）** 可以让 AI 一次性生成高质量脚手架代码，但在复杂跨层联调中（如 `websockets 14.1` 接口变更、容器内代理污染、以及原厂 Weston `transform=270` 物理显示缓冲旋转问题），大模型仅凭静态常识往往会给出表面正确却在真实设备上失效的方案。

因此，真正保障代码质量的并非盲目信任大模型的初始输出，而是用 **“真实编译器（`falcon build/verify`）+ 自动化测试（`pytest`/`cargo test`）+ 最小复现控制变量实验 + 真机抓图直接检验”** 四道确定性裁判来驱动验证与修正：把 AI 从“碰运气的盲写生成器”转化为“有确定性反馈闭环自愈的工程协作者”，这正是本次移动项目开发与数科工程实践带来的最大收获。

---

# 九、参考文献

[1] 腾讯微信团队. 微信开放文档: 小程序开发指南[EB/OL]. [2026-12-15]. https://developers.weixin.qq.com/miniprogram/dev/framework/MINA.html.

[2] Ramírez S. FastAPI: modern, fast (high-performance), web framework for building APIs with Python[EB/OL]. [2026-12-15]. https://fastapi.tiangolo.com/.

[3] Fette I, Melnikov A. The WebSocket Protocol: RFC 6455[S/OL]. Fremont: RFC Editor, 2011[2026-12-15]. https://www.rfc-editor.org/info/rfc6455. DOI: 10.17487/RFC6455.

[4] Jones M, Bradley J, Sakimura N. JSON Web Token (JWT): RFC 7519[S/OL]. Fremont: RFC Editor, 2015[2026-12-15]. https://www.rfc-editor.org/info/rfc7519. DOI: 10.17487/RFC7519.

[5] Hipp D R. Write-Ahead Logging[EB/OL]. (2026-08-25)[2026-12-15]. https://www.sqlite.org/wal.html.

[6] Merkel D. Docker: lightweight Linux containers for consistent development and deployment[J]. Linux Journal, 2014, 2014(239): 2.

[7] Chen X, Lin M, Schärli N, et al. Teaching Large Language Models to Self-Debug[C]//Proceedings of the Twelfth International Conference on Learning Representations (ICLR). Vienna: OpenReview.net, 2024: 8746-8825.

[8] Google DeepMind. Structured outputs | Gemini API[EB/OL]. [2026-12-15]. https://ai.google.dev/gemini-api/docs/structured-output.

---

# 十、附录

## （一）分步开发记录表（对应第十二章“分步表”）

| 步骤 | 目标模块 | 让 AI / 工具做什么 | 如何验证与验收 |
| :--- | :--- | :--- | :--- |
| 1 | 笔端 `of-agent` 局域网扩展与原厂适配 | 在 `openfalcon-hub` 扩展 `DEFAULT_LAN_PORT=18492`、UDP `OF_DISCOVER_V1`、`weston-screenshooter` 兜底及 `install-hub` 原子部署指令 | `cargo test --workspace` 14/14 通过；`./scripts/deploy-adb-hub.sh --start-lan` 成功部署 P5 真机并开启监听 |
| 2 | 数据库 WAL 与 JWT 鉴权底座 | 构建 `users`/`saved_devices`/`command_logs`/`wish_tasks` 表模型、`bcrypt` 摘要与 PyJWT 校验中间件 | `pytest` 验证未授权返回 401、重复注册返回 409、设备簿增删改查跨请求持久化 |
| 3 | 局域网传输抽象与离线 P5 沙箱 | 实现 `PenTransport` 抽象、`LanPenClient` 9 字节 `TunnelFrame` 客户端与 `MockPenSandbox`（Pillow 渲染） | 启动真实 `of-agent` 与沙箱对比测试 UDP 扫描、Exec 执行、文件 SHA-256 及 960×266 PNG |
| 4 | Gemini Neon 编译器自愈工坊 | 构建 Docker 预热 `@openfalcon/sdk` 编译池，封装 `gemini-4-neon` 2 轮编译自愈流水线 | `POST /api/wishes?wait=true` 实测产出并通过 `falcon verify`（生成 `org.openpen.wish.w2`），真机安装回显 |
| 5 | 微信小程序 6 页面与容器编排 | 编写 `app.js`/`utils/request.js` 拦截与 6 个 MD3 浅蓝色原生页面（统一 `88rpx` 输入框与安全弹窗栅格），配置国内镜像加速 | `docker compose up -d --build` 一键启动；Mac 微信开发者工具扫描、执行终端与护栏验证 |
| 6 | 宿舍实机跨网联调与边界打磨 | 修复广播隔离单播扫描与原厂 Weston 480×960 自动旋转裁切，补充系统边界测试并双端提交 | `pytest -v` 6/6 全过；Mac → Linux → P5 跨机完整演示走通 |

## （二）AI 协作与关键 Prompt 记录表

| 序号 | Prompt 要点（摘要） | AI 初版输出存在的问题 | 你如何验证并修正 |
| :--- | :--- | :--- | :--- |
| 1 | 基于原有 `remote.rs` 隧道协议扩展 `of-agent` 局域网直连监听，要求零额外公网依赖且复用流控 | 初版将帧解析逻辑复制一份重写在 `lan.rs`，产生逻辑重复且编译警告 | 代码审查后将 `StreamSink`、`cleanup_sink` 与 `handle_incoming_frame` 抽为 `pub(crate)` 共享，并经 `cargo test` 验证 |
| 2 | 用 Python `websockets` 实现 9 字节二进制 `TunnelFrame` 局域网客户端 | 传入 `proxy=None` 以期禁用代理，在 `websockets 14.1` 报错参数不存在 | 运行集成测试触发 `TypeError` 报错定位后删去该多余参数，改用默认直连复测通过 |
| 3 | 构建 `gemini-4-neon` 到 OpenFalcon Vue 2 SFC 的转换 Agent，限制 240spx 与纯黑 UI | 大模型生成代码中偶发写入带复合选择器（如 `.card .btn`）或裸文本导致构建失败 | 在后端引入 `@openfalcon/sdk` 预热池执行真实 `falcon build + verify`，将报错日志自动回喂模型做最多 2 轮自愈 |
| 4 | 编写 Dockerfile 在本地网络环境下构建含 Python 与 Node 20 编译池的服务镜像 | 默认国外源与宿主机全局代理造成镜像拉取与 `pip/npm` 下载 IPv6 超时失败 | 修改 Dockerfile 使用国内 apt/PyPI/Node 镜像，配置局部 `GEMINI_PROXY` 并验证离线冷构建顺利通过 |
| 5 | 针对有道词典笔 P5 原厂与 OpenFalcon 双系统实现自动抓图回显 | 原厂无 `/dev/fb0`，改用 `weston-screenshooter` 后回传画面竖置且带黑边 | 用 `adb` 实机读取 `weston.ini` 发现 `transform=270` 与黑边分布，在后端 `lan_client.py` 增加居中裁切与旋转归一化 |
| 6 | 解决路由器过滤 Wi-Fi UDP 广播时无法发现局域网 P5 设备 | `255.255.255.255` 与 `.255` 广播发送后超时无响应 | 编写控制变量实验对比广播与单播回包，增加物理网卡 `ioctl` + ARP 邻居 + 分批 `/24` 单播扫描 |
| 7 | 编写微信小程序公共请求工具 `utils/request.js` 与防连点提交 | 未处理 Token 过期后仍携带旧 Token 循环报错，连点按钮会触发重复 AI 许愿请求 | 加入 `401` 自动清理本地 `setAuth("", null)` 逻辑，并在终端和许愿页绑定 `busy`/`submitting` 禁用互斥锁 |

## （三）核心功能真机与小程序实测运行截图

以下为系统在 macOS 微信开发者工具、Linux 容器宿主机与有道词典笔 P5 真机跨设备局域网环境下的实测运行截图：

1. **图 10-1**：首页看板（`pages/dashboard/index`）扫描到局域网真实 P5 设备，输入 6 位 PIN 成功连入并回显正向 `960×266` 实时截屏。
![图 10-1 首页看板扫描局域网 P5 真机并回显实时画面](screenshots/fig10-1.png)
2. **图 10-2**：远程终端页（`pages/terminal/index`）执行 `uname -a && id` 返回 `aarch64` 结果，以及提交 `rm -rf /` 触发安全护栏返回 400 拦截提示对比图。
![图 10-2 远程终端真机指令执行与安全护栏拦截对比](screenshots/fig10-2.png)
3. **图 10-3**：文件与包管理页（`pages/files/index`）浏览 `/userdisk/openfalcon` 目录详情、在线读取文件 SHA-256 预览与 `.amr` 应用列表界面。
![图 10-3 文件浏览、在线文本 SHA-256 预览与 .amr 应用管理](screenshots/fig10-3.png)
4. **图 10-4**：AI 许愿工坊页（`pages/wish/index`）及详情页（`pages/wish-detail/index?id=3`）展示编译器校验报告、`org.openpen.wish.w3` 构建结果与一键推笔亮屏效果。
![图 10-4 AI 许愿工坊与详情页推笔亮屏效果](screenshots/fig10-4.png)
5. **图 10-5**：个人中心页（`pages/profile/index`）登录态展示及常用词典笔设备簿新增/编辑/删除实时生效截图。
![图 10-5 个人中心 JWT 登录态与常用设备簿管理](screenshots/fig10-5.png)
6. **图 10-6**：微信开发者工具 `Network` 调试面板，真实展示前端经 `wx.request` 调用 FastAPI `/api/stats/overview`、`/api/debug/exec` 返回 HTTP 200 的网络证据（核验 R2、R3）。
![图 10-6 微信开发者工具 Network 面板 HTTP 200 网络证据](screenshots/fig10-6.png)
7. **图 10-7**：后端 Docker 容器运行态与 `pytest -v` 6/6 全部 `PASSED` 终端截图（核验 R5 及过程测试）。
![图 10-7 Docker 容器运行态与 Pytest 6/6 全部通过](screenshots/fig10-7.png)
8. **图 10-8**：有道词典笔 P5 真机屏幕点亮展示与 `git log --oneline` 仓库规范提交记录截图（核验真机联动与 B1/B2 加分项）。
![图 10-8 P5 真机帧缓冲实拍与规范 Git 提交历史](screenshots/fig10-8.png)

---

## （四）附录 C：功能核验表（提交时自查，答辩时对照）

| 编号 | 功能（与文档第 2 节对应） | 验收标准 | 结果 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| **F1** | 局域网词典笔自动发现与离线沙箱双模连接 | 点击扫描可经 UDP 探测发现 P5 真机并返回虚拟沙箱选项；错误 PIN 返回 401；正确 PIN 或 `000000` 建立会话 | ☑ 完整  ☐ 部分  ☐ 未实现 | `dashboard` + `/api/devices/{discover,connect}` (TC-01) |
| **F2** | 词典笔条形屏实时抓图与双运行时画面自适应 | 实时抓取回显 960×266 正向高清 PNG，兼容 OpenFalcon 与原厂 Weston 缓冲；支持一键切换运行时 | ☑ 完整  ☐ 部分  ☐ 未实现 | `dashboard` + `/api/devices/{screenshot,runtime-switch}` (TC-02) |
| **F3** | 远程 Shell 诊断终端与快捷指令集 | 支持快捷诊断芯片与自定义命令执行，实时返回输出、退出码与耗时并记入历史表 | ☑ 完整  ☐ 部分  ☐ 未实现 | `terminal` + `/api/debug/{exec,history}` (TC-03) |
| **F4** | 高危破坏性指令安全护栏与输入边界防护 | 拦截空输入、超长/空字节输入及 `rm -rf /` 等危险命令并审计入库；按钮具备互斥防抖锁 | ☑ 完整  ☐ 部分  ☐ 未实现 | `terminal` + `wish` + `debug_router` (TC-04, BC-01~04) |
| **F5** | 笔端文件系统浏览、在线文本读写与 `.amr` 应用包管控 | 支持目录导航、≤256 KB 文本阅读（含 SHA-256）与编辑保存，及 `.amr` 列表查询与启停卸载 | ☑ 完整  ☐ 部分  ☐ 未实现 | `files` + `/api/fs/*` (TC-05) |
| **F6** | Gemini Neon 编译器闭环的 AI 许愿轻应用生成 | 后端代理 `gemini-4-neon` 生成 Vue 2 SFC，经预热编译池 `falcon build/verify` 校验及最多 2 轮自愈产包 | ☑ 完整  ☐ 部分  ☐ 未实现 | `wish` + `/api/wishes` + `wish_agent` (TC-06) |
| **F7** | 许愿作品集详情检视、一键隔空装机亮屏与 `.amr` 归档下载 | 参数化跳转 `?id=` 详情页，查看日志/源码，支持一键推笔安装点亮抓图与 `.amr` 下载 | ☑ 完整  ☐ 部分  ☐ 未实现 | `wish-detail` + `/api/wishes/{id}/{deploy,download}` (TC-07) |
| **F8** | 研发遥测与系统数据聚合统计看板 | 动态展示 SQLite 聚合命令统计、拦截率、AI 成功率、自愈数、机型分布与设备实时 RAM/存储 | ☑ 完整  ☐ 部分  ☐ 未实现 | `dashboard` + `/api/stats/overview` (TC-08) |
| **F9** | 基于 bcrypt 与 JWT 的开发者注册、登录与登录态管理 | 注册加盐入库防重名，登录签发 Bearer JWT，本地持久化且 `401` 失效自动清态引导重登 | ☑ 完整  ☐ 部分  ☐ 未实现 | `profile` + `/api/auth/*` + `request.js` (TC-09) |
| **F10** | 常用词典笔设备簿增删改查与本地配置持久化 | 常用设备档案完整增删改查跨刷新持久化；后端服务 URL 支持自定义并本地持久化 | ☑ 完整  ☐ 部分  ☐ 未实现 | `profile` + `/api/saved-devices/*` (TC-10) |
