#!/bin/bash
set -e

echo "--- Secure Redaction System Startup ---"

# 1. Directory Initialization
echo "[Init] Checking directories..."

# Root Directory (Persistent)
if [ ! -d "/app/redacted_storage" ]; then
    echo "[Init] Creating redacted_storage..."
    mkdir -p /app/redacted_storage
    # Create case folders 1-5
    for i in {1..5}; do
        mkdir -p "/app/redacted_storage/case_$i"
    done
fi

# Normal Directory (Ephemeral - The HOT ZONE)
if [ -d "/app/retrieved_storage" ]; then
    echo "[Init] Cleaning up old retrieved_storage (Pristine Check)..."
    rm -rf /app/retrieved_storage
fi
echo "[Init] Creating fresh retrieved_storage..."
mkdir -p /app/retrieved_storage
for i in {1..5}; do
    mkdir -p "/app/retrieved_storage/case_$i"
done

# 2. Start MCP Server (Background)
echo "[Process] Starting MCP Server..."
python mcp/server/server.py &
MCP_PID=$!

# 3. Start Electron Client (Foreground)
# Note: Requires DISPLAY to be set correctly on the host
echo "[Process] Starting Electron Client..."
# We use 'npm start' from the client dir
cd /app/mcp/client

# Wait a moment for server
sleep 2

# Start Electron
# If in a headless env, this might fail, but architecture assumes desktop docker env
npm start &
ELECTRON_PID=$!

# 4. Wait for processes
wait $MCP_PID $ELECTRON_PID
