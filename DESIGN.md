# System Design Document
## Secure Redaction & Retrieval Application

---

## 1. Architecture Overview

The system follows a **client-server architecture** with strict separation of responsibilities.

- Electron Client (UI)
- MCP Backend Server
- Modular backend tools
- WebSocket communication tunnel
- Docker-based deployment

---

## 2. High-Level Architecture

Electron UI (HTML)
|
WebSocket
|
MCP Server
|
Modular Tools


---

## 3. Folder Structure

root/
└── mcp/
├── client/
│ └── Electron UI
└── server/
└── tools/
├── upload_tool
├── redaction_tool
├── storage_tool
├── file_listing_tool
├── retrieval_tool
├── password_tool
├── cleanup_tool
└── logging_tool


Each tool performs exactly one responsibility.

---

## 4. Directory Design

### Root Directory (Persistent)
- Contains redacted files only
- Case-based folder organization

### Normal Directory (Ephemeral)
- Contains retrieved files only
- Auto-deleted on app close

---

## 5. Data Flow Design

### Redaction Flow
1. UI uploads file
2. Upload tool receives file
3. Redaction tool processes file
4. Storage tool saves output in root directory
5. Logging tool records action

### Retrieval Flow
1. UI requests retrieval
2. File listing tool validates selection
3. Password tool verifies access
4. Retrieval tool decrypts content
5. Storage tool saves to normal directory
6. Logging tool records action

### Cleanup Flow
1. App shutdown detected
2. Cleanup tool deletes normal directory
3. Logging tool records cleanup

---

## 6. WebSocket Communication

- Persistent bidirectional channel
- All commands are message-based
- Supports:
  - Upload
  - List
  - Redact
  - Retrieve
  - Delete
  - Log

---

## 7. Security Design

- Password validated before any retrieval
- No sensitive data cached in memory post-operation
- Retrieved files never persist across sessions

---

## 8. Logging Design

- Centralized logging tool
- Timestamped entries
- Stored outside normal directory
- Used for auditing and debugging

---

## 9. Docker Design

- Single Docker environment
- OS-agnostic configuration
- Identical runtime behavior on Windows and macOS
