# AI-study 项目说明（供 AI 参考）

## 项目是什么

个人学习用的 **RAG 知识库**：本地/上传文档接入 → 向量存储（Chroma）→ 千问检索+生成回答；后续可做「突破舒适区/技能树」分析和检索评估闭环。

## 技术栈

- **后端**：Python 3.10+ / FastAPI / LangChain / Chroma / 千问 DashScope（对话 + Embedding）
- **前端**：Vue 3 / TypeScript / Vite 4；UI 组件用 **Arco Design Vue**（字节），布局与页面结构用 **Tailwind CSS**；开发时代理到后端 8000
- **配置**：后端从 `backend/.env` 读 `DASHSCOPE_API_KEY`、`CHAT_MODEL`（默认 qwen-plus）、`CHROMA_PERSIST_DIR` 等

## 目录与关键文件

- `backend/app/`：`config.py` 配置；`routers/` 下 ingest、chat、collections；`services/` 下 loader、store、embedding、rag
- `frontend/src/`：`views/` 下 HomeView（知识库管理）、AskView（问答，流式 + Markdown + 参考来源）；`api/kb.ts` 封装接口
- `docs/检索与评估-设计文档.md`：检索可配置、仅检索接口、评估集与指标、实现顺序的详细设计
- `docs/前端重构计划.md`：前端界面美观化重构的目标、范围与阶段；技术选型为 Arco（组件）+ Tailwind（布局）
- `sample-knowledge/`：示例文档（MD/TXT），用于接入与问答测试

## 运行方式

- **后端**：`cd backend && source .venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`（API 文档 http://127.0.0.1:8000/docs）
- **前端**：需 Node 20（fnm），`cd frontend && npm run dev`，默认 http://localhost:5173，请求代理到 8000

## 约定与注意

- 修改后端代码后需要**重启后端**（或依赖 --reload 自动重启）才能生效
- 回答/注释优先使用**中文**（除非变量名、技术术语等）
- 做检索、评估或 RAG 相关改动时，先参考 `docs/检索与评估-设计文档.md`，再动 `store.py` / `rag.py` / 新路由
- 做前端界面/样式改造时，参考 `docs/前端重构计划.md`；组件用 Arco，布局用 Tailwind，不改业务逻辑与接口
- 前端参考来源已做「文件名 + 卡片 + 片段截断 3 行」展示，路径用 basename，完整路径在 title 悬停

## 检索与评估（已实现）

- **仅检索**：`POST /api/retrieve`（body: question, collection_name?, top_k?），返回检索到的 documents，不调千问。
- **评估**：评估集 JSON 放在 `backend/data/eval/sets/`（如 `lowcode-v1.json`）。`GET /api/eval/sets` 列出集合；`POST /api/eval/run`（body: set_name, top_k?, collection_name?）执行评估，返回 summary（hit_at_k_rate, mrr, point_pass_rate）与 details。
- 详见 `docs/检索与评估-设计文档.md`。

## 后续可做

- 分块参数可配置（接入时传入 chunk_size / chunk_overlap）
- 评估结果持久化到 `data/eval/runs/`、多知识库管理、重建索引、技能树/突破舒适区分析
