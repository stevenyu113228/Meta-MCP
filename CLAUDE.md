# Meta-MCP: MCP Tools Manager

## 專案概述

Meta-MCP 是一個「管理 MCP 工具的 MCP 工具」，解決 AI Agent 面對大量 MCP 工具時 context 過長的問題。透過智能檢索和統一代理機制，讓 AI 只需載入相關的工具，而非一次性載入所有工具定義。

## 核心問題

- AI Agent 面對數十個 MCP 工具時，每個工具的 name/description/schema 會佔用大量 context
- 大部分情況下，使用者的需求只會用到其中少數幾個工具
- 需要一個智能的工具選擇層 (Tool Selection Layer)

## 解決方案

建立一個 Meta-MCP Server，作為所有 MCP 工具的統一入口：

1. **工具檢索** - 使用 LangChain + Vector Store 做語義搜尋
2. **統一代理** - 所有工具執行都透過 Meta-MCP 路由
3. **Web 管理介面** - 人工安裝/管理 MCP servers 和查看 logs

## 系統架構

```
┌─────────────────────────────────────────────────────────────┐
│                         使用者/AI                            │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                    Meta-MCP Server                           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  MCP Server Interface (對外暴露的 MCP Tools)          │  │
│  │  • search_tools(query) → filtered tool list          │  │
│  │  • get_tool_details(tool_ids) → full schemas         │  │
│  │  • execute_tool(tool_id, params) → execution result  │  │
│  │  • list_categories() → tool categories               │  │
│  │  • get_favorites() → favorite tools                  │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Internal Components                                  │  │
│  │  ┌─────────────────────────────────────────────┐     │  │
│  │  │ MCP Client Manager                          │     │  │
│  │  │ - 管理多個下游 MCP server 連接              │     │  │
│  │  │ - 動態載入/卸載 MCP servers                 │     │  │
│  │  └─────────────────────────────────────────────┘     │  │
│  │  ┌─────────────────────────────────────────────┐     │  │
│  │  │ Tool Registry                                │     │  │
│  │  │ - 儲存所有工具的 metadata                   │     │  │
│  │  │ - 工具分類和標籤                            │     │  │
│  │  │ - 常用工具標記                              │     │  │
│  │  └─────────────────────────────────────────────┘     │  │
│  │  ┌─────────────────────────────────────────────┐     │  │
│  │  │ LangChain Vector Store                       │     │  │
│  │  │ - Tool descriptions embeddings              │     │  │
│  │  │ - 語義搜尋和相似度匹配                      │     │  │
│  │  └─────────────────────────────────────────────┘     │  │
│  │  ┌─────────────────────────────────────────────┐     │  │
│  │  │ Execution Router                             │     │  │
│  │  │ - 路由請求到正確的 MCP server               │     │  │
│  │  │ - 參數轉換和驗證                            │     │  │
│  │  └─────────────────────────────────────────────┘     │  │
│  │  ┌─────────────────────────────────────────────┐     │  │
│  │  │ Logging System                               │     │  │
│  │  │ - 結構化日誌記錄                            │     │  │
│  │  │ - 工具執行追蹤                              │     │  │
│  │  └─────────────────────────────────────────────┘     │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Connected MCP Servers (下游)                    │
│  • filesystem-mcp (檔案操作)                                │
│  • database-mcp (資料庫查詢)                                │
│  • web-search-mcp (網路搜尋)                                │
│  • custom-mcp-1, custom-mcp-2, ...                          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   Web Management Interface                   │
│  • MCP Server 安裝/移除/啟用/停用                           │
│  • 工具瀏覽器 (查看所有可用工具)                            │
│  • 即時 Log 查看                                             │
│  • 執行歷史追蹤                                             │
│  • 系統健康監控                                             │
└─────────────────────────────────────────────────────────────┘
```

## 核心功能

### 1. MCP Tools (對外暴露)

#### `search_tools(query: string, limit?: number)`
- 使用 LangChain embedding 做語義搜尋
- 回傳最相關的工具清單（精簡版，不含完整 schema）
- 支援關鍵字和自然語言查詢

