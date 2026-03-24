# dataset_helper Script
# Script created  10/10/2025
# Last updated 03/03/2026

import numpy as np
import pandas as pd
import time

from datetime import datetime
from pathlib import Path
from typing import Union, Any

from src.connection_helper import connect_insight, get_pdfs
from src.csv_helper import CSV
from src.file_helper import format_case_list, get_new_case_numbers, save_analysis_dataset
from src.input_helper import get_integer_input, get_choice_input
from src.pdf_helper import extract_case_info_pdf

from src.utils import config as conf
from src.utils.logger import get_logger

logger = get_logger(__name__)

def load_or_init_dataset() -> pd.DataFrame:
    '''
    Load existing dataset or initialize a new one if file doesn't exist
    Args:
      None. 
    Returns:
      DataFrame (possibly empty).
    '''
    if Path(conf.DATASET).exists():
        df = pd.read_csv(conf.DATASET)
        logger.info(f'Dataset file found: {conf.DATASET} ({len(df)} rows)')
        return df
    
    logger.warning('Dataset file not found. Initializing new dataset...')
    CSV.initialize_csv(conf.DATASET)
    logger.info(f'New dataset file created at: {conf.DATASET}')
    return pd.DataFrame(columns=conf.DATASET_COLUMNS)

def update_dataset(timer: float) -> None:
    '''
    Update the dataset by importing new cases and merging with PDF-extracted info.
    This function handles the entire update process including data extraction, merging, and saving.
    Args:
        timer: float. The timer started at the beginning of the main function for elapsed time logging.
    Returns:
        None.
    '''
    logger.info('Importing source dataset from data/files directory...')
    imported_df: pd.DataFrame = connect_insight(conf.FILENAME)

    new_cases: list[str] = get_new_case_numbers(imported_df, conf.DATASET)

    # No new cases detected, prompt user for daily summary/ report
    if not new_cases:
        logger.info('No new cases detected...')
        return
    
    # New cases detected - proceed with full update
    logger.info(f'{len(new_cases)} new cases: {format_case_list(new_cases)}')
    
    # Download PDFs only for new cases onto the specified directoryy
    logger.info('Downloading PDFs for new cases (fast mode)...')
    get_pdfs(new_cases, conf.IMPORTED_PDF_DIR, fast_mode=True, max_workers=8)

    # Extract PDF info for new cases
    logger.info('Extracting PDF data...')
    start_pdf: float = time.time()
    pdf_info: pd.DataFrame = extract_case_info_pdf(new_cases, conf.IMPORTED_PDF_DIR)
    logger.info(f'PDF extraction completed in {time.time() - start_pdf:.2f}s')
    logger.debug(f'PDF info head:\n{pdf_info.head()}')

    # Save pdf_info to csv for analysis
    save_analysis_dataset(conf.OUTPUT_DIR, 'pdf_info.csv', pdf_info)

    # Build final augmented dataset for new cases only
    logger.info('Merging new case data into final dataset...')
    final_df: pd.DataFrame = create_dataset(imported_df, new_cases, pdf_info)

    # Append new entries to the main dataset
    CSV.add_entry(final_df)
    logger.info('Final Dataset append complete.')
    logger.debug(f'New rows tail:\n{final_df.tail()}')

