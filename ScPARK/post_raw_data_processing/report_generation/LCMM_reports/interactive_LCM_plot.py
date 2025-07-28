#!/usr/bin/env python3.10
# -*- coding: utf-8 -*-
"""
Interactive plotting of experiment report from pickle (Pandas DataFrame)
using Plotly
@author: Neva C. Durand
"""
__version__ = '1.0.2'

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy.stats import gaussian_kde
import plotly.express as px
import argparse
import os
from ScPARK.post_raw_data_processing.report_generation.LCMM_reports.generate_LCM_html import generate_html_report

from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells


def plot_distribution(fig, df_traj, phenotype_or_fate, row, col, nb_cols):
    """
    Add a distribution plot of cell phenotype or fate to a specific subplot in a Plotly figure.

    Parameters:
        fig (plotly.graph_objs._figure.Figure): The main Plotly figure.
        df_traj (pd.DataFrame): DataFrame containing data for the specific group.
        phenotype_or_fate (str): Indicates whether to plot 'fate' or 'phenotype'.
        row (int): The row index of the subplot where the plot will be added.
        col (int): The column index of the subplot where the plot will be added.
        nb_cols (int): Total number of columns in the subplot grid, used for label placement.
    """

    # Count the number of rows for each phenotype
    category_counts = df_traj[phenotype_or_fate].value_counts().reset_index()
    category_counts.columns = [phenotype_or_fate, 'Cell count']

    # Remove 'Discarded' rows from category_counts
    category_counts = category_counts[category_counts[phenotype_or_fate] != 'Discarded']

    # Calculate the total count after removing 'Discarded'
    total_cells = category_counts['Cell count'].sum()

    # Calculate percentage
    category_counts['Percentage'] = (category_counts['Cell count'] / total_cells) * 100

    # Map each category to its color
    color_map = df_traj.drop_duplicates(subset=[phenotype_or_fate]) \
        .set_index(phenotype_or_fate)[phenotype_or_fate + '_color'].to_dict()

    # Apply the color mapping to the category_counts dataframe
    category_counts['Color'] = category_counts[phenotype_or_fate].map(
        color_map)

    category_counts = category_counts.sort_values(
        phenotype_or_fate, ascending=False)

    for _, row_data in category_counts.iterrows():
        category = row_data[phenotype_or_fate]

        # Skip plotting for phenotype "Discarded"
        if category == 'Discarded':
            continue

        percentage = row_data['Percentage']
        fig.add_trace(go.Bar(
            x=[percentage],
            y=[category],
            name=category,
            orientation='h',
            marker=dict(color=row_data['Color']),
            showlegend=False
        ), row=row, col=col)

    # Calculate xref and yref for annotations in subplots
    xref = f'x{col + (row - 1) * nb_cols}'  # Adjust for correct subplot
    yref = f'y{col + (row - 1) * nb_cols}'  # Adjust for correct subplot

    # Add annotations (cell counts) to the subplot
    for i, row_data in category_counts.iterrows():
        # Skip adding annotation for phenotype "Discarded"
        if row_data[phenotype_or_fate] == 'Discarded':
            continue
        fig.add_annotation(
            x=row_data['Percentage'] / 2,
            y=row_data[phenotype_or_fate],
            text=str(row_data['Cell count']),
            showarrow=False,
            font=dict(color="white", size=12),
            xref=xref,
            yref=yref
        )
    # Update layout for the specific subplot to add x-axis label
    fig.update_xaxes(title_text="Percentage (%)", row=row, col=col)

    fig.update_layout(showlegend=False)
    return fig


def plot_fret(fig, df_traj, time_vector, tt_columns_names,
              phenotype_or_fate, row, col, nb_cols):
    """
    Add FRET traces to a Plotly figure based on phenotype or fate.

    Parameters:
        fig (plotly.graph_objs._figure.Figure): Plotly figure to which the traces will be added.
        df_traj (pd.DataFrame): DataFrame containing the data for each group.
        time_vector (list/array): Time points for the FRET data.
        tt_columns_names (list): Names of the columns containing the FRET data.
        phenotype_or_fate (str): Name of the column in df_traj to group data by (e.g., 'phenotype' or 'fate').
        row (int): Row index for the subplot positioning.
        col (int): Column index for the subplot positioning.
        nb_cols (int): Total number of columns in the subplot grid, used for determining the position.
    """
    # Add FRET traces
    sorted_categories = sorted(df_traj[phenotype_or_fate].unique(), reverse=True)
    max_vals = []
    min_vals = []
    color_column = phenotype_or_fate + "_color"
    for category in sorted_categories:
        # Skip 'Discarded'
        if category == 'Discarded':
            continue

        category_df = df_traj[df_traj[phenotype_or_fate] == category]
        for _, row_data in category_df.iterrows():
            fig.add_trace(go.Scatter(x=time_vector,
                                     y=row_data[tt_columns_names],
                                     mode='lines',
                                     name=row_data['hover_text'],
                                     showlegend=True,
                                     line=dict(color=row_data[color_column])),
                          row=row, col=col)
            max_vals.append(np.nanmax(row_data[tt_columns_names]))
            min_vals.append(np.nanmin(row_data[tt_columns_names]))
            # Check if phenotype is one of the specified categories
            if row_data[phenotype_or_fate] in ['Sensitive', 'Dead', 'Lost']:
                # Add an 'x' marker at the last time point
                # Find the index of the last non-NaN value
                last_valid_index = row_data[tt_columns_names].last_valid_index()
                if last_valid_index is not None:
                    # Get the last non-NaN value and its corresponding time
                    last_value = row_data[tt_columns_names].loc[last_valid_index]
                    last_time_point = time_vector[tt_columns_names.index(last_valid_index)]
                    fig.add_trace(go.Scatter(x=[last_time_point],
                                             y=[last_value],
                                             mode='markers',
                                             showlegend=False,
                                             marker_symbol='x',
                                             marker_size=5,
                                             marker_color="black"),
                                  row=row, col=col)

    # Add legend per subplot
    # get max
    top_percentile = np.percentile(max_vals, 95)
    bot_percentile = np.percentile(min_vals, 95)

    # Update y-axis for each subplot
    fig.update_yaxes(
        title='FRET ' +
              phenotype_or_fate,
        range=[
            bot_percentile,
            top_percentile],
        row=row,
        col=col)
    # Update x-axis for each subplot
    fig.update_xaxes(
        title='Time in minutes',
        row=row, col=col
    )
    fig = add_phenotype_proportions_annotation(
        fig,
        df_traj,
        phenotype_or_fate,
        row,
        col,
        nb_cols,
        0,
        top_percentile)
    return fig


