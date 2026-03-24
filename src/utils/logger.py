'''
Logging configuration.
Provides centralized logging setup with file and console handlers
Environment Variables:
    LOG_LEVEL: Set console log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
               Default: INFO
'''

import logging
import os
from datetime import datetime
from pathlib import Path
from logging.handlers import TimedRotatingFileHandler
import src.utils.config as conf

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent.parent
LOGS_DIR = PROJECT_ROOT / 'logs'

# Configure logging format
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
DATE_FORMAT = conf.TIME_FORMAT
LOG_DATE_FORMAT = '%Y%m%d'

# Log rotation settings
LOG_ROTATION_WHEN = 'midnight'  # Rotate at midnight
LOG_ROTATION_INTERVAL = 1       # Every 1 day
LOG_BACKUP_COUNT = 7            # Keep 7 days of logs

# Get log level from environment variable or use default
LOG_LEVEL_NAME = os.getenv('LOG_LEVEL', 'INFO').upper()
LOG_LEVEL_MAP = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL
}
DEFAULT_LOG_LEVEL = LOG_LEVEL_MAP.get(LOG_LEVEL_NAME, logging.INFO)

# Track if logging has been initialized (singleton pattern)
_logging_initialized = False

def setup_logging(level: int = DEFAULT_LOG_LEVEL) -> None:
    '''
    Set up logging configuration.
    This function is idempotent - it can be called multiple times safely.
    Only the first call will configure logging; subsequent calls are ignored.
    Configures two handlers:
    - File handler: Writes ALL logs (DEBUG+) to rotating daily files
    - Console handler: Writes logs at specified level to stdout
    Args:
        level: Console logging level (default: from LOG_LEVEL env var or INFO)
    Returns:
        None
    Raises:
        OSError: If log directory cannot be created or accessed
    '''
    global _logging_initialized
    
    # Prevent duplicate initialization
    if _logging_initialized:
        return
    
    try:
        # Ensure logs directory exists
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
    except (OSError, PermissionError) as e:
        # Fallback to console-only logging if file logging fails
        print(f"Warning: Could not create logs directory: {e}")
        print("Logging will be console-only.")
        _configure_console_only_logging(level)
        _logging_initialized = True
        return
    
    # Create formatter
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)
    
    # Initialize file_handler to None to avoid unbound variable error
    file_handler = None
    file_handler_created = False
    
    try:
        # File handler - writes all logs with daily rotation
        log_filename = LOGS_DIR / f'app_{datetime.now().strftime(LOG_DATE_FORMAT)}.log'
        file_handler = TimedRotatingFileHandler(
            filename=log_filename,
            when=LOG_ROTATION_WHEN,
            interval=LOG_ROTATION_INTERVAL,
            backupCount=LOG_BACKUP_COUNT,
            encoding='utf-8'
        )
        file_handler.setLevel(LOG_LEVEL_NAME)  # Capture all levels in file
        file_handler.setFormatter(formatter)
        file_handler_created = True
    except (OSError, PermissionError) as e:
        print(f"Warning: Could not create file handler: {e}")
        print("File logging disabled. Console logging only.")
        file_handler_created = False
    
    # Console handler - writes to stdout at specified level
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(LOG_LEVEL_NAME)  # Capture INFO level at root level
    
    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()
    
    # Add handlers
    if file_handler_created and file_handler is not None:
        root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    _logging_initialized = True

def _configure_console_only_logging(level: int) -> None:
    '''
    Configure console-only logging as a fallback.  
    Args:
        level: Console logging level
    Returns:
        None
    '''
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()
    root_logger.addHandler(console_handler)

def get_logger(name: str) -> logging.Logger:
    '''
    Get a logger instance for a specific module.
    Automatically initializes logging on first call if not already configured.
    Args:
        name: Module name (typically __name__)
    Returns:
        logging.Logger: Configured logger instance for the specified module
    '''
    # Auto-initialize logging if not done yet
    if not _logging_initialized:
        setup_logging()
    
    return logging.getLogger(name)
