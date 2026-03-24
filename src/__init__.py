'''
Source Module - Core Analysis Functions
=======================================

This module contains all the core analysis functions 

Available modules:
- directory_helper: Functions to handle directory operations
- file_helper: Functions to handle file operations
- dataset_helper: Functions to create and manipulate datasets
- pdf_helper: Functions to extract data from PDFs
- connection_helper: Functions to connect to external services
- csv_helper: Functions to handle CSV operations
- graph_helper: Functions to generate graphs
- input_helper: Functions to handle user input
- main: Main analysis pipeline
'''
# Directory_helper functions
from .utils.directory_helper import (
    init_directories,
    clear_data_directories
)

# File helper functions
from .file_helper import (
    format_case_list,
    get_new_case_numbers,
    save_analysis_dataset,
    rename_file
)

# Dataset helper functions
from .dataset_helper import (
    load_or_init_dataset,
    update_dataset,
    generate_reports,
    integrity_check,
    normalize_numeric_to_string,
    create_new_cases_df,
    add_anesthesia_duration,
    add_extubation_time,
    is_afterhours,
    add_blank_column,
    parse_time_format,
    create_dataset,
    create_daily_dataset,
    create_anesthesia_hours_dataset,
    create_anesth_hours_result,
    create_anesth_hours_pivot
)

# PDF helper functions
from .pdf_helper import (
    extract_data_from_pdf,
    extract_case_info_pdf
)

# Connection helper functions
from .connection_helper import (
    connect_insight,
    get_anesthesia_appointment_info,
    get_pdfs
)

# CSV helper functions
from .csv_helper import (
    check_update,
    get_date
)

# Graph helper functions
from .graph_helper import (
    generate_plots,
    plot_anesthesia_hours,
    plot_caseload_graphs
)

# Input helper functions
from .input_helper import (
    get_yes_no_input,
    get_integer_input,
    get_choice_input
)

# Main analysis function
from .main import main

# Define what gets exported with "from src import *"
__all__ = [
    # File Helper
    'rename_file',
    'format_case_list',
    'get_new_case_numbers',
    'save_analysis_dataset',
    
    # Dataset Helper
    'load_or_init_dataset',
    'update_dataset',
    'generate_reports',
    'integrity_check',
    'normalize_numeric_to_string',
    'create_new_cases_df',
    'add_anesthesia_duration',
    'add_extubation_time',
    'is_afterhours',
    'add_blank_column',
    'parse_time_format',
    'create_dataset',
    'create_daily_dataset',
    'create_anesthesia_hours_dataset',
    'create_anesth_hours_result',
    'create_anesth_hours_pivot',

    # Directory Helper
    'init_directories',
    'clear_data_directories',
    
    # PDF Helper
    'extract_data_from_pdf',
    'extract_case_info_pdf',
    
    # Connection Helper
    'connect_insight',
    'get_anesthesia_appointment_info',
    'get_pdfs',
    
    # CSV Helper
    'check_update',
    'get_date',
    
    # Graph Helper
    'generate_plots',
    
    # Input Helper
    'get_yes_no_input',
    'get_integer_input',
    'get_choice_input',
    
    # Main
    'main'
]
