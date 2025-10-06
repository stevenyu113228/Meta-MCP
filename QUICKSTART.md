# Meta-MCP Quick Start Guide

快速開始使用 Meta-MCP，這是一個管理多個 MCP 工具的智能工具管理系統。

## 📋 前置需求

- Python 3.11+
- Node.js 20+
- [uv](https://github.com/astral-sh/uv) (Python 包管理器)
- Claude Code CLI
- OpenAI API Key（用於 embeddings）

## 🚀 快速安裝

### 1. 安裝依賴

```bash
cd /home/kali/Meta-MCP

# 使用 uv 安裝 Python 依賴
uv sync

# 安裝前端依賴
cd web
npm install
cd ..
```

### 2. 初次配置（使用 Web UI）

```bash
# 啟動 Web UI 和 API Server
./scripts/start.sh
```

這會啟動：
- **Backend API**: http://localhost:8000
- **Frontend UI**: http://localhost:5173

### 3. 配置 OpenAI API

1. 開啟瀏覽器訪問 http://localhost:5173/settings

2. 填寫設定：
   - **API Endpoint**: `https://api.openai.com/v1`（或你的自定義 endpoint）
   - **API Key**: 你的 OpenAI API key
   - **Model**: `text-embedding-3-small`（推薦）或 `text-embedding-3-large`

3. 點擊 **"Test Connection"** 確認連接成功

4. 點擊 **"Save Settings"** 儲存配置

### 4. 添加下游 MCP Servers

1. 訪問 http://localhost:5173/servers

2. 點擊 **"Add Server"** 按鈕

3. 填寫 MCP Server 資訊（範例：Filesystem Server）：
   ```
   Name: filesystem
   Command: npx
   Arguments: -y @modelcontextprotocol/server-filesystem /tmp
   Environment: {} (留空或填寫 JSON)
   ```

4. 點擊 **"Create Server"**

5. 點擊 **"Start"** 按鈕啟動 server

6. 確認狀態變為 **"running"**（綠色）

### 5. 驗證工具載入

訪問 http://localhost:5173/tools，應該可以看到：
- Filesystem 相關工具（read_file, write_file, list_directory 等）
- 可以使用搜尋功能測試語義搜尋

### 6. 停止 Web UI

配置完成後，可以停止 Web UI：
```bash
# 按 Ctrl+C 停止
```

## 🔌 接入 Claude Code

### 方法 1：使用 Claude Code CLI（推薦）

```bash
cd ~/your-project

# 添加 Meta-MCP server
claude mcp add meta-mcp /home/kali/Meta-MCP/scripts/start-mcp-server.sh

# 驗證連接
claude mcp list
```

應該看到：
```
meta-mcp: /home/kali/Meta-MCP/scripts/start-mcp-server.sh - ✓ Connected
```

### 方法 2：手動編輯配置文件

編輯 `~/.claude.json`：

```json
{
  "mcpServers": {
    "meta-mcp": {
      "command": "/home/kali/Meta-MCP/scripts/start-mcp-server.sh"
    }
  }
}
```

## 🎯 使用 Meta-MCP

### MCP Server 自動啟動

當 Claude Code 啟動 Meta-MCP 時，會自動：

1. ✅ 讀取資料庫中的 OpenAI API 設定
2. ✅ 自動連接所有已啟用（`is_enabled=true`）的下游 MCP servers
3. ✅ 載入所有工具到 registry
4. ✅ 初始化 embedding service 用於語義搜尋

**不需要同時運行 Web UI！** Web UI 只用於初始配置和管理。

### 可用的 MCP Tools

Meta-MCP 提供 5 個工具：

#### 1. `search_tools`
搜尋可用的工具（支援語義搜尋）

**範例使用**：
```
請幫我搜尋與檔案讀取相關的工具
```

**參數**：
- `query` (string): 搜尋關鍵字或自然語言描述
- `limit` (number, optional): 回傳結果數量，預設 10

#### 2. `get_tool_details`
取得工具的完整定義（包含 schema）

**範例使用**：
```
請取得 read_file 工具的詳細資訊
```

**參數**：
- `tool_ids` (array): 工具 ID 清單，例如 `["filesystem_read_file"]`

#### 3. `execute_tool`
執行指定的工具

**範例使用**：
```
請使用 read_file 讀取 /tmp/test.txt
```

**參數**：
- `tool_id` (string): 工具 ID，例如 `"filesystem_read_file"`
- `parameters` (object): 工具參數，例如 `{"path": "/tmp/test.txt"}`

#### 4. `list_categories`
列出所有工具分類

**參數**：無

#### 5. `get_favorites`
取得標記為常用的工具

**參數**：
- `limit` (number, optional): 回傳結果數量，預設 10

### 實際使用流程

Claude Code 會自動使用 Meta-MCP 的工具：

```
使用者: 幫我讀取 /tmp/config.json 的內容

Claude Code 內部執行:
1. search_tools(query="read file")
   → 找到 filesystem_read_file

2. get_tool_details(tool_ids=["filesystem_read_file"])
   → 取得完整 schema

3. execute_tool(
     tool_id="filesystem_read_file",
     parameters={"path": "/tmp/config.json"}
   )
   → 執行並回傳結果
```

## 🛠️ 管理 MCP Servers（使用 Web UI）

如果需要添加/修改/刪除 MCP servers，重新啟動 Web UI：

```bash
cd /home/kali/Meta-MCP
./scripts/start.sh
```

然後訪問 http://localhost:5173

### Web UI 功能

1. **Dashboard** (`/`)
   - 系統概覽
   - Server 和 Tool 統計
   - 最近執行記錄

2. **Settings** (`/settings`)
   - OpenAI API 設定
   - Test connection

3. **MCP Servers** (`/servers`)
   - 查看所有 MCP servers
   - 添加/刪除 servers
   - 啟動/停止 servers

4. **Tools Browser** (`/tools`)
   - 瀏覽所有可用工具
   - 語義搜尋工具
   - 標記常用工具

5. **Logs** (`/logs`)
   - 查看工具執行歷史
   - 過濾和搜尋 logs

## 📝 常見 MCP Servers 配置範例

### 1. Filesystem Server

```
Name: filesystem
Command: npx
Arguments: -y @modelcontextprotocol/server-filesystem /tmp
```

**提供工具**：read_file, write_file, list_directory, create_directory, etc.

### 2. Brave Search Server

```
Name: brave-search
Command: npx
Arguments: -y @modelcontextprotocol/server-brave-search
Environment: {"BRAVE_API_KEY": "your-api-key"}
```

**提供工具**：brave_web_search, brave_local_search

### 3. GitHub Server

```
Name: github
Command: npx
Arguments: -y @modelcontextprotocol/server-github
Environment: {"GITHUB_PERSONAL_ACCESS_TOKEN": "your-token"}
```

**提供工具**：create_or_update_file, push_files, create_issue, etc.

### 4. Puppeteer Server

```
Name: puppeteer
Command: npx
Arguments: -y @modelcontextprotocol/server-puppeteer
```

**提供工具**：puppeteer_navigate, puppeteer_screenshot, puppeteer_click, etc.

### 5. Slack Server

```
Name: slack
Command: npx
Arguments: -y @modelcontextprotocol/server-slack
Environment: {
  "SLACK_BOT_TOKEN": "xoxb-your-token",
  "SLACK_TEAM_ID": "your-team-id"
}
```

**提供工具**：slack_list_channels, slack_post_message, etc.

## 🔍 測試 MCP Server

### 使用 MCP Inspector（推薦）

```bash
# 安裝 MCP Inspector
npm install -g @modelcontextprotocol/inspector

# 啟動 Inspector
mcp-inspector /home/kali/Meta-MCP/scripts/start-mcp-server.sh
```

會開啟一個 Web 介面，可以：
- 列出所有可用工具
- 測試工具執行
- 查看請求/回應

### 手動測試

```bash
# 測試 MCP server 啟動
timeout 3 /home/kali/Meta-MCP/scripts/start-mcp-server.sh

# 應該看到：
# INFO:__main__:Starting Meta-MCP Server...
# INFO:__main__:Loading MCP servers from database...
# INFO:__main__:Starting MCP server: filesystem
# INFO:__main__:✓ MCP server started: filesystem
# INFO:__main__:Meta-MCP Server is ready
```

## 🐛 故障排除

### 問題 1：Claude Code 連接失敗

**症狀**：`claude mcp list` 顯示 `✗ Failed to connect`

**解決方法**：
1. 確認腳本有執行權限：
   ```bash
   chmod +x /home/kali/Meta-MCP/scripts/start-mcp-server.sh
   ```

2. 手動測試 MCP server：
   ```bash
   /home/kali/Meta-MCP/scripts/start-mcp-server.sh
   ```

3. 檢查是否有錯誤訊息

### 問題 2：Embedding service 初始化失敗

**症狀**：看到 `ERROR:src.core.embeddings:Failed to initialize embedding service`

**原因**：OpenAI API 未配置或配置錯誤

**解決方法**：
1. 啟動 Web UI：`./scripts/start.sh`
2. 訪問 http://localhost:5173/settings
3. 重新配置 OpenAI API settings
4. 點擊 "Test Connection" 確認成功
5. 點擊 "Save Settings"

### 問題 3：找不到任何工具

**症狀**：`search_tools` 回傳空結果

**原因**：沒有啟動任何下游 MCP servers

**解決方法**：
1. 啟動 Web UI
2. 訪問 http://localhost:5173/servers
3. 添加至少一個 MCP server（例如 filesystem）
4. 點擊 "Start" 啟動 server
5. 重新啟動 Meta-MCP

### 問題 4：工具執行失敗

**症狀**：`execute_tool` 回傳錯誤

**可能原因**：
1. 下游 MCP server 未運行
2. 參數格式錯誤
3. 權限問題（例如讀取受保護的檔案）

**解決方法**：
1. 檢查 Web UI 的 Logs 頁面查看詳細錯誤
2. 確認 MCP server 狀態為 "running"
3. 驗證參數格式符合工具 schema

### 問題 5：資料庫加密錯誤

**症狀**：`cryptography.exceptions.InvalidSignature`

**原因**：加密金鑰改變（通常是刪除 `.env` 或重新啟動）

**解決方法**：
```bash
# 刪除舊資料庫
rm data/meta_mcp.db

# 重新初始化
cd /home/kali/Meta-MCP
./scripts/start.sh

# 重新配置 OpenAI API 和 MCP servers
```

## 📚 更多資源

- **[完整專案文件](./CLAUDE.md)** - 系統架構和設計說明
- **[Web UI 使用指南](./WEB_UI_GUIDE.md)** - Web 介面詳細說明
- **[Claude Code 接入指南](./CLAUDE_CODE_SETUP.md)** - 進階配置和故障排除
- **[MCP 官方文件](https://modelcontextprotocol.io/)** - Model Context Protocol 規格

## 🎉 完成！

現在你可以在 Claude Code 中使用 Meta-MCP 來智能管理和執行所有 MCP 工具了！

### 使用範例

```
使用者: 幫我列出 /tmp 目錄的內容

Claude Code: 我會使用 Meta-MCP 來完成這個任務。

1. [執行 search_tools] 搜尋 "list directory"
2. [執行 execute_tool] 使用 filesystem_list_directory
3. /tmp 目錄內容：
   - file1.txt
   - file2.json
   - subdirectory/
```

---

**提示**：如果遇到問題，請查看：
1. Web UI Logs 頁面：http://localhost:5173/logs
2. Backend 控制台輸出
3. Claude Code 的錯誤訊息