def generate_reports() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    '''
    Generate daily caseload and anesthesia hours reports.
    This is the common code block that gets executed after dataset updates.
    '''
    # Build daily caseload summary
    logger.info('Building daily caseload dataset...')
    pivot_dataset: tuple[pd.DataFrame, pd.DataFrame, int, str] = create_daily_dataset()
    logger.info('Daily caseload dataset created successfully.')
    daily_caseload_pivot_df: pd.DataFrame = pivot_dataset[1]
    month: int = pivot_dataset[2]
    hospital: str = pivot_dataset[3] 
    logger.info(f'Month: {month} hospital: {hospital}\npreview:\n{daily_caseload_pivot_df}')
    save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'daily_caseload_month: {month}_hosp: {hospital}.csv', daily_caseload_pivot_df)

    # Build anesthesia/hours dataset
    logger.info('Generating anesthesia hours dataset...')

    # Read dataset starting from 01/01/year (conf.YEAR) 
    df_updated = pd.read_csv(conf.DATASET, parse_dates=['Appt Date'])
    df_updated = df_updated[pd.to_datetime(df_updated['Appt Date']).dt.year == int(conf.YEAR)]
    logger.debug(f'Updated dataset read with {len(df_updated)} entries for year {conf.YEAR}.')
    # filter for the month
    df_updated = df_updated[pd.to_datetime(df_updated['Appt Date']).dt.month == month]
    logger.debug(f'Updated dataset filtered for month {month} with {len(df_updated)} entries.')
    # filter for hospital
    df_updated = df_updated[df_updated['Hospital Name'] == hospital]
    logger.debug(f'Updated dataset filtered for hospital {hospital} with {len(df_updated)} entries.')

    logger.debug(f'Updated dataset read for anesthesia hours report for hospital {hospital} with {len(df_updated)} entries.')
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'updated_dataset_for_anesthesia_hours_month: {month}_hosp: {hospital}.csv', df_updated)

    anesthesia_hours_tuple: tuple[int, pd.DataFrame, pd.DataFrame, pd.DataFrame] = create_anesthesia_hours_dataset(df_updated, hospital)
    df_grouped: pd.DataFrame = anesthesia_hours_tuple[3]
    anes_hours_pivot_df: pd.DataFrame = anesthesia_hours_tuple[2]
    logger.info('Anesthesia_hours dataset created successfully.')
    logger.debug(f'Preview:\n{anes_hours_pivot_df.head()}')
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'anesthesia_hours_hosp: {hospital}.csv', df_grouped)
    save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'anesthesia_hours_pivot_hosp: {hospital}.csv', anes_hours_pivot_df)
    
    # Calculate totals
    anesthesia_hours_result: float = create_anesth_hours_result(anesthesia_hours_tuple)
    logger.info(f'Anesthesia hours total: {anesthesia_hours_result}')
    
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'anesthesia_hours_total_hosp: {hospital}.csv', pd.DataFrame({'Total Anesthesia Hours': [anesthesia_hours_result]}))

    anesthesia_hours_pivot: pd.DataFrame = create_anesth_hours_pivot(anesthesia_hours_tuple[3])
    logger.info(f'Anesthesia hours pivot preview:\n{anesthesia_hours_pivot.head()}')

    return daily_caseload_pivot_df, df_grouped, anesthesia_hours_pivot, month

def integrity_check(_df: pd.Series, _df2: pd.Series) -> Union[bool, pd.Series]:
    '''
    Check integrity between pdf_info.csv and debug_new_cases_dataset_segment.csv.
    Logs warnings if the number of rows differ or if there are mismatches in case numbers.
    Args:
        _df: pd.Series - Series from the first dataframe to check
        _df2: pd.Series - Series from the second dataframe to check against
    Returns:
        bool or pd.Series: True if integrity is maintained, otherwise a Series of missing case numbers from _df2
    '''
    # Normalize both series to string for comparison
    normalized_df1: pd.Series = normalize_numeric_to_string(_df, 'Case Number (Patient)')
    normalized_df2: pd.Series = normalize_numeric_to_string(_df2, 'case_number')

    # Identify case numbers in _df2 (pdf_info) that are missing from _df (new_cases)
    missing_cases: pd.Series = normalized_df2[~normalized_df2.isin(normalized_df1)]
    
    if not missing_cases.empty:
        logger.warning('Data integrity check: Mismatches detected between datasets.')
        logger.warning(f'  debug_new_cases_dataset_segment.csv rows: {len(_df)}')
        logger.warning(f'  debug_pdf_info.csv rows: {len(_df2)}')
        logger.warning(f'  Missing Case Numbers in new_cases_df: {missing_cases.tolist()}')
        logger.warning(f'  Total missing cases: {len(missing_cases)}')
        return missing_cases
    else:
        logger.debug('Data integrity check passed: All case numbers match between datasets.')
        return True

def normalize_numeric_to_string(series: pd.Series, label: str) -> pd.Series:  
    '''
    Converts a numeric-like series to pandas StringDtype for safe matching.
    Args:
        series (pd.Series): The input series to normalize
        label (str): Label for logging purposes
    Returns:
        pd.Series: The normalized series as StringDtype
    '''
    try:
        normalized = (
            pd.to_numeric(series, errors='coerce')
            .astype('Int64')
            .astype('string')
        )
    except Exception as e:
        logger.warning(f'Could not normalize {label} to numeric strings: {e}. Using string conversion.')
        normalized = series.astype('string')

    nulls = normalized.isna().sum()
    if nulls:
        logger.debug(f'{label} normalization produced {nulls} <NA> values.')

    return normalized

