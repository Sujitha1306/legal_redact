# Legal Redact - Secure Document Redaction System

A secure, cross-platform desktop application for document and image redaction with controlled retrieval capabilities.

## Features

- 🔒 **Secure Redaction**: Automatically detect and redact sensitive information (faces, PII, text)
- 📁 **Case Management**: Organize redacted files by case (case_1 through case_5)
- 🔐 **Password-Protected Retrieval**: Retrieve original files with password authentication
- 💾 **Persistent Storage**: Redacted files stored securely, retrieved files are ephemeral
- 🖥️ **Cross-Platform**: Runs on Windows and macOS via local Python environment

## Quick Start

### Prerequisites
- Python 3.9 or higher
- Node.js 18.x or higher
- Git (for cloning)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Sujitha1306/legal_redact.git
   cd legal_redact
   ```

2. **Run setup**
   ```bash
   setup_env.bat
   ```
   This will create a virtual environment and install all dependencies.

3. **Configure (optional)**
   Edit `.env` file to customize settings:
   - Storage paths
   - Server port
   - Logging preferences

### Running the Application

```bash
run_local.bat
```

This will:
- Start the MCP Server (backend) on localhost:8080
- Launch the Electron Client (UI)

## Usage

1. **Select a Case**: Choose from case_1 to case_5 in the dropdown
2. **Upload Files**: Select documents or images for redaction
3. **Redaction**: Files are automatically processed and stored securely
4. **Retrieval**: Enter password to retrieve original files (temporary access)

## Project Structure

```
legal_redact/
├── mcp/
│   ├── client/          # Electron UI
│   ├── server/          # WebSocket backend
│   └── tools/           # Storage, redaction, retrieval modules
├── redacted_storage/    # Persistent encrypted files
├── retrieved_storage/   # Ephemeral decrypted files
├── tests/              # Integration tests
├── .env                # Configuration
├── setup_env.bat       # Setup script
├── run_local.bat       # Run script
└── requirements.txt    # Python dependencies
```

## Technology Stack

- **Backend**: Python (WebSocket server, cryptography, OpenCV)
- **Frontend**: Electron (HTML/CSS/JavaScript)
- **Communication**: WebSocket (JSON messages)
- **Storage**: File-based with encryption

## Security Features

- Zero-knowledge persistence (retrieved files auto-deleted)
- Password-based encryption for original files
- Secure WebSocket communication
- Isolated case management

## Development

### Running Tests
```bash
venv\Scripts\activate
python tests\integration_test.py
```

### Manual Server Start
```bash
venv\Scripts\activate
python mcp\server\server.py
```

### Manual Client Start
```bash
cd mcp\client
npm install
npm start
```

## Configuration

Edit `.env` to customize:
- `HOST`: Server host (default: localhost)
- `PORT`: Server port (default: 8080)
- `REDACTED_STORAGE_PATH`: Encrypted files location
- `RETRIEVED_STORAGE_PATH`: Temporary files location
- `LOG_LEVEL`: Logging verbosity (INFO, DEBUG, WARNING, ERROR)

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## Support

For issues or questions, please open a GitHub issue.
