# csv_helper Script
# Script created  10/18/2025
# Last revision 01/29/2026

import pandas as pd
from datetime import datetime
from src.utils import config as conf
from src.utils.logger import get_logger
from pathlib import Path

logger = get_logger(__name__)

def check_update(df: pd.DataFrame) -> bool:
    '''
    Determine if the dataset needs updating based on the most recent 'Appt Date'.
    Returns True when:
      - File missing or empty
      - 'Appt Date' column missing or unparsable
      - Last recorded date differs from today's date
    Uses flexible parsing to accept multiple incoming date formats and normalizes to conf.DATE_FORMAT.
    Args:
        dataset_path (str): Path to the dataset CSV file
    Returns:
        bool: True if update is needed, False otherwise
    '''
    if df.empty:
        return True
    
    if 'Appt Date' not in df.columns:
        logger.error("'Appt Date' column missing from dataset.")
        return True

    # Parse dates robustly (accept existing mm/dd/YYYY or ISO formats) then normalize
    # Use robust parsing without infer_datetime_format for type stub compatibility
    parsed_dates = pd.to_datetime(df['Appt Date'], errors='coerce')
    if parsed_dates.isna().all():
        logger.warning("All 'Appt Date' values are invalid or unparsable.")
        return True

    last_date = parsed_dates.iloc[-1].date()
    today_date = datetime.now().date()
    needs_update = last_date != today_date
    logger.debug(f'Last dataset date: {last_date} | Today: {today_date} | Update needed: {needs_update}')
    return needs_update

def get_date(time_format: str = conf.DATE_FORMAT) -> str:
    '''
    Generates a timestamp for the backup file
    Args:
        time_format (str): The format string for the timestamp
    Returns:
        str: The current timestamp
    '''
    today: str = datetime.now().strftime(time_format)
    return today

class CSV:
    '''
    Class to handle CSV operations for the case load dataset.
    '''
    COLUMNS: list[str] = conf.DATASET_COLUMNS

    @classmethod
    def initialize_csv(cls, _df: str) -> None:
        '''
        Initializes the CSV file. saves the file onto a csv file in the output directory with the specified columns.
        Args:
            df (str): Path to the dataset file
            csv_file (str): Path to the CSV file
            
        Returns:
            None
        '''       
        # Creates a new CSV file with the specified columns (dataset columns)
        df: pd.DataFrame = pd.DataFrame(columns=cls.COLUMNS)

        # initializes a new dataset file in the output directory
        df.to_csv(_df, index=False)

        logger.info(f'Created new dataset file: {_df}')

    @classmethod
    def add_entry(cls, _df: pd.DataFrame) -> None:
        '''
        Appends new entries to the dataset CSV file without rewriting the entire file.
        Uses pandas append mode for efficient writing.
        Args:
            _df (pd.DataFrame): DataFrame containing the new entries to add
        Returns:
            None
        '''
        # Check if dataset file exists
        if not Path(conf.DATASET).is_file():
            logger.error(f"Dataset file not found: {conf.DATASET}")
            return
    
        # Skip if nothing to add
        if _df is None or _df.empty:
            logger.info("No new rows to add; skipping dataset update.")
            return

        # Create a copy to avoid modifying the original
        df_to_add = _df.copy()

        # Ensure df_to_add has required columns; add missing with empty values
        for col in cls.COLUMNS:
            if col not in df_to_add.columns:
                df_to_add[col] = ''

        # Reorder columns to match dataset structure
        df_to_add = df_to_add[cls.COLUMNS]

        # Normalize incoming 'Appt Date' values to datetime (preserve dtype for downstream math)
        # and convert to conf.DATE_FORMAT
        if 'Appt Date' in df_to_add.columns:
            df_to_add['Appt Date'] = pd.to_datetime(df_to_add['Appt Date'], errors='coerce').dt.strftime(conf.DATE_FORMAT)

        # Log a preview of case numbers
        if 'case number' in df_to_add.columns:
            logger.debug(f'Case Number column in final DataFrame (before append):\n{df_to_add["case number"].head()}')

        # Append new rows to existing file (mode='a' for append, header=False to skip column names)
        df_to_add.to_csv(conf.DATASET, mode='a', header=False, index=False)
        logger.debug(f'Appended {len(df_to_add)} new entries to the dataset file: {conf.DATASET}')