def create_new_cases_df(_df: pd.DataFrame, _lst: list[str]) -> pd.DataFrame:
    '''
    Filter imported_df to only rows matching the new_cases list (Consult Numbers).
    Args:
        df (pd.DataFrame): The full imported dataset
        lst (list[str]): List of consult numbers to filter for
    Returns:
        pd.DataFrame: Filtered dataset containing only new cases
    '''
    df_copy = _df.copy()
    
    # Normalize Consult Number column to integers then strings for consistent matching
    try:
        df_copy['Consult Number'] = (
            df_copy['Consult Number']
            .astype(float)
            .astype(int)
            .astype(str)
        )
    except (ValueError, TypeError) as e:
        logger.warning(f'Could not normalize Consult Number to int: {e}. Using as-is.')
        df_copy['Consult Number'] = df_copy['Consult Number'].astype(str)
    
    # Normalize the input list (convert to int then string for consistency)
    normalized_list = []
    for item in _lst:
        try:
            normalized_list.append(str(int(float(item))))
        except (ValueError, TypeError):
            normalized_list.append(str(item).strip())
    
    logger.debug(f'Sample from df Consult Numbers: {df_copy["Consult Number"].head().tolist()}')
    logger.debug(f'Sample from new_cases list: {normalized_list[:5]}')
    
    # Filter to matching rows
    filtered_df = df_copy[df_copy['Consult Number'].isin(normalized_list)].copy()
    
    logger.info(f'Filtered new cases dataset to {len(filtered_df)} rows from {len(_df)} total imported rows.')
    
    if filtered_df.empty:
        logger.warning('No matching Consult Numbers found!')
        logger.warning(f'  Unique Consult Numbers in data: {df_copy["Consult Number"].unique()[:10].tolist()}')
        logger.warning(f'  Looking for: {normalized_list[:10]}')

    return filtered_df

def add_anesthesia_duration(_df: pd.DataFrame, duration: pd.DataFrame) -> pd.DataFrame:
    '''
    Adds column "Anesthesia Duration"
    Args:
        _df (pd.DataFrame): The main dataset
        duration (pd.DataFrame): The anesthesia duration information
    Returns:
        pd.DataFrame: The merged dataset with PDF info added
    '''
    # Validate required columns exist before processing
    if 'Case Number (Patient)' not in _df.columns:
        logger.error('Required column "Case Number (Patient)" not found in main dataset.')
        raise KeyError('Missing required column: Case Number (Patient)')
    
    if 'case_number' not in duration.columns or 'anesthetic_time' not in duration.columns:
        logger.error('Required columns not found in duration dataset. Need "case_number" and "anesthetic_time".')
        raise KeyError('Missing required columns in duration dataset')
    
    df_copy: pd.DataFrame = _df.copy()
    duration_copy: pd.DataFrame = duration.copy()

    # Normalize case numbers to strings for consistent matching
    normalized_case_numbers: pd.Series = normalize_numeric_to_string(
        df_copy['Case Number (Patient)'],
        'Case Number (Patient)'
    )
    # Update df_copy with normalized case numbers
    df_copy['Case Number (Patient)'] = normalized_case_numbers

    # Normalize duration case numbers to strings for consistent matching
    normalized_duration_numbers: pd.Series = normalize_numeric_to_string(
        duration_copy['case_number'],
        'case_number'
    )
    # Update duration_copy with normalized case numbers
    duration_copy['case_number'] = normalized_duration_numbers

    # Add "Anesthesia Duration" column to _df with info from duration['anesthetic_time'] by mapping case_number
    duration_map = dict(zip(duration_copy['case_number'], duration_copy['anesthetic_time']))
    df_copy['Anesthesia Duration'] = df_copy['Case Number (Patient)'].map(duration_map)
    
    matched_count = df_copy['Anesthesia Duration'].notna().sum()
    total_count = len(df_copy)
    logger.info(f'Added "Anesthesia Duration" to dataset for {matched_count}/{total_count} entries.')
    
    if matched_count == 0:
        logger.warning('No matching case numbers found. Anesthesia Duration will be empty for all entries.')

    return df_copy

def add_extubation_time(_df: pd.DataFrame, extubation: pd.DataFrame) -> pd.DataFrame:
    '''
    Adds column "extubation_time" based on information from PDF extraction.
    Args:
        _df (pd.DataFrame): The main dataset
        extubation (pd.DataFrame): The extubation time information from pdf info
    Returns:
        pd.DataFrame: The merged dataset with extubation time added
    '''
    # Validate required columns exist before processing
    if 'Case Number (Patient)' not in _df.columns:
        logger.error('Required column "Case Number (Patient)" not found in main dataset.')
        raise KeyError('Missing required column: Case Number (Patient)')
    
    if 'case_number' not in extubation.columns or 'extubation_time' not in extubation.columns:
        logger.error('Required columns not found in extubation dataset. Need "case_number" and "extubation_time".')
        raise KeyError('Missing required columns in extubation dataset')
    
    df_copy: pd.DataFrame = _df.copy()
    extubation_copy: pd.DataFrame = extubation.copy()

    # Normalize case numbers to strings for consistent matching
    normalized_case_numbers: pd.Series = normalize_numeric_to_string(
        df_copy['Case Number (Patient)'],
        'Case Number (Patient)'
    )
    # Update df_copy with normalized case numbers
    df_copy['Case Number (Patient)'] = normalized_case_numbers

    # Normalize extubation case numbers to strings for consistent matching
    normalized_extubation_numbers: pd.Series = normalize_numeric_to_string(
        extubation_copy['case_number'],
        'case_number'
    )
    # Update extubation_copy with normalized case numbers
    extubation_copy['case_number'] = normalized_extubation_numbers

    # Add "extubation_time" column to _df with info from extubation['extubation_time'] by mapping case_number
    extubation_map = dict(zip(extubation_copy['case_number'], extubation_copy['extubation_time']))
    df_copy['extubation_time'] = df_copy['Case Number (Patient)'].map(extubation_map)
    
    matched_count = df_copy['extubation_time'].notna().sum()
    total_count = len(df_copy)
    logger.info(f'Added "extubation_time" to dataset for {matched_count}/{total_count} entries.')
    
    if matched_count == 0:
        logger.warning('No matching case numbers found. extubation_time will be empty for all entries.')

    return df_copy

