#!/usr/bin/env bash
# ==============================================================================
# PhishGuard SOC Platform - Master Launch Script
# Starts PostgreSQL (if available), FastAPI backend, and Next.js frontend
# ==============================================================================

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

# Terminal Colors
CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color
BOLD='\033[1m'

echo -e "${CYAN}${BOLD}"
echo "============================================================"
echo "          🛡️  BOOTING PHISHGUARD SOC PLATFORM  🛡️          "
echo "============================================================"
echo -e "${NC}"

# ------------------------------------------------------------------------------
# 1. Check PostgreSQL Database Service
# ------------------------------------------------------------------------------
echo -e "${CYAN}[1/4] Checking PostgreSQL database service...${NC}"
DB_RUNNING=0

# Check if port 5432 is already open
if command -v nc >/dev/null 2>&1; then
    if nc -z 127.0.0.1 5432 2>/dev/null; then
        DB_RUNNING=1
    fi
elif command -v lsof >/dev/null 2>&1; then
    if lsof -i :5432 >/dev/null 2>&1; then
        DB_RUNNING=1
    fi
fi

if [ $DB_RUNNING -eq 1 ]; then
    echo -e "${GREEN}✓ PostgreSQL database is active on port 5432.${NC}"
else
    echo -e "${YELLOW}ℹ Port 5432 is not currently listening.${NC}"
    # Check if Docker / Docker Compose is available to spin up db
    if command -v docker >/dev/null 2>&1; then
        echo -e "${CYAN}  Attempting to start PostgreSQL container via Docker Compose...${NC}"
        if docker compose up -d db >/dev/null 2>&1; then
            echo -e "${GREEN}✓ PostgreSQL container started via 'docker compose up -d db'.${NC}"
            DB_RUNNING=1
        elif docker-compose up -d db >/dev/null 2>&1; then
            echo -e "${GREEN}✓ PostgreSQL container started via 'docker-compose up -d db'.${NC}"
            DB_RUNNING=1
        else
            echo -e "${YELLOW}⚠️ Could not start Docker db container. Continuing...${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️ Docker not detected. FastAPI will run in resilient mode.${NC}"
        echo -e "${YELLOW}  (Models and scans function in-memory; DB telemetry enables upon DB connection.)${NC}"
    fi
fi

# ------------------------------------------------------------------------------
# 2. Activate Python Virtual Environment
# ------------------------------------------------------------------------------
echo ""
echo -e "${CYAN}[2/4] Setting up Python environment...${NC}"

PYTHON_BIN="python3"
if [ -f "$PROJECT_ROOT/.venv/bin/python" ]; then
    echo -e "${GREEN}✓ Using virtualenv: $PROJECT_ROOT/.venv${NC}"
    PYTHON_BIN="$PROJECT_ROOT/.venv/bin/python"
    source "$PROJECT_ROOT/.venv/bin/activate" 2>/dev/null || true
elif [ -f "$PROJECT_ROOT/backend/.venv/bin/python" ]; then
    echo -e "${GREEN}✓ Using virtualenv: $PROJECT_ROOT/backend/.venv${NC}"
    PYTHON_BIN="$PROJECT_ROOT/backend/.venv/bin/python"
    source "$PROJECT_ROOT/backend/.venv/bin/activate" 2>/dev/null || true
elif [ -f "$PROJECT_ROOT/venv/bin/python" ]; then
    echo -e "${GREEN}✓ Using virtualenv: $PROJECT_ROOT/venv${NC}"
    PYTHON_BIN="$PROJECT_ROOT/venv/bin/python"
    source "$PROJECT_ROOT/venv/bin/activate" 2>/dev/null || true
else
    echo -e "${YELLOW}ℹ No dedicated virtualenv folder found at .venv. Using system Python: $($PYTHON_BIN --version 2>&1)${NC}"
fi