def add_phenotype_proportions_annotation(
        fig, df_traj, phenotype_or_fate, row, col, nb_cols, xstart, ystart, stepy=False):
    """
    Add labels of proportions as annotations to the subplot figures in a Plotly figure.

    Parameters:
        fig (plotly.graph_objs._figure.Figure): Plotly figure to which the annotations will be added.
        df_traj (pd.DataFrame): DataFrame containing the data for each group.
        phenotype_or_fate (str): Name of the column in df_traj to group data by (e.g., 'phenotype' or 'fate').
        row (int): Row index for the subplot positioning.
        col (int): Column index for the subplot positioning.
        nb_cols (int): Total number of columns in the subplot grid, used for determining the position.
        xstart (int/float): X starting position of annotations.
        ystart (int/float): Y starting position of annotations.
        stepy (bool): True if annotations should be stacked vertically (default False)
    """

    color_column = phenotype_or_fate + "_color"
    # don't plot Discarded daa
    filtered_df = df_traj[df_traj[phenotype_or_fate] != 'Discarded']
    # get counts of each category (e.g. Tolerant/Sensitive)
    category_counts = filtered_df[phenotype_or_fate].value_counts(
        normalize=True)

    for category, proportion in category_counts.items():
        # Format the proportion as a whole number percentage
        proportion_text = f"{category[:3]}: {proportion:.0%}"

        # Plotly specific, in order to place the labels correctly
        xref = f"x{((row - 1) * nb_cols) + col}"
        yref = f"y{((row - 1) * nb_cols) + col}"

        # Add a separate annotation for each phenotype
        fig.add_annotation(
            text=proportion_text,
            x=xstart,
            y=ystart,
            xref=xref,
            yref=yref,
            showarrow=False,
            xanchor="left",
            yanchor="top",
            align="left",
            # (below) color of label same as color of line in the plot
            font=dict(
                size=10, color=filtered_df[filtered_df[phenotype_or_fate] == category][color_column].iloc[0]),
            bgcolor="rgba(255, 255, 255, 0.7)",  # light gray
            bordercolor="black",
            borderwidth=1
        )
        if stepy:
            ystart -= 25
        else:
            xstart += 75  # Adjust position for the next annotation, this could be done based on data instead

    return fig


def plot_slope_max_k(fig, df_traj, slope_max_or_k,
                     time_phenotyping_in_min, cutoff_time, row, col):
    """
    Create a violin plot of FRET slope or k distribution for different categories using Plotly.
    To make this beautiful, needed to do it with Plotly express and then import those traces
    into the figure, since plotly express doesn't support subplots.

    Parameters:
        fig (plotly.graph_objs._figure.Figure): Plotly figure to which the subplot will be added.
        df_traj (pd.DataFrame): DataFrame containing data for FRET slope or k values.
        slope_max_or_k (str): Column to plot, 'slope_max' or 'k'.
        time_phenotyping_in_min (int, optional): Time in minutes after which phenotyping occurred, used for analysis.
        row (int): Row index of the subplot within the figure.
        col (int): Column index of the subplot within the figure.
    """
    # Filter out 'Discarded' phenotype and sort
    filtered_df = df_traj[df_traj['phenotype'] !=
                          'Discarded'].sort_values('phenotype', ascending=False)
    # Get the colors associated with the phenotypes
    colors = filtered_df['phenotype_color'].drop_duplicates().tolist()

    # custom labels contain number of cells in each category
    phenotype_counts = filtered_df.groupby('phenotype')['phenotype'].count()
    filtered_df['custom_label'] = filtered_df['phenotype'].map(lambda x: f"{x} (n={phenotype_counts[x]})")

    # Make violin plot using Plotly express; similar to ggplot2 in R, the
     # x, y, color, and hover_data are given as columns into the input data frame
    fig2 = px.violin(filtered_df, x='custom_label', y=slope_max_or_k, color='phenotype',
                     color_discrete_sequence=colors, hover_data=['hover_text'])

    # Add in the dataset points with jitter
    fig2.update_traces(box_visible=False, meanline_visible=False,
                       points='all', pointpos=-0, jitter=0.5,
                       marker_line_color='rgba(0,0,0,0.5)',
                       marker_line_width=1,
                       showlegend=True,
                       hoveron='points')
    # Update hover text to remove some unnecessary stuff
    fig2.update_traces(hovertemplate='%{y} <br>%{customdata[0]}<extra></extra>')

    # For as many traces that exist per Express figure, get the traces from each plot and store them in an array.
    # This is essentially breaking down the Express fig into its traces
    fig2_traces = []
    for trace in range(len(fig2["data"])):
        fig2_traces.append(fig2["data"][trace])

    # Get the Express fig broken down as traces and add the traces to the proper plot within in the subplot
    for traces in fig2_traces:
        fig.add_trace(traces, row=row, col=col)

    # Update x-axis for each subplot
    fig.update_xaxes(
        title='Phenotype after {}m, cutoff {}m'.format(time_phenotyping_in_min, cutoff_time),
        row=row, col=col
    )

    # Update y-axis for each subplot
    fig.update_yaxes(
        title='FRET ' + slope_max_or_k,
        row=row, col=col
    )

    fig.update_layout(showlegend=False)

    return fig