def is_afterhours(df: pd.DataFrame) -> pd.DataFrame:
    '''
    Determines if the extubation time is after hours 
    (later than 5PM or earlier than 8AM, or anytime during Saturday or Sunday)
    Adds this pd.Series to the main dataset as a new column "after 5pm-8am"
    Args:
        time (pd.Series): The extubation time in HH:MM format
        df (pd.DataFrame): The main dataset
    Returns:
        pd.DataFrame: The main dataset with an added column "after 5pm-8am" indicating after hours status
    '''
    time: pd.Series = df['extubation_time'].copy()

    def check(t: str) -> bool:
        '''
        Check if a given time string is after hours.
        Args:
            t (str): Time string in HH:MM format
        Returns:
            bool: True if after hours, False otherwise
        '''
        if t is None or (isinstance(t, float) and pd.isna(t)):
            return False
        if not isinstance(t, str):
            return False
        t = t.strip()
        if not t:
            return False
        # Expect HH:MM; ignore malformed values
        try:
            tt = datetime.strptime(t, "%H:%M").time()
        except ValueError:
            return False
        start = datetime.strptime(conf.AFTERHOURS_START_TIME, "%H:%M").time()
        end = datetime.strptime(conf.AFTERHOURS_END_TIME, "%H:%M").time()
        return tt >= start or tt <= end

    after_hours_series: pd.Series = time.apply(check)
    logger.info(f'Determined after hours status for {len(time)} entries.')
    logger.debug(f'After hours status preview:\n{after_hours_series.head()}')
    
    # Add the series to the main dataset
    df['after 5pm-8am'] = after_hours_series.values
    logger.debug(f'Added "after 5pm-8am" column to dataset.')

    return df

def add_blank_column(df: pd.DataFrame) -> pd.DataFrame:
    '''
    Adds a blank column "scheduling info" in between after 5pm-8am and the next column to match the dataset.
    Args:
        df (pd.DataFrame): The main dataset
    Returns:
        pd.DataFrame: The dataset with an added blank column "scheduling info"
    '''
    df_copy: pd.DataFrame = df.copy()
    loc = df_copy.columns.get_loc('after 5pm-8am')
    if isinstance(loc, slice):
        insert_at = loc.stop if loc.stop is not None else len(df_copy.columns)
    elif isinstance(loc, (list, pd.Index, np.ndarray)):
        insert_at = int(loc[0]) + 1 if len(loc) else len(df_copy.columns)
    else:
        insert_at = int(loc) + 1
    df_copy.insert(insert_at, 'scheduling info', '')
    logger.info('Added blank column "scheduling info" to match the dataset.')
    return df_copy

def parse_time_format(time_str) -> Any:
    '''
    Parse time strings in various formats to timedelta.
    Supports: M:SS, MM:SS, H:MM:SS, HH:MM:SS, HHH:MM:SS
    Returns pd.NaT for missing or malformed values.
    '''
    if pd.isna(time_str):
        return pd.NaT
    try:
        parts = str(time_str).strip().split(':')
        
        if len(parts) == 2:
            # M:MM or HH:MM format - treat first part as hours
            hours, minutes = int(parts[0]), int(parts[1])
            return pd.Timedelta(hours=hours, minutes=minutes)
        elif len(parts) == 3:
            # H:MM:SS or HH:MM:SS format - treat first part as hours
            hours, minutes, seconds = int(parts[0]), int(parts[1]), int(parts[2])
            return pd.Timedelta(hours=hours, minutes=minutes, seconds=seconds)
        else:
            return pd.NaT
    except (ValueError, AttributeError):
        return pd.NaT