#### `get_tool_details(tool_ids: string[])`
- 取得指定工具的完整 schema
- 用於 AI 選定工具後載入完整定義

#### `execute_tool(tool_id: string, parameters: object)`
- 統一的工具執行入口
- 自動路由到對應的下游 MCP server
- 記錄執行日誌

#### `list_categories()`
- 列出所有工具分類
- 用於結構化瀏覽

#### `get_favorites()`
- 取得標記為常用的工具
- 可優先載入這些工具

### 2. Internal Components

#### MCP Client Manager
- 使用 MCP Python SDK 作為 client 連接下游 servers
- 支援多個 MCP server 同時連接
- 動態管理連接生命週期
- 健康檢查和自動重連

#### Tool Registry
```python
{
  "tool_id": "filesystem_read_file",
  "mcp_server": "filesystem-mcp",
  "name": "read_file",
  "description": "讀取檔案內容",
  "category": "filesystem",
  "tags": ["file", "io", "read"],
  "is_favorite": false,
  "usage_count": 42,
  "schema": {...}  # 完整的 tool schema
}
```

#### LangChain Integration
- 使用 `langchain-chroma` 或 `langchain-faiss` 作為 vector store
- Tool descriptions 轉換為 embeddings
- 支援語義相似度搜尋

#### Execution Router
- 根據 tool_id 找到對應的 MCP server
- 驗證參數格式
- 呼叫下游 MCP tool
- 錯誤處理和回傳

#### Logging System
- 結構化日誌 (JSON format)
- 記錄每次工具執行
- 支援 log level filtering
- 可查詢歷史記錄

### 3. Web Management Interface

#### 技術棧
- **Backend**: FastAPI (提供 REST API)
- **Frontend**: React + TypeScript (或 Vue 3)
- **UI Library**: shadcn/ui 或 Ant Design
- **Real-time**: WebSocket (用於即時 logs)

#### 功能頁面

##### MCP Server 管理
- 列表顯示所有已安裝的 MCP servers
- 狀態顯示（運行中/已停止/錯誤）
- 新增 MCP server（填寫 connection config）
- 啟用/停用/刪除 MCP server
- 測試連接

##### Tool 瀏覽器
- 樹狀結構顯示所有工具（依 MCP server 或 category 分組）
- 搜尋工具（關鍵字 + 語義搜尋）
- 查看工具詳細資訊（schema, description）
- 標記常用工具
- 查看使用統計

##### Log Viewer
- 即時日誌串流（WebSocket）
- 歷史日誌查詢
- 過濾功能（時間、MCP server、tool、log level）
- 執行追蹤（trace ID）
- 錯誤高亮

##### Dashboard
- 系統概覽（已安裝 MCP 數量、總工具數）
- 最常用工具 top 10
- 最近執行記錄
- 系統健康狀態

