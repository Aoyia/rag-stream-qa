# 文档问答系统 - API 接口文档

> 版本：v1.0  
> 日期：2026-07-01  
> Base URL: `http://localhost:8000/api`

---

## 一、概述

本文档描述文档问答系统的所有 API 接口。

### 1.1 基础信息

- **Base URL**: `/api`
- **数据格式**: JSON
- **字符编码**: UTF-8
- **认证方式**: 暂无（Demo 版本）

### 1.2 在线文档

启动后端服务后，可以访问以下地址查看交互式 API 文档：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 二、文档接入

### 2.1 从本地目录接入

从本地目录扫描并接入文档。

**接口地址：** `POST /api/ingest/path`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| path | string | 是 | 本地目录绝对路径 |
| collection_name | string | 否 | 知识库名称，默认 default |
| chunk_size | int | 否 | 分块大小，默认 768 |
| chunk_overlap | int | 否 | 分块重叠，默认 128 |

**请求示例：**

```json
{
  "path": "/Users/yourname/docs",
  "collection_name": "default",
  "chunk_size": 768,
  "chunk_overlap": 128
}
```

**响应示例：**

```json
{
  "collection_name": "default",
  "documents": 5,
  "chunks": 42,
  "path": "/Users/yourname/docs"
}
```

**响应字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| collection_name | string | 知识库名称 |
| documents | int | 接入的文档数量 |
| chunks | int | 生成的 chunk 数量 |
| path | string | 目录路径 |

---

### 2.2 上传文件接入

上传单个文件并接入知识库。

**接口地址：** `POST /api/ingest/upload`

**Content-Type:** `multipart/form-data`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| file | file | 是 | 上传的文件 |
| collection_name | string | 否 | 知识库名称，默认 default |
| chunk_size | int | 否 | 分块大小，默认 768 |
| chunk_overlap | int | 否 | 分块重叠，默认 128 |

**支持的文件格式：**
- `.txt` - 纯文本
- `.md` - Markdown
- `.pdf` - PDF 文档
- `.docx` - Word 文档

**请求示例：**

```bash
curl -X POST http://localhost:8000/api/ingest/upload \
  -F "file=@document.pdf" \
  -F "collection_name=default" \
  -F "chunk_size=768" \
  -F "chunk_overlap=128"
```

**响应示例：**

```json
{
  "collection_name": "default",
  "filename": "document.pdf",
  "chunks": 15
}
```

**响应字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| collection_name | string | 知识库名称 |
| filename | string | 文件名 |
| chunks | int | 生成的 chunk 数量 |

---

## 三、问答接口

### 3.1 非流式问答

基于知识库回答问题，一次性返回完整回答。

**接口地址：** `POST /api/ask`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| question | string | 是 | 用户问题 |
| collection_name | string | 否 | 知识库名称，默认 default |
| top_k | int | 否 | 检索文档数量，默认 10 |
| chat_model | string | 否 | 对话模型，默认使用配置的模型 |

**请求示例：**

```json
{
  "question": "什么是 RAG？",
  "collection_name": "default",
  "top_k": 10,
  "chat_model": "qwen-plus"
}
```

**响应示例：**

```json
{
  "answer": "RAG（Retrieval-Augmented Generation，检索增强生成）是一种结合了信息检索和文本生成的技术...",
  "sources": [
    {
      "path": "/path/to/doc1.md",
      "snippet": "RAG 是 Retrieval-Augmented Generation 的缩写...",
      "score": 0.85
    },
    {
      "path": "/path/to/doc2.pdf",
      "snippet": "检索增强生成技术通过从知识库中检索相关文档...",
      "score": 0.78
    }
  ]
}
```

**响应字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| answer | string | 回答内容 |
| sources | array | 参考来源列表 |
| sources[].path | string | 文档路径 |
| sources[].snippet | string | 相关片段 |
| sources[].score | float | 相似度分数 |

---

### 3.2 流式问答