def create_dataset(df: pd.DataFrame, lst: list[str], pdf_df: pd.DataFrame) -> pd.DataFrame:
    '''
    Build the final dataset for the new cases by merging source data with PDF-extracted info.
    Args:
        df (pd.DataFrame): The DataFrame containing imported dataset from Cornell website (insights) in data/files directory.
        lst (list[str]): List of new consult numbers to process.
        pdf_df (pd.DataFrame): The DataFrame containing PDF-extracted data (anesthesia duration and extubation time).
    Returns:
        pd.DataFrame: The merged and augmented dataset for new cases.
    '''
    # Create new cases dataset
    new_cases_df: pd.DataFrame = create_new_cases_df(df, lst)
    logger.debug(f'New cases DataFrame created')

    # Save new_cases_df for debugging if debug mode is enabled
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.OUTPUT_DIR, 'debug_new_cases_dataset_segment.csv', new_cases_df)

    # Ensure data integrity between PDF info and new cases dataset
    # Compare case_number and Case Number (Patient) columns for mismatches
    integrity_result: Union[bool, pd.Series] = integrity_check(new_cases_df['Case Number (Patient)'], pdf_df['case_number'])
    
    # Handle integrity check results
    if isinstance(integrity_result, pd.Series):
        logger.warning(f'Data integrity issues detected. {len(integrity_result)} case(s) with mismatches.')
        logger.warning('Adding blank rows for missing case numbers to maintain alignment with PDF data.')
        save_analysis_dataset(conf.OUTPUT_DIR, 'debug_integrity_mismatches.csv', integrity_result)
        
        # Add blank rows for missing case numbers
        for missing_case in integrity_result:
            blank_row = pd.DataFrame({
                'Case Number (Patient)': [missing_case]
            })
            # Fill other columns with NaN/empty values
            for col in new_cases_df.columns:
                if col != 'Case Number (Patient)':
                    blank_row[col] = [np.nan if new_cases_df[col].dtype in ['float64', 'int64'] else '']
            
            new_cases_df = pd.concat([new_cases_df, blank_row], ignore_index=True)
        
        logger.info(f'Added {len(integrity_result)} blank row(s) for missing case numbers.')
        logger.info(f'Updated new_cases_df now has {len(new_cases_df)} rows.')

    else:
        logger.info('Data integrity check passed successfully.')

    # Add Anesthesia Duration from pdf_info
    expanded_duration_df: pd.DataFrame = add_anesthesia_duration(new_cases_df, pdf_df[['anesthetic_time', 'case_number']])

    # save expanded_df (debugging)
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.OUTPUT_DIR, 'debug_expanded_dataset_segment_w_duration.csv', expanded_duration_df)
    logger.debug(f'expanded dataset rows: {len(expanded_duration_df)}')
    logger.debug(f'expanded dataset columns: {expanded_duration_df.columns.tolist()}')
    logger.debug(f'pdf_df columns are: {pdf_df.columns.tolist()} with {len(pdf_df)} rows.')

    # Add extubation time from pdf_info
    expanded_extubation_df: pd.DataFrame = add_extubation_time(expanded_duration_df, pdf_df[['extubation_time', 'case_number']])

    # save expanded_df (debugging)
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.OUTPUT_DIR, 'debug_expanded_dataset_segment_w_extubation.csv', expanded_extubation_df)
    logger.debug(f'expanded dataset rows (after extubation added): {len(expanded_extubation_df)}')
    logger.debug(f'expanded dataset columns (after extubation added): {expanded_extubation_df.columns.tolist()}')

    # Add Afterhours column using the merged extubation_time
    augmented_df: pd.DataFrame = is_afterhours(expanded_extubation_df)

    # save augmented_df (debugging)
    if conf.DEBUG_MODE:
        debug_final_path: Path = Path(conf.OUTPUT_DIR) / 'debug_augmented_dataset_segment_w_afterhours.csv'
        augmented_df.to_csv(debug_final_path, index=False)
        logger.debug(f'augmented_df saved for debugging at: {debug_final_path}')
    logger.info(f'Augmented dataset rows (afterhours added): {len(augmented_df)}')
    logger.debug(f'Final dataset columns: {augmented_df.columns.tolist()}')

    # Save augmented_df (debugging)
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.OUTPUT_DIR, 'debug_augmented_dataset_segment_w_afterhours.csv', augmented_df)          
    
    logger.debug(f'Final dataset columns: {augmented_df.columns.tolist()}')

    # Add blank scheduling info column to match dataset structure
    final_added_dataset:pd.DataFrame = add_blank_column(augmented_df)
    logger.info(f'Final dataset rows (with blank "scheduling info"): {len(final_added_dataset)}')
    logger.debug(f'Final dataset columns: {final_added_dataset.columns.tolist()}')
    
    return final_added_dataset

