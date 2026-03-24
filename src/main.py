'''
This script updates a .csv dataset by checking daily on new patients, downloading their associated pdf files,
extracting relevant data, and appending it to the dataset.
It generates graphs and adds the new info to the dataset file in the output files directory.
'''
# Main Script: 
# Last updated: 03/24/2026

import pandas as pd
import time
from src.csv_helper import check_update
from src.dataset_helper import (load_or_init_dataset, 
                                generate_reports,
                                update_dataset) 
from src.file_helper import rename_file                         
from src.graph_helper import generate_plots
from src.input_helper import get_yes_no_input
from src.utils import config as conf
from src.utils.directory_helper import (init_directories,
                                        clear_data_directories)
from src.utils.logger import setup_logging, get_logger

def main() -> None:
    # start timer
    timer: float = time.time()

    # Setup logging
    setup_logging()
    global logger
    logger = get_logger(__name__)
    
    # Initialize directories
    logger.info('Initializing directories...')
    init_directories()

    # Rename imported excel file in data/files directory
    rename_file()
    logger.info('Renamed imported excel file to consistent name.')

    # Load or initialize dataset
    dataset: pd.DataFrame = load_or_init_dataset()

    # Determine if update is required
    update_needed: bool = check_update(dataset)
    logger.info(f'Update needed: {update_needed}')
    
    # If no update is due, prompt user whether to proceed with daily report
    if not update_needed:
        logger.info('No update needed today.')
        proceed: bool = get_yes_no_input('Do you want the reports only?', default=False)
        if not proceed:
            clear_data_directories()  # Clear data directories if user opts to exit
            logger.info('data directories cleared')
            logger.info('User opted to exit without daily summary... Good Bye!')
            logger.info(f'Total elapsed: {time.time() - timer:.2f}s')
            return
    else:   
        # If update is due, proceed with update
        update_dataset(timer)
        reports: bool = get_yes_no_input('Do you want the reports?', default=False)
        if not reports:
            clear_data_directories()  # Clear data directories if user opts to exit
            logger.info('data directories cleared')
            logger.info('User opted to exit without reports... Good Bye!')
            logger.info(f'Total elapsed: {time.time() - timer:.2f}s')
            return
    
    # Generate reports if we reach this point
    tuple_reports: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int] = generate_reports()
    generate_plots(tuple_reports)
    logger.info(f'Total time elapsed: {time.time() - timer:.2f}s')
