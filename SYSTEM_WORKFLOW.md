# System Workflow Definition (Refined)

## 1. Executive Summary

This document defines the complete end-to-end workflow for the Secure Redaction & Retrieval Application. It maps the interactions between the Electron UI, the MCP Backend Server, and the underlying logic components.

**Key Architectural Decisions**:
*   **Separation of Concerns**: `redact.py` is strictly responsible for **redaction logic and metadata generation**. Encryption, key management, and storage orchestration are handled by the MCP/System layer (following "Option A").
*   **Zero-Knowledge Persistence**: Sensitive data exists only during runtime (in memory or internal buffers) and is strictly cleaned up upon application exit. The persistent storage contains only safe, redacted artifacts.
*   **Authentication Model**: Passwords are **only required for retrieval**. Redaction is a streamlined process protected by the system's storage architecture.

---

## 2. Directory & Storage Initialization (Startup Phase)

On application startup (before UI launch), the system guarantees the following directory structure:

1.  **Root Directory** (`./redacted_storage`):
    *   **Purpose**: Persistent storage for redacted/safe artifacts.
    *   **Structure**: Subdirectories named `case_n` (e.g., `case_1`, `case_2`).
    *   **Behavior**: Created if missing. Files here are never automatically deleted.
2.  **Normal Directory** (`./retrieved_storage`):
    *   **Purpose**: Ephemeral "Hot Zone" for retrieved (decrypted) files.
    *   **Structure**: Mirrors the case-based naming (e.g., `case_1`).
    *   **Behavior**:
        *   **Must be pristine**: If it exists on startup (e.g., from a crash), it is **DELETED** and recreated empty.
        *   **Lifecycle**: Exists only for the session duration.

---

## 3. Application Lifecycle Flow

### 3.1 Startup
1.  **Docker Container** starts.
2.  **Entrypoint Script**:
    *   Performs "Pristine Check": Deletes any stale `./retrieved_storage`.
    *   Ensures `./redacted_storage` existence.
    *   Starts **MCP Server**.
    *   Starts **Electron Client** (connecting to MCP via WebSocket).
3.  **Connection**:
    *   Electron Handshake -> MCP.
    *   System Ready.

### 3.2 Shutdown
1.  **Trigger**: User closes Electron window OR Docker container stop signal.
2.  **Cleanup Action (Critical)**:
    *   MCP `Cleanup Tool` is invoked.
    *   **Action**: Recursively delete `./retrieved_storage`.
    *   **Log**: "Session cleanup completed. Ephemeral data destroyed."
3.  **Termination**: Processes exit.

---

## 4. Core Functional Workflows

### 4.1 Redaction Lifecycle (The "Write" Path)

This process takes a sensitive file, sanitizes it for storage, and effectively locks away the original.

**Actors**: User -> Electron -> MCP -> `Redaction Tool` -> (`redact.py` + `Encryption Service`) -> `Storage Tool`

**Step-by-Step**:
1.  **User Action**:
    *   Selects File (Document or Image).
    *   Selects Case (e.g., `case_1`).
    *   **Note**: No password entry at this stage.
2.  **Upload**:
    *   Electron streams file to MCP.
    *   MCP buffers file to an **internal runtime location** (e.g., `/tmp/secure_upload`). *This location is not part of the storage model and is transient.*
3.  **Processing**:
    *   MCP invokes **Redaction Tool**.
    *   **Step A (Redaction Logic)**: Calls `redact.py` to process the file and produce a **Redacted Visual/Text Artifact** (e.g., blurred image, sanitized text).
    *   **Step B (Security)**: Calls `Encryption Service` to encrypt the *original* file.
        *   *Key Management*: Uses a consistent case/system keying mechanism (compatible with later retrieval).
    *   **Step C (Packaging)**: Bundles the Redacted Artifact and Encrypted Original into a single **Redacted Output File** (generic container or specific format).
4.  **Persistence**:
    *   `Storage Tool` moves the Redacted Output File to `./redacted_storage/case_1/<filename>`.
5.  **Cleanup**:
    *   MCP securely deletes the `/tmp/secure_upload` buffer.
6.  **Completion**:
    *   MCP logs success. UI updates to show new file in "Redacted" list.

### 4.2 Retrieval Lifecycle (The "Read" Path)

This process restores the original file for temporary viewing using user authentication.

**Actors**: User -> Electron -> MCP -> `Retrieval Tool` -> (`Decryption Service`) -> `Storage Tool`

**Step-by-Step**:
1.  **Listing**: Electron requests file list. MCP scans `./redacted_storage` and returns structure.
2.  **User Action**:
    *   Selects a file from the list.
    *   **Enters Password**.
    *   Clicks "Retrieve".
3.  **Request**: Electron sends `RETRIEVE` command (File ID, Password) to MCP.
4.  **Verification & Restoration**:
    *   MCP invokes **Retrieval Tool**.
    *   **Step A (Unpack)**: Reads the Redacted Output File.
    *   **Step B (Decrypt)**: Uses provided **Password** to attempt decryption of the embedded original.
        *   *Failure*: If password is wrong, aborts and logs "Auth Failed".
        *   *Success*: Yields **Original File Bytes**.
5.  **Ephemeral Storage**:
    *   `Storage Tool` writes **Original File Bytes** to `./retrieved_storage/case_1/<original_filename>`.
6.  **Completion**:
    *   MCP logs retrieval event.
    *   Electron receives path to the retrieved file and opens/displays it.
7.  **Runtime**: User views file. File remains in `retrieved_storage` until app exit.

---

## 5. Component Responsibilities & Boundaries

### 5.1 `redact.py` (Redaction Logic)
*   **Role**: Specialized logic library.
*   **Responsibility**:
    *   Identifying sensitive content (faces, text).
    *   Generating the "Redacted" version (visual blurring, text replacement).
*   **Constraint**: It DOES NOT handle disk I/O, encryption keys, or final storage. It acts as a transformation function: `Input -> [Redacted Object]`.

### 5.2 MCP Backend Tools
*   **Redaction Tool**: Orchestrator. Connects upload -> `redact.py` -> system encryption -> storage.
*   **Retrieval Tool**: Gatekeeper. Validates password -> decrypts -> writes to ephemeral storage.
*   **Storage Tool**: The only component allowed to write to `./redacted_storage` or `./retrieved_storage`.
*   **Logging Tool**: Centralized audit trail writer.

---

## 6. Security & Storage Rules

1.  **Temporary Paths**: Any use of `/tmp` or system temp folders is for **atomic processing only**. These are unrelated to the project's directory structure and are scrubbed immediately after operation.
2.  **Output Format**: The "Redacted Output File" is defined by the system's ability to store both the sanitized view and the encrypted original. (e.g., A PDF wrapper, a Steganographic Image, or a custom container format).
3.  **Strict Isolation**:
    *   **Redacted Storage**: Safe. Permanent. Contains NO plaintext.
    *   **Retrieved Storage**: Unsafe. Temporary. Contains plaintext. DESTROYED on exit.
4.  **Case Naming**: All folders strictly follow `case_<number>` format.

---

## 7. Logging Policy

*   **Events Logged**:
    *   Startup (System Init)
    *   File Upload (Source Name, Case ID)
    *   Redaction Completion (Target Path)
    *   Retrieval Attempt (Target Path, Success/Fail result)
    *   Cleanup (Deletion confirmation)
*   **No Sensitive Data**: Logs must NEVER contain file contents or passwords.
