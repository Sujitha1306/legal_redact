import os
import shutil
import logging

logger = logging.getLogger("StorageTool")

class StorageTool:
    def __init__(self, root_storage_path=None, normal_storage_path=None):
        # Read from environment variables or use defaults
        if root_storage_path is None:
            root_storage_path = os.getenv('REDACTED_STORAGE_PATH')
            if root_storage_path is None:
                # Fallback to default relative path
                current_dir = os.path.dirname(os.path.abspath(__file__))
                project_root = os.path.abspath(os.path.join(current_dir, "../../"))
                root_storage_path = os.path.join(project_root, "redacted_storage")
            else:
                # Convert relative path to absolute
                if not os.path.isabs(root_storage_path):
                    current_dir = os.path.dirname(os.path.abspath(__file__))
                    project_root = os.path.abspath(os.path.join(current_dir, "../../"))
                    root_storage_path = os.path.join(project_root, root_storage_path)
        
        if normal_storage_path is None:
            normal_storage_path = os.getenv('RETRIEVED_STORAGE_PATH')
            if normal_storage_path is None:
                # Fallback to default relative path
                current_dir = os.path.dirname(os.path.abspath(__file__))
                project_root = os.path.abspath(os.path.join(current_dir, "../../"))
                normal_storage_path = os.path.join(project_root, "retrieved_storage")
            else:
                # Convert relative path to absolute
                if not os.path.isabs(normal_storage_path):
                    current_dir = os.path.dirname(os.path.abspath(__file__))
                    project_root = os.path.abspath(os.path.join(current_dir, "../../"))
                    normal_storage_path = os.path.join(project_root, normal_storage_path)

        self.root_storage_path = root_storage_path
        self.normal_storage_path = normal_storage_path
        self._ensure_directories()

    def _ensure_directories(self):
        """
        Ensures that the root and normal storage directories exist.
        Cases are created dynamically by users.
        """
        try:
            # 1. Root Storage (Persistent)
            if not os.path.exists(self.root_storage_path):
                logger.info(f"Creating root storage at {self.root_storage_path}")
                os.makedirs(self.root_storage_path, exist_ok=True)
            
            # 2. Normal Storage (Ephemeral)
            # Note: We don't delete here to avoid wiping mid-session if re-initialized.
            # Entrypoint handles the 'start-of-session' wipe.
            if not os.path.exists(self.normal_storage_path):
                logger.info(f"Creating normal storage at {self.normal_storage_path}")
                os.makedirs(self.normal_storage_path, exist_ok=True)

            # 3. Create default cases (1-5) if they don't exist
            # This ensures backward compatibility
            for i in range(1, 6):
                case_name = f"case_{i}"
                self.create_case(case_name, silent=True)
                
        except Exception as e:
            logger.error(f"Error initializing directories: {e}")
            raise

    def create_case(self, case_name, silent=False):
        """
        Creates a new case folder in both redacted and retrieved storage.
        
        Args:
            case_name: Name of the case (e.g., "case_6")
            silent: If True, don't log or raise errors if case already exists
        
        Returns:
            True if created, False if already exists
        """
        try:
            # Validate case name format
            if not case_name.startswith("case_"):
                raise ValueError("Case name must start with 'case_'")
            
            redacted_path = os.path.join(self.root_storage_path, case_name)
            retrieved_path = os.path.join(self.normal_storage_path, case_name)
            
            # Check if already exists
            if os.path.exists(redacted_path) and os.path.exists(retrieved_path):
                if not silent:
                    logger.info(f"Case {case_name} already exists")
                return False
            
            # Create directories
            os.makedirs(redacted_path, exist_ok=True)
            os.makedirs(retrieved_path, exist_ok=True)
            
            if not silent:
                logger.info(f"Created case: {case_name}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating case {case_name}: {e}")
            raise

    def list_cases(self):
        """
        Returns a list of available case names.
        """
        try:
            # We treat root_storage as the source of truth for cases
            items = os.listdir(self.root_storage_path)
            cases = [item for item in items if os.path.isdir(os.path.join(self.root_storage_path, item)) and item.startswith("case_")]
            cases.sort()
            return cases
        except Exception as e:
            logger.error(f"Error listing cases: {e}")
            return []

    def get_case_path(self, case_name, storage_type="redacted"):
        """
        Securely returns the absolute path for a case folder.
        storage_type: 'redacted' or 'retrieved'
        """
        if storage_type == "redacted":
            base = self.root_storage_path
        elif storage_type == "retrieved":
            base = self.normal_storage_path
        else:
            raise ValueError("Invalid storage_type")

        # Basic path traversal protection
        sanitized_case = os.path.basename(case_name)
        if sanitized_case != case_name:
             raise ValueError("Invalid case name")

        target_path = os.path.join(base, sanitized_case)
        if not os.path.exists(target_path):
             raise ValueError(f"Case {case_name} does not exist")
             
        return target_path

    def list_files_in_case(self, case_name):
        """
        Lists files in a specific redacted case folder.
        """
        try:
            path = self.get_case_path(case_name, "redacted")
            files = [f for f in os.listdir(path) if os.path.isfile(os.path.join(path, f))]
            files.sort()
            return files
        except Exception as e:
            logger.error(f"Error listing files in {case_name}: {e}")
            return []
    
    def cleanup_retrieved_storage(self):
        """
        Deletes all files in the retrieved storage directory.
        This is called when the application exits to ensure no sensitive data persists.
        Returns the number of files deleted.
        """
        try:
            file_count = 0
            
            if not os.path.exists(self.normal_storage_path):
                logger.info("Retrieved storage directory does not exist, nothing to clean")
                return 0
            
            # Walk through all case folders and delete files
            for root, dirs, files in os.walk(self.normal_storage_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    try:
                        os.remove(file_path)
                        file_count += 1
                        logger.debug(f"Deleted: {file_path}")
                    except Exception as e:
                        logger.error(f"Failed to delete {file_path}: {e}")
            
            logger.info(f"Cleanup complete: {file_count} files deleted from retrieved storage")
            return file_count
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            raise
