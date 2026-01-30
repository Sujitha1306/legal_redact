# Secure Redaction System - Local Setup

## Quick Start

### 1. Initial Setup
Run the setup script to create a virtual environment and install dependencies:
```bash
setup_env.bat
```

This will:
- Create a Python virtual environment in `venv/`
- Install all required packages from `requirements.txt`
- Create storage directories (`redacted_storage/`, `retrieved_storage/`)
- Set up case folders (case_1 through case_5)

### 2. Configuration
Edit `.env` file to customize settings:
- `HOST`: Server host (default: localhost)
- `PORT`: Server port (default: 8080)
- `REDACTED_STORAGE_PATH`: Path for encrypted/redacted files
- `RETRIEVED_STORAGE_PATH`: Path for temporarily retrieved files
- `LOG_LEVEL`: Logging level (INFO, DEBUG, WARNING, ERROR)
- `LOG_FILE`: Optional log file path

### 3. Run the Application
```bash
run_local.bat
```

This will:
- Activate the virtual environment
- Load environment variables from `.env`
- Clean up retrieved storage (ephemeral)
- Start the MCP Server (backend)
- Launch the Electron Client (UI)

### 4. Stop the Application
Close the Electron window and press any key in the terminal to exit.

## Project Structure
```
e:/redact/
├── venv/                    # Virtual environment (created by setup)
├── redacted_storage/        # Persistent encrypted storage
│   ├── case_1/
│   ├── case_2/
│   └── ...
├── retrieved_storage/       # Ephemeral decrypted storage
│   ├── case_1/
│   └── ...
├── mcp/
│   ├── client/             # Electron UI
│   ├── server/             # WebSocket backend
│   └── tools/              # Storage, redaction, retrieval tools
├── tests/                  # Integration tests
├── .env                    # Environment configuration
├── setup_env.bat          # Setup script
├── run_local.bat          # Run script
└── requirements.txt       # Python dependencies
```

## Troubleshooting

### Virtual environment not found
Run `setup_env.bat` first to create the environment.

### Port already in use
Change the `PORT` value in `.env` file or stop other applications using port 8080.

### Dependencies installation failed
Ensure Python 3.9+ is installed and accessible via `python` command.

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
