# TripPilot AI · Local Scene Agent

> A production-style local trip planning Agent that turns one natural-language goal into an executable Shanghai city plan: itinerary, tickets, restaurant booking, route, risks, notifications and mock order.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python" />
  <img src="https://img.shields.io/badge/Streamlit-1.36%2B-ff4b4b" alt="Streamlit" />
  <img src="https://img.shields.io/badge/Agent-Planning%20%2B%20Tools-7c3aed" alt="Agent" />
  <img src="https://img.shields.io/badge/Mock%20API-Executable%20Workflow-10b981" alt="Mock API" />
  <img src="https://img.shields.io/badge/LLM-Optional-orange" alt="LLM Optional" />
  <img src="https://img.shields.io/badge/WeChat-Share%20Confirm-07c160" alt="WeChat Share" />
</p>

<p align="center">
  <b>中文</b> · <a href="#english-version">English</a>
</p>

---

## 项目简介

**TripPilot AI** 是一个面向「帮用户把事情做完」场景的本地生活智能体项目。它不是简单的景点推荐器，而是一个可以把用户目标拆解为可执行任务链路的 **Local Scene Agent**。

用户只需要输入一句话，例如：

> 周六下午 2 点，从人民广场出发，4 个朋友聚会，想在上海玩 4-6 小时。路线不要太累，先玩一个有上海辨识度的地方，再找不用排太久的餐厅吃饭，饭后可以看夜景或散步。预算每人 300，不吃太辣。请帮我把票、餐位、路线和通知都安排好。

系统会自动完成：

- 自然语言约束抽取
- 多候选地点和餐厅检索
- 路线和时间窗口规划
- 余票、餐位、天气、交通风险检查
- 无票、无座、超时、雨天等异常修复
- 输出三套可选择方案
- 方案确认后，一键模拟锁票、订座、通知同行人、创建订单
- 生成微信分享确认链接，支持同行人在线确认、反馈和重新优化

> 核心目标：从 “Give me suggestions” 升级为 “Get things done”。

---

## Demo Preview

> 

<p align="center">
  <img src="./assets/preview_home.png" alt="TripPilot AI Home Page" width="88%" />
</p>

<p align="center">
  <b>Home Page · 主界面与自然语言目标输入</b>
</p>

<p align="center">
  <img src="./assets/preview_plan.png" alt="TripPilot AI Generated Plan" width="88%" />
</p>

<p align="center">
  <b>Generated Plan · 三套动态出游方案与执行动作台</b>
</p>

<p align="center">
  <img src="./assets/preview_trace.png" alt="TripPilot AI Tool Trace" width="88%" />
</p>

<p align="center">
  <b>Tool Trace · Agent 工具调用链路与 Mock API 执行回执</b>
</p>

---

## 项目亮点

### 1. 一句话生成完整本地出游执行方案

系统支持从自然语言中解析出发地、时间、人数、预算、口味、同行人关系、体力限制、室内外偏好、排队敏感度、饭后偏好等信息，并自动生成结构化计划。

### 2. 真正动态响应 Prompt，而不是固定模板

Agent 会额外识别：

- 主体验意图：地标、文化建筑、艺术展、自然公园、购物、咖啡慢节奏、夜生活
- 饭后意图：夜景、散步、咖啡、商场、小酌、艺术、安静小众
- 餐饮偏好：本帮菜、江浙菜、粤菜、点心小吃、咖啡下午茶、素食、海鲜等
- 强约束：少排队、不吃辣、预算内、少走路、室内、不要游客感、不要指定地点

同一个 Prompt 会稳定生成一致结果，不同 Prompt 会在高质量 Top-K 候选中动态切换，避免 Demo 项目常见的“永远推荐同一个地点”。

### 3. Agent + Tool Calling + Mock API 的完整闭环

项目内置 Mock API 层，模拟真实本地生活服务：

- 地点检索
- 餐厅检索
- 余票检查
- 门票锁定
- 餐位检查
- 餐位预订
- 路线 ETA
- 天气检查
- 同行人通知
- Mock 订单创建

每次工具调用都会被记录到 Trace 中，包含参数、结果、耗时和成功状态，方便演示和答辩。

### 4. 多约束规划与异常修复

Agent 会自动处理以下风险：

- 热门地点无票：自动切换备选地点
- 餐厅无座：自动选择附近可订餐厅
- 行程超时：压缩饭后活动或改为就近短路线
- 雨天户外风险：优先推荐室内方案
- 老人 / 儿童同行：降低体力难度和步行压力
- 预算约束：综合票价、餐饮、人均成本进行控制