基于知识库回答问题，流式返回回答内容。

**接口地址：** `POST /api/ask/stream`

**Content-Type:** `text/event-stream`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| question | string | 是 | 用户问题 |
| collection_name | string | 否 | 知识库名称，默认 default |
| top_k | int | 否 | 检索文档数量，默认 10 |
| chat_model | string | 否 | 对话模型 |

**响应格式：**

使用 SSE（Server-Sent Events）格式，每个事件以 `data: ` 开头，事件之间用空行分隔。

**事件类型：**

1. **delta 事件**：回答的文本片段
   ```
   data: {"delta": "你"}
   
   data: {"delta": "好"}
   
   data: {"delta": "，"}
   ```

2. **sources 事件**：回答结束，返回参考来源
   ```
   data: {"sources": [{"path": "...", "snippet": "...", "score": 0.85}]}
   ```

3. **error 事件**：错误信息
   ```
   data: {"error": "错误信息"}
   ```

**请求示例：**

```javascript
// 前端调用示例
const response = await fetch('/api/ask/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    question: '什么是 RAG？',
    collection_name: 'default'
  })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  // 解析 SSE 事件
  const events = chunk.split('\n\n');
  for (const event of events) {
    const line = event.split('\n').find(l => l.startsWith('data: '));
    if (line) {
      const data = JSON.parse(line.slice(6));
      if (data.delta) {
        // 处理文本片段
        console.log(data.delta);
      }
      if (data.sources) {
        // 处理参考来源
        console.log(data.sources);
      }
    }
  }
}
```

---

## 四、检索接口

### 4.1 仅检索

只检索相关文档，不生成回答。用于调试和评估。

**接口地址：** `POST /api/retrieve`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| question | string | 是 | 查询问题 |
| collection_name | string | 否 | 知识库名称，默认 default |
| top_k | int | 否 | 返回数量，默认 10 |

**请求示例：**

```json
{
  "question": "RAG 技术原理",
  "collection_name": "default",
  "top_k": 5
}
```

**响应示例：**

```json
{
  "query": "RAG 技术原理",
  "collection_name": "default",
  "top_k": 5,
  "documents": [
    {
      "content": "RAG 的核心原理是先检索后生成...",
      "metadata": {
        "source": "/path/to/doc.md",
        "page": 1
      },
      "score": 0.92
    }
  ]
}
```

**响应字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| query | string | 查询问题 |
| collection_name | string | 知识库名称 |
| top_k | int | 返回数量 |
| documents | array | 文档列表 |
| documents[].content | string | 文档内容 |
| documents[].metadata | object | 元数据 |
| documents[].score | float | 相似度分数 |

---

## 五、知识库管理

### 5.1 知识库列表

获取所有知识库列表。

**接口地址：** `GET /api/collections`

**响应示例：**

```json
{
  "collections": [
    {
      "name": "default",
      "count": 156
    },
    {
      "name": "tech-docs",
      "count": 89
    }
  ]
}
```

**响应字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| collections | array | 知识库列表 |
| collections[].name | string | 知识库名称 |
| collections[].count | int | 文档 chunk 数量 |

---

### 5.2 删除知识库

删除整个知识库及其所有文档。

**接口地址：** `DELETE /api/collections/{collection_name}`

**路径参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| collection_name | string | 知识库名称 |

**响应示例：**

```json
{
  "success": true,
  "collection_name": "default",
  "message": "知识库已删除"
}
```

---

## 六、会话管理

### 6.1 创建会话

创建一个新的对话会话。

**接口地址：** `POST /api/conversations`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| title | string | 否 | 会话标题，默认"新对话" |
| collection_name | string | 否 | 关联知识库，默认 default |

**请求示例：**

```json
{
  "title": "RAG 技术问答",
  "collection_name": "default"
}
```

**响应示例：**

```json
{
  "id": "conv_abc123",
  "title": "RAG 技术问答",
  "collection_name": "default",
  "created_at": "2026-07-01T12:00:00Z",
  "updated_at": "2026-07-01T12:00:00Z"
}
```