# Check for uvicorn
if ! "$PYTHON_BIN" -c "import uvicorn" >/dev/null 2>&1; then
    echo -e "${YELLOW}⚠️ 'uvicorn' not found in current Python environment ($PYTHON_BIN).${NC}"
    echo -e "${YELLOW}  Installing dependencies with: $PYTHON_BIN -m pip install -r backend/requirements.txt${NC}"
    "$PYTHON_BIN" -m pip install -r "$PROJECT_ROOT/backend/requirements.txt"
fi

# ------------------------------------------------------------------------------
# 3. Start FastAPI Backend Service
# ------------------------------------------------------------------------------
echo ""
echo -e "${CYAN}[3/4] Launching FastAPI Backend (port 8000)...${NC}"

# Ensure log directory exists
mkdir -p "$PROJECT_ROOT/logs"

# Launch uvicorn with backend as app-dir to prevent root app.py conflicts
"$PYTHON_BIN" -m uvicorn app.main:app --reload --app-dir "$PROJECT_ROOT/backend" --host 127.0.0.1 --port 8000 > "$PROJECT_ROOT/logs/backend.log" 2>&1 &
BACKEND_PID=$!

echo -e "${GREEN}✓ Backend process launched (PID: $BACKEND_PID). Logging to logs/backend.log${NC}"

# ------------------------------------------------------------------------------
# 4. Start Next.js Frontend Dashboard
# ------------------------------------------------------------------------------
echo ""
echo -e "${CYAN}[4/4] Launching Next.js SOC Dashboard (port 3000)...${NC}"

if [ ! -d "$PROJECT_ROOT/frontend/node_modules" ]; then
    echo -e "${YELLOW}ℹ node_modules missing in frontend directory. Running npm install...${NC}"
    (cd "$PROJECT_ROOT/frontend" && npm install)
fi

(cd "$PROJECT_ROOT/frontend" && npm run dev) > "$PROJECT_ROOT/logs/frontend.log" 2>&1 &
FRONTEND_PID=$!

echo -e "${GREEN}✓ Frontend process launched (PID: $FRONTEND_PID). Logging to logs/frontend.log${NC}"

# ------------------------------------------------------------------------------
# Graceful Process Management Trap
# ------------------------------------------------------------------------------
cleanup() {
    echo ""
    echo -e "${YELLOW}🛑 Shutting down PhishGuard services...${NC}"
    if [ -n "$BACKEND_PID" ]; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi
    if [ -n "$FRONTEND_PID" ]; then
        kill "$FRONTEND_PID" 2>/dev/null || true
    fi
    echo -e "${GREEN}✓ All services stopped successfully.${NC}"
    exit 0
}

trap cleanup SIGINT SIGTERM EXIT

# ------------------------------------------------------------------------------
# Wait and Check Service Readiness
# ------------------------------------------------------------------------------
sleep 2

echo ""
echo -e "${GREEN}${BOLD}============================================================${NC}"
echo -e "${GREEN}${BOLD}      🛡️  PHISHGUARD SOC PLATFORM IS NOW ONLINE  🛡️      ${NC}"
echo -e "${GREEN}${BOLD}============================================================${NC}"
echo ""
echo -e "  ${BOLD}Next.js SOC Dashboard:${NC}    ${CYAN}http://localhost:3000${NC}"
echo -e "  ${BOLD}FastAPI Backend API:${NC}      ${CYAN}http://localhost:8000${NC}"
echo -e "  ${BOLD}Interactive Swagger Docs:${NC} ${CYAN}http://localhost:8000/docs${NC}"
echo -e "  ${BOLD}System Health Check:${NC}      ${CYAN}http://localhost:8000/health${NC}"
echo ""
echo -e "  ${BOLD}Backend Logs:${NC}             tail -f logs/backend.log"
echo -e "  ${BOLD}Frontend Logs:${NC}            tail -f logs/frontend.log"
echo ""
echo -e "${YELLOW}Press [Ctrl+C] at any time to gracefully stop all services.${NC}"
echo -e "${GREEN}${BOLD}============================================================${NC}"
echo ""

# Keep running and stream backend/frontend combined updates
wait