def create_daily_dataset() -> tuple[pd.DataFrame, pd.DataFrame, int, str]:
    '''
    Create a DataFrame with counts of cases per Appt Type, Hospital Name, Appt Date, and Day of the week.
    Group by these columns and count the occurrences
    Aggregate the data
    Args: 
        None - prompts user for month and hospital input
    Returns:   
        tuple[pd.DataFrame, pd.DataFrame, int, str] - the aggregated caseload dataset (caseload_df, pivot_df, month, hospital)
    '''
    # Get validated month input
    month: int = get_integer_input('Enter month number', min_value=1, max_value=12)
    
    # Get validated hospital input
    hospital_choices = {'1': conf.HOSPITAL[0], '2': conf.HOSPITAL[1]}
    hospital: str = get_choice_input('Select hospital:', hospital_choices)
    year: str = conf.YEAR
    
    logger.info(f'Generating daily caseload dataset for month {month}/ {year} and hospital {hospital}.')

    # Read dataset starting from 01/01/year (conf.YEAR)
    df: pd.DataFrame = pd.read_csv(conf.DATASET, parse_dates=['Appt Date'])
    df: pd.DataFrame = df[pd.to_datetime(df['Appt Date']) >= pd.to_datetime(f'01/01/{year}')]
    logger.debug(f'dataset read from main dataset for the month of {month}/ {year} with {len(df)} entries.')

    # Ensude Appt Date is datetime format and follows conf.DATE_FORMAT
    df['Appt Date'] = pd.to_datetime(df['Appt Date'], errors='coerce').dt.strftime(conf.DATE_FORMAT)
    logger.debug(f'Converted Appt Date to datetime format with conf.DATE_FORMAT: {conf.DATE_FORMAT}')

    # Create a dataframe grouped by Appt Type and Hospital Name with counts
    caseload_df: pd.DataFrame = df.groupby(['Appt Type', 'Hospital Name']).size().reset_index(name='Number of Cases')
    logger.debug(f'Caseload grouped by Appt Type and Hospital Name with {len(caseload_df)} entries.')
    logger.debug(f'Caseload DataFrame head:\n{caseload_df.head()}')
    
    # Filter for monthly and year data
    _df: pd.DataFrame = df[(pd.to_datetime(df['Appt Date']).dt.month == month) & (pd.to_datetime(df['Appt Date']).dt.year == int(year))].copy()
    logger.debug(f'Filtered dataset for month {month}/ {year} with {len(_df)} entries.')

    # Filter by Hospital Name 
    _df: pd.DataFrame = _df[_df['Hospital Name'] == hospital]
    logger.debug(f'Filtered dataset for hospital {hospital} for year {year} and month {month} with {len(_df)} entries.')
    logger.debug(f'Filtered by hospital dataset preview:\n{_df.head()}')
    
    # Build service counts using pivot table
    pivot_df: pd.DataFrame = (
        _df
        .groupby(['Day of the Week', 'Appt Type'])
        .size()
        .unstack('Appt Type', fill_value=0)
        .reset_index()
    )
    logger.debug(f'Pivoted daily caseload data with {len(pivot_df)} entries.')
    logger.debug(f'Pivoted DataFrame tail: \n{pivot_df.tail()}')

    # Guarantee all services exist as columns; add missing with 0
    for service in conf.SERVICE:
        if service not in pivot_df.columns:
            pivot_df[service] = 0
    
    # Sort by day of the week to ensure Monday-first ordering
    day_order: list = conf.WEEKDAYS_ORDER
    pivot_df['Day of the Week'] = pd.Categorical(pivot_df['Day of the Week'], categories=day_order, ordered=True)
    pivot_df = pivot_df.sort_values('Day of the Week').reset_index(drop=True)
    
    # Reorder columns: Appt Date, Day, services
    ordered_cols: list = ['Day of the Week'] + conf.SERVICE
    pivot_df: pd.DataFrame = pivot_df[ordered_cols]
    
    # Convert counts to int safely
    for service in conf.SERVICE:
        pivot_df[service] = pivot_df[service].astype(int)
    logger.debug(f'Converted service counts to integers for services: {conf.SERVICE}')
    
    # Add total column
    pivot_df['total'] = pivot_df[conf.SERVICE].sum(axis=1)
    logger.debug('Added total column to caseload dataset.')

    logger.debug(f'total columns only')
    logger.debug(pivot_df[['Day of the Week', 'total']])
    
    logger.debug(f'Created caseload dataset with {len(caseload_df)} summary entries and {len(pivot_df)} daily rows.')
    logger.debug(f'Caseload (by Appt Type & Hospital) preview:\n{caseload_df.head()}')
    logger.debug(f'Daily pivot preview:\n{pivot_df.head()}')
    
    return caseload_df, pivot_df, month, hospital

