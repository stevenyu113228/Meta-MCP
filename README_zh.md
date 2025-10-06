# Meta-MCP: MCP 工具管理器

一個強大的 **Model Context Protocol (MCP) 伺服器**，管理並提供對多個 MCP 工具的智能訪問，解決 AI 代理面對數十個工具定義時的上下文溢出問題。

## 🎯 問題陳述

使用 MCP 的 AI 代理在處理大量工具時面臨挑戰：
- 每個工具的名稱/描述/架構都會消耗寶貴的上下文空間
- 大多數查詢只需要少數幾個特定工具
- 預先載入所有工具效率低下

## 💡 解決方案

Meta-MCP 作為智能的**工具選擇層**：

1. **智能檢索**: 使用 LangChain + 向量存儲進行語義搜索
2. **統一代理**: 所有工具執行都通過 Meta-MCP 路由
3. **Web 管理**: 易用的 GUI 管理 MCP 伺服器和查看日誌

## ✨ 功能特性

### 核心功能
- 🔍 **語義工具搜索**: 使用自然語言查詢尋找工具
- 🤖 **LLM 查詢優化**: 使用 GPT-5 進行智能查詢優化的兩階段搜索
- 🔗 **多伺服器管理**: 同時連接到多個 MCP 伺服器
- 📊 **使用追蹤**: 監控工具使用統計和收藏
- 🔒 **安全配置**: API 密鑰的加密存儲
- 📝 **執行日誌**: 所有工具執行的完整審計追蹤
- ⚡ **快速 API**: 所有操作的 RESTful API
- 🌐 **Web 管理介面**: 基於 React 的 UI，便於配置和監控

### Meta-MCP 暴露的工具
Meta-MCP 向 AI 代理暴露這些工具：
- `search_tools`: 語義/關鍵字搜索工具
- `get_tool_details`: 獲取所選工具的完整架構
- `execute_tool`: 在下游伺服器上執行工具
- `list_categories`: 按類別瀏覽工具
- `get_favorites`: 訪問常用工具

## 🏗️ 架構

```
AI Agent (AI 代理)
   ↓
Meta-MCP Server (MCP 工具介面)
   ↓
Query Optimizer (查詢優化器 GPT-5) → Embedding Service (嵌入服務) → Tool Registry (工具註冊表)
   ↓
MCP Client Manager (MCP 客戶端管理器)
   ↓
Multiple Downstream MCP Servers (多個下游 MCP 伺服器：檔案系統、資料庫、網頁搜索等)
```

**兩階段搜索架構**：
1. **階段 1**: 用戶查詢 → LLM (GPT-5) 提取簡潔關鍵字
2. **階段 2**: 關鍵字 → 通過嵌入進行語義搜索 → 相關工具

詳細文檔請參閱 [SEARCH_ARCHITECTURE.md](SEARCH_ARCHITECTURE.md)。

## 🚀 快速開始