def plot_both_slopes(fig, df_traj, 
                     time_phenotyping_in_min, cutoff_time, row, col):
    """
    Create a violin plot of FRET slope or k distribution for different categories using Plotly.
    To make this beautiful, needed to do it with Plotly express and then import those traces
    into the figure, since plotly express doesn't support subplots.

    Parameters:
        fig (plotly.graph_objs._figure.Figure): Plotly figure to which the subplot will be added.
        df_traj (pd.DataFrame): DataFrame containing data for FRET slope or k values.
        slope_max_or_k (str): Column to plot, 'slope_max' or 'k'.
        time_phenotyping_in_min (int, optional): Time in minutes after which phenotyping occurred, used for analysis.
        row (int): Row index of the subplot within the figure.
        col (int): Column index of the subplot within the figure.
    """
    # Filter out 'Discarded' phenotype and sort
    filtered_df = df_traj[df_traj['phenotype'] !=
                          'Discarded'].sort_values('phenotype', ascending=False)
    # Get the colors associated with the phenotypes
    colors = filtered_df['phenotype_color'].drop_duplicates().tolist()
    
    df_max = filtered_df[['phenotype', 'slope_max','phenotype_color','hover_text']].copy()
    df_max = df_max[df_max['phenotype'] != 'Discarded']
    df_max['slope'] = df_max['slope_max']
    df_max['slope_type'] = 'slope_max'
    df_max['phenotype + slope_type'] = df_max['phenotype'] + '/ max'
    df_max['color_phenotype_slope_type'] = ['red' if df_max['phenotype'].loc[i] == 'Sensitive' else 'blue' for i in df_max.index]

    df_last = filtered_df[['phenotype', 'slope_mean_four_last_frames','phenotype_color','hover_text']].copy()
    df_last= df_last[df_last['phenotype'] != 'Discarded']
    df_last['slope'] = df_last['slope_mean_four_last_frames']
    df_last['slope_type'] = 'slope_mean_four_last_frames'
    df_last['phenotype + slope_type'] = df_last['phenotype'] + '/ last'
    df_last['color_phenotype_slope_type'] = ['red' if df_last['phenotype'].loc[i] == 'Sensitive' else 'blue' for i in df_last.index]
    
    # Step 2: Concatenate the DataFrames vertically
    df_combined = pd.concat([df_max, df_last], axis=0)
    
    
    
    # Step 3: Drop unnecessary columns and reset index
    df_combined = df_combined.drop(columns=['slope_max', 'slope_mean_four_last_frames'], errors='ignore').reset_index(drop=True)
    
    # print(df_combined['slope_type'])
        
    
    palette = dict(df_combined[['phenotype + slope_type','phenotype_color']].drop_duplicates('phenotype + slope_type').to_numpy(dtype='str'))


    

    # custom labels contain number of cells in each category
    phenotype_counts = df_combined.groupby('phenotype + slope_type')['phenotype + slope_type'].count()
    df_combined['custom_label'] = df_combined['phenotype + slope_type'].map(lambda x: f"{x} (n={phenotype_counts[x]})")

    df_last['custom_label'] = df_last['phenotype + slope_type'].map(lambda x: f"{x} (n={phenotype_counts[x]})")
    df_max['custom_label'] = df_max['phenotype + slope_type'].map(lambda x: f"{x} (n={phenotype_counts[x]})")
    
    list_phenotype_type_slope = list(df_max['custom_label'].drop_duplicates())+\
         list(df_last['custom_label'].drop_duplicates())
    # Ensure the order is as desired: Sensitive / last, Tolerant / last, Sensitive / max, Tolerant / max
    custom_order = []
    for p_and_s in list_phenotype_type_slope:
        custom_order.append(p_and_s)
        
    # custom_order = [
    #     'Sensitive / last (n={})'.format(phenotype_counts['Sensitive / last']),
    #     'Tolerant / last (n={})'.format(phenotype_counts['Tolerant / last']),
    #     'Sensitive / max (n={})'.format(phenotype_counts['Sensitive / max']),
    #     'Tolerant / max (n={})'.format(phenotype_counts['Tolerant / max'])
    # ]
    
    # print('custom order',custom_order)
    # print(df_combined['custom_label'])
    df_combined['custom_label'] = pd.Categorical(df_combined['custom_label'], 
                                                 categories=custom_order, ordered=True)
    df_combined.sort_values(by = 'custom_label',
                             inplace= True )

    # print("df_combined",df_combined)
   
    # Step 4: Create a violin plot using Plotly Express
    color=df_combined['color_phenotype_slope_type'].drop_duplicates().to_list()
    fig2 = px.violin(df_combined,
                    x=df_combined['custom_label'], y=df_combined['slope'], 
                    color= 'color_phenotype_slope_type',
                    color_discrete_sequence=colors,
                    # color_discrete_sequence=color,sg
                    title='Slope Values by Phenotype and Slope Type', 
                    hover_data = ['hover_text'])

    
    # fig2 = px.violin(filtered_df, x='custom_label', y='slope_max', color='phenotype',
    #                  color_discrete_sequence=colors, hover_data=['hover_text'])

    # Add in the dataset points with jitter
    fig2.update_traces(box_visible=False, meanline_visible=False,
                       points='all', pointpos=-0, jitter=0.5,
                       marker_line_color='rgba(0,0,0,0.5)',
                       marker_line_width=1,
                       showlegend=True,
                       hoveron='points')
    # Update hover text to remove some unnecessary stuff
    fig2.update_traces(hovertemplate='%{y} <br>%{customdata[0]}<extra></extra>')

    # For as many traces that exist per Express figure, get the traces from each plot and store them in an array.
    # This is essentially breaking down the Express fig into its traces
    fig2_traces = []
    for trace in range(len(fig2["data"])):
        fig2_traces.append(fig2["data"][trace])

    # Get the Express fig broken down as traces and add the traces to the proper plot within in the subplot
    for traces in fig2_traces:
        fig.add_trace(traces, row=row, col=col)

    # Update x-axis for each subplot
    fig.update_xaxes(
        title='Phenotype after {}m, cutoff {}m'.format(time_phenotyping_in_min, cutoff_time),
        row=row, col=col
    )

    # Update y-axis for each subplot
    fig.update_yaxes(
        title='FRET slopes' ,
        row=row, col=col
    )

    fig.update_layout(showlegend=False)

    return fig