---

### 6.2 会话列表

获取所有会话列表，按更新时间倒序排列。

**接口地址：** `GET /api/conversations`

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| limit | int | 否 | 返回数量，默认 50 |
| offset | int | 否 | 偏移量，默认 0 |

**响应示例：**

```json
{
  "conversations": [
    {
      "id": "conv_abc123",
      "title": "RAG 技术问答",
      "collection_name": "default",
      "message_count": 10,
      "created_at": "2026-07-01T12:00:00Z",
      "updated_at": "2026-07-01T12:30:00Z"
    }
  ],
  "total": 1
}
```

---

### 6.3 会话详情

获取单个会话的详细信息，包括所有消息。

**接口地址：** `GET /api/conversations/{conversation_id}`

**路径参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| conversation_id | string | 会话 ID |

**响应示例：**

```json
{
  "id": "conv_abc123",
  "title": "RAG 技术问答",
  "collection_name": "default",
  "created_at": "2026-07-01T12:00:00Z",
  "updated_at": "2026-07-01T12:30:00Z",
  "messages": [
    {
      "id": "msg_1",
      "role": "user",
      "content": "什么是 RAG？",
      "created_at": "2026-07-01T12:00:00Z"
    },
    {
      "id": "msg_2",
      "role": "assistant",
      "content": "RAG 是检索增强生成技术...",
      "sources": [
        {
          "path": "/path/to/doc.md",
          "snippet": "..."
        }
      ],
      "created_at": "2026-07-01T12:00:05Z"
    }
  ]
}
```

---

### 6.4 删除会话

删除一个会话及其所有消息。

**接口地址：** `DELETE /api/conversations/{conversation_id}`

**响应示例：**

```json
{
  "success": true,
  "id": "conv_abc123",
  "message": "会话已删除"
}
```

---

### 6.5 追加消息（多轮问答）

向会话中追加消息并获取回答。这是多轮对话的核心接口。

**接口地址：** `POST /api/conversations/{conversation_id}/messages`

**路径参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| conversation_id | string | 会话 ID |

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| question | string | 是 | 用户问题 |
| top_k | int | 否 | 检索文档数量 |
| chat_model | string | 否 | 对话模型 |
| stream | bool | 否 | 是否流式输出，默认 false |

**请求示例：**

```json
{
  "question": "它的工作原理是什么？",
  "top_k": 10,
  "stream": false
}
```

**非流式响应示例：**

```json
{
  "message": {
    "id": "msg_3",
    "role": "assistant",
    "content": "RAG 的工作原理分为两个阶段...",
    "sources": [
      {
        "path": "/path/to/doc.md",
        "snippet": "...",
        "score": 0.88
      }
    ],
    "created_at": "2026-07-01T12:05:00Z"
  },
  "conversation_id": "conv_abc123"
}
```

**流式响应：**

与 `/api/ask/stream` 相同，使用 SSE 格式。

---

## 七、文档管理

### 7.1 文档列表

获取指定知识库下的所有文档列表。

**接口地址：** `GET /api/documents`

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| collection_name | string | 是 | 知识库名称 |

**响应示例：**

```json
{
  "collection_name": "default",
  "documents": [
    {
      "source": "/path/to/doc1.md",
      "chunk_count": 15,
      "first_added": "2026-07-01T10:00:00Z"
    },
    {
      "source": "/path/to/doc2.pdf",
      "chunk_count": 28,
      "first_added": "2026-07-01T11:00:00Z"
    }
  ],
  "total": 2
}
```

---

### 7.2 删除文档

从知识库中删除单个文档及其所有 chunk。

**接口地址：** `DELETE /api/documents`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| collection_name | string | 是 | 知识库名称 |
| source | string | 是 | 文档路径（source） |

**请求示例：**

```json
{
  "collection_name": "default",
  "source": "/path/to/doc1.md"
}
```