### 5. 商业级 Streamlit Web UI

界面采用产品化设计，不是普通脚本 Demo：

- 顶部品牌 Hero 区
- 玻璃拟态输入面板
- 三套方案切换
- KPI 预算概览
- 路线地图感预览
- Timeline 行程卡片
- 执行动作台
- 风险与备选方案
- Tool Trace 与 Scorecard
- 作者主页与项目展示模块

### 6. 方案确认、微信分享与协同反馈闭环

项目新增了更完整的交互执行链路，覆盖“确认方案 → 分享给同行人 → 收集反馈 → 重新优化方案”的闭环。

- **方案确认状态**：用户在三套方案中选择一套后，需要先点击“确认此方案”，确认后才开放一键执行。
- **一键顺滑执行**：确认后可一键触发订票、订座、同行人通知和 Mock 订单创建。
- **微信分享确认链接**：系统会生成 `?share=token` 形式的确认链接，可复制到微信发送给同行人。
- **一键复制按钮**：支持一键复制微信分享链接或完整分享文案。
- **同行人状态反馈表**：发起人可点击“刷新/查看同行人确认状态”，查看每位同行人的确认状态、反馈意见和更新时间。
- **反馈再规划**：当同行人提出“少走路”“换餐厅”“时间不合适”等意见时，可将反馈重新注入 Agent，生成优化后的方案。

本地开发时分享链接默认为 `localhost`，只能在本机访问；如需微信好友真实访问，可使用 ngrok 或部署到公网环境。

---

## 技术栈

| Layer | Tech |
| --- | --- |
| Web UI | Streamlit, HTML/CSS Components, JavaScript copy component |
| Agent Core | Python Rule-based Planner + Optional LLM |
| Data Model | Dataclass / Pydantic-style structured objects |
| Tool Layer | Mock APIs for booking, routing, weather, notification and confirmation |
| Data | Shanghai local POI / Restaurant / Transport JSON database |
| LLM Integration | OpenAI-compatible API, optional; tested with LongCat models |
| Testing | Pytest smoke test |

---

## 数据规模

当前 Mock 数据库包含：

- **120** 个上海本地地点 / 景点 / 街区 / 博物馆 / 滨江场景
- **103** 个餐厅候选
- **87** 组区域交通时间矩阵
- 多维标签：价格、区域、评分、拥挤度、亲子适配、老人适配、体力难度、室内外、是否预约、开放时间等

---

## Agent 工作流

```mermaid
flowchart TD
    A[User Natural Language Goal] --> B[NLU Constraint Extraction]
    B --> C[User Profile]
    C --> D[Search Places]
    C --> E[Search Restaurants]
    D --> F[Ticket Availability Check]
    E --> G[Table Availability Check]
    F --> H[Route ETA + Weather Check]
    G --> H
    H --> I[Multi-constraint Scoring]
    I --> J[Schedule Builder]
    J --> K{Risk Detected?}
    K -->|No| L[Executable Plan]
    K -->|Yes| M[Auto Repair]
    M --> J
    L --> N[Reserve Ticket]
    L --> O[Reserve Table]
    L --> P[Notify Participants]
    L --> Q[Create Mock Order]
    P --> R[Generate WeChat Share Link]
    R --> S[Participant Confirmation]
    S --> T{Feedback?}
    T -->|No| U[Confirmed Plan]
    T -->|Yes| B
```

---

## 项目结构

```text
city_done_agent/
├─ app.py                         # Streamlit 商业级 Web UI
├─ requirements.txt               # Python 依赖
├─ run.bat                        # Windows 一键启动
├─ run.sh                         # macOS/Linux 一键启动
├─ data/
│  ├─ shanghai_scene_db.json      # 上海 POI / 餐厅 / 交通 Mock 数据库
│  └─ share_confirmations.json    # 微信分享确认记录，运行时自动生成
├─ core/
│  ├─ agent.py                    # Agent 规划、评分、修复、执行闭环核心
│  ├─ llm_client.py               # OpenAI-compatible LLM 客户端
│  ├─ models.py                   # UserProfile / PlanResult / ToolCall 等数据结构
│  └─ utils.py                    # 工具函数
├─ tools/
│  ├─ mock_api.py                 # Mock API：查票、订票、订座、路线、天气、通知、订单
│  └─ tool_runner.py              # 工具调用 Trace 记录器
├─ docs/
│  └─ design.md                   # Agent 设计说明文档
├─ tests/
│  └─ test_agent_smoke.py         # 基础冒烟测试
└─ assets/
   ├─ avatar_ding.jpg
   ├─ avatar_kong.jpg
   └─ avatar_lin.jpg
```