def create_anesthesia_hours_dataset(df: pd.DataFrame, hospital: str) -> tuple[int, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    '''
    The function accepts a full dataset (df) and a specific hospital name (hospital),
    then returns a processed DataFrame containing aggregated anesthesia duration totals.
    Args:
        df (pd.DataFrame): The main dataset
        hospital (str): The hospital name to filter the dataset
    Returns:
        tuple[int, pd.DataFrame, pd.DataFrame, pd.DataFrame]: Tuple containing dataframes for lvt_number,
        filtered data, pivot table, and grouped data.
    '''
    # Create dataset with only relevant columns
    df_filtered: pd.DataFrame = df[conf.ANES_HOURS_COLUMNS].copy()
    logger.debug(f'Filtered dataset preview:\n{df_filtered.head()}')
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'debug_anesthesia_hours_full_dataset {hospital}.csv', df_filtered)
        logger.debug('Saved full anesthesia hours dataset for debugging.')

    # Ensure Appt Date is datetime format and follows conf.DATE_FORMAT
    df_filtered['Appt Date'] = pd.to_datetime(df_filtered['Appt Date'], errors='coerce').dt.strftime(conf.DATE_FORMAT)
    logger.debug(f'Converted Appt Date to datetime format with conf.DATE_FORMAT: {conf.DATE_FORMAT}')
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'debug_anesthesia_hours_dateformatted_dataset {hospital}.csv', df_filtered)
        logger.debug('Saved date-formatted anesthesia hours dataset for debugging.')
    
    # Ensure Anesthesia Duration is in timedelta format for summing
    df_filtered['Anesthesia Duration'] = df_filtered['Anesthesia Duration'].apply(parse_time_format)
    logger.debug(f'Converted Anesthesia Duration to timedelta format for calculations')
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'debug_anesthesia_hours_timeformatted_dataset {hospital}.csv', df_filtered)
        logger.debug('Saved time-formatted anesthesia hours dataset for debugging.')

    # Start 1/5/2026
    #df_filtered: pd.DataFrame = df_filtered[pd.to_datetime(df_filtered['Appt Date']) >= pd.to_datetime('01-05-2026')]
    logger.debug(f'Initial dataset: {len(df_filtered)} rows')
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'debug_anesthesia_hours_initial_dataset {hospital}.csv', df_filtered)
        logger.debug('Saved initial anesthesia hours dataset for debugging.')
    
    # Apply filters to exclude unwanted appointment types and apply conditions
    mask: pd.Series = (
        (df_filtered['Hospital Name'] == hospital)
        & (~df_filtered['Calendar Name'].isin(conf.EXCLUDED_APPT_TYPES))
        & (~df_filtered['scheduling info'].isin(['holiday transfer', 'weekday/overnight', 'weekend/daytime', 'weekend/overnight']))
        & (df_filtered['Appt Cancelled?'] != 'YES')
        & (~df_filtered['Day of the Week'].isin(['Saturday', 'Sunday']))
        & (df_filtered['Anesthesia Duration'].notna())
        & (df_filtered['after 5pm-8am'] != 'YES')
    )
    df_filtered: pd.DataFrame = df_filtered[mask].copy()
    logger.debug(f'After applying combined filters: {len(df_filtered)} rows')
    logger.debug(f'Sample Anesthesia Duration values: {df_filtered["Anesthesia Duration"].head(10).tolist()}')
    logger.debug(f'Anesthesia Duration dtype: {df_filtered["Anesthesia Duration"].dtype}')

    # Convert Anesthesia Duration from M:SS or MM:SS format to timedelta
    #df['Anesthesia Duration'] = df['Anesthesia Duration'].apply(_parse_time_format)
    logger.info(f'Filtered anesthesia hours dataset to {len(df_filtered)} valid entries.')
    logger.debug(f'Anesthesia_hours dataset preview:\n{df_filtered.head()}')

    # Create pivot table
    pivot_df: pd.DataFrame = (
        df_filtered
        .groupby(['Day of the Week', 'Calendar Name'])
        .agg({'Anesthesia Duration': 'sum'})
        .unstack('Calendar Name', fill_value=pd.Timedelta(0))
        .reset_index()
    )
    logger.info(f'Created pivot table for anesthesia hours with {len(pivot_df)} entries.')
    logger.debug(f'Anesthesia hours pivot table preview:\n{pivot_df.head()}')
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'debug_anesthesia_hours_pivot_dataset {hospital}.csv', pivot_df)
        logger.debug('Saved anesthesia hours pivot dataset for debugging.')

    # group by Calendar Name and Hospital name to get total anesthesia duration
    df_grouped: pd.DataFrame = (
        df_filtered
        .groupby(['Hospital Name', 'Calendar Name', 'Day of the Week'], as_index=False)
        .agg({'Anesthesia Duration': 'sum'})
    )
    logger.info(f'Aggregated anesthesia hours dataset to {len(df_grouped)} entries by Hospital Name and Calendar Name.')
    logger.debug(f'Anesthesia hours aggregated dataset preview:\n{df_grouped.head()}')

    # Save new_cases_df for debugging if debug mode is enabled
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'debug_anesthesia_hours_dataset {hospital}.csv', df_grouped)
        logger.debug('Saved anesthesia hours dataset for debugging.')

    lvt_number: int = df_grouped['Calendar Name'].nunique()
    logger.debug(f'Number of unique LVTs in anesthesia hours dataset: {lvt_number}')
    
    return lvt_number, df_filtered, pivot_df, df_grouped