**响应示例：**

```json
{
  "success": true,
  "collection_name": "default",
  "source": "/path/to/doc1.md",
  "deleted_chunks": 15
}
```

---

## 八、评估接口

### 8.1 评估集列表

获取所有评估集。

**接口地址：** `GET /api/eval/sets`

**响应示例：**

```json
{
  "sets": [
    {
      "name": "rag-basic",
      "version": "1.0",
      "file": "rag-basic.json"
    }
  ]
}
```

---

### 8.2 运行评估

运行评估集，测试检索和回答质量。

**接口地址：** `POST /api/eval/run`

**请求参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| set_name | string | 是 | 评估集名称 |
| top_k | int | 否 | 检索数量，默认 10 |
| collection_name | string | 否 | 知识库名称，默认 default |

**响应示例：**

```json
{
  "set_name": "rag-basic",
  "total_cases": 20,
  "summary": {
    "hit_at_k_rate": 0.95,
    "mrr": 0.82,
    "point_pass_rate": 0.88
  },
  "details": [
    {
      "case_id": "case_1",
      "question": "什么是 RAG？",
      "retrieval_hit": true,
      "retrieval_rank": 1,
      "answer_pass": true,
      "hit_points": ["定义", "原理"],
      "error": null
    }
  ]
}
```

---

### 8.3 评估历史

获取评估运行历史。

**接口地址：** `GET /api/eval/runs`

**查询参数：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| set_name | string | 否 | 按评估集筛选 |

**响应示例：**

```json
{
  "runs": [
    {
      "run_id": "run_abc123",
      "set_name": "rag-basic",
      "collection_name": "default",
      "top_k": 10,
      "run_at": "2026-07-01T12:00:00Z",
      "total_cases": 20,
      "summary": {
        "hit_at_k_rate": 0.95,
        "mrr": 0.82,
        "point_pass_rate": 0.88
      }
    }
  ]
}
```

---

### 8.4 评估详情

获取单次评估运行的详细结果。

**接口地址：** `GET /api/eval/runs/{run_id}`

**响应示例：**

同 8.2 运行评估的响应格式，额外包含 `run_id`、`run_at`、`collection_name` 字段。

---

## 九、错误处理

### 9.1 错误响应格式

所有错误响应统一格式：

```json
{
  "detail": "错误描述信息"
}
```

### 9.2 常见错误码

| HTTP 状态码 | 说明 |
|-------------|------|
| 200 | 请求成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### 9.3 常见错误

| 错误 | 原因 | 解决方案 |
|------|------|----------|
| 知识库不存在 | collection_name 错误 | 检查知识库名称是否正确 |
| 文件格式不支持 | 上传了不支持的格式 | 使用支持的格式（txt/md/pdf/docx） |
| 文档路径不存在 | 目录接入时路径错误 | 检查路径是否正确且存在 |
| API Key 未配置 | 未设置 LLM API Key | 在 .env 中配置 API Key |
| 模型调用失败 | API 调用出错 | 检查 API Key 和网络连接 |

---

## 十、附录

### 10.1 数据模型

#### Conversation（会话）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 会话唯一标识 |
| title | string | 会话标题 |
| collection_name | string | 关联知识库 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

#### Message（消息）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 消息唯一标识 |
| conversation_id | string | 所属会话 ID |
| role | string | 角色：user / assistant |
| content | string | 消息内容 |
| sources | array | 参考来源（仅 assistant） |
| created_at | datetime | 创建时间 |

#### Source（参考来源）

| 字段 | 类型 | 说明 |
|------|------|------|
| path | string | 文档路径 |
| snippet | string | 相关片段 |
| score | float | 相似度分数 |

---

### 10.2 配置项

详见 `backend/.env.example` 文件。

---

### 10.3 版本历史

| 版本 | 日期 | 说明 |
|------|------|------|
| v1.0 | 2026-07-01 | 初始版本 |
