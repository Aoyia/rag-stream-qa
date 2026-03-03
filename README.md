# RAG 知识库（企业级 · 个人可用）

基于 **Python FastAPI + Vue 3 + 千问** 的 RAG 知识库：支持本地目录扫描与文件上传、向量检索与千问问答，后续可扩展「突破舒适区 / 技能树」分析。

## 技术栈

- **后端**: Python 3.10+ / FastAPI / LangChain / Chroma / 千问 DashScope
- **前端**: Vue 3 / TypeScript / Vite；Arco Design Vue（组件）+ Tailwind CSS（布局）；界面风格仿 MDN（深色顶栏、橙色强调）
- **模型**: 千问（对话 + 文本向量）

## 快速开始

### 1. 后端

```bash
cd backend
cp .env.example .env
# 编辑 .env，填入 DASHSCOPE_API_KEY

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API 文档: http://127.0.0.1:8000/docs

### 2. 前端

前端需 **Node 20**，推荐使用 [fnm](https://github.com/Schniz/fnm) 管理版本。运行前请切换：

- 首次使用：在项目根或 `frontend` 目录执行 `fnm install 20`，再执行 `fnm use`。
- 若已配置 fnm 的 shell 集成，进入项目目录时会根据 `.node-version` 自动切换。

然后执行：

```bash
cd frontend
npm install
npm run dev
```

浏览器打开提示的本地地址（如 http://localhost:5173），开发环境下请求会代理到后端 `http://127.0.0.1:8000`。

### 3. 使用

- **知识库管理**（首页）：输入本地目录绝对路径并选择知识库名称，点击「扫描并接入」；或上传单个 PDF/MD/TXT 文件。
- **问答**：在「问答」页选择知识库、输入问题，即可基于已接入内容得到回答与参考来源。
- **评估**：在「评估」页可运行评估集（Hit@K、MRR、要点通过率）或单独测试「仅检索」召回结果。

## 目录结构

```
AI-study/
├── backend/           # FastAPI + RAG
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── models/
│   │   ├── routers/   # ingest, chat, collections, retrieve, eval
│   │   └── services/  # loader, store, embedding, rag
│   ├── requirements.txt
│   └── .env.example
├── frontend/          # Vue 3 + Arco + Tailwind（MDN 风格）
│   └── src/
│       ├── api/
│       ├── views/     # HomeView, AskView, EvalView
│       └── router/
└── README.md
```

## 环境变量（后端）

| 变量 | 说明 |
|------|------|
| `DASHSCOPE_API_KEY` | 必填，千问 API Key（DashScope 或 [百炼控制台](https://bailian.console.aliyun.com)，qwen3.5-plus 见百炼文档） |
| `CHAT_MODEL` | 可选，默认 `qwen-turbo` |
| `EMBEDDING_MODEL` | 可选，默认 `text-embedding-v2` |
| `CHROMA_PERSIST_DIR` | 向量库持久化目录 |
| `UPLOAD_DIR` | 上传文件临时目录 |

## 常见问题 / 排查

- **POST /api/ingest/path 500 或「DASHSCOPE_API_KEY 未配置」**  
  在 `backend` 目录下必须有 `.env` 文件，且其中配置 `DASHSCOPE_API_KEY=你的Key`。从 [DashScope 控制台](https://dashscope.console.aliyun.com/) 获取 Key 后填入，保存并**重启后端**再试。

- **connect ECONNREFUSED 127.0.0.1:8000**  
  表示后端未启动。在 `backend` 目录执行：  
  `source .venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`，保持该终端运行，再在前端点击接入或问答。

## 后续规划

- 阶段二：多知识库管理、重建索引、简单权限/命名空间
- 阶段三：突破舒适区 / 技能树（知识分布分析 + 建议下一步 + 前端展示）