def plot_density_death(fig, df_traj, row, col, nb_cols):
    """
    Create a density distribution (KDE) of death time and add it to a subplot in the provided figure.

    Parameters:
        fig (plotly.graph_objs._figure.Figure): Plotly figure to which the density plot will be added.
        df_traj (pd.DataFrame): DataFrame containing death times data.
        row (int): Row index of the subplot within the figure.
        col (int): Column index of the subplot within the figure.
        nb_cols (int): Number of columns, used to place annotations
    """

    # Prepare data for the plot
    data = df_traj['death_time_in_min'].dropna()
    data = data[data >= 0]

    # Check if there are more than one data points
    if len(data) <= 1:
        return fig  # Return the original figure if there's no data

    # Calculate the density using a wider range or more points
    try:
        density = gaussian_kde(data)
    except np.linalg.LinAlgError:  # exception will be due to too few points
        print("Skipping plot density death due to gaussian_kde error")
        return fig
    # Extend the range by 5% and increase points
    xs = np.linspace(0, data.max() * 1.05, 400)
    ys = density(xs)

    # Add the calculated density to the plot
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode='lines',
            showlegend=False,
            line=dict(
                color='red')),
        row=row,
        col=col)

    # Update layout for each subplot
    fig.update_xaxes(title_text='Death time (in minutes)', row=row, col=col)
    fig.update_yaxes(
        title_text='Density',
        range=[
            0,
            max(ys) * 1.05],
        row=row,
        col=col)  # Extend y-axis by 5%
    fig = add_phenotype_proportions_annotation(
        fig,
        df_traj,
        'fate',
        row,
        col,
        nb_cols,
        0,
        0.001)
    fig.update_layout(showlegend=False)
    return fig


def plot_C8_scatter(fig, df_traj, row, col, nb_cols):
    """
    Create a scatter plot of k versus C8 activity and add it to a subplot in the provided figure.

    Parameters:
        fig (plotly.graph_objs._figure.Figure): Plotly figure to which the scatter plot will be added.
        df_traj (pd.DataFrame): DataFrame containing the data for k and C8 activity.
        row (int): Row index of the subplot within the figure.
        col (int): Column index of the subplot within the figure.
        nb_cols (int): Number of columns, used to place annotations
    """
    for phenotype, phenotype_df in df_traj.groupby('phenotype'):
        # Skip certain categories if needed (e.g., 'Discarded')
        if phenotype == 'Discarded':
            continue
        phenotype_df = phenotype_df[phenotype_df['k'].notna() & (
                phenotype_df['k'] > 0)]

        if not phenotype_df.empty:
            fig.add_trace(go.Scatter(
                x=phenotype_df['k'],
                y=phenotype_df['time_max_C8_activity'],
                mode='markers',
                marker=dict(color=phenotype_df['phenotype_color'].iloc[0]),
                showlegend=False,
                name=phenotype,
                text=phenotype_df['hover_text'],  # Add hover text
                hoverinfo='text'  # Display only the custom text on hover
            ), row=row, col=col)
            # Define log scale tick values for each subplot
    # Filtering the DataFrame
   # df_traj_filtered = df_traj[df_traj['k'].notna() & (df_traj['k'] > 0) & (df_traj['phenotype'] != 'Discarded')]
    # why non-negative????
    df_traj_filtered = df_traj[df_traj['k'].notna()  & (df_traj['phenotype'] != 'Discarded')]

    # Calculating x_min and x_max
    k_min = df_traj_filtered['k'].min()
    k_max = df_traj_filtered['k'].max()
    x_min = np.log10(k_min) if k_min > 0 else 0
    x_max = np.log10(k_max) if k_max > 0 else 0

    # Creating tick values
    tick_vals = [10 ** x for x in range(int(np.floor(x_min)), int(np.ceil(x_max)) + 1)]
    ticktext = [f'10^{x}' for x in range(int(np.floor(x_min)), int(np.ceil(x_max)) + 1)]
    # Update x-axis for each subplot
    fig.update_xaxes(
        title='k in log from C8 phen. model',
        type='log',
        tickvals=tick_vals,
        ticktext=ticktext,
        row=row, col=col
    )

    # Update y-axis for each subplot
    fig.update_yaxes(
        title='T (Time of maximum C8 activity)',
        row=row, col=col
    )
    fig = add_phenotype_proportions_annotation(
        fig,
        df_traj,
        'phenotype',
        row,
        col,
        nb_cols,
        x_min,
        100, stepy=True)
    return fig


