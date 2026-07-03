# AI-study 项目说明（供 AI 参考）

## 项目是什么

**RAG 知识库**：面向个人学习的检索增强生成应用。用户将本地目录或上传的文档（PDF/MD/TXT）接入系统，经分块、向量化写入 Chroma；提问时先按问题检索相关片段，再结合千问生成回答并展示参考来源。支持多知识库（collection）管理、流式问答、「仅检索」查看召回结果、以及基于评估集的检索/答案质量评估（Hit@K、MRR、要点通过率），便于形成「改参数 → 看指标」的闭环。后续可扩展分块可配置、评估结果持久化、多知识库增强、「突破舒适区/技能树」分析等。

**完整需求**：见 `docs/项目需求文档.md`（定位、用户场景、功能/非功能需求、术语与后续规划）。

## 技术栈

- **后端**：Python 3.10+ / FastAPI / LangChain / Chroma / 千问 DashScope（对话 + Embedding）
- **前端**：Vue 3 / TypeScript / Vite 4；UI 组件用 **Arco Design Vue**（字节），布局与样式用 **Tailwind CSS**；整体风格仿 **MDN**（深色顶栏、橙色强调、白底文档区块）；开发时代理到后端 8000
- **配置**：后端从 `backend/.env` 读 `DASHSCOPE_API_KEY`、`CHAT_MODEL`（默认 qwen-plus）、`CHROMA_PERSIST_DIR` 等
- **约定**：开发前先阅读 `docs/项目需求文档.md` 与 `docs/前后端技术文档.md`，了解项目定位、需求与技术栈，确定会改动的点，并且修改技术文档中对应内容，再进行开发

## 目录与关键文件

- `backend/app/`：`config.py` 配置；`routers/` 下 ingest、chat、collections；`services/` 下 loader、store、embedding、rag
- `frontend/src/`：`views/` 下 HomeView（知识库管理）、AskView（问答，流式 + Markdown + 参考来源）、EvalView（检索与评估）；`api/kb.ts` 封装接口；`assets/base.css` / `main.css` 为 MDN 色板与全局样式；Tailwind 配置在 `tailwind.config.cjs`、`postcss.config.cjs`（content 用相对路径 `./src/**/*.{vue,js,ts,jsx,tsx}`）
- `docs/项目需求文档.md`：项目完整需求（定位、场景、功能/非功能、术语、后续规划）
- `docs/前后端技术文档.md`：目录结构、前后端技术说明、功能流程图
- `docs/可选模型与Gemini-需求文档.md`：对话模型可选与 Gemini 支持的需求与验收
- `docs/自动化测试设计.md`：基于需求文档的自动化测试分层、接口/单元/集成/E2E 用例设计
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
- 做前端界面/样式改造时，参考 `docs/前端重构计划.md`；组件用 Arco，布局用 Tailwind，色板与风格沿用 MDN（`--mdn-*` 变量与 `tailwind.config.cjs` 的 `theme.extend.colors.mdn`），不改业务逻辑与接口
- 前端参考来源已做「文件名 + 卡片 + 片段截断 3 行」展示，路径用 basename，完整路径在 title 悬停

## 检索与评估（已实现）

- **仅检索**：`POST /api/retrieve`（body: question, collection_name?, top_k?），返回检索到的 documents，不调千问。
- **评估**：评估集 JSON 放在 `backend/data/eval/sets/`（如 `lowcode-v1.json`）。`GET /api/eval/sets` 列出集合；`POST /api/eval/run`（body: set_name, top_k?, collection_name?）执行评估，返回 summary（hit_at_k_rate, mrr, point_pass_rate）与 details。
- **评估结果持久化**：每次评估运行结果自动写入 `data/eval/runs/`；`GET /api/eval/runs` 列出历史；`GET /api/eval/runs/{run_id}` 获取详情。前端评估页可查看历史记录与指标对比。
- **评估容错**：单条用例检索/RAG 失败不会中断整个评估，错误信息记录在 detail 的 `error` 字段中。
- **分块参数可配置**：接入时可传入 `chunk_size` / `chunk_overlap`（不传则用全局默认 768/128），前端首页已有对应输入框。
- **Embedding 重试**：DashScope 嵌入调用失败自动重试最多 3 次（间隔 1 秒）。
- **Chroma 客户端复用**：`store.py` 使用模块级单例客户端，避免高频调用时的文件锁冲突。
- **SSE 流完整性检查**：前端流式问答结束时检查是否收到完整响应，截断时提示用户重试。
- **前端知识库列表同步**：使用 Pinia store（`stores/collections.ts`）统一管理，接入/删除后各页面自动更新。
- 详见 `docs/检索与评估-设计文档.md` 和 `docs/功能健壮性优化-设计文档.md`。

## 后续可做

- 多知识库管理增强（重建索引、重命名）、技能树/突破舒适区分析
