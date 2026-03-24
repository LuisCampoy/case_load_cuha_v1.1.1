# Recovery Score Calculations: Graph_Helper Script
# Script created  11/22/2025
# Last revision 03/03/2026

import matplotlib.pyplot as plt
import os
import pandas as pd
import seaborn as sns
from src.utils import config as conf

def generate_plots(tp: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]) -> None:
    '''
    Function to generate various plots
    Args:
        tp (tuple): A tuple containing three DataFrames needed for plotting.
                    tp[0] = daily_caseload_pivot_df
                    tp[1] = df_grouped (anesthesia hours grouped)
                    tp[2] = anesthesia_hours_pivot
                    tp[3] = month
    Returns:
        None
    '''
    daily_caseload_df: pd.DataFrame = tp[0]
    anesth_hours_pivot_df: pd.DataFrame = tp[2]
    df_grouped: pd.DataFrame = tp[1]
    month: int = tp[3]

    plot_caseload_graphs(daily_caseload_df, os.path.join(conf.PLOTS_DIR, f'caseload_pivot_month_{month}.png'), month)
    plot_anesthesia_hours(anesth_hours_pivot_df, os.path.join(conf.PLOTS_DIR, f'anesthesia_hours_month_{month}.png'), month)
    plot_anesthesia_hours_grouped(df_grouped, os.path.join(conf.PLOTS_DIR, f'anesthesia_hours_grouped_month_{month}.png'), month)
    

def plot_caseload_graphs(df: pd.DataFrame, file_name: str, month: int) -> None:
    '''
    Plots pivot caseload graphs (grouped by service).
    Args:
        df (pd.DataFrame): DataFrame containing caseload data.
        file_name (str): The filename to save the plot.
        month (int): The month for the plot title.
    Returns:
        None
    '''
    # Handle MultiIndex columns if present
    if isinstance(df.columns, pd.MultiIndex):
        # Flatten MultiIndex columns
        df.columns = [col[0] if col[1] == '' else f"{col[0]}_{col[1]}" for col in df.columns]
    
    # Check if 'Day of the Week' is in index or columns
    if df.index.name == 'Day of the Week':
        df = df.reset_index()
    
    # Verify the column exists now
    if 'Day of the Week' not in df.columns:
        raise ValueError(f"'Day of the Week' column not found. Available columns: {df.columns.tolist()}")
    
    # Melt the DataFrame to long format (exclude 'total' column)
    df_melted = df.melt(
        id_vars=['Day of the Week'],
        value_vars=[col for col in df.columns if col not in ['Day of the Week', 'total']],
        var_name='Service',
        value_name='Case Count'
    )
    
    # Set the style for the plots with better color contrast
    sns.set_theme(style="whitegrid")
    service_count = df_melted['Service'].nunique()
    high_contrast_palette = sns.color_palette("tab20", n_colors=max(service_count, 1))
    
    # Create the plot
    plt.figure(figsize=(14, 8))
    sns.barplot(
        data=df_melted,
        x='Day of the Week',
        y='Case Count',
        hue='Service',
        palette=high_contrast_palette,
        edgecolor='black',
        linewidth=0.5
    )
    plt.title(f'Daily Caseload by Service for {month}')
    plt.xlabel('Day of the Week')
    plt.ylabel('Case Count')
    plt.xticks(rotation=45)
    plt.legend(title='Service', bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig(file_name)
    plt.show()
    plt.close()

def plot_anesthesia_hours(df: pd.DataFrame, filename: str, month: int) -> None:
    '''
    Plots anesthesia hours graph based on the provided dataset.
    Args:
        df (pd.DataFrame): DataFrame containing anesthesia hours data.
        filename (str): The filename to save the plot.
        month (int): The month for the plot title.
    Returns:
        None
    '''
    # Set the style for the plots
    sns.set_theme(style="whitegrid")

    # Convert Total hours timedelta to hours (float)
    df_copy = df.copy()
    df_copy['Total hours'] = pd.to_timedelta(df_copy['Total hours'])
    df_copy['Total Hours (numeric)'] = df_copy['Total hours'].apply(lambda x: x.total_seconds() / 3600)
    
    # Plot anesthesia hours by Day of the Week
    plt.figure(figsize=(10, 6))
    sns.barplot(data=df_copy, x='Day of the Week', y='Total Hours (numeric)', hue='Day of the Week', legend=False)
    plt.title(f'Anesthesia Hours by Day of the Week for {month}')
    plt.xlabel('Day of the Week')
    plt.ylabel('Total Anesthesia Hours')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(filename)
    plt.show()
    plt.close()

def plot_anesthesia_hours_grouped(df: pd.DataFrame, filename: str, month: int) -> None:
    '''
    Plots anesthesia hours grouped by staff member and day of the week.
    Creates a heatmap showing hours worked by each staff member per day.
    Args:
        df (pd.DataFrame): DataFrame with columns: Hospital Name, Calendar Name, 
                          Day of the Week, Anesthesia Duration
        filename (str): The filename to save the plot.
        month (int): The month for the plot title.
    Returns:
        None
    '''
    # Convert Anesthesia Duration to numeric hours
    df_copy = df.copy()
    df_copy['Hours'] = pd.to_timedelta(df_copy['Anesthesia Duration']).dt.total_seconds() / 3600
    
    # Pivot the data: rows=Day of Week, columns=Staff (Calendar Name), values=Hours
    pivot_df = df_copy.pivot_table(
        index='Day of the Week',
        columns='Calendar Name',
        values='Hours',
        aggfunc='sum',
        fill_value=0
    )
    
    # Reorder rows by day of the week
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    pivot_df = pivot_df.reindex([day for day in day_order if day in pivot_df.index])
    
    # Create heatmap
    plt.figure(figsize=(16, 6))
    sns.heatmap(pivot_df, annot=True, fmt='.1f', cmap='YlOrRd', 
                cbar_kws={'label': 'Hours'}, linewidths=0.5)
    plt.title(f'Anesthesia Hours by Staff Member and Day of Week for {month}')
    plt.xlabel('Staff Member')
    plt.ylabel('Day of the Week')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(filename, dpi=100, bbox_inches='tight')
    plt.show()
    plt.close()