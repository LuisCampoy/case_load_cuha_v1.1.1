import os
import shutil

from src.utils import config as conf

def init_directories() -> None:
    '''
    Initialize data directories
    Args:
        None
    Returns:
        None
    '''
    os.makedirs(conf.OUTPUT_DIR, exist_ok=True)
    os.makedirs(conf.IMPORTED_FILES_DIR, exist_ok=True)
    os.makedirs(conf.IMPORTED_PDF_DIR, exist_ok=True)
    os.makedirs(conf.DATASET_ANALYSIS_DIR, exist_ok=True)
    os.makedirs(conf.PLOTS_DIR, exist_ok=True)

def clear_data_directories() -> None:
    '''
    Clear data directories
    Args:
        None
    Returns:
        None
    '''
    # Clear data/pdf directory
    if os.path.exists(conf.IMPORTED_PDF_DIR):
        shutil.rmtree(conf.IMPORTED_PDF_DIR)
    os.makedirs(conf.IMPORTED_PDF_DIR, exist_ok=True)

    # Clear data/files directory
    if os.path.exists(conf.IMPORTED_FILES_DIR):
        shutil.rmtree(conf.IMPORTED_FILES_DIR)
    os.makedirs(conf.IMPORTED_FILES_DIR, exist_ok=True)
