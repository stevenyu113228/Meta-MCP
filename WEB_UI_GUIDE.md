# Meta-MCP Web UI Guide

## 🎉 Overview

The Meta-MCP Web UI provides a comprehensive interface for managing your MCP servers, browsing tools, viewing logs, and configuring settings.

## 🚀 Quick Start

### Starting the Application

1. **Start Backend Server**:
   ```bash
   ./scripts/start.sh
   ```
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

2. **Start Frontend Dev Server**:
   ```bash
   cd web
   npm run dev
   ```
   - Frontend UI: http://localhost:5173

## 📱 Pages Overview

### 1. Dashboard (`/`)
**Purpose**: System overview and health monitoring

**Features**:
- **Stats Cards**: Display total servers, tools, favorites, and executions
- **Server Status**: Real-time status of all MCP servers
- **Quick Overview**: Active vs total servers count

**Use Cases**:
- Monitor system health at a glance
- Check which servers are running
- View overall tool availability

---

### 2. Settings (`/settings`)
**Purpose**: Configure OpenAI API for semantic search

**Features**:
- **API Endpoint**: Configure OpenAI API endpoint (default: https://api.openai.com/v1)
- **API Key**: Securely store encrypted API key
- **Model Selection**: Choose embedding model (text-embedding-3-small, text-embedding-3-large, etc.)
- **Test Connection**: Verify API credentials before saving

**Use Cases**:
- Initial system setup
- Update API credentials
- Test connection before committing changes

**Steps**:
1. Enter your OpenAI API endpoint
2. Paste your API key (it will be encrypted)
3. Select your preferred embedding model
4. Click "Test Connection" to verify
5. Click "Save Settings" to persist

---

### 3. MCP Servers (`/servers`)
**Purpose**: Manage MCP server connections

**Features**:
- **List Servers**: View all configured servers with status indicators
- **Add Server**: Create new MCP server connections
- **Start/Stop**: Control server lifecycle
- **Delete**: Remove servers from configuration
- **Status Indicators**:
  - 🟢 Green: Running
  - ⚫ Gray: Stopped
  - 🔴 Red: Error

**Use Cases**:
- Add new MCP servers (filesystem, database, web-search, etc.)
- Start/stop servers as needed
- Monitor server health

**Adding a New Server**:
1. Click "Add Server" button
2. Fill in the form:
   - **Name**: Friendly name for the server
   - **Command**: Executable command (e.g., `npx`, `python`)
   - **Arguments**: Space-separated args
   - **Environment**: JSON object with env variables
3. Click "Create Server"
4. Server will appear in the list
5. Click ▶️ to start the server

**Example Configurations**:

```json
// Filesystem MCP
Name: my-filesystem
Command: npx
Args: -y @modelcontextprotocol/server-filesystem /path/to/directory
Env: {}

// Brave Search MCP
Name: brave-search
Command: npx
Args: -y @modelcontextprotocol/server-brave-search
Env: {"BRAVE_API_KEY": "your-api-key"}

// PostgreSQL MCP
Name: postgres
Command: npx
Args: -y @modelcontextprotocol/server-postgres postgres://user:pass@localhost/db
Env: {}
```

---

### 4. Tools Browser (`/tools`)
**Purpose**: Discover and search available tools

**Features**:
- **Semantic Search**: Use natural language to find tools
- **Category Filter**: Filter by tool category
- **Favorite Tools**: Mark frequently used tools
- **Tool Details**: View tool descriptions, categories, tags, and usage count

**Use Cases**:
- Find tools by description ("read file content", "search web", etc.)
- Browse tools by category
- Mark favorites for quick access
- Check tool usage statistics

**Search Examples**:
- "read file" → Returns filesystem read_file tool
- "database query" → Returns SQL execution tools
- "web search" → Returns web search tools

**Tips**:
- Leave search empty to view all tools
- Use category filter to narrow results
- Click ⭐ to mark/unmark favorites
- Usage count shows how often a tool has been executed

---

### 5. Logs (`/logs`)
**Purpose**: Monitor tool execution history

**Features**:
- **Real-time Updates**: Automatically refreshes every 5 seconds
- **Status Filter**: Filter by success/error
- **Execution Details**: View parameters, results, and timing
- **Error Highlighting**: Easily spot failed executions

**Use Cases**:
- Debug tool execution issues
- Monitor system activity
- Review execution parameters
- Track execution performance (ms timing)

**Log Entry Information**:
- **Tool Name**: Which tool was executed
- **Server**: Which MCP server handled it
- **Status**: Success (green) or Error (red)
- **Timestamp**: When it was executed
- **Execution Time**: How long it took (milliseconds)
- **Parameters**: What parameters were passed
- **Error Message**: If failed, why it failed

---

## 🎨 UI Components

### Navigation Sidebar
- **Logo**: Meta-MCP branding
- **Navigation Menu**: Quick access to all pages
- **Active Indicator**: Blue highlight on current page
- **Footer**: Version information

### Common Elements
- **Loading States**: Spinners while data loads
- **Error Messages**: Red alerts for errors
- **Success Messages**: Green alerts for success
- **Empty States**: Helpful messages when no data exists

### Color Scheme
- **Primary**: Blue (#3B82F6)
- **Success**: Green (#10B981)
- **Warning**: Yellow (#F59E0B)
- **Error**: Red (#EF4444)
- **Neutral**: Gray tones

---

## 🔧 Technical Details

### Frontend Stack
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Routing**: React Router v6
- **HTTP Client**: Axios
- **Icons**: Lucide React

### Backend Integration
All pages communicate with the backend REST API:
- `GET /api/dashboard/stats` - Dashboard statistics
- `GET /api/settings/openai` - Get OpenAI settings
- `PUT /api/settings/openai` - Update settings
- `POST /api/settings/openai/test` - Test connection
- `GET /api/mcp-servers` - List servers
- `POST /api/mcp-servers` - Create server
- `POST /api/mcp-servers/{id}/start` - Start server
- `POST /api/mcp-servers/{id}/stop` - Stop server
- `DELETE /api/mcp-servers/{id}` - Delete server
- `GET /api/tools/search` - Search tools
- `GET /api/tools/categories` - List categories
- `POST /api/tools/{id}/favorite` - Toggle favorite
- `GET /api/logs` - List execution logs

### State Management
- React hooks (useState, useEffect)
- No global state library needed (simple enough)
- API calls encapsulated in `src/lib/api.ts`

---

## 📝 Common Workflows

### Initial Setup Workflow
1. Open http://localhost:5173
2. Navigate to Settings
3. Configure OpenAI API credentials
4. Test connection
5. Save settings
6. Go to MCP Servers
7. Add your first MCP server
8. Start the server
9. Navigate to Tools Browser to see available tools

### Daily Usage Workflow
1. Check Dashboard for system overview
2. Review Logs for any errors
3. Use Tools Browser to find needed tools
4. Manage servers as needed (start/stop)

### Debugging Workflow
1. Go to Logs page
2. Filter by "error" status
3. Click on failed execution to see details
4. Review error message and parameters
5. Check if server is running in MCP Servers page
6. Fix issue and retry

---

## 🚨 Troubleshooting

### Frontend Not Loading
```bash
# Check if dev server is running
cd web
npm run dev
```

### Backend API Errors
```bash
# Check backend logs
# Should see: "FastAPI server on http://localhost:8000"
./scripts/start.sh
```

### CORS Errors
- Backend is configured to allow http://localhost:5173
- Check browser console for specific CORS errors
- Verify backend is running on port 8000

### Cannot Find Tools
1. Verify MCP server is running (green status)
2. Check Settings page - OpenAI API must be configured
3. Try keyword search instead of semantic search
4. Check Logs for any embedding errors

### Server Won't Start
1. Check command and arguments are correct
2. Verify environment variables are properly formatted (valid JSON)
3. Check backend logs for error messages
4. Try testing the command manually in terminal

---

## 🎯 Best Practices

1. **Always test OpenAI connection** before saving settings
2. **Use meaningful server names** for easy identification
3. **Mark frequently used tools as favorites** for quick access
4. **Monitor logs regularly** to catch issues early
5. **Stop unused servers** to save resources
6. **Use semantic search** in Tools Browser for better results

---

## 📚 Next Steps

1. **Add more MCP servers** to expand tool availability
2. **Configure favorites** for your most-used tools
3. **Set up monitoring** by regularly checking the dashboard
4. **Explore semantic search** capabilities in Tools Browser

---

## 💡 Tips & Tricks

- **Keyboard Navigation**: Use browser keyboard shortcuts to navigate
- **Refresh Data**: Most pages auto-refresh, but you can manually refresh browser
- **Multiple Servers**: You can run multiple MCP servers simultaneously
- **Search Shortcuts**: In Tools Browser, try natural language like "how do I read a file?"
- **Status Colors**: Learn the color coding (green=good, gray=stopped, red=error)

---

## 🔐 Security Notes

- API keys are encrypted before storage
- Keys are masked in the UI (only showing last 4 chars)
- Never commit `.env` files with real credentials
- Use environment variables for sensitive data

---

## 📞 Support

For issues or questions:
1. Check backend logs: `./scripts/start.sh` output
2. Check browser console: F12 → Console tab
3. Review API documentation: http://localhost:8000/docs
4. Check GitHub issues: https://github.com/anthropics/claude-code/issues

---

**Built with ❤️ using Claude Code**