### 前置要求
- Python 3.13+
- [uv](https://github.com/astral-sh/uv) 套件管理器
- Node.js 20+ (用於下游 MCP 伺服器)

### 安裝

```bash
# 克隆儲存庫
git clone <repository-url>
cd Meta-MCP

# 使用 uv 安裝依賴
uv sync

# 初始化資料庫
uv run python -c "from src.storage.database import Database; import asyncio; asyncio.run(Database('sqlite+aiosqlite:///./data/meta_mcp.db').init_db())"
```

### 配置

1. **配置 OpenAI API**（用於語義搜索）：

創建 `.env.local` 檔案：
```bash
OPENAI_API_ENDPOINT=https://api.openai.com/v1
OPENAI_API_KEY=your-api-key-here
OPENAI_MODEL=text-embedding-3-small
```

或通過 Web UI 配置（推薦）。

2. **設置加密密鑰**（用於安全存儲）：

```bash
export META_MCP_ENCRYPTION_KEY=$(uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
```

### 運行伺服器

**選項 1: 快速啟動腳本**（推薦 - 同時運行後端和前端）
```bash
./scripts/start.sh
```
- 後端 API: http://localhost:8000
- 前端 UI: http://localhost:5173
- API 文檔: http://localhost:8000/docs

**選項 2: 僅 FastAPI Web 伺服器**（用於 Web UI 和 REST API）
```bash
uv run uvicorn src.api.main:app --reload --port 8000
```

**選項 3: 僅 MCP 伺服器**（用於 AI 代理）
```bash
uv run python src/mcp_server/server.py
```

**選項 4: 使用 Claude Code**
```bash
./scripts/start-mcp-server.sh
```
請參閱 [CLAUDE_CODE_SETUP.md](CLAUDE_CODE_SETUP.md) 獲取整合指南。

## 📖 使用方式

### 1. 通過 API 添加 MCP 伺服器

```bash
curl -X POST http://localhost:8000/api/mcp-servers \
  -H "Content-Type: application/json" \
  -d '{
    "name": "filesystem-mcp",
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
    "env": {}
  }'
```

### 2. 啟動 MCP 伺服器

```bash
curl -X POST http://localhost:8000/api/mcp-servers/{server_id}/start
```

### 3. 搜索工具

```bash
curl "http://localhost:8000/api/tools/search?q=read+file&use_semantic=true"
```

### 4. 執行工具

```bash
curl -X POST http://localhost:8000/api/tools/execute \
  -H "Content-Type: application/json" \
  -d '{
    "tool_id": "filesystem_read_file",
    "parameters": {"path": "/tmp/test.txt"}
  }'
```

### 與 AI 代理一起使用

配置 Claude 或其他兼容 MCP 的 AI 連接到 Meta-MCP：

```json
{
  "mcpServers": {
    "meta-mcp": {
      "command": "uv",
      "args": ["run", "python", "src/mcp_server/server.py"],
      "cwd": "/path/to/Meta-MCP"
    }
  }
}
```

## 🧪 測試

```bash
# 運行所有測試
PYTHONPATH=/path/to/Meta-MCP uv run pytest tests/ -v

# 運行特定測試文件
PYTHONPATH=/path/to/Meta-MCP uv run pytest tests/test_tool_registry.py -v

# 運行並生成覆蓋率報告
PYTHONPATH=/path/to/Meta-MCP uv run pytest --cov=src --cov-report=html
```

當前測試覆蓋率：**34 個測試通過** ✅

## 📁 專案結構

```
Meta-MCP/
├── src/
│   ├── api/                 # FastAPI REST API
│   │   ├── main.py         # API 入口點
│   │   └── routes/         # API 路由處理器
│   ├── core/               # 核心業務邏輯
│   │   ├── client_manager.py    # MCP 客戶端連接
│   │   ├── tool_registry.py     # 工具存儲和搜索
│   │   ├── execution_router.py  # 工具執行路由
│   │   ├── embeddings.py        # 語義搜索
│   │   ├── query_optimizer.py   # LLM 查詢優化
│   │   └── logger.py            # 結構化日誌
│   ├── mcp_server/         # Meta-MCP 伺服器
│   │   ├── server.py       # MCP 伺服器入口點
│   │   ├── tools.py        # 工具定義
│   │   └── config.py       # 配置管理
│   ├── storage/            # 數據持久化
│   │   ├── database.py     # 資料庫管理
│   │   └── models.py       # SQLAlchemy 模型
│   └── utils/              # 工具類
│       └── crypto.py       # 加密工具
├── web/                    # React 前端
│   ├── src/
│   │   ├── components/     # React 組件
│   │   └── pages/          # 頁面組件
│   └── package.json
├── scripts/                # 實用腳本
│   ├── start.sh           # 啟動後端和前端
│   └── start-mcp-server.sh # 為 Claude Code 啟動 MCP 伺服器
├── tests/                  # 測試套件
├── data/                   # 運行時數據（git 忽略）
├── config/                 # 配置文件
└── docker/                 # Docker 配置
```

## 🔧 API 端點

### 設置
- `GET /api/settings/openai` - 獲取 OpenAI 設置
- `PUT /api/settings/openai` - 更新 OpenAI 設置
- `POST /api/settings/openai/test` - 測試 OpenAI 連接

### MCP 伺服器
- `GET /api/mcp-servers` - 列出所有 MCP 伺服器
- `POST /api/mcp-servers` - 創建新的 MCP 伺服器
- `GET /api/mcp-servers/{id}` - 獲取伺服器詳情
- `DELETE /api/mcp-servers/{id}` - 刪除伺服器
- `POST /api/mcp-servers/{id}/start` - 啟動/連接伺服器
- `POST /api/mcp-servers/{id}/stop` - 停止/斷開伺服器
- `POST /api/mcp-servers/{id}/test` - 測試伺服器連接

### 工具
- `GET /api/tools` - 列出所有工具
- `GET /api/tools/search` - 搜索工具（語義/關鍵字）
- `GET /api/tools/{id}` - 獲取工具詳情
- `POST /api/tools/{id}/favorite` - 切換收藏狀態
- `GET /api/tools/categories/list` - 列出類別
- `GET /api/tools/favorites/list` - 列出收藏的工具

## 🛠️ 開發

### 代碼質量

```bash
# 格式化代碼
uv run black src tests

# 檢查代碼
uv run ruff check src tests

# 類型檢查
uv run mypy src
```

### Git 工作流程

```bash
# 使用約定式提交格式提交
git commit -m "feat(component): description"
# 類型：feat, fix, docs, test, refactor, chore
```

## 🐳 Docker 部署

```bash
# 使用 Docker Compose 構建並運行
docker-compose up -d

# 查看日誌
docker-compose logs -f

# 停止服務
docker-compose down
```

## 🔒 安全性

- 使用 Fernet（對稱加密）加密 API 密鑰
- 使用環境變量存儲敏感數據
- MCP 伺服器在隔離的進程中運行
- 所有 API 端點的輸入驗證

## 📝 授權

MIT License - 詳見 LICENSE 文件

## 🤝 貢獻

歡迎貢獻！請閱讀 CONTRIBUTING.md 獲取指南。

## 📚 文檔

- [QUICKSTART.md](QUICKSTART.md) - 快速入門指南
- [CLAUDE_CODE_SETUP.md](CLAUDE_CODE_SETUP.md) - Claude Code 整合
- [SEARCH_ARCHITECTURE.md](SEARCH_ARCHITECTURE.md) - 兩階段 LLM 搜索架構
- [WEB_UI_GUIDE.md](WEB_UI_GUIDE.md) - Web UI 用戶指南
- [DEVELOPMENT_SUMMARY.md](DEVELOPMENT_SUMMARY.md) - 開發進度

## 📚 外部資源

- [Model Context Protocol 規範](https://modelcontextprotocol.io/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [LangChain 文檔](https://python.langchain.com/)
- [FastAPI 文檔](https://fastapi.tiangolo.com/)

## 🙏 致謝

使用以下技術構建：
- [FastAPI](https://fastapi.tiangolo.com/) - 現代 web 框架
- [LangChain](https://python.langchain.com/) - AI 應用程序框架
- [Chroma](https://www.trychroma.com/) - 向量資料庫
- [SQLAlchemy](https://www.sqlalchemy.org/) - 資料庫 ORM
- [uv](https://github.com/astral-sh/uv) - 快速 Python 套件管理器

---

**狀態**: 🚀 生產就緒
**版本**: 1.0.0
**最後更新**: 2025-10-06
