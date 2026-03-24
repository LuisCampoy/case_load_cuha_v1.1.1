# File_helper Script
# Script created  10/10/2025
# Last updated 03/26/2026

import pandas as pd
from pathlib import Path
from typing import Union
from src.utils.logger import get_logger
import src.utils.config as conf

logger = get_logger(__name__)

def rename_file() -> None:
    '''
    Renames the imported excel file in data/files directory to a consistent name (data/files/Anesthesia_Appointme.xlsx).
    This ensures that the main script can always look for the same filename regardless of the original name of the imported file.
    Args:
        None
    Returns:
        None
    '''
    # Find the first Excel file in the imported files directory
    imported_files_path: Path = Path(conf.IMPORTED_FILES_DIR)
    excel_files: list[Path] = list(imported_files_path.glob('*.xlsx'))
    if not excel_files:
        logger.error("No Excel files found in the imported files directory.")
        return
    first_excel_file: Path = excel_files[0]
    target_file: Path = imported_files_path / 'Anesthesia_Appointme.xlsx'
    if first_excel_file != target_file:
        first_excel_file.rename(target_file)
        logger.info(f"Renamed {first_excel_file} to {target_file}")


def format_case_list(cases: list[str], limit: int = 10) -> str:
    '''
    Human friendly truncated list representation for logging.
    Args:
        cases (list[str]): List of case numbers
        limit (int): Maximum number of cases to display before truncation
    Returns:
        str: Formatted string of case numbers
    '''
    if len(cases) <= limit:
        return ', '.join(cases)
    return ', '.join(cases[:limit]) + f', ... (+{len(cases)-limit} more)'

def get_new_case_numbers(_df: pd.DataFrame, filepath: str) -> list:
    '''
    Compares case numbers and Appt Date between the imported DataFrame and the existing dataset.
    Identifies and returns a list of case numbers that are either:
    1. Not present in the existing dataset, OR
    2. Present but with a different Appt Date
    Args:
        _df (pd.DataFrame): The DataFrame containing imported data.
        filepath (str): The file path to the existing dataset CSV file (data/output).
    Returns:
        list: A list of case numbers (Consult Number) that are new or have different Appt Dates.
    '''
    # Prepare imported data: clean Consult Number and ensure Appt Date is in correct format
    imported_df: pd.DataFrame = _df[['Consult Number', 'Appt Date']].copy()
    imported_df['Consult Number'] = (
        imported_df['Consult Number']
        .dropna()
        .astype(float)
        .astype(int)
        .astype(str)
        .str.strip()
    )
    # Convert Appt Date to datetime for consistent comparison
    imported_df['Appt Date'] = pd.to_datetime(imported_df['Appt Date'], format=conf.DATE_FORMAT).dt.date
    imported_df: pd.DataFrame = imported_df.dropna()  # Drop rows with NaN values
    
    # Load existing dataset to get current case numbers and dates
    if not Path(filepath).is_file():
        logger.error(f"Dataset file not found: {filepath}")
        unique_cases: list = sorted(imported_df['Consult Number'].unique().tolist())
        logger.debug(f'✅ Found {len(unique_cases)} new case numbers (no existing dataset).')
        return unique_cases

    # Read and prepare existing dataset
    existing_dataset: pd.DataFrame = pd.read_csv(filepath)
    existing_df: pd.DataFrame = existing_dataset[['Consult Number', 'Appt Date']].copy()
    existing_df['Consult Number'] = (
        existing_df['Consult Number']
        .dropna()
        .astype(float)
        .astype(int)
        .astype(str)
        .str.strip()
    )
    existing_df['Appt Date'] = pd.to_datetime(existing_df['Appt Date'], format='mixed').dt.date
    existing_df: pd.DataFrame = existing_df.dropna()
    
    # Create sets of (Consult Number, Appt Date) tuples for comparison
    imported_pairs: set = set(zip(imported_df['Consult Number'], imported_df['Appt Date']))
    existing_pairs: set = set(zip(existing_df['Consult Number'], existing_df['Appt Date']))
    
    # Find pairs that are new (either new case number or existing case with different date)
    new_pairs: set = imported_pairs - existing_pairs
    
    # Extract unique case numbers from the new pairs
    new_custom_numbers: list = sorted(list(set(case_num for case_num, _ in new_pairs)))
    logger.debug(f'✅ Found {len(new_custom_numbers)} case numbers (new or with different Appt Date).')
    
    return new_custom_numbers

def save_analysis_dataset(directory:str, name:str, df: Union[pd.DataFrame, pd.Series], append: bool = False) -> None:
    '''
    Saves or appends the dataset to a CSV file.
    Args:
        directory (str): The directory where the file will be saved.
        name (str): The name of the CSV file.
        df (pd.DataFrame | pd.Series): The DataFrame or Series to save.
        append (bool): If True, appends to existing file. If False, overwrites. Default is False.
    Returns:
        None
    '''
    output_path: Path = Path(directory) / name
    
    if append and output_path.is_file():
        # Append mode: add new rows without rewriting the entire file
        df.to_csv(output_path, mode='a', header=False, index=False)
        logger.debug(f'Appended {len(df)} rows to: {output_path}')
    else:
        # Default mode: create new file or overwrite existing
        df.to_csv(output_path, index=False)
        logger.debug(f'Analysis dataset saved at: {output_path}')