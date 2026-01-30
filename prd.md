# Product Requirements Document (PRD)
## Secure Document & Image Redaction and Controlled Retrieval Application

---

## 1. Product Overview

This product is a **local, cross-platform (Windows and macOS)** desktop application designed for **secure document and image redaction and controlled retrieval**. The application operates fully **offline** and runs **inside Docker** to ensure consistent behavior across systems.

The system consists of:
- An **Electron-based HTML UI**
- An **MCP-style backend server**
- **WebSocket-based communication** between UI and backend
- Modular backend tools for each operation
- Strict security enforcement for sensitive data handling
- Persistent logging and full documentation

---

## 2. Objectives

- Allow users to upload documents and images for redaction
- Securely store only redacted/encrypted files permanently
- Enable controlled retrieval of original content using password-based access
- Ensure retrieved sensitive files are temporary and automatically deleted
- Maintain a clear separation between redacted and retrieved data
- Provide a modular, extensible backend architecture
- Ensure cross-platform compatibility using Docker

---

## 3. Supported File Types

- Documents (PDF, DOC, DOCX, etc.)
- Images (PNG, JPG, JPEG, etc.)
- Files are uploaded only via the Electron UI

---

## 4. Core Functional Processes

### 4.1 Redaction Process
- Sensitive information is removed or encrypted using provided redaction logic
- Only redacted files are permanently stored

### 4.2 Retrieval Process
- Original content is restored from redacted files
- Access is password-protected
- Retrieved files are temporary and deleted on app exit

---

## 5. Directory & Storage Requirements

On first application run, two directories must be automatically created:

### 5.1 Root Directory (Redacted Storage)
- Stores only redacted/encrypted files
- Contains folders named:
  - `case_1`
  - `case_2`
  - `case_n`
- Files here are safe to persist permanently

### 5.2 Normal Directory (Retrieved Storage)
- Stores retrieved/decrypted files
- Same case-based folder structure as root directory
- Highly sensitive
- Entire directory must be deleted when the app closes

A file manager view must clearly distinguish:
- Root directory → redacted files
- Normal directory → retrieved files

---

## 6. Electron UI Requirements

### 6.1 Section 1 – Redaction Section

Purpose: Upload files, redact them, and store securely.

Requirements:
- Single file upload at a time
- Uses user-provided redaction logic
- User must select:
  - Case folder (`case_1`, `case_2`, etc.)
- Redaction must occur before storage
- Redacted file stored only in root directory

Flow:
1. File selection
2. Case selection
3. Redaction execution
4. Storage in root directory

---

### 6.2 Section 2 – Retrieval Section

Purpose: Restore original content from redacted files.

Requirements:
- Display list of files from root directory
- Allow multi-file selection
- Only listed files can be selected
- Password prompt before retrieval
- Same password used consistently

Flow:
1. Select redacted files
2. Enter password
3. Decryption/retrieval
4. Store in normal directory under same case folder

Critical Rule:
- All retrieved files must be deleted when the app fully closes

---

## 7. Security Requirements

- Retrieved sensitive information exists only during runtime
- Mandatory password verification before retrieval
- No sensitive data persists after app exit
- Redacted files are safe to retain
- Retrieval must be repeated if data is needed again

---

## 8. Cross-Platform & Deployment Requirements

- Must work on Windows and macOS
- Entire system runs inside Docker:
  - UI
  - MCP server
  - Tools/models
- Ensures identical behavior across systems

---

## 9. Logging Requirements

- Log every action:
  - File upload
  - Redaction
  - Storage location
  - Retrieval request
  - Password validation
  - Cleanup on exit
  - Errors
- Logs must persist for analysis and auditing

---

## 10. Documentation Requirements

- Architecture explanation
- Folder structure
- Tool responsibilities
- Data flow
- Security rules
- WebSocket communication flow
- Run procedure and lifecycle documentation
