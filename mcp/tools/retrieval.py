import os
import logging
from mcp.tools.storage import StorageTool
import redact  # Refactored local module

logger = logging.getLogger("RetrievalTool")

class RetrievalTool:
    def __init__(self):
        self.storage = StorageTool()

    def retrieve_file(self, file_name, case_name, password):
        """
        Retrieves (decrypts) a file from redacted storage to retrieved storage.
        """
        try:
            # 1. Resolve Paths
            source_dir = self.storage.get_case_path(case_name, "redacted")
            source_path = os.path.join(source_dir, file_name)
            
            dest_dir = self.storage.get_case_path(case_name, "retrieved")
            
            # Validation
            if not os.path.exists(source_path):
                raise FileNotFoundError(f"File {file_name} not found in case {case_name}")

            logger.info(f"Attempting retrieval for {file_name} in {case_name}")

            # 2. Perform Decoding (Redaction Logic)
            # This handles key derivation and decryption
            restored_path = redact.perform_decoding(
                stego_path=source_path,
                output_dir=dest_dir,
                password_str=password
            )
            
            logger.info(f"Retrieval successful: {restored_path}")
            
            # Return relative path or absolute? Absolute is fine for local electron.
            return restored_path

        except Exception as e:
            logger.error(f"Retrieval failed for {file_name}: {e}")
            raise e
