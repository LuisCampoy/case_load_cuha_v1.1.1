"""
Test dataset creation and aggregation functions.

This module tests monthly and daily dataset aggregation logic.
Tests use real dataset file if available, otherwise skip gracefully.
"""
import pandas as pd
import pytest
from pathlib import Path

from src.utils import config as conf
from src.utils.logger import setup_logging, get_logger
from src.dataset_helper import create_daily_dataset

# Initialize logging
setup_logging()
logger = get_logger(__name__)

def create_monthly_dataset() -> tuple[pd.DataFrame, pd.DataFrame]:
    '''
    Aggregate counts per month, hospital, and Appt Type.
    Returns detailed monthly breakdown plus totals per month/hospital.
    '''
    df: pd.DataFrame = pd.read_csv(conf.DATASET)
    logger.debug(f'dataset read from main dataset with {len(df)} entries.')

    # Normalize and derive month names for grouping
    date_series = pd.to_datetime(df['Appt Date'], errors='coerce')
    df = df.assign(Month=date_series.dt.month_name())
    logger.debug(f'Derived Month column for monthly aggregation.')
    logger.debug(f'Month column preview:\n{df["Month"].head()}')

    # Build detailed monthly counts including Appt Type
    detailed = (
        df
        .dropna(subset=['Month'])
        .groupby(['Month', 'Hospital Name', 'Appt Type'])
        .size()
        .reset_index(name='Number of Cases')
    )

    # Ensure all months exist in output ordered by conf.MONTHS_ORDER
    detailed['Month'] = pd.Categorical(detailed['Month'], categories=conf.MONTHS_ORDER, ordered=True)
    detailed = detailed.sort_values(['Month', 'Hospital Name', 'Appt Type']).reset_index(drop=True)

    # Fill missing month/hospital/appt type combos with 0
    all_index = pd.MultiIndex.from_product(
        [conf.MONTHS_ORDER, conf.HOSPITALS, conf.SERVICE],
        names=['Month', 'Hospital Name', 'Appt Type']
    )
    detailed = detailed.set_index(['Month', 'Hospital Name', 'Appt Type']).reindex(all_index, fill_value=0).reset_index()

    # Monthly totals per hospital
    monthly_totals = (
        detailed.groupby(['Month', 'Hospital Name'])['Number of Cases']
        .sum()
        .reset_index()
    )

    logger.debug(f'Monthly dataset created with {len(detailed)} entries.')
    logger.debug(f'Monthly dataset preview:\n{detailed.head()}')
    logger.debug(f'Monthly totals preview:\n{monthly_totals.head()}')

    return detailed, monthly_totals


@pytest.mark.skipif(not Path(conf.DATASET).exists(), reason="Dataset file not found")
def test_dataset_exists():
    """Test that dataset file exists and is readable."""
    assert Path(conf.DATASET).exists(), f"Dataset not found at {conf.DATASET}"
    df = pd.read_csv(conf.DATASET)
    assert len(df) > 0, "Dataset is empty"
    assert 'Appt Type' in df.columns, "Missing required column: Appt Type"
    assert 'Hospital Name' in df.columns, "Missing required column: Hospital Name"


@pytest.mark.skipif(not Path(conf.DATASET).exists(), reason="Dataset file not found")
def test_monthly_dataset_structure():
    """Test monthly dataset aggregation produces expected structure."""
    detailed, monthly_totals = create_monthly_dataset()
    
    # Verify detailed structure
    assert 'Month' in detailed.columns
    assert 'Hospital Name' in detailed.columns
    assert 'Appt Type' in detailed.columns
    assert 'Number of Cases' in detailed.columns
    
    # Verify monthly totals structure
    assert 'Month' in monthly_totals.columns
    assert 'Hospital Name' in monthly_totals.columns
    assert 'Number of Cases' in monthly_totals.columns
    assert len(monthly_totals) > 0


def main() -> None:
    """Manual test runner for dataset creation."""
    if not Path(conf.DATASET).exists():
        logger.error(f"Dataset not found at {conf.DATASET}")
        return
    
    # Create monthly Dataset
    df, _df = create_monthly_dataset()
    logger.info('Monthly caseload dataset created successfully.')
    logger.info(f'Monthly dataset preview:\n{df}')
    logger.info(f'Monthly totals preview:\n{_df}')
    

if __name__ == "__main__":
    main()