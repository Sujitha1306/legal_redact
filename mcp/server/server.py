import sys
import os

# Add project root to sys.path to allow imports from mcp.* and redact.py
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../"))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import asyncio
import json
import logging
import signal
import websockets

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Constants - read from environment or use defaults
HOST = os.getenv('HOST', 'localhost')
PORT = int(os.getenv('PORT', '8080'))

# Logging Setup
log_level = os.getenv('LOG_LEVEL', 'INFO')
log_file = os.getenv('LOG_FILE', None)

handlers = [logging.StreamHandler(sys.stdout)]
if log_file:
    handlers.append(logging.FileHandler(log_file))

logging.basicConfig(
    level=getattr(logging, log_level.upper()),
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=handlers
)
logger = logging.getLogger("MCP_Server")

async def handle_connection(websocket):
    """
    Handles a single WebSocket connection from the Electron Client.
    """
    from mcp.tools.logging_tool import get_logger
    log_tool = get_logger()
    
    logger.info(f"Client connected: {websocket.remote_address}")
    log_tool.log_websocket_event("CLIENT_CONNECTED", str(websocket.remote_address))
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                command = data.get('command', 'UNKNOWN')
                logger.info(f"Received command: {command}")
                
                response = {"status": "success"}

                # --- Command Routing ---
                if command == "HANDSHAKE":
                    response["message"] = "Ready"
                
                elif command == "LIST_CASES":
                    try:
                        # Import here to avoid circular dependencies if any, or move to top
                        from mcp.tools.storage import StorageTool
                        storage = StorageTool()
                        cases = storage.list_cases()
                        response["cases"] = cases
                    except Exception as e:
                        response["status"] = "error"
                        response["message"] = str(e)
                
                elif command == "CREATE_CASE":
                    try:
                        case_name = data.get('caseName')
                        if not case_name:
                            raise ValueError("Missing caseName")
                        
                        from mcp.tools.storage import StorageTool
                        storage = StorageTool()
                        storage.create_case(case_name)
                        
                        response["caseCreated"] = True
                        response["caseName"] = case_name
                        response["message"] = f"Case {case_name} created successfully"
                        
                    except Exception as e:
                        response["status"] = "error"
                        response["message"] = str(e)
                
                elif command == "UPLOAD":
                    try:
                        file_name = data.get('fileName')
                        file_data = data.get('fileData') # Base64
                        case_name = data.get('caseName')
                        
                        if not all([file_name, file_data, case_name]):
                            raise ValueError("Missing upload parameters")
                        
                        log_tool.log_upload(file_name, case_name, "started")
                        
                        from mcp.tools.redaction import RedactionTool
                        tool = RedactionTool()
                        result = tool.process_upload(file_name, file_data, case_name)
                        
                        log_tool.log_upload(file_name, case_name, "success")
                        log_tool.log_redaction(file_name, result.get('redacted_path', 'unknown'), "success")
                        
                        response["result"] = result
                        response["message"] = "File uploaded and redacted successfully."
                        
                    except Exception as e:
                        import traceback
                        tb = traceback.format_exc()
                        logger.error(f"Upload error: {e}\n{tb}")
                        response["status"] = "error"
                        response["message"] = f"Upload failed: {str(e)}"

                elif command == "LIST_FILES":
                    try:
                        case_name = data.get('caseName')
                        if not case_name:
                            raise ValueError("Missing caseName")
                            
                        from mcp.tools.storage import StorageTool
                        storage = StorageTool()
                        files = storage.list_files_in_case(case_name)
                        response["files"] = files
                        response["caseName"] = case_name
                    except Exception as e:
                        response["status"] = "error"
                        response["message"] = str(e)

                elif command == "RETRIEVE":
                    try:
                        file_name = data.get('fileName')
                        case_name = data.get('caseName')
                        password = data.get('password')
                        
                        if not all([file_name, case_name, password]):
                            raise ValueError("Missing retrieval parameters")
                        
                        log_tool.log_retrieval_request(file_name, case_name)
                        
                        from mcp.tools.retrieval import RetrievalTool
                        tool = RetrievalTool()
                        # Allow single file retrieval for atomic error handling
                        restored_path = tool.retrieve_file(file_name, case_name, password)
                        
                        log_tool.log_retrieval_success(file_name, restored_path)
                        log_tool.log_password_validation(True)
                        
                        response["restoredPath"] = restored_path
                        response["originalName"] = file_name
                        response["message"] = "File retrieved successfully."
                        
                    except Exception as e:
                        logger.error(f"Retrieval error: {e}")
                        log_tool.log_retrieval_failure(data.get('fileName', 'unknown'), str(e))
                        log_tool.log_password_validation(False)
                        response["status"] = "error"
                        response["message"] = f"Retrieval failed: {str(e)}"

                elif command == "CLEANUP":
                    try:
                        from mcp.tools.storage import StorageTool
                        from mcp.tools.logging_tool import get_logger
                        
                        storage = StorageTool()
                        log_tool = get_logger()
                        
                        file_count = storage.cleanup_retrieved_storage()
                        log_tool.log_cleanup("retrieved_storage", file_count)
                        
                        response["filesDeleted"] = file_count
                        response["message"] = f"Cleanup complete: {file_count} files deleted"
                        
                    except Exception as e:
                        logger.error(f"Cleanup error: {e}")
                        response["status"] = "error"
                        response["message"] = f"Cleanup failed: {str(e)}"

                else:
                    response["message"] = f"Unknown command: {command}"
                
                await websocket.send(json.dumps(response))
            except json.JSONDecodeError:
                logger.error("Invalid JSON received")
                await websocket.send(json.dumps({"status": "error", "message": "Invalid JSON"}))
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                await websocket.send(json.dumps({"status": "error", "message": str(e)}))
                
    except websockets.exceptions.ConnectionClosed:
        logger.info("Client disconnected")
        log_tool.log_websocket_event("CLIENT_DISCONNECTED")

async def main():
    """
    Main entrypoint for MCP Server.
    """
    logger.info(f"Starting MCP Server on ws://{HOST}:{PORT}")
    
    stop_event = asyncio.Future()
    
    # Signal handling for graceful shutdown (Docker/System)
    loop = asyncio.get_running_loop()
    try:
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, stop_event.set_result, None)
    except NotImplementedError:
        # Windows ProactorEventLoop does not support add_signal_handler
        logger.warning("Signal handling not supported on this platform/loop. Use Ctrl+C or kill to stop.")
        
    async with websockets.serve(handle_connection, HOST, PORT):
        await stop_event # Run forever until signal
        logger.info("Shutting down MCP Server...")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
