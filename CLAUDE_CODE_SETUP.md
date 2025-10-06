# 如何在 Claude Code 中使用 Meta-MCP

## 方法一：使用 Claude Code 配置文件

### 1. 找到 Claude Code 的配置目錄

Claude Code 的 MCP 配置文件位於：
- **Linux/Mac**: `~/.config/claude-code/mcp.json`
- **Windows**: `%APPDATA%\claude-code\mcp.json`

### 2. 編輯 `mcp.json` 文件

在配置文件中添加 Meta-MCP server：

```json
{
  "mcpServers": {
    "meta-mcp": {
      "command": "/home/kali/Meta-MCP/scripts/start-mcp-server.sh"
    }
  }
}
```

或者，如果配置文件已經有其他 MCP servers，添加到現有配置中：

```json
{
  "mcpServers": {
    "existing-server": {
      "command": "existing-command"
    },
    "meta-mcp": {
      "command": "/home/kali/Meta-MCP/scripts/start-mcp-server.sh"
    }
  }
}
```

### 3. 重啟 Claude Code

關閉並重新啟動 Claude Code，讓配置生效。

### 4. 驗證連接

在 Claude Code 中，你應該可以看到 Meta-MCP 提供的工具：
- `search_tools` - 搜尋可用的工具
- `get_tool_details` - 取得工具詳細資訊
- `execute_tool` - 執行工具
- `list_categories` - 列出工具分類
- `get_favorites` - 取得常用工具

## 方法二：使用 Claude Desktop

如果你使用的是 Claude Desktop 而不是 Claude Code：

### 1. 找到 Claude Desktop 的配置文件

- **Linux/Mac**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

### 2. 編輯配置文件

```json
{
  "mcpServers": {
    "meta-mcp": {
      "command": "/home/kali/Meta-MCP/scripts/start-mcp-server.sh"
    }
  }
}
```

### 3. 重啟 Claude Desktop

## 使用範例

### 搜尋工具
```
請幫我搜尋與檔案操作相關的工具
```

Claude 會使用 `search_tools` 來搜尋相關工具。

### 執行工具
```
請使用 read_file 工具讀取 /path/to/file.txt
```

Claude 會：
1. 使用 `search_tools` 找到 `read_file` 工具
2. 使用 `get_tool_details` 取得完整定義
3. 使用 `execute_tool` 執行工具

## 前置需求

### 1. 確保 Python 依賴已安裝

```bash
cd /home/kali/Meta-MCP
pip install -r requirements.txt
```

或使用 uv：

```bash
cd /home/kali/Meta-MCP
uv sync
```

### 2. 確保資料庫已初始化

```bash
cd /home/kali/Meta-MCP
python3 -m src.storage.database
```

### 3. 配置 OpenAI API（用於 embeddings）

有兩種方式：

**方式 A：使用 Web UI（推薦）**

1. 啟動 Web UI：
```bash
cd /home/kali/Meta-MCP
./scripts/start.sh
```

2. 開啟瀏覽器訪問 http://localhost:5173/settings

3. 填寫：
   - API Endpoint: `https://api.openai.com/v1`（或你的 API endpoint）
   - API Key: 你的 OpenAI API key
   - Model: `text-embedding-3-small`（推薦）

4. 點擊 "Test Connection" 確認連接成功

5. 點擊 "Save Settings" 儲存

**方式 B：使用環境變數**

在 `~/.bashrc` 或 `~/.zshrc` 中添加：

```bash
export OPENAI_API_KEY="your-api-key-here"
```

然後重新載入：
```bash
source ~/.bashrc
```

### 4. 添加 MCP Servers（透過 Web UI）

1. 訪問 http://localhost:5173/servers

2. 點擊 "Add Server"

3. 填寫範例（以 filesystem server 為例）：
   - Name: `filesystem`
   - Command: `npx`
   - Args: `-y @modelcontextprotocol/server-filesystem /tmp`

4. 點擊 "Create Server"

5. 點擊 "Start" 啟動 server

## 測試 MCP Server

### 手動測試

```bash
cd /home/kali/Meta-MCP

# 運行 MCP server（會等待 stdin 輸入）
python3 -m src.mcp_server.server
```

然後在另一個終端測試：

```bash
# 測試 list tools
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3 -m src.mcp_server.server
```

### 使用 MCP Inspector（推薦）

安裝 MCP Inspector：

```bash
npm install -g @modelcontextprotocol/inspector
```

運行 Inspector：

```bash
mcp-inspector /home/kali/Meta-MCP/scripts/start-mcp-server.sh
```

這會打開一個 Web 介面讓你測試 MCP server。

## 故障排除

### 問題：Claude Code 找不到 Meta-MCP tools

**檢查項目：**

1. 確認啟動腳本有執行權限：
```bash
ls -la /home/kali/Meta-MCP/scripts/start-mcp-server.sh
# 應該顯示 -rwxr-xr-x
```

2. 確認可以手動運行：
```bash
/home/kali/Meta-MCP/scripts/start-mcp-server.sh
```

3. 查看 Claude Code 的日誌（如果有）

### 問題：執行工具時出錯

**可能原因：**

1. **OpenAI API 未配置**
   - 解決：訪問 Web UI Settings 頁面配置

2. **MCP Server 未啟動**
   - 解決：在 Web UI Servers 頁面啟動 server

3. **資料庫問題**
   - 解決：刪除 `data/meta_mcp.db` 重新初始化

### 問題：Embedding 搜尋不準確

**調整方式：**

1. 在 Web UI Settings 嘗試不同的 embedding model：
   - `text-embedding-3-small`（速度快，成本低）
   - `text-embedding-3-large`（準確度高，成本較高）

2. 重建 embeddings：
```bash
cd /home/kali/Meta-MCP
python3 scripts/rebuild_embeddings.py  # 如果這個腳本存在
```

## 進階配置

### 自定義啟動參數

編輯 `scripts/start-mcp-server.sh`，可以添加環境變數：

```bash
#!/bin/bash
export LOG_LEVEL=DEBUG
export DATABASE_URL=sqlite+aiosqlite:///./data/meta_mcp.db

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"
export PYTHONPATH="$PROJECT_DIR:$PYTHONPATH"
exec python3 -m src.mcp_server.server
```

### 使用 uv 運行

如果你使用 uv 管理依賴，修改啟動腳本：

```bash
#!/bin/bash
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"
exec uv run python -m src.mcp_server.server
```

## 相關資源

- [MCP 官方文件](https://modelcontextprotocol.io/)
- [Claude Code 文件](https://docs.anthropic.com/claude/docs)
- [Meta-MCP Web UI 使用指南](./WEB_UI_GUIDE.md)
- [Meta-MCP 專案概述](./CLAUDE.md)

## 支援

如有問題，請：
1. 查看 Web UI 的 Logs 頁面
2. 檢查 FastAPI 的控制台輸出
3. 查看資料庫中的執行日誌