def plot_all_fret(df, group_column, time_vector,
                  tt_columns_names, nb_rows, nb_cols, phenotype_or_fate):
    """
    Plot all FRET trajectories across a specified grouping criterion (e.g., wells, positions, treatment_dose).

    This function creates a figure with multiple subplots, each representing data from a different group.

    Parameters:
        df (pd.DataFrame): Pandas DataFrame containing the FRET data.
        group_column (str): Column name used for grouping. Should be 'Well', 'Position', or 'Treatment_Dose',
                            but can be any column in the DataFrame.
        time_vector (list/array): Provides the X-axis of the FRET plot, representing time
                                  (e.g., from 0 to 360 minutes).
        tt_columns_names (list of str): Column names under which the smoothed FRET
                                        trajectories are stored (e.g., 'plot_traj_1', 'plot_traj_2').
        nb_rows (int): Total number of rows for the subplot grid.
        nb_cols (int): Total number of columns for the subplot grid.
        phenotype_or_fate (str): Category for plotting, either 'phenotype' or 'fate'.
    """

    # Create a list of unique groups in the order they will be used
    ordered_groups = [group for group, _ in df.groupby(group_column)]

    # Create a subplot figure with titles in the correct order
    fig = make_subplots(rows=nb_rows, cols=nb_cols,
                        subplot_titles=[create_subtitle(df, group_column, group) for group in ordered_groups])

    # Iterate over the DataFrame grouped by the group_column
    for i, group in enumerate(ordered_groups):
        group_df = df[df[group_column] == group]
        # Add each group's data as a separate subplot
        row, col = (i // nb_cols) + 1, (i % nb_cols) + 1

        fig = plot_fret(
            fig,
            group_df,
            time_vector,
            tt_columns_names,
            phenotype_or_fate,
            row,
            col,
            nb_cols)
        i += 1
    title = f"<b>Time trajectories {phenotype_or_fate}</b>"
    fig.update_layout(height=500 * nb_rows,
                      title_text=f"{title}<br>Hypothesis: {df['Hypothesis'].iloc[0]}")

    fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
    div_id = f"time-traj-{phenotype_or_fate}"
    fig_html_with_id = fig_html.replace('<div>', f'<div id="{div_id}">', 1)

    return {title: fig_html_with_id}


def plot_all_distribution(df, group_column, nb_rows,
                          nb_cols, phenotype_or_fate):
    """
    Create bar plots of distributions (e.g., phenotype: Tolerant or Sensitive)
    across specified grouping criteria such as 'Well', 'Position', or 'Treatment_Dose'.

    This function generates a series of subplots, each representing a different group,
    and organizes them into a single tab.

    Parameters:
        df (pd.DataFrame): Pandas DataFrame containing the data.
        group_column (str): Column name used for grouping the data. Recommended values
                            include 'Well', 'Position', or 'Treatment_Dose', but it can
                            be any column in the DataFrame.
        nb_rows (int): Total number of rows for the subplot grid.
        nb_cols (int): Total number of columns for the subplot grid.
        phenotype_or_fate (str): Category to be plotted, either 'phenotype' or 'fate'.
    """
    # Create a list of unique groups in the order they will be used
    ordered_groups = [group for group, _ in df.groupby(group_column)]

    # Create a subplot figure with titles in the correct order
    fig = make_subplots(rows=nb_rows, cols=nb_cols,
                        subplot_titles=[create_subtitle(df, group_column, group) for group in ordered_groups])

    # Iterate over the DataFrame grouped by the group_column
    for i, group in enumerate(ordered_groups):
        group_df = df[df[group_column] == group]
        row, col = (i // nb_cols) + 1, (i % nb_cols) + 1
        fig = plot_distribution(
            fig,
            group_df,
            phenotype_or_fate,
            row,
            col,
            nb_cols)
        i += 1
    title = f"<b>Distributions of {phenotype_or_fate}</b>"
    fig.update_layout(
        height=300 * nb_rows,
        title_text=f"{title}<br>Hypothesis: {df['Hypothesis'].iloc[0]}")

    fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
    return {title: fig_html}


def plot_all_slope_max_k(df, group_column, slope_max_or_k,
                         time_phenotyping_in_min, cutoff_time, nb_rows, nb_cols):
    """
    Create violin plots of slope_max or k of the phenotype: Tolerant or Sensitive
    across specified grouping criteria ('Well', 'Position', 'Treatment_Dose').

    This function creates a tab containing all subplots.

    Parameters:
        df (pd.DataFrame): Pandas DataFrame containing the data.
        group_column (str): Name of the column to group data by. Should be one of
                            'Well', 'Position', or 'Treatment_Dose' but can be any column.
        slope_max_or_k (str): Category to plot, one of 'slope_max' or 'k'.
        time_phenotyping_in_min (int): End time of phenotype (Sensitive or Tolerant)
        nb_rows (int): Total number of rows for subplots.
        nb_cols (int): Total number of columns for subplots.
    """
    # Create a list of unique groups in the order they will be used
    ordered_groups = [group for group, _ in df.groupby(group_column)]

    # Create a subplot figure with titles in the correct order
    fig = make_subplots(rows=nb_rows, cols=nb_cols,
                        subplot_titles=[create_subtitle(df, group_column, group) for group in ordered_groups])

    # Iterate over the DataFrame grouped by the group_column
    for i, group in enumerate(ordered_groups):
        group_df = df[df[group_column] == group]

        row, col = (i // nb_cols) + 1, (i % nb_cols) + 1
        fig = plot_slope_max_k(
            fig,
            group_df,
            slope_max_or_k,
            time_phenotyping_in_min,
            cutoff_time,
            row,
            col)
        i += 1
    title = f"<b>Violin {slope_max_or_k} distribution</b>"
    fig.update_layout(height=300 * nb_rows,
                      title_text=f"{title}<br>Hypothesis: {df['Hypothesis'].iloc[0]}")

    fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
    return {title: fig_html}


def plot_all_C8_scatter(df, group_column, nb_rows, nb_cols):
    """
    Create scatter plots of k/time_max from the C8 phenotyping model using Plotly,
    grouped by the specified column.

    This function generates multiple scatter plots, each representing data from a different group,
    and organizes them into a grid layout.

    Parameters:
        df (pd.DataFrame): DataFrame containing data for k, time_max_C8_activity, and phenotypes.
        group_column (str): Column name used for grouping the data. Recommended values
                            include 'Well', 'Position', or 'Treatment_Dose', but it can
                            be any column in the DataFrame.
        nb_rows (int): Total number of rows for the subplot grid.
        nb_cols (int): Total number of columns for the subplot grid.
    """
    # Create a list of unique groups in the order they will be used
    ordered_groups = [group for group, _ in df.groupby(group_column)]

    # Create a subplot figure with titles in the correct order
    fig = make_subplots(rows=nb_rows, cols=nb_cols,
                        subplot_titles=[create_subtitle(df, group_column, group) for group in ordered_groups])

    # Iterate over the DataFrame grouped by the group_column
    for i, group in enumerate(ordered_groups):
        group_df = df[df[group_column] == group]
        row, col = (i // nb_cols) + 1, (i % nb_cols) + 1
        fig = plot_C8_scatter(fig, group_df, row, col, nb_cols)
        i += 1

    title = "<b>k vs time maximum C8 activity</b>"
    fig.update_layout(height=300 * nb_rows,
                      title=f"{title}<br>Hypothesis: {df['Hypothesis'].iloc[0]}",
                      showlegend=True
                      )

    fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
    return {title: fig_html}


def plot_all_density_death(df, group_column, nb_rows, nb_cols):
    """
    Create a grid of density distribution plots for death times in different wells using Plotly.

    This function generates a figure with multiple subplots, each representing the death time
    distribution for a specific well. The plots are organized in a grid layout as specified by
    the number of rows and columns.

    Parameters:
        df (pd.DataFrame): DataFrame containing the data, including death times and wells.
        group_column (str): Column name used for grouping the data. Recommended values
                            include 'Well', 'Position', or 'Treatment_Dose', but it can
                            be any column in the DataFrame.
        nb_rows (int): Total number of rows in the subplot grid.
        nb_cols (int): Total number of columns in the subplot grid.
    """
    # Create a list of unique groups in the order they will be used
    ordered_groups = [group for group, _ in df.groupby(group_column)]

    # Create a subplot figure with titles in the correct order
    fig = make_subplots(rows=nb_rows, cols=nb_cols,
                        subplot_titles=[create_subtitle(df, group_column, group) for group in ordered_groups])

    # Iterate over the DataFrame grouped by the group_column
    for i, group in enumerate(ordered_groups):
        group_df = df[df[group_column] == group]
        row, col = (i // nb_cols) + 1, (i % nb_cols) + 1
        fig = plot_density_death(fig, group_df, row, col, nb_cols)
        i += 1
    title = "<b>Death time distribution</b>"
    fig.update_layout(height=300 * nb_rows,
                      title=f"<b>Death time distribution in minutes of sensitive cells</b><br>Hypothesis: {df['Hypothesis'].iloc[0]}",
                      showlegend=True
                      )

    fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
    return {title: fig_html}


def create_subtitle(df, group_column, group_value):
    """
    Generate a subtitle string for a plot based on a specific grouping in a DataFrame.

    This function selects the first row of the specified group and constructs a subtitle string
    that varies depending on the chosen grouping column. The subtitle can include details like
    well, position, treatment, dose, and units, depending on the group_column specified.

    Parameters:
        df (pd.DataFrame): DataFrame containing the data from which to extract subtitle information.
        group_column (str): The column name used for grouping, which determines the content of the subtitle.
                           Expected values are 'Well', 'Position', or 'Treatment_Dose', but it can be any column.
        group_value: The specific value of the group_column for which the subtitle is being generated.

    Returns:
        str: A formatted subtitle string for the specified group.
    """
    # Select the first row for the given group
    row = df[df[group_column] == group_value].iloc[0]
    cell = ''
    clone = row.get('Clone', '')
    treatment = row.get('Treatment', '')
    dose = row.get('Dose', '')
    unit = row.get('Unit', '')

    # Determine the cell information
    if 'Cell Type' in row:
        cell = row['Cell Type']
    elif 'Cell Line' in row:
        cell = row['Cell Line']

    # get number of cells
    count = df[(df[group_column] == group_value) & (df['fate'] != 'Discarded')].shape[0]

    # Initialize the subtitle based on the group_column
    if group_column == 'Well':
        subtitle = f"<b>{row['Well']}</b> {cell} {clone} {treatment} {dose} {unit}: {count} cells"
    elif group_column == 'Position':
        subtitle = f"<b>{row['Position']}</b> {row['Well']} {cell} {clone} {treatment} {dose} {unit}: {count} cells"
    elif group_column == 'Treatment_Dose':
        # Handle combination of Treatment and Dose
        subtitle = f"<b>{row['Treatment_Dose']}</b> {cell} {clone} {treatment} {dose} {unit}: {count} cells"
    else:
        # Default case if different grouping is used
        subtitle = f"<b>{group_value}</b>: {count} cells"

    # Additional treatments, if present
    if not pd.isna(row.get('Treatment2')):
        subtitle += f" {row['Treatment2']} {row['Dose2']} {row['Unit2']}"

    return subtitle


def generate_fig_data_visualization_across_grouping(df,
                                                    group_column,
                                                    tt_columns_names_list_for_phenotype,
                                                    tt_columns_names_list_for_fate,
                                                    time_vector_phenotype,
                                                    time_vector_fate,
                                                    time_phenotyping_in_min,
                                                    cutoff_time,
                                                    print_track_lost,
                                                    time_step):
    """
    Generate a comprehensive data visualization across a specified grouping criterion. This function plots
    comparisons of key features such as phenotype and fate distributions, k and slope violinplots, death time density,
    MSB scatter plot, and time trajectories according to phenotype and fate.

    Parameters:
        df (pd.DataFrame): DataFrame with all features for all cells of experiments.
        group_column (str): Column name used for grouping data (e.g., 'Well', 'Position', 'Treatment_Dose').
        tt_columns_names_list_for_phenotype (list of str): DataFrame column names corresponding to FRET points for
                                                           plotting trajectories according to phenotype. Passed
                                                           automatically as part of fig_arguments
        tt_columns_names_list_for_fate (list of str): DataFrame column names corresponding to FRET points for
                                                      plotting trajectories according to fate. Passed automatically
                                                      as part of fig_arguments
        time_vector_phenotype (list or numpy array): Time points for plotting FRET trajectories according to phenotype.
                                                     Passed automatically as part of fig_arguments
        time_vector_fate (list or numpy array): Time points for plotting FRET trajectories according to fate.
                                                Passed automatically as part of fig_arguments
        time_phenotyping_in_min (float, optional): Time at which FRET trajectories are cut to compute phenotype &
                                                    other features, used only in a label. Passed automatically as
                                                    part of fig_arguments
        print_track_lost (bool): Whether to consider lost as discarded (unused, needed in fig_arguments)
        time_step (int): Time in minutes between frames (unused, needed in fig_arguments)


    Returns:
        dict: title. fig_html pairs with the title of the tab and the html string that goes along with it
    """
    # Calculate the number of unique items in the group_column
    unique_groups = df[group_column].nunique()

    # Calculate the number of columns and rows for the subplot grid
    nb_cols = 3
    nb_rows = unique_groups // nb_cols + (unique_groups % nb_cols > 0)

    html_dict = dict()
    # Distribution of phenotype and fate (bar plots)
    fig_html_entry = plot_all_distribution(df=df, group_column=group_column, nb_rows=nb_rows,
                                           nb_cols=nb_cols, phenotype_or_fate='phenotype')
    html_dict.update(fig_html_entry)

    fig_html_entry = plot_all_distribution(df=df, group_column=group_column, nb_rows=nb_rows,
                                           nb_cols=nb_cols, phenotype_or_fate='fate')
    html_dict.update(fig_html_entry)

    # FRET time trajectories, phenotype and fate (line plots)
    fig_html_entry = plot_all_fret(df=df, group_column=group_column, time_vector=time_vector_phenotype,
                                   tt_columns_names=tt_columns_names_list_for_phenotype, nb_rows=nb_rows,
                                   nb_cols=nb_cols, phenotype_or_fate='phenotype')
    html_dict.update(fig_html_entry)

    fig_html_entry = plot_all_fret(df=df, group_column=group_column, time_vector=time_vector_fate,
                                   tt_columns_names=tt_columns_names_list_for_fate, nb_rows=nb_rows,
                                   nb_cols=nb_cols, phenotype_or_fate='fate')
    html_dict.update(fig_html_entry)

    # Violin plots of slope and k
    fig_html_entry_max = plot_all_slope_max_k(df=df, group_column=group_column, slope_max_or_k='slope_max',
                                          time_phenotyping_in_min=time_phenotyping_in_min, cutoff_time=cutoff_time,
                                          nb_rows=nb_rows,
                                          nb_cols=nb_cols)
 
    html_dict.update(fig_html_entry_max)
    
    fig_html_entry_mean = plot_all_slope_max_k(df=df, group_column=group_column, slope_max_or_k='slope_mean_four_last_frames',
                                          time_phenotyping_in_min=time_phenotyping_in_min, cutoff_time=cutoff_time,
                                          nb_rows=nb_rows,
                                          nb_cols=nb_cols)
    html_dict.update(fig_html_entry_mean)


    fig_html_entry_k = plot_all_slope_max_k(df=df, group_column=group_column, slope_max_or_k='k',
                                          time_phenotyping_in_min=time_phenotyping_in_min, cutoff_time=cutoff_time,
                                          nb_rows=nb_rows,
                                          nb_cols=nb_cols)
    html_dict.update(fig_html_entry_k)

    # MSB scatter plot
    fig_html_entry = plot_all_C8_scatter(df=df, group_column=group_column, nb_rows=nb_rows, nb_cols=nb_cols)
    html_dict.update(fig_html_entry)

    # Density death time plots
    fig_html_entry = plot_all_density_death(df=df, group_column=group_column, nb_rows=nb_rows, nb_cols=nb_cols)
    html_dict.update(fig_html_entry)

    return html_dict


def generate_fig_data_visualization_within_grouping(df,
                                                    group_column,
                                                    tt_columns_names_list_for_phenotype,
                                                    tt_columns_names_list_for_fate,
                                                    time_vector_phenotype,
                                                    time_vector_fate,
                                                    time_phenotyping_in_min,
                                                    cutoff_time,
                                                    print_track_lost,
                                                    time_step):
    """
    Generate a comprehensive data visualization across a specified grouping criterion.
    This is within the grouping, so each group will have its own tab with
    comparisons of key features such as phenotype and fate distributions, k and slope violin plots, death time density,
    MSB scatter plot, and time trajectories according to phenotype and fate.

    Parameters:
        df (pd.DataFrame): DataFrame with all features for all cells of experiments.
        group_column (str): Column name used for grouping data (e.g., 'Well', 'Position', 'Treatment_Dose').
        tt_columns_names_list_for_phenotype (list of str): DataFrame column names corresponding to FRET points for
                                                           plotting trajectories according to phenotype. Passed
                                                           automatically as part of fig_arguments
        tt_columns_names_list_for_fate (list of str): DataFrame column names corresponding to FRET points for
                                                      plotting trajectories according to fate. Passed automatically
                                                      as part of fig_arguments
        time_vector_phenotype (list or numpy array): Time points for plotting FRET trajectories according to phenotype.
                                                     Passed automatically as part of fig_arguments
        time_vector_fate (list or numpy array): Time points for plotting FRET trajectories according to fate.
                                                Passed automatically as part of fig_arguments
        time_phenotyping_in_min (float, optional): Time at which FRET trajectories are cut to compute phenotype &
                                                    other features, used only in a label. Passed automatically as
                                                    part of fig_arguments
        print_track_lost (bool): Whether to consider lost as discarded (unused, needed in fig_arguments)
        time_step (int): Time in minutes between frames (unused, needed in fig_arguments)
    Returns:
        dict: title. fig_html pairs with the title of the tab and the html string that goes along with it
    """

    subplot_titles = ['Phenotype distribution',
                      'Fate distribution',
                      'Time trajectories cut at phenotyping time according to phenotype',
                      'Full time trajectories according to fate',
                      'FRET slope distribution',
                      'k distribution from C8 phen. model',
                      'Reproducing Roux et al. MSB (2015)',
                      'Density plot death time']
    html_dict = dict()
    # This can be well, well_df to group by wells, or can group by Treatment,
    # Position, etc

    for group, group_df in df.groupby(group_column):
        fig = make_subplots(rows=4, cols=2,
                            subplot_titles=subplot_titles)
        fig = plot_distribution(fig, group_df, 'phenotype', 1, 1, 2)
        fig = plot_distribution(fig, group_df, 'fate', 1, 2, 2)
        fig = plot_fret(fig, group_df, time_vector_phenotype, tt_columns_names_list_for_phenotype,
                        'phenotype', 2, 1, 2)
        fig = plot_fret(fig, group_df, time_vector_fate, tt_columns_names_list_for_fate,
                        'fate', 2, 2, 2)

        fig = plot_both_slopes(fig, group_df,  time_phenotyping_in_min, cutoff_time, 3, 1)
        fig = plot_slope_max_k(fig, group_df, 'k', time_phenotyping_in_min, cutoff_time, 3, 2)
        fig = plot_C8_scatter(fig, group_df, 4, 1, 2)
        fig = plot_density_death(fig, group_df, 4, 2, 2)
        
        # fig = plot_distribution(fig, group_df, 'phenotype', 1, 1, 2)
        # fig = plot_distribution(fig, group_df, 'fate', 1, 2, 2)
        # fig = plot_fret(fig, group_df, time_vector_phenotype, tt_columns_names_list_for_phenotype,
        #                 'phenotype', 2, 1, 2)
        # fig = plot_fret(fig, group_df, time_vector_fate, tt_columns_names_list_for_fate,
        #                 'fate', 2, 2, 2)
        # fig = plot_slope_max_k(fig, group_df, 'slope_max', time_phenotyping_in_min, cutoff_time, 3, 3)
        # fig = plot_slope_max_k(fig, group_df, 'slope_mean_four_last_frames', time_phenotyping_in_min, cutoff_time, 3, 4)
        # fig = plot_slope_max_k(fig, group_df, 'k', time_phenotyping_in_min, cutoff_time, 3, 1)
        # fig = plot_C8_scatter(fig, group_df, 4, 1, 2)
        # fig = plot_density_death(fig, group_df, 4, 2, 2)

        title = create_subtitle(df, group_column, group)
        fig.update_layout(height=1500, showlegend=True, title=title, autosize=True)  # Make the figure responsive

        fig_html = fig.to_html(full_html=False, include_plotlyjs='cdn')
        html_dict[title] = fig_html
    return html_dict


def generate_interactive_plot(pathway_pickle_file, config_path=None, group_by='Well', progress_callback=None):
    """
    Generates an interactive plot and accompanying HTML report from a specified pickle file containing trajectory data.

    The function processes trajectory data, generates plots for data analysis across and within specified grouping
    columns, and compiles the results into an HTML report. Progress can be tracked and reported through a callback.

    Parameters:
    - pathway_pickle_file (str): Path to the pickle file containing trajectory data.
    - config_path (str): Path to the configuration file that specifies parameters for trajectory analysis.
    - group_by (str, optional): Column name to group data by for analysis. Defaults to 'Well'.
    - progress_callback (callable, optional): Function to call for progress updates. It should accept two arguments:
      progress percentage (int) and a status message (str).

    The process includes the following steps:
    1. Reading the pickle file to obtain experiment data.
    2. Analyzing trajectories for all wells with provided configurations.
    3. Generating line plots across and within the specified grouping.
    4. Combining results into HTML strings.
    5. Generating an HTML report that includes visualizations.

    Progress is reported at key stages of the process if a progress callback is provided. The HTML report is saved to
    the same directory as the input pickle file, with a change from the .pkl to .html extension.

    The function returns nothing, but as a side effect, it writes the generated HTML content to a file.

    Raises:
    - Various exceptions related to file operations, pandas operations, or if the progress_callback is not callable.
    """
    # Read pickle file
    df_all_exp = pd.read_pickle(pathway_pickle_file)
    if progress_callback:
        progress_callback(10, 'Analyzing Trajectories')
    df_all_exp, fig_arguments = process_traj_all_wells(df_all_exp, config_path, progress_callback)
    
    # print(list(df_all_exp.columns))
    if progress_callback:
        progress_callback(75, 'Generating Plots Across ' + group_by)
    print('Generating Plots Across ' + group_by)
    df_all_exp['Treatment_Dose'] = df_all_exp['Treatment'] + ' ' + df_all_exp['Dose'].astype(str) + ' ' + df_all_exp['Unit']
    df_all_exp['Date_Treatment_Dose'] = df_all_exp['Date'].astype(str) + ' ' + df_all_exp['Treatment_Dose']
    df_all_exp['hover_text'] = df_all_exp['Well'] + ', ' + df_all_exp['Position'] + ', ' + df_all_exp['Original Cell ID'].astype(str)


    # Comparison across wells
    # number columns as a parameter?
    html_strings1 = generate_fig_data_visualization_across_grouping(df=df_all_exp,
                                                                    group_column=group_by,
                                                                    **fig_arguments)
    if progress_callback:
        progress_callback(85, 'Generating Plots Within ' + group_by)

    html_strings2 = generate_fig_data_visualization_within_grouping(df=df_all_exp,
                                                                    group_column=group_by,
                                                                    **fig_arguments)
    if progress_callback:
        progress_callback(95, 'Generating html')

    # Combine the dictionaries
    html_strings = {**html_strings1, **html_strings2}

    # Filter out 'Discarded' cells first
    df_filtered = df_all_exp[df_all_exp['phenotype'] != 'Discarded']

    # Aggregate to get count of cells per well
    cells_per_well = df_filtered.groupby('Well').size().reset_index(name='# of cells')

    # Create a dataframe with unique wells
    filenames_df = df_all_exp.drop_duplicates('Position').copy()

    # Merge the count back to filenames_df based on 'Well'
    filenames_df = filenames_df.merge(cells_per_well, on='Well', how='left')

    html_content = generate_html_report(html_strings=html_strings,
                                        wells_df=filenames_df,
                                        time_phenotyping_in_min=fig_arguments['time_phenotyping_in_min'],
                                        cutoff_time=fig_arguments['cutoff_time'],
                                        time_step=fig_arguments['time_step'],
                                        print_track_lost=fig_arguments['print_track_lost'],
                                        version=__version__)

    dir_name, file_name = os.path.split(pathway_pickle_file)
    # Change the file extension from .pkl to .html
    file_name_html = os.path.splitext(file_name)[0] + ".html"

    # Combine the directory and new file name to get the new path
    html_file_path = os.path.join(dir_name, file_name_html)

    with open(html_file_path, "w", encoding="utf-8") as file:
        file.write(html_content)
    if progress_callback:
        progress_callback(100, 'Done!')


def parse_arguments():
    """
    Parses command line arguments for a script that creates interactive plots from DataFrame and saves to an HTML file.

    This function sets up command line argument parsing and associates the expected arguments with their corresponding
    actions in the script. It uses Python's argparse library to define expected arguments, set defaults, and handle
    user input from the command line.

    Users must provide a configuration file 'config_plot.ini'; this is created by the launch_pipeline interface.

    Arguments:
    - path_to_pickle (str): Mandatory argument specifying the path to the pickle file containing DataFrame data.
    - config_path (str): Mandatory argument specifying the path to the configuration file.
    - --group_by (str): Optional argument to group data by a specific column for analysis; defaults to 'Well'.
    - --show (bool): Optional flag that, when specified, will suppress the display of figures.

    Returns:
    - Namespace: A Namespace object containing the arguments and their values as parsed from the command line.

    Example usage:
    python3.10 interactivePlot.py path_to_data.pkl --config_path config_plot.ini --group_by Position
    """

    parser = argparse.ArgumentParser(description='Create interactive plots from DataFrame and save to html file')
    parser.add_argument('path_to_pickle', help='Path to the pickle file')
    parser.add_argument('config_path', help='Configuration file')
    parser.add_argument('--group_by', help='Optional group by parameter', default='Well')
    return parser.parse_args()


# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    args = parse_arguments()
    generate_interactive_plot(args.path_to_pickle, args.config_path, args.group_by)
