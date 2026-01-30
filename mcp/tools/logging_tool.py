import os
import logging
from datetime import datetime
from typing import Optional

class LoggingTool:
    """
    Centralized logging tool for the Secure Redaction System.
    Logs all operations to both console and a persistent file.
    """
    
    def __init__(self, log_file_path: Optional[str] = None):
        if log_file_path is None:
            # Determine project root dynamically
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.abspath(os.path.join(current_dir, "../../"))
            log_file_path = os.path.join(project_root, "system.log")
        
        self.log_file_path = log_file_path
        self._setup_logger()
    
    def _setup_logger(self):
        """
        Sets up the logger with both file and console handlers.
        """
        self.logger = logging.getLogger("SecureRedactionSystem")
        self.logger.setLevel(logging.INFO)
        
        # Avoid duplicate handlers if re-initialized
        if self.logger.handlers:
            return
        
        # File handler
        file_handler = logging.FileHandler(self.log_file_path, mode='a', encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def log_upload(self, file_name: str, case_name: str, status: str = "success"):
        """Log file upload event."""
        self.logger.info(f"UPLOAD | File: {file_name} | Case: {case_name} | Status: {status}")
    
    def log_redaction(self, file_name: str, redacted_path: str, status: str = "success"):
        """Log redaction operation."""
        self.logger.info(f"REDACTION | File: {file_name} | Output: {redacted_path} | Status: {status}")
    
    def log_storage(self, file_path: str, storage_type: str):
        """Log file storage event."""
        self.logger.info(f"STORAGE | Path: {file_path} | Type: {storage_type}")
    
    def log_retrieval_request(self, file_name: str, case_name: str, user: str = "unknown"):
        """Log retrieval request."""
        self.logger.info(f"RETRIEVAL_REQUEST | File: {file_name} | Case: {case_name} | User: {user}")
    
    def log_retrieval_success(self, file_name: str, restored_path: str):
        """Log successful retrieval."""
        self.logger.info(f"RETRIEVAL_SUCCESS | File: {file_name} | Restored: {restored_path}")
    
    def log_retrieval_failure(self, file_name: str, reason: str):
        """Log failed retrieval."""
        self.logger.warning(f"RETRIEVAL_FAILURE | File: {file_name} | Reason: {reason}")
    
    def log_password_validation(self, success: bool, attempt_count: int = 1):
        """Log password validation attempt."""
        status = "SUCCESS" if success else "FAILURE"
        self.logger.info(f"PASSWORD_VALIDATION | Status: {status} | Attempt: {attempt_count}")
    
    def log_cleanup(self, directory: str, file_count: int):
        """Log cleanup operation."""
        self.logger.info(f"CLEANUP | Directory: {directory} | Files Deleted: {file_count}")
    
    def log_error(self, operation: str, error_message: str):
        """Log error event."""
        self.logger.error(f"ERROR | Operation: {operation} | Message: {error_message}")
    
    def log_system_event(self, event: str, details: str = ""):
        """Log general system event."""
        self.logger.info(f"SYSTEM | Event: {event} | Details: {details}")
    
    def log_websocket_event(self, event_type: str, client_address: str = "unknown"):
        """Log WebSocket connection events."""
        self.logger.info(f"WEBSOCKET | Event: {event_type} | Client: {client_address}")

# Singleton instance for easy import
_logging_tool_instance = None

def get_logger():
    """Returns the singleton LoggingTool instance."""
    global _logging_tool_instance
    if _logging_tool_instance is None:
        _logging_tool_instance = LoggingTool()
    return _logging_tool_instance
