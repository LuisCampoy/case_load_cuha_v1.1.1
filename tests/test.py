import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

MONTH: int = 1
HOSPITAL: str = 'CUHA'

def create_caseload_dataset(df: pd.DataFrame, month: int, hospital: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    '''
    Create a DataFrame with counts of cases per Appt Type, Hospital Name, Appt Date, and Day of the week.
    Group by these columns and count the occurrences
    Aggregate the data
    Transpose and name the columns with the previous 'Appt Type' values
    Filter for November 2025 data
    Args: 
        df: pd.DataFrame - the input dataset
        month: int - the month to filter data for (e.g., 11 for November)
    Returns: 
        tuple[pd.DataFrame, pd.DataFrame] - the aggregated caseload dataset
    '''   
    # Create a dataframe grouped by Appt Type and Hospital Name with counts
    caseload_df: pd.DataFrame = df.groupby(['Appt Type', 'Hospital Name']).size().reset_index(name='Number of Cases')
    
    # Filter for monthly data
    _df: pd.DataFrame = df[pd.to_datetime(df['Appt Date']).dt.month == month].copy()

    # Filter by Hospital Name 
    _df: pd.DataFrame = _df[_df['Hospital Name'] == hospital]
    
    # Group by date and day of week, count different appointment types
    _df: pd.DataFrame = _df.groupby(['Appt Date', 'Day of the week']).agg({
        'Appt Type': [
            lambda x: sum(x == 'soft tissue'),
            lambda x: sum(x == 'orthopedics'),
            lambda x: sum(x == 'cardiology')
        ]
    }).reset_index()
    
    # Flatten column names
    _df.columns = ['Appt Date', 'Day of the week', 'soft tissue', 'orthopedics', 'cardiology']
    
    # Convert to integers
    _df['soft tissue'] = _df['soft tissue'].astype(int)
    _df['orthopedics'] = _df['orthopedics'].astype(int)
    _df['cardiology'] = _df['cardiology'].astype(int)
    
    # Add totals column
    _df['total'] = _df['soft tissue'] + _df['orthopedics'] + _df['cardiology']
    
    return caseload_df, _df

def calculate_daily_average(df, month) -> pd.DataFrame:
    '''
    Calculates the daily average number of cases from the dataset
    Args:
        df: pd.DataFrame - the input dataset with daily counts
        month: int - the month to filter data per month
    Returns:
        pd.DataFrame - DataFrame with daily averages
    '''
    df = df.copy()

    # Filter per month of November (11)
    df = df[pd.to_datetime(df['Appt Date']).dt.month == month]

    # Add column with average number of cases per day of the week for the entire month
    df['Average'] = df.groupby('Day of the week')['total'].transform('mean')

    return df

def test_create_test_dataset() -> None:
    # Arrange: build a small sample dataset
    data = [
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Wednesday', 'Appt Date': '2025-01-01'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Thursday', 'Appt Date': '2025-01-02'},
        {'Appt Type': 'orthopedics', 'Hospital Name': 'CUHA', 'Day of the week': 'Thursday', 'Appt Date': '2025-01-02'},
        {'Appt Type': 'orthopedics', 'Hospital Name': 'CUHA', 'Day of the week': 'Friday', 'Appt Date': '2025-01-03'},
        {'Appt Type': 'cardiology', 'Hospital Name': 'CUHA', 'Day of the week': 'Saturday', 'Appt Date': '2025-01-04'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'ENFAH', 'Day of the week': 'Saturday', 'Appt Date': '2025-01-04'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Sunday', 'Appt Date': '2025-01-05'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Monday', 'Appt Date': '2025-01-06'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Monday', 'Appt Date': '2025-01-06'},
        {'Appt Type': 'cardiology', 'Hospital Name': 'CUHA', 'Day of the week': 'Tuesday', 'Appt Date': '2025-01-07'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'ENFAH', 'Day of the week': 'Tuesday', 'Appt Date': '2025-01-08'},
        {'Appt Type': 'orthopedics', 'Hospital Name': 'CUHA', 'Day of the week': 'Wednesday', 'Appt Date': '2025-01-09'},
        {'Appt Type': 'cardiology', 'Hospital Name': 'ENFAH', 'Day of the week': 'Thursday', 'Appt Date': '2025-01-10'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Friday', 'Appt Date': '2025-01-11'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'ENFAH', 'Day of the week': 'Monday', 'Appt Date': '2025-02-03'},
        {'Appt Type': 'cardiology', 'Hospital Name': 'CUHA', 'Day of the week': 'Monday', 'Appt Date': '2025-02-03'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Tuesday', 'Appt Date': '2025-02-04'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'ENFAH', 'Day of the week': 'Wednesday', 'Appt Date': '2025-02-05'},
        {'Appt Type': 'orthopedics', 'Hospital Name': 'CUHA', 'Day of the week': 'Thursday', 'Appt Date': '2025-02-06'},
        {'Appt Type': 'orthopedics', 'Hospital Name': 'CUHA', 'Day of the week': 'Thursday', 'Appt Date': '2025-02-06'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Thursday', 'Appt Date': '2025-02-06'},
        {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Day of the week': 'Friday', 'Appt Date': '2025-02-07'},
        {'Appt Type': 'cardiology', 'Hospital Name': 'ENFAH', 'Day of the week': 'Friday', 'Appt Date': '2025-02-07'}       
    ]

    df: pd.DataFrame = pd.DataFrame(data)
    print(f'test dataframe:\n{df}')

    # Create datasets for testing
    dataset: tuple[pd.DataFrame, pd.DataFrame] = create_caseload_dataset(df, MONTH, HOSPITAL)
    print(f'\n caseload DataFrame:\n{dataset[0]}')
    print(f'\n test dataset January:\n{dataset[1]}')

    caseload_plot = sns.barplot(data=dataset[1], x='Appt Date', y='total', hue='Day of the week')   
    plt.show()

    # Daily average table:
    da: pd.DataFrame = calculate_daily_average(dataset[1], MONTH)
    print("\n Daily average:")
    print(da)

    # Assert: compare against expected aggregation
    expected = pd.DataFrame(
        [
            {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Number of Cases': 1},
            {'Appt Type': 'cardiology', 'Hospital Name': 'CUHA',  'Number of Cases': 1},
            {'Appt Type': 'cardiology', 'Hospital Name': 'ENFAH', 'Number of Cases': 1},
            {'Appt Type': 'soft tissue', 'Hospital Name': 'CUHA', 'Number of Cases': 2},
            {'Appt Type': 'soft tissue', 'Hospital Name': 'ENFAH', 'Number of Cases': 1},
            {'Appt Type': 'orthopedics', 'Hospital Name': 'CUHA', 'Number of Cases': 1},
        ]
    )
    

    # Sort for deterministic comparison
    #result_sorted = result.sort_values(['Appt Type', 'Hospital Name']).reset_index(drop=True)
    #expected_sorted = expected.sort_values(['Appt Type', 'Hospital Name']).reset_index(drop=True)

    #assert result_sorted.equals(expected_sorted), (
        #f"Unexpected aggregation result.\nGot:\n{result_sorted}\nExpected:\n{expected_sorted}"
    #)


if __name__ == "__main__":
    # Run the test manually without a test runner
    test_create_test_dataset()
    
    

  
    # Fake date column by reusing Appt Type for structure; real usage should pass a proper date column.
    #wide = generate_daily_counts(pd.DataFrame(sample_data), category_col="Appt Type", date_col="Appt Type")
    

