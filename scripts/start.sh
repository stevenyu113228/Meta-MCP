#!/bin/bash
# Meta-MCP Startup Script

set -e

# Get the absolute path of the project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Change to project directory
cd "$PROJECT_DIR"

echo "🚀 Starting Meta-MCP..."

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ Error: uv is not installed"
    echo "Install it with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Check if .env.local exists
if [ ! -f ".env.local" ]; then
    echo "⚠️  Warning: .env.local not found"
    echo "Creating from template..."
    cat > .env.local <<EOF
# OpenAI API Configuration
OPENAI_API_ENDPOINT=https://api.openai.com/v1
OPENAI_API_KEY=your-api-key-here
OPENAI_MODEL=text-embedding-3-small

# Encryption Key (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
META_MCP_ENCRYPTION_KEY=
EOF
    echo "✓ Created .env.local - Please configure it before starting"
    exit 0
fi

# Load environment variables
export $(cat .env.local | grep -v '^#' | xargs)

# Create data directory
mkdir -p data

# Initialize database
echo "📦 Initializing database..."
uv run python -c "
from src.storage.database import Database
import asyncio
asyncio.run(Database('sqlite+aiosqlite:///./data/meta_mcp.db').init_db())
print('✓ Database initialized')
"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down servers..."
    kill $(jobs -p) 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Check if npm dependencies are installed
if [ ! -d "web/node_modules" ]; then
    echo "📦 Installing frontend dependencies..."
    cd web
    npm install
    cd ..
fi

# Start the backend server in background
echo "🌐 Starting FastAPI server on http://localhost:8000"
echo "📚 API docs available at http://localhost:8000/docs"
uv run uvicorn src.api.main:app --reload --port 8000 &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 2

# Start the frontend dev server in background
echo "🎨 Starting Frontend dev server on http://localhost:5173"
cd web
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✓ Servers started successfully!"
echo "  - Backend:  http://localhost:8000"
echo "  - Frontend: http://localhost:5173"
echo "  - API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers"
echo ""

# Wait for both processes
wait
