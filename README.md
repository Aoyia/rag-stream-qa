# 📚 RAG 文档问答系统

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688?logo=fastapi&logoColor=white)
![Vue](https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vuedotjs&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.1+-1C3C3C?logo=langchain&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**基于 RAG（检索增强生成）的智能文档问答系统**

支持多格式文档上传 · 多轮对话 · 多 AI 服务商 · 流式输出 · Web UI

</div>

---

## ✨ 功能特性

### 📁 文档管理
- 支持上传 **TXT、Markdown、PDF** 格式文档
- 本地目录批量扫描接入，或单文件上传
- 文档解析、分块、向量化存储（ChromaDB）
- 知识库列表查询与文档删除

### 💬 智能问答
- 基于检索增强生成（RAG），回答严格来自知识库
- **支持多轮对话**，保持上下文连贯（滑动窗口历史）
- **流式输出（SSE）**，实时显示回答
- 答案附带文献来源引用（行内 `[1]`、`[2]` 标注）

### ⚙️ 系统管理
- **多 AI 提供方支持**：
  - 千问（Qwen / DashScope）
  - Gemini（Google AI）
  - Ollama（本地模型）
  - 任意 OpenAI 兼容接口（DeepSeek、OpenRouter 等）
- 会话历史记录（SQLite 持久化），支持查询与删除
- 检索评估（Hit@K、MRR、要点通过率）

### 🎁 加分项
- 完整 Web UI（Vue 3 + TypeScript）
- Docker 镜像 & docker-compose 一键部署
- 完整文档（架构设计、API 接口、用户手册）
- 单元测试 + API 集成测试（pytest）

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────┐
│                    Web UI (Vue 3)                   │
│         Arco Design · TypeScript · Vite             │
└─────────────────────┬───────────────────────────────┘
                      │  HTTP / SSE
┌─────────────────────▼───────────────────────────────┐
│               后端 API (FastAPI)                     │
│  /api/ingest  /api/ask  /api/conversations          │
│  /api/documents  /api/collections  /api/eval        │
└──────────┬────────────────────┬────────────────────┘
           │                    │
┌──────────▼──────────┐  ┌─────▼──────────────────────┐
│   RAG 引擎           │  │  会话历史 (SQLite)           │
│  LangChain           │  │  多轮对话上下文管理           │
│  ChromaDB 向量存储   │  └────────────────────────────┘
│  本地 Embedding      │
└──────────┬──────────┘
           │
┌──────────▼────────────────────────────────────────┐
│              LLM 提供方（可配置）                    │
│  Qwen(DashScope) · Gemini · Ollama · OpenAI兼容   │
└───────────────────────────────────────────────────┘
```

---

## 🚀 快速开始

### 方式一：Docker Compose（推荐）

```bash
# 克隆项目
git clone https://github.com/Aoyia/rag-stream-qa.git
cd rag-stream-qa

# 配置环境变量（至少填写一个 API Key）
cp backend/.env.example backend/.env
# 编辑 backend/.env，填入 DASHSCOPE_API_KEY 或其他 API Key

# 一键启动
docker-compose up -d

# 访问
# Web UI:  http://localhost:8080
# API文档: http://localhost:8000/docs
```

### 方式二：本地开发

#### 后端（Python 3.11+）

```bash
cd backend

# 复制并配置环境变量
cp .env.example .env
# 编辑 .env，填入 API Key（见下方环境变量说明）

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动后端
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API 交互文档：[http://localhost:8000/docs](http://localhost:8000/docs)

#### 前端（Node 20+）

```bash
cd frontend

# 推荐使用 fnm 管理 Node 版本
# 首次：fnm install 20 && fnm use

npm install
npm run dev
```

浏览器访问：[http://localhost:5173](http://localhost:5173)（已配置代理到后端 8000 端口）

---

## ⚙️ 环境变量配置

复制 `backend/.env.example` 为 `backend/.env` 并按需填写：

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `DASHSCOPE_API_KEY` | 条件必填* | — | 千问 API Key，从 [DashScope 控制台](https://dashscope.console.aliyun.com/) 获取 |
| `GEMINI_API_KEY` | 条件必填* | — | Google AI API Key，从 [Google AI Studio](https://aistudio.google.com/) 获取 |
| `LLM_PROVIDER` | 否 | `qwen` | AI 提供方：`qwen` / `gemini` / `ollama` / 自定义 |
| `LLM_API_KEY` | 否 | — | 通用 LLM API Key（覆盖上方具体 Key） |
| `LLM_BASE_URL` | 否 | — | 通用 LLM Base URL（用于 OpenAI 兼容接口） |
| `LLM_MODEL` | 否 | — | 通用 LLM 模型名 |
| `CHAT_MODEL` | 否 | `qwen-plus` | 默认对话模型 |
| `EMBEDDING_MODEL` | 否 | `BAAI/bge-small-zh-v1.5` | Embedding 模型（本地加载） |
| `CHROMA_PERSIST_DIR` | 否 | `./data/chroma` | 向量库持久化目录 |
| `UPLOAD_DIR` | 否 | `./data/uploads` | 上传文件临时目录 |
| `HISTORY_DB_PATH` | 否 | `./data/history.db` | 会话历史数据库路径 |
| `HISTORY_WINDOW_SIZE` | 否 | `5` | 多轮对话历史窗口大小（轮数） |
| `RETRIEVAL_TOP_K` | 否 | `10` | 默认检索 top-k 数量 |

> *至少需要配置一个 AI 提供方的 API Key。

### 接入其他 OpenAI 兼容模型（如 DeepSeek）

```env
LLM_PROVIDER=openai
LLM_API_KEY=sk-your-deepseek-api-key
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

### 接入本地 Ollama

```env
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3
```

---

## 📂 项目结构

```
rag-stream-qa/
├── backend/                   # FastAPI 后端
│   ├── app/
│   │   ├── main.py            # 应用入口 & 路由注册
│   │   ├── config.py          # 配置（从环境变量读取）
│   │   ├── models/
│   │   │   └── schemas.py     # Pydantic 数据模型
│   │   ├── routers/           # API 路由层
│   │   │   ├── ingest.py      # 文档上传与目录扫描
│   │   │   ├── documents.py   # 文档查询与删除
│   │   │   ├── collections.py # 知识库管理
│   │   │   ├── chat.py        # 单轮问答
│   │   │   ├── conversations.py # 多轮对话（会话管理）
│   │   │   ├── retrieve.py    # 向量检索
│   │   │   └── eval.py        # 检索评估
│   │   └── services/          # 业务逻辑层
│   │       ├── loader.py      # 文档加载（PDF/MD/TXT）
│   │       ├── store.py       # ChromaDB 向量存储
│   │       ├── embedding.py   # Embedding 服务
│   │       ├── rag.py         # RAG 问答核心
│   │       ├── history.py     # 会话历史（SQLite）
│   │       ├── eval_service.py # 评估服务
│   │       └── llm/           # LLM 抽象层
│   │           ├── factory.py           # LLM 工厂（多提供方路由）
│   │           ├── base.py              # 抽象基类
│   │           ├── openai_compatible.py # OpenAI 兼容实现
│   │           └── gemini.py            # Gemini 实现
│   ├── tests/                 # 测试
│   │   ├── api/               # API 集成测试
│   │   └── unit/              # 单元测试
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/                  # Vue 3 前端
│   └── src/
│       ├── views/             # 页面组件
│       │   ├── HomeView.vue   # 知识库管理
│       │   ├── AskView.vue    # 问答页
│       │   └── EvalView.vue   # 评估页
│       ├── components/        # 通用组件
│       │   ├── ChatSidebar.vue
│       │   ├── ChatMessage.vue
│       │   └── ChatInput.vue
│       ├── stores/            # Pinia 状态管理
│       ├── api/               # API 封装
│       └── router/            # 路由配置
├── docs/                      # 完整文档
│   ├── 架构设计文档.md
│   ├── API接口文档.md
│   └── 用户文档.md
├── sample-knowledge/          # 示例知识库文件
├── docker-compose.yml         # Docker 编排
└── README.md
```

---

## 🧪 运行测试

```bash
cd backend

# 激活虚拟环境
source .venv/bin/activate

# 运行所有测试
pytest

# 运行指定测试并显示详情
pytest tests/api/test_chat.py -v

# 查看测试覆盖率
pytest --cov=app tests/
```

---

## 📖 文档

| 文档 | 说明 |
|------|------|
| [架构设计文档](docs/架构设计文档.md) | 系统整体架构、模块设计、数据流 |
| [API 接口文档](docs/API接口文档.md) | 所有接口定义、请求/响应格式 |
| [用户文档](docs/用户文档.md) | 功能使用说明、操作指南 |
| [前后端技术文档](docs/前后端技术文档.md) | 前后端技术选型与实现细节 |

在线 API 文档（Swagger）：启动后端后访问 [http://localhost:8000/docs](http://localhost:8000/docs)

---

## ❓ 常见问题

**Q: 启动后端报 `DASHSCOPE_API_KEY 未配置`？**  
A: 确保 `backend/.env` 文件存在且填写了有效的 API Key，**重启后端**生效。

**Q: 前端报 `connect ECONNREFUSED 127.0.0.1:8000`？**  
A: 后端未启动。在 `backend/` 目录执行启动命令并保持终端运行。

**Q: 首次启动下载 Embedding 模型很慢？**  
A: 系统默认使用本地 `BAAI/bge-small-zh-v1.5` 模型（约 100MB），首次运行会从 HuggingFace 下载。可通过配置使用在线 Embedding API 替代。

**Q: 如何使用非千问的 AI 模型？**  
A: 在 `.env` 中配置 `LLM_PROVIDER`、`LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL` 四个变量，支持任意 OpenAI 兼容接口。也可在问答界面的模型选择框中直接输入模型名称切换（如 `gemini-1.5-flash`）。

---

## 📄 License

[MIT](LICENSE)