---

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/YOUR_NAME/YOUR_REPO.git
cd YOUR_REPO
```

### 2. 创建虚拟环境

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

在项目根目录创建 `.env` 文件。Windows PowerShell 可执行：

```powershell
New-Item .env
```

macOS / Linux 可执行：

```bash
touch .env
```

`.env` 示例：

```env
# 是否启用大模型。USE_LLM=0 时使用本地规则引擎，项目仍可完整运行。
USE_LLM=1

# OpenAI-compatible API 配置。变量名沿用 MIMO，但可填写其他兼容平台。
MIMO_API_KEY=replace_with_your_api_key
MIMO_BASE_URL=https://api.longcat.chat/openai/v1
MIMO_MODEL=LongCat-2.0-Preview

# 微信分享链接的公网基础地址。
# 本地测试可用 http://localhost:8501；真实微信分享建议填写 ngrok 或部署后的公网地址。
PUBLIC_SHARE_BASE_URL=http://localhost:8501
```

推荐模型：

- `LongCat-2.0-Preview`：Agentic 能力更强，适合旅游规划、工具链和多步骤任务。
- `LongCat-Flash-Chat`：更轻量稳定，适合课堂演示或答辩备用。

可用以下命令检查模型接口是否连通：

```bash
python check_models.py
```

> 注意：`.env` 不应提交到 GitHub。请只提交 `.env.example` 或在 README 中提供示例配置。

### 5. 启动应用

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

打开浏览器访问：

```text
http://localhost:8501
```

---

## 微信分享与多人确认演示

### 1. 本机演示

如果只在自己电脑上演示，`.env` 中保持：

```env
PUBLIC_SHARE_BASE_URL=http://localhost:8501
```

进入页面后：

1. 在“智能生成”中输入旅游需求并生成方案。
2. 进入“方案实现”，选择一套方案。
3. 点击“确认此方案”。
4. 在“分享确认”中填写同行人名单，例如 `我,朋友A,朋友B,朋友C`。
5. 点击“生成微信分享确认链接”。
6. 点击“一键复制微信分享链接”或“一键复制完整微信文案”。
7. 在新浏览器窗口打开该链接，选择同行人身份并提交确认或反馈。
8. 回到主页面点击“刷新/查看同行人确认状态”，即可看到确认表格。

### 2. 微信好友真实访问

`localhost` 只能本机访问，微信好友无法打开。真实分享需要公网地址，开发演示推荐使用 ngrok：

```powershell
ngrok http 8501
```

启动后会得到类似：

```text
Forwarding  https://xxxx.ngrok-free.dev -> http://localhost:8501
```

把 `.env` 改成：

```env
PUBLIC_SHARE_BASE_URL=https://xxxx.ngrok-free.dev
```

然后重启 Streamlit，并重新生成分享链接。生成后的链接形如：

```text
https://xxxx.ngrok-free.dev?share=abc123
```

将该链接复制到微信，同行人即可打开确认页面。ngrok 免费链接每次重启可能变化，变化后需要更新 `.env` 并重新生成分享链接。

### 3. 协同反馈闭环

同行人可提交以下状态：

- 已确认
- 想少走路
- 想换餐厅
- 时间不合适
- 不能参加

发起人在主页面点击“刷新/查看同行人确认状态”后，可以看到每位同行人的状态、反馈意见和更新时间。当存在修改意见时，可点击“根据同行反馈重新优化方案”，系统会把反馈拼入新 Prompt，再调用 Agent 重新生成方案。

---

## 推荐演示 Prompt

### 朋友聚会

```text
周六下午2点，从人民广场出发，4个人朋友聚会，想在上海玩4-6小时。希望路线不要太累，先玩一个有上海辨识度的地方，再找不用排太久的餐厅吃饭，饭后可以看夜景或散步。预算每人300，不吃太辣。请帮我把票、餐位、路线和通知都安排好。
```

### 亲子出游

```text
周末下午，我和老婆带5岁孩子从上海出发，4-6小时，不要太累，最好室内，有吃饭安排，孩子能玩，大人也不无聊。
```

### 老人同行

```text
周六上午带爸妈在上海玩半天，老人腿脚一般，少走路，吃清淡上海菜，预算每人350，最好能提前订位。
```

### 小众约会

```text
周五晚上从静安寺出发，两个人约会，想要小众、有氛围、不要太游客感，可以先看展或喝咖啡，晚上散步看夜景，预算每人400。
```

### 异常修复演示

```text
周末下午2点带孩子去上海天文馆，4小时内完成，吃饭也要安排，尽量少走路。
```

### 多人协同确认演示

```text
周六下午2点，从人民广场出发，4个人朋友聚会，预算每人300，想要一个有上海辨识度的主体验，餐厅不用排太久，饭后可以散步看夜景。生成后请给我一个可以发到微信的同行人确认链接。
```

---

## 测试

```bash
pip install pytest
pytest -q
```

---

## 为什么这个项目适合展示给评委 / 招聘方

这个项目不只是调用大模型生成一段文本，而是体现了完整的工程能力：

1. **产品理解**：把“本地出游”拆成真实用户任务链路。
2. **Agent 设计**：规划、检索、校验、修复、执行闭环完整。
3. **工程实现**：模块化代码、结构化数据、Mock API、工具 Trace。
4. **UI 表达**：商业级页面，适合比赛答辩和作品集展示。
5. **稳定性**：LLM 是可选增强，不依赖模型也能完整运行。
6. **协同闭环**：支持微信分享确认、同行人反馈状态表和基于反馈的重新规划。
7. **可扩展性**：可以扩展到北京、南京、新加坡等城市，也可以替换为真实票务、餐厅和地图 API。

---

## Roadmap

- [ ] 接入真实地图 API，生成真实路线和交通方式
- [ ] 支持更多城市数据库，例如南京、北京、杭州、新加坡
- [ ] 加入用户偏好记忆，例如预算、口味、常去区域
- [x] 加入多人协同确认流程：微信分享链接、状态反馈表、反馈再规划
- [ ] 加入日历同步和提醒功能
- [ ] 支持导出 PDF / 分享海报
- [ ] 支持真实票务、餐厅和支付 Sandbox API

---

## 安全说明

请不要提交以下内容到 GitHub：

```text
.env
.venv/
.idea/
__pycache__/
*.pyc
.pytest_cache/
.streamlit/secrets.toml
data/share_confirmations.json
```

如果 API Key 已经被提交或截图公开，建议立即到服务商后台重置密钥。

---

## License

This project is released under the MIT License. You can use it for learning, portfolio, demos and hackathon submissions.

---

## Author

**Justin Ding**

- Focus: AI Agent, LLM Applications, Frontend Product Design, Machine Learning
- Project: TripPilot AI · Local Scene Agent

If this project helps you understand how to build an executable Agent product, feel free to ⭐ star this repository.

---

<a id="english-version"></a>

## English Version

**TripPilot AI** is a production-style local trip planning Agent for Shanghai. It transforms one natural-language goal into an executable city plan, including itinerary generation, ticket availability check, restaurant booking, route ETA, risk repair, participant notification and mock order creation.

Unlike a basic recommendation system, this project focuses on the full task-completion loop: **understand → plan → verify → repair → execute**.

### Key Features

- Natural-language goal understanding
- Multi-constraint itinerary planning
- Shanghai POI / restaurant / transport mock database
- Ticket and table availability simulation
- Route ETA and weather-aware planning
- Risk handling for no-ticket, no-seat, rain and schedule conflict
- Three alternative plans for each user goal
- Tool call trace with latency and result details
- Optional OpenAI-compatible LLM integration
- Commercial-style Streamlit UI
- WeChat-style share link for participant confirmation and feedback loop

### Quick Start

```bash
git clone https://github.com/YOUR_NAME/YOUR_REPO.git
cd YOUR_REPO
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

Create a `.env` file when LLM or public sharing is needed:

```env
USE_LLM=1
MIMO_API_KEY=replace_with_your_api_key
MIMO_BASE_URL=https://api.longcat.chat/openai/v1
MIMO_MODEL=LongCat-2.0-Preview
PUBLIC_SHARE_BASE_URL=http://localhost:8501
```

### Example Prompt

```text
Saturday 2 PM, starting from People's Square, four friends want to spend 4-6 hours in Shanghai. We prefer an iconic place, a restaurant with short waiting time, and a night-view walk after dinner. Budget is 300 RMB per person. Please arrange tickets, table booking, route and notifications.
```


### Participant Confirmation Demo

For a real WeChat sharing demo, expose the local Streamlit port using ngrok:

```bash
ngrok http 8501
```

Then set `PUBLIC_SHARE_BASE_URL` to the generated public forwarding URL, restart Streamlit, and regenerate the share link. Participants can open the link, confirm the itinerary, leave feedback, and the host can refresh the confirmation table in the main app.