##### Settings (設定頁面)
- **OpenAI API 設定**
  - API Endpoint (預設: https://api.openai.com/v1)
  - API Key (安全輸入框，加密儲存)
  - Model 選擇 (text-embedding-3-small, text-embedding-3-large, etc.)
- **Vector Store 設定**
- **系統設定** (log level, retention days, etc.)

## 開發計劃

**開發順序決策**：
1. Phase 1 (基礎架構) → 先建立核心功能，確保系統可運行
2. Phase 3 (Web UI - Settings 頁面) → 優先開發設定頁面，讓使用者可以配置 OpenAI API
3. Phase 2 (Tool Retrieval) → 在有 API 設定後，整合 LangChain 和 Vector Store
4. Phase 3 (Web UI - 其他頁面) → 完成其他管理介面
5. Phase 4 (生產優化) → 最後優化和完善

### Phase 1: 基礎架構與專案初始化 (Week 1)

#### 1.0 使用 uv 初始化專案
```bash
# 使用 uv 建立專案
uv init meta-mcp
cd meta-mcp

# 使用 uv 新增依賴
uv add fastapi uvicorn sqlalchemy mcp
uv add --dev pytest black ruff

# 建立虛擬環境（uv 會自動管理）
```

#### 1.1 建立專案結構
```
meta-mcp/
├── src/
│   ├── mcp_server/          # Meta-MCP Server 實作
│   │   ├── __init__.py
│   │   ├── server.py        # MCP server 主程式
│   │   ├── tools.py         # MCP tools 定義
│   │   └── config.py        # 設定管理
│   ├── core/                # 核心元件
│   │   ├── client_manager.py   # MCP Client Manager
│   │   ├── tool_registry.py    # Tool Registry
│   │   ├── execution_router.py # Execution Router
│   │   └── logger.py           # Logging System
│   ├── storage/             # 資料儲存
│   │   ├── database.py      # SQLite/PostgreSQL
│   │   └── models.py        # Data models
│   ├── api/                 # FastAPI REST API
│   │   ├── __init__.py
│   │   ├── main.py          # API entry point
│   │   └── routes/          # API routes
│   │       ├── settings.py  # Settings API
│   │       ├── mcp_servers.py
│   │       ├── tools.py
│   │       └── logs.py
│   └── utils/
│       └── helpers.py
├── web/                     # React Frontend
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Settings.tsx      # 優先開發
│   │   │   ├── MCPServers.tsx
│   │   │   ├── Tools.tsx
│   │   │   └── Logs.tsx
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── tests/
├── config/
│   ├── mcp_servers.yaml     # MCP servers 設定檔
│   └── settings.yaml        # 系統設定
├── data/                    # Runtime data (git ignored)
│   ├── meta_mcp.db
│   └── vectorstore/
├── docker/
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── docker-compose.yml
├── pyproject.toml           # uv 專案配置
├── uv.lock
└── README.md
```

#### 1.2 實作 MCP Client Manager
- 使用 `mcp` Python package 建立 client
- 實作連接單一 MCP server
- 載入工具列表
- 測試執行工具

#### 1.3 實作 Tool Registry
- 設計資料結構（SQLite）
- 實作 CRUD 操作
- 工具索引和查詢

#### 1.4 建立 Meta-MCP Server
- 使用 MCP Python SDK 建立 server
- 實作基本的 `list_tools()` 和 `execute_tool()`
- 簡單的工具查詢（關鍵字匹配）

**交付成果**:
- 可運行的 Meta-MCP server
- 能連接至少一個下游 MCP server
- 基本的工具列表和執行功能

### Phase 2: Tool Retrieval (Week 3-4)

#### 2.1 整合 LangChain
```bash
pip install langchain langchain-openai langchain-chroma
```

#### 2.2 建立 Vector Store
- 選擇 embedding model（OpenAI 或開源模型）
- 將 tool descriptions 轉為 embeddings
- 建立 Chroma/FAISS vector store
- 實作增量更新（新增工具時更新 embeddings）

#### 2.3 實作 search_tools()
- 語義搜尋實作
- 相似度排序
- 結果過濾和限制
- 混合搜尋（關鍵字 + 語義）

#### 2.4 優化 Retrieval
- 測試不同 embedding models
- 調整 similarity threshold
- 快取熱門查詢

**交付成果**:
- 智能工具搜尋功能
- 語義匹配準確率 > 80%
- 查詢回應時間 < 500ms

### Phase 3: Web 管理介面 (Week 5-7)

#### 3.1 Backend API (FastAPI)
```python
# API 端點設計
GET    /api/mcp-servers           # 列出所有 MCP servers
POST   /api/mcp-servers           # 新增 MCP server
GET    /api/mcp-servers/{id}      # 取得單一 server 資訊
PUT    /api/mcp-servers/{id}      # 更新 server 設定
DELETE /api/mcp-servers/{id}      # 刪除 server
POST   /api/mcp-servers/{id}/test # 測試連接

GET    /api/tools                 # 列出所有工具
GET    /api/tools/search?q=...    # 搜尋工具
GET    /api/tools/{id}            # 工具詳情
POST   /api/tools/{id}/favorite   # 標記常用

GET    /api/logs                  # 查詢日誌
WS     /api/logs/stream           # 即時日誌串流

GET    /api/dashboard/stats       # Dashboard 統計資料
```

#### 3.2 Frontend 開發
- 初始化 React/Vue 專案
- 設計 UI/UX（參考 Vercel/Railway dashboard）
- 實作各功能頁面
- WebSocket 整合（即時 logs）

#### 3.3 MCP 安裝流程
- UI 表單收集 MCP server 資訊
  - Server name
  - Command (執行指令)
  - Args
  - Env variables
- 驗證設定
- 啟動連接
- 載入工具並建立 embeddings

**交付成果**:
- 完整的 Web 管理介面
- 可視化管理所有 MCP servers
- 即時 log 查看功能

### Phase 4: 生產優化 (Week 8-9)

#### 4.1 錯誤處理
- 下游 MCP server 斷線處理
- 工具執行失敗重試機制
- 友善的錯誤訊息

#### 4.2 效能優化
- Tool registry 快取
- Embedding 快取
- 連接池管理
- 非同步執行

#### 4.3 監控與健康檢查
- MCP server 心跳檢測
- 執行時間監控
- 錯誤率追蹤
- Prometheus metrics (選配)

#### 4.4 文件與測試
- API 文件（OpenAPI/Swagger）
- 使用手冊
- 單元測試覆蓋率 > 70%
- 整合測試

**交付成果**:
- 生產就緒的系統
- 完整的文件
- 測試覆蓋

## 技術選型

### Backend
- **Language**: Python 3.11+
- **Package Manager**: uv (用於依賴管理和虛擬環境)
- **MCP SDK**: `mcp` (官方 Python SDK)
- **Web Framework**: FastAPI
- **Vector Store**: Chroma (開發) / Qdrant (生產)
- **Embedding**: OpenAI API (`text-embedding-3-small`)
- **Database**: SQLite (開發) / PostgreSQL (生產)
- **ORM**: SQLAlchemy
- **Async**: asyncio

### Frontend
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **UI Library**: shadcn/ui
- **State**: Zustand
- **HTTP Client**: axios
- **WebSocket**: native WebSocket API

### DevOps
- **Container**: Docker + Docker Compose
- **Process Manager**: systemd 或 PM2
- **Logging**: structlog (Python)

## 資料模型

### MCP Server
```python
class MCPServer:
    id: str
    name: str
    command: str
    args: List[str]
    env: Dict[str, str]
    status: Literal["running", "stopped", "error"]
    is_enabled: bool
    created_at: datetime
    updated_at: datetime
    last_health_check: datetime
```

### Tool
```python
class Tool:
    id: str  # {mcp_server_id}_{tool_name}
    mcp_server_id: str
    name: str
    description: str
    category: str
    tags: List[str]
    schema: Dict  # JSON schema
    is_favorite: bool
    usage_count: int
    last_used_at: datetime
    embedding: List[float]  # 儲存在 vector store
```

### ExecutionLog
```python
class ExecutionLog:
    id: str
    tool_id: str
    mcp_server_id: str
    parameters: Dict
    result: Dict
    status: Literal["success", "error"]
    error_message: Optional[str]
    execution_time_ms: int
    created_at: datetime
```

## 配置文件範例

### `config/mcp_servers.yaml`
```yaml
mcp_servers:
  - name: filesystem-mcp
    command: npx
    args:
      - -y
      - @modelcontextprotocol/server-filesystem
      - /Users/steven/projects
    env: {}
    enabled: true

  - name: brave-search
    command: npx
    args:
      - -y
      - @modelcontextprotocol/server-brave-search
    env:
      BRAVE_API_KEY: ${BRAVE_API_KEY}
    enabled: true
```

### `config/settings.yaml`
```yaml
meta_mcp:
  host: 0.0.0.0
  port: 8000

embedding:
  provider: openai  # 固定使用 OpenAI
  api_endpoint: https://api.openai.com/v1  # 可由 Web UI 設定
  api_key: ${OPENAI_API_KEY}  # 可由 Web UI 設定
  model: text-embedding-3-small  # 可由 Web UI 設定
  dimension: 1536

vector_store:
  type: chroma  # chroma / qdrant
  persist_directory: ./data/vectorstore

database:
  url: sqlite:///./data/meta_mcp.db

logging:
  level: INFO
  format: json
  retention_days: 30

web_ui:
  enabled: true
  port: 3000
```

## 使用流程範例

### AI Agent 使用 Meta-MCP

```python
# 1. AI 收到使用者請求："幫我讀取 /path/to/file.txt"

# 2. AI 呼叫 Meta-MCP
response = meta_mcp.search_tools(query="read file content")
# 回傳: [
#   {"id": "filesystem_read_file", "name": "read_file", "description": "讀取檔案內容"},
#   {"id": "filesystem_list_directory", "name": "list_directory", "description": "列出目錄內容"}
# ]

# 3. AI 選擇相關工具並取得完整定義
tool_details = meta_mcp.get_tool_details(["filesystem_read_file"])
# 回傳完整 schema

# 4. AI 執行工具
result = meta_mcp.execute_tool(
    tool_id="filesystem_read_file",
    parameters={"path": "/path/to/file.txt"}
)
# Meta-MCP 自動路由到 filesystem-mcp 並執行
```

### 管理員使用 Web 介面

1. 開啟 `http://localhost:3000`
2. 點擊「新增 MCP Server」
3. 填寫表單：
   - Name: my-custom-mcp
   - Command: python
   - Args: ["-m", "my_mcp_server"]
   - Environment: {"API_KEY": "xxx"}
4. 點擊「測試連接」→ 成功
5. 點擊「安裝」
6. 系統自動：
   - 啟動 MCP client 連接
   - 載入工具列表
   - 生成 embeddings
   - 更新 Tool Registry
7. 在 Tool Browser 中查看新工具

## 安全考量

1. **MCP Server 隔離**: 每個 MCP server 在獨立 process 執行
2. **參數驗證**: 執行前驗證所有參數
3. **權限控制**: Web 介面加入認證機制（Phase 4）
4. **日誌稽核**: 記錄所有敏感操作
5. **Secrets 管理**: 環境變數加密儲存

## 未來擴展

- [ ] 多租戶支援
- [ ] 工具使用配額限制
- [ ] 自動工具推薦（根據使用歷史）
- [ ] 工具版本管理
- [ ] A/B testing 不同 retrieval 策略
- [ ] GraphQL API
- [ ] 工具執行沙箱化

## 參考資源

- [Model Context Protocol Specification](https://modelcontextprotocol.io/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [LangChain Tool Retrieval](https://python.langchain.com/docs/how_to/tools_retrieval)
- [FastAPI Best Practices](https://fastapi.tiangolo.com/tutorial/)

## Docker 部署

### Dockerfile.backend
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安裝 uv
RUN pip install uv

# 複製專案文件
COPY pyproject.toml uv.lock ./
COPY src ./src
COPY config ./config

# 使用 uv 安裝依賴
RUN uv sync --frozen

# 建立 data 目錄
RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Dockerfile.frontend
```dockerfile
FROM node:20-alpine as builder

WORKDIR /app

COPY web/package*.json ./
RUN npm ci

COPY web/ ./
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 3000
```

### docker-compose.yml
```yaml
version: '3.8'

services:
  backend:
    build:
      context: .
      dockerfile: docker/Dockerfile.backend
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
      - ./config:/app/config
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    restart: unless-stopped

  frontend:
    build:
      context: .
      dockerfile: docker/Dockerfile.frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  data:
```

### 使用方式
```bash
# 啟動服務
docker-compose up -d

# 查看 logs
docker-compose logs -f

# 停止服務
docker-compose down
```

## 里程碑

- **Week 1**: Phase 1 完成 - 基礎架構與 Settings API/UI
- **Week 2**: Phase 2 完成 - 智能工具檢索功能（需要先設定 OpenAI API）
- **Week 3**: Phase 3.1 完成 - MCP Server 管理介面
- **Week 4**: Phase 3.2 完成 - Tool 瀏覽器和 Log Viewer
- **Week 5**: Phase 4 完成 - 生產優化與 Docker 化

---

## 開發規範與要求

### 測試要求
每個功能模組都必須編寫對應的測試案例，確保功能完整可用：

1. **單元測試覆蓋率**: 目標 > 70%
2. **測試框架**: pytest + pytest-asyncio
3. **測試檔案命名**: `test_*.py`
4. **測試類型**:
   - 單元測試：測試個別函數和類別
   - 整合測試：測試元件之間的互動
   - E2E 測試：測試完整的使用流程

#### 必須測試的核心模組
- `src/core/client_manager.py` → `tests/test_client_manager.py`
- `src/core/tool_registry.py` → `tests/test_tool_registry.py`
- `src/core/execution_router.py` → `tests/test_execution_router.py`
- `src/core/embeddings.py` → `tests/test_embeddings.py`
- `src/mcp_server/tools.py` → `tests/test_mcp_tools.py`
- `src/api/routes/*.py` → `tests/test_api_*.py`

#### 測試範例
```python
# tests/test_tool_registry.py
import pytest
from src.core.tool_registry import ToolRegistry
from src.storage.database import Database

@pytest.fixture
async def db():
    """建立測試用資料庫"""
    db = Database("sqlite+aiosqlite:///:memory:")
    await db.init_db()
    return db

@pytest.fixture
async def tool_registry(db):
    return ToolRegistry(db)

@pytest.mark.asyncio
async def test_register_tools(tool_registry):
    """測試註冊工具"""
    tools = [
        {
            "name": "read_file",
            "description": "讀取檔案內容",
            "schema": {...}
        }
    ]
    await tool_registry.register_tools("test-server", tools)

    # 驗證工具已註冊
    result = await tool_registry.get_tool("test-server_read_file")
    assert result is not None
    assert result.name == "read_file"
```

### Git 版本控制要求

1. **提交頻率**: 每完成一個功能模組就提交
2. **提交訊息格式**:
   ```
   <type>(<scope>): <subject>

   <body>
   ```
   - type: feat, fix, docs, test, refactor, chore
   - scope: 模組名稱
   - subject: 簡短描述
   - body: 詳細說明（選填）

3. **提交範例**:
   ```
   feat(storage): implement SQLAlchemy models

   - Add MCPServer, Tool, ExecutionLog, Settings models
   - Implement database initialization
   - Add async session management
   ```

4. **分支策略**:
   - `main`: 穩定版本
   - `develop`: 開發分支（當前工作分支）
   - `feature/*`: 功能分支（選用）

5. **重要里程碑標記**: 使用 git tag
   - `v0.1.0-phase1`: Phase 1 完成
   - `v0.2.0-phase2`: Phase 2 完成
   - 以此類推

### 開發流程

1. **開發前**: 確認當前 TODO 清單
2. **開發中**:
   - 實作功能
   - 撰寫測試
   - 執行測試確保通過
   - 更新 TODO 清單
3. **開發後**:
   - Git commit
   - 更新 CLAUDE.md（如有重大變更）
   - 標記 TODO 為完成

### 自動化測試指令

```bash
# 執行所有測試
uv run pytest

# 執行特定測試檔案
uv run pytest tests/test_tool_registry.py

# 執行測試並顯示覆蓋率
uv run pytest --cov=src --cov-report=html

# 執行測試並顯示詳細輸出
uv run pytest -v

# 只執行標記為 asyncio 的測試
uv run pytest -m asyncio
```

### 程式碼品質檢查

```bash
# 格式化程式碼
uv run black src tests

# Linting
uv run ruff check src tests

# Type checking
uv run mypy src
```

---

**Current Status**: ✅ Planning Complete, Ready for Development
**Next Action**: 開始 Phase 1 開發 - 初始化專案與 git 設定