def create_anesth_hours_result(tp: tuple[int, pd.DataFrame, pd.DataFrame, pd.DataFrame]) -> float:
    '''
    Create a summarized DataFrame showing total anesthesia hours per Hospital and Calendar Name.
    Args:
        tp (tuple[int, pd.DataFrame, pd.DataFrame]): Tuple containing anesthesia hours dataset components
       
    Returns:
        float: The average anesthesia hours per staff member
    '''
    # Create a copy to avoid modifying the original DataFrame
    tuple_copy: pd.DataFrame = tp[1].copy()
   
    # Count how may days in df
    staff_number: int = tuple_copy['Calendar Name'].nunique()
    logger.info(f'Total staff number for dataset: {staff_number}')

    # Count total anesthesia duration in conf.TIME_FORMAT format
    total_anesth_duration: pd.Timedelta = tuple_copy['Anesthesia Duration'].sum()
    logger.info(f'Total anesthesia duration: {total_anesth_duration}')

    # Count days elapsed from first entry to last entry 
    days_elapsed: int = tuple_copy['Appt Date'].nunique()
    logger.info(f'Total days elapsed in dataset: {days_elapsed}')

    result: float = total_anesth_duration.total_seconds() / 3600 / staff_number/ days_elapsed
    logger.info(f'Average anesthesia hours per staff per day: {result:.2f} hours')

    return result

def create_anesth_hours_pivot(df: pd.DataFrame) -> pd.DataFrame:
    '''
    Create a pivot table with number of Staff  and Total hours per staff member
    table with four columns: Day of the Week, Number of Staff, Total hours, Hours per Staff Member
    In original table (df), if any calendar name has 0 hours for a day, it will not appear in the pivot table.
    Args:
        df (pd.DataFrame): The anesthesia hours dataset (df_pivot)
    Returns:
        pd.DataFrame: The pivot table of anesthesia hours
    '''
    result_df: pd.DataFrame = (
        df
        .groupby(['Day of the Week'])
        .agg({'Anesthesia Duration': 'sum'})
        .rename(columns={'Anesthesia Duration': 'Total hours'})
        .reset_index()
    )

    result_df['Day of the Week'] = pd.Categorical(result_df['Day of the Week'], categories=conf.WEEKDAYS_ORDER, ordered=True)
    result_df = result_df.sort_values('Day of the Week').reset_index(drop=True)
    logger.info(f'results_df preview:\n{result_df.head()}')

    # Add Number of Staff column
    staff_counts: pd.Series[int] = (
        df
        .groupby('Day of the Week')['Calendar Name']
        .nunique()
    )
    result_df['Number of Staff'] = result_df['Day of the Week'].map(staff_counts)

    # Calculate Hours per Staff Member
    result_df['Hours per Staff Member'] = result_df['Total hours'] / result_df['Number of Staff']

    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, 'debug_anesthesia_hours_final_pivot_dataset.csv', result_df)
        logger.debug('Saved final anesthesia hours pivot dataset for debugging.')

    return result_df

    '''
    # Build anesthesia/hours dataset
    logger.info('Generating anesthesia hours dataset...')
    # Load the dataset first
    df_updated = pd.read_csv(conf.DATASET)
    anesthesia_hours_tuple: tuple[int, pd.DataFrame, pd.DataFrame, pd.DataFrame] = create_anesthesia_hours_dataset(df_updated, hospital)
    logger.info('Anesthesia_hours dataset created successfully.')
    logger.debug(f'Preview:\n{anesthesia_hours_tuple[3].head()}')
    save_analysis_dataset(conf.DATASET_ANALYSIS_DIR, f'anesthesia_hours_hosp: {hospital}.csv', anesthesia_hours_tuple[3])

    # Calculate totals
    anesthesia_hours_results: float = create_anesth_hours_result(anesthesia_hours_tuple)

    anesthesia_hours_pivot: pd.DataFrame = create_anesth_hours_pivot(anesthesia_hours_tuple[3])
    logger.info(f'Anesthesia hours pivot preview:\n{anesthesia_hours_pivot.head()}')
    '''