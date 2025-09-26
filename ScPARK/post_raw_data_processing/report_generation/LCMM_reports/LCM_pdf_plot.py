# -*- coding: utf-8 -*-
"""
Created on Thu Oct 26 13:40:13 2023

@author: mpere

Removing mean_CTRL_cell & normalization will be mandatory
derivative is computed with np.gradient
"""
__version__ = '1.0.1'
# =============================================================================
# IMPORT
# =============================================================================
import pandas as pd
import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.ticker as ticker
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from matplotlib.ticker import MaxNLocator
import matplotlib.backends.backend_pdf as plt_b_pdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from pypdf import PdfWriter
import matplotlib
from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells
import argparse
import configparser
from datetime import datetime
import ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories as analyzeTrajectories
# =============================================================================
# FUNCTIONS
# =============================================================================


def get_report_signature():
    home_dir = os.environ.get('HOME', "~")
    # Get config gui file
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    # print( config_glow_file)
    config_glow.read(os.path.join(current_folder, config_glow_file))
    config_glow.read(config_glow_file)

    signature_dict = dict(config_glow.items('ReportSignature'))
  
    return signature_dict


def plot_tt_according_to_phenotype( df, time_vector, tt_columns_names_list,
                                   ax = [], show_title=True,
                                   y_lim = None):

    """
    Plot FRET time trajectories according to cell phenotype.

    Parameters
    ----------
    ax : matplotlib.axes._subplots.AxesSubplot:
    df : pandas dataframe
        contains all the features extracted from the FRET signal of all cells
        of the experiments
    time_vector : numpy array or list
        time vector.
    tt_columns_names_list : df columns names corresponding to FRET points
    show_title : Bool, optional
        True if ax should have a title, False if not title is needed. The default is True.

    Returns
    -------
    ax : matplotlib.axes._subplots.AxesSubplot:
       subplots ax with the FRET time trajectories on it, colored according to phenotype

    """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)
   

    # Trajectories according to phenotype
    # Get phenotype
    list_phenotype = df['phenotype'].drop_duplicates().sort_values(ascending=False)
    list_phenotype = list_phenotype[list_phenotype!='Discarded']
    # print(list_phenotype)
    
    p_legend = []
    p_legend_name = []
    for phenotype in list_phenotype:
        df_tmp = pd.DataFrame(df[df['phenotype']==phenotype].loc[:, tt_columns_names_list])
        # print(df.index)
        df_tmp.columns = time_vector
        # tolerant
        df_tmp.T.plot(color=df[df['phenotype']==phenotype]['phenotype_color'].to_numpy(dtype='str'),
                      ax=ax,
                      label=phenotype)
        p = ax.plot(time_vector, df_tmp.iloc[0,:], 
                        color=df[df['phenotype']==phenotype]['phenotype_color'].to_numpy(dtype='str')[0], label=phenotype)
        p_legend.append(p[0])
        p_legend_name.append(phenotype)
        # add crosses
        if phenotype == 'Sensitive':
            for ind in df_tmp.index:
                cell_traj = df_tmp.loc[ind,:]
                cell_traj_without_nan = cell_traj[~np.isnan(cell_traj)]
                name_columns = df_tmp.columns[~np.isnan(cell_traj)][-1]
                time = time_vector[len(cell_traj_without_nan)-1]
                ax.scatter(time,cell_traj_without_nan.iloc[-1], marker = 'x', c='k', s= 24)
                # ax.text(time,cell_traj_without_nan.iloc[-1], str(ind))
        
 
    
   
    # Handles duplicated labels
    handles, labels = ax.get_legend_handles_labels()
    unique_fate_df = df['phenotype'].drop_duplicates()
    
    unique_fate_df = df['phenotype'].drop_duplicates()
    unique_fate_df = unique_fate_df[unique_fate_df !='Discarded']


    # legend
    ax.legend(p_legend,p_legend_name, loc = 'lower right')
    
    if not y_lim:
        ax.set_ylabel(r'$\bf{FRET\ time\ traj.}$')
    else:
        ax.set_ylim(y_lim)
        ax.set_ylabel(r'$\bf{FRET\ time\ traj.}$') 

 
    # Layout
    ax.set_xlabel(r'$\mathbf{Time}$' + '\n(in minutes)')
    # ax.set_ylabel(r'$\mathbf{FRET\ time\ traj.}$')
    if show_title:
        ax.set_title(
            'Time trajectories cut\nat phenotyping time\naccording to phenotype',
            fontweight='bold')

    # Remove the legend
    # ax.legend().set_visible(False)

    return ax


def plot_tt_according_to_fate(ax, df, time_vector, tt_columns_names_list,
                              show_title=True,  y_lim = None):
    """
    Plot FRET time trajectories according to cell FATE.

    Parameters
    ----------
    ax : matplotlib.axes._subplots.AxesSubplot:
    df : pandas dataframe
        contains all the features extracted from the FRET signal of all cells
        of the experiments
    time_vector : numpy array or list
        time vector.
    tt_columns_names_list : df columns names corresponding to FRET points
    show_title : Bool, optional
        True if ax should have a title, False if not title is needed. The default is True.

    Returns
    -------
    ax : matplotlib.axes._subplots.AxesSubplot:
       subplots ax with the FRET time trajectories on it, colored according to fate
    """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)
    # Trajectories according to fate
    df_tmp = pd.DataFrame(df.loc[:, tt_columns_names_list])
    df_tmp.columns = time_vector
    df_tmp.T.plot(color=df['fate_color'].to_numpy(dtype='str'),
                  ax=ax,
                  label=df['fate'])

    
    unique_fate_df = df['fate'].drop_duplicates()
    unique_fate_df = unique_fate_df[unique_fate_df!='Discarded']
    
    # Crosses at the end of each sensitive traj
    # sensitive_df = df_tmp
   
    # Plot trajectories and create legend only for unique phenotypes
    p_legend = []
    p_legend_name = []
    for fate in unique_fate_df:
        fate_data = df[df['fate'] == fate]
        
        p = ax.plot(time_vector, fate_data[tt_columns_names_list].T,
                    color=fate_data['fate_color'].iloc[0], label=fate)
        p_legend.append(p[0])
        p_legend_name.append(fate)
   
    
    ax.legend(p_legend,p_legend_name, loc = 'lower right')

    # Layout
    # Compute y_lim sup
    if not y_lim:
        ax.set_ylabel(r'$\bf{FRET\ time\ traj.}$')
    else:
        ax.set_ylim(y_lim)
        ax.set_ylabel(r'$\bf{FRET\ time\ traj.}$') 
     
        # ax.text(0.9,time_vector[-1],'Zoom!')
    ax.set_xlabel(r'$\mathbf{Time}$' + '\n(in minutes)')

    if show_title:
        ax.set_title(
            'Full time trajectories\naccording to fate',
            fontweight='bold')

  
    return ax

def boxplot_for_both_slopes(ax, df, time_phenotyping_in_min, show_title=True):
    """
    Create a boxplot of FRET slope (last frame & max) distribution for different phenotypes.

    Parameters:
    - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the boxplot on.
    - df (pd.DataFrame): DataFrame containing data for FRET slope and phenotypes.
    - time_phenotyping_in_min (int, optional): Time in minutes after which phenotyping occurred.
    - show_title (bool, optional): Whether to show the title on the plot.

    Returns:
    matplotlib.axes._subplots.AxesSubplot: The subplot with the boxplot.
    """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)
    # Boxplot slope according to phenotype
    # df['phenotype'] = df['phenotype'].astype('category', ordered=True)
    
    # Step 1: Create new columns for slope_type and combined phenotype + slope_type
    
    
    df_max = df[['phenotype', 'slope_max','phenotype_color']].copy()
    df_max = df_max[df_max['phenotype'] != 'Discarded']
    df_max['slope'] = df_max['slope_max']
    df_max['slope_type'] = 'slope_max'
    df_max['phenotype + slope_type'] = df_max['phenotype'] + '/ max'
    
    df_last = df[['phenotype', 'slope_mean_four_last_frames','phenotype_color']].copy()
    df_last= df_last[df_last['phenotype'] != 'Discarded']
    df_last['slope'] = df_last['slope_mean_four_last_frames']
    df_last['slope_type'] = 'slope_mean_four_last_frames'
    df_last['phenotype + slope_type'] = df_last['phenotype'] + ' last'
    
    # Step 2: Concatenate the DataFrames vertically
    df_combined = pd.concat([df_max, df_last], axis=0)
    
    # Step 3: Drop unnecessary columns and reset index
    df_combined = df_combined.drop(columns=['slope_max', 'slope_mean_four_last_frames'], errors='ignore').reset_index(drop=True)
    
    # print(df_combined['slope_type'])
        
    
    palette = dict(df_combined[['phenotype','phenotype_color']].drop_duplicates('phenotype').to_numpy(dtype='str'))

    ax = sns.boxplot(x='slope_type', y='slope',
                data= df_combined,
                palette=palette, hue='phenotype',
                ax=ax, boxprops={'alpha': 0.5}, legend = False)
    
    sns.stripplot(x='slope_type', y='slope',
                  data=df_combined,
                  hue='phenotype',
                  dodge=True,
                  palette=palette,
                  ax=ax)
    # ax = sns.boxplot(x='phenotype + slope_type', y='slope',
    #                  data=df_combined, hue = 'phenotype + slope_type',
    #                  palette=palette)
    # sns.stripplot(x='phenotype + slope_type', y='slope',
    #               data=df_combined, hue='phenotype + slope_type',
                                 # palette=palette, alpha=0.5)
    
 

   
    # ax.legend_.remove()
    ax.set_xlabel(
        r'$\mathbf{Phenotype}$' +
        '\nafter ' +
        str(time_phenotyping_in_min) +
        ' min of exp.')
    ax.set_ylabel(r'$\mathbf{FRET}$' + r'$\mathbf{ slopes}$')
    if show_title:
        ax.set_title('Boxplot\nFRET slope max & last frame distribution', fontweight='bold')
    ax.legend('', frameon=False)
    return ax
    
def boxplot_for_slope_max(ax, df, time_phenotyping_in_min, show_title=True):
    """
    Create a boxplot of FRET slope distribution for different phenotypes.

    Parameters:
    - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the boxplot on.
    - df (pd.DataFrame): DataFrame containing data for FRET slope and phenotypes.
    - time_phenotyping_in_min (int, optional): Time in minutes after which phenotyping occurred.
    - show_title (bool, optional): Whether to show the title on the plot.

    Returns:
    matplotlib.axes._subplots.AxesSubplot: The subplot with the boxplot.
    """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)
    # Boxplot slope according to phenotype
    # df['phenotype'] = df['phenotype'].astype('category', ordered=True)
    palette = dict(df[['phenotype','phenotype_color']].drop_duplicates('phenotype').to_numpy(dtype='str'))
    ax = sns.boxplot(x='phenotype', y='slope_max',
                data=df[df['phenotype'] != 'Discarded'].sort_values(
                    'phenotype', ascending=False),

                palette=palette, hue='phenotype',
                ax=ax, boxprops={'alpha': 0.5}, legend = False)
    sns.stripplot(x='phenotype', y='slope_max',
                  data=df[df['phenotype'] != 'Discarded'].sort_values(
                      'phenotype', ascending=False),
                  hue='phenotype',
                  palette=palette,
                  ax=ax)
    # ax.legend_.remove()
    ax.set_xlabel(
        r'$\mathbf{Phenotype}$' +
        '\nafter ' +
        str(time_phenotyping_in_min) +
        ' min of exp.')
    ax.set_ylabel(r'$\mathbf{FRET}$' + r'$\mathbf{ slope_max}$')
    if show_title:
        ax.set_title('Boxplot\nFRET slope max distribution', fontweight='bold')
    ax.legend('', frameon=False)
    return ax

def boxplot_for_slope_mean_four_last_frames(ax, df, time_phenotyping_in_min, show_title=True):
    """
    Create a boxplot of FRET slope distribution for different phenotypes.

    Parameters:
    - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the boxplot on.
    - df (pd.DataFrame): DataFrame containing data for FRET slope and phenotypes.
    - time_phenotyping_in_min (int, optional): Time in minutes after which phenotyping occurred.
    - show_title (bool, optional): Whether to show the title on the plot.

    Returns:
    matplotlib.axes._subplots.AxesSubplot: The subplot with the boxplot.
    """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)
    # Boxplot slope according to phenotype
    # df['phenotype'] = df['phenotype'].astype('category', ordered=True)
    palette = dict(df[['phenotype','phenotype_color']].drop_duplicates('phenotype').to_numpy(dtype='str'))
    ax = sns.boxplot(x='phenotype', y='slope_mean_four_last_frames',
                data=df[df['phenotype'] != 'Discarded'].sort_values(
                    'phenotype', ascending=False),

                palette=palette, hue='phenotype',
                ax=ax, boxprops={'alpha': 0.5}, legend = False)
    sns.stripplot(x='phenotype', y='slope_mean_four_last_frames',
                  data=df[df['phenotype'] != 'Discarded'].sort_values(
                      'phenotype', ascending=False),
                  hue='phenotype',
                  palette=palette,
                  ax=ax)
    # ax.legend_.remove()
    ax.set_xlabel(
        r'$\mathbf{Phenotype}$' +
        '\nafter ' +
        str(time_phenotyping_in_min) +
        ' min of exp.')
    ax.set_ylabel(r'$\mathbf{FRET}$' + r'$\mathbf{ slope last frame}$')
    if show_title:
        ax.set_title('Boxplot\nFRET slope last distribution', fontweight='bold')
    ax.legend('', frameon=False)
    return ax

def boxplot_for_k(ax, df, time_phenotyping_in_min, show_title=True):
    """
    Create a boxplot of FRET C8 phenomenological model k parameters
    distribution for different phenotypes.

    Parameters:
    - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the boxplot on.
    - df (pd.DataFrame): DataFrame containing data for FRET slope and phenotypes.
    - time_phenotyping_in_min (int, optional): Time in minutes after which phenotyping occurred
    - show_title (bool, optional): Whether to show the title on the plot.

    Returns:
    matplotlib.axes._subplots.AxesSubplot: The subplot with the boxplot.
    """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)

    # Filter out 'Discarded' phenotypes and sort
    filtered_df = df[df['phenotype'] != 'Discarded'].sort_values('phenotype', ascending=False)

    # Boxplot k according to phenotype
    palette = dict(df[['phenotype','phenotype_color']].drop_duplicates('phenotype').to_numpy(dtype='str'))
   
    sns.boxplot(x='phenotype', y='k', data=filtered_df,
                hue='phenotype', palette=palette,
                ax=ax, boxprops={'alpha': 0.5}, legend = False)
    sns.stripplot(x='phenotype', y='k', data=filtered_df,
                  hue='phenotype', palette=palette,
                  ax=ax)

    # Set labels and title
    ax.set_xlabel(r'$\mathbf{Phenotype}$' + ' \nafter ' + str(time_phenotyping_in_min) + ' min of exp.')
    ax.set_ylabel(r'$\mathbf{k}$' + '\nfrom C8 phen. model')
    if show_title:
        ax.set_title('Boxplot\nk distribution from C8 phen. model', fontweight='bold')

    # Remove the legend
    ax.legend('', frameon=False)

    return ax


def scatter_plot_MSB(ax, df, show_title=True):
    """
   Create a scatter plot of k/time_max from the C8 phenotyping model.

   Parameters:
   - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the scatter plot on.
   - df (pd.DataFrame): DataFrame containing data for k, time_max_C8_activity, and phenotypes.
   - show_title (bool, optional): Whether to show the title on the plot.

   Returns:
   matplotlib.axes._subplots.AxesSubplot: The subplot with the scatter plot.
   """
    if type(ax) != matplotlib.axes._axes.Axes:
       fig,ax = plt.subplots(1,1)
    unique_phenotype_df = df['phenotype'].drop_duplicates()

    for phenotype in unique_phenotype_df:
        # Scatter plot k/ time max c8 activity
        ax.scatter(df['k'][df['phenotype'] == phenotype],
                   df['time_max_C8_activity'][df['phenotype'] == phenotype],
                   color=df['phenotype_color'][df['phenotype'] == phenotype], label=phenotype)

    ax.legend('', frameon=False)

    # Layout
    ax.set_xscale('log')
    ax.set_xlabel(r'$\mathbf{k}$ in log' + '\nfrom C8 phen. model')
    ax.set_ylabel(r'$\mathbf{\tau}$' + '\n(Time of maximum C8 activity)')
    if show_title:
        ax.set_title(
            'Scatter plot\nReproducing Roux et al. MSB (2015)',
            fontweight='bold')
    return ax


def density_plot_death_time(ax, df, show_title=True):
    """
   Create a density plot of death times for sensitive cells.

   Parameters:
   - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the density plot on.
   - df (pd.DataFrame): DataFrame containing data for death_time_in_min and sensitive cells.
   - show_title (bool, optional): Whether to show the title on the plot.

   Returns:
   matplotlib.axes._subplots.AxesSubplot: The subplot with the death time density plot.
   """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)
    try:
        df2 = df['death_time_in_min'][df['death_time_in_min'] >= 0]
        if len(df2) > 1:
            df['death_time_in_min'][df['death_time_in_min']
                                >= 0].plot.kde(ax=ax, color='r')
            data = ax.lines[0].get_xydata()
            max_y = np.max(data[:, 1]) + 0.05 * np.max(data[:, 1])
            ax.set_ylim([0, max_y])
    except np.linalg.LinAlgError:
        print('not enough cells dead to build the histogram')
    ax.set_xlabel(
        r'$\mathbf{Death\ time}$' +
        '\nfor sensitive cells (in minutes)')
    ax.set_ylabel(r'$\mathbf{Density}$')
    
    if show_title:
        ax.set_title('Density plot\ndeath times', fontweight='bold')
    return ax


def distribution_plot_fate(ax, df_fate,
                           show_title=True):
    """
  Create a distribution plot of cell fate.

  Parameters:
  - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the distribution plot on.
  - df (pd.DataFrame): DataFrame containing data for cell fate.
  - show_title (bool, optional): Whether to show the title on the plot.

  Returns:
  matplotlib.axes._subplots.AxesSubplot: The subplot with the cell fate distribution plot.
  """
    if type(ax) != matplotlib.axes._axes.Axes:
        fig,ax = plt.subplots(1,1)

    # Filter out the rows where phenotype is "Discarded"
    df_fate = df_fate[df_fate['fate'] != 'Discarded']
    # Count the number of rows for each phenotype
    fate_counts = df_fate['fate'].value_counts().reset_index()
    fate_counts.columns = ['fate', 'Cell count']
    fate_counts = fate_counts.sort_values('fate', ascending=False)

    custom_order = ['Surviving', 'Dead'] +\
        [other_fate for other_fate in fate_counts['fate']
            if other_fate not in ['Surviving', 'Dead']]

    # Convert the 'fate' column to a Categorical data type with custom order
    fate_counts['fate'] = pd.Categorical(
        fate_counts['fate'],
        categories=custom_order,
        ordered=True)

    # Sort the DataFrame based on the 'fate' column
    sorted_fate_counts = fate_counts.sort_values(by='fate', ascending = True)
    sorted_fate_counts['Fate proportion in %'] = 100*sorted_fate_counts['Cell count']/np.sum(sorted_fate_counts['Cell count'])

    
  
    # Barplot
    palette = dict(df_fate[['fate','fate_color']].drop_duplicates('fate').to_numpy(dtype='str'))
   
    ax = sns.barplot(x='Fate proportion in %', y='fate', data=sorted_fate_counts, orient='h', hue='fate',
                ax=ax,
                palette=palette, width = 1.2)
    # ax.legend_.remove()
    # Layout
    if show_title:
        ax.set_title('\n\n\n' + r'$\mathbf{Fate\ distribution}$')
    for i, (p,phen, phen_label) in enumerate(zip(ax.patches,range(fate_counts.shape[0]),fate_counts['fate'])):
    
        # axs[3,1].annotate(f'{p.get_width():.2f}', (p.get_width(),  p.get_y() + p.get_height() / 2), ha='left', va='center')
        ax.annotate(f"{int(sorted_fate_counts.iloc[i,1])}", (p.get_width() / 2, p.get_y() + p.get_height() / 2),
                    ha='left', va='center', color='deepskyblue', fontweight='bold')
    ax.set_ylabel(r'$\mathbf{Fate}$')
    ax.set_xlabel(r'$\mathbf{Fate\ proportion\ in\ \%}$')
    return ax


def distribution_plot_phenotype(ax, df_phenotype,
                                show_title=True):
    """
   Create a distribution plot of cell phenotype.

   Parameters:
   - ax (matplotlib.axes._subplots.AxesSubplot): The subplot to draw the distribution plot on.
   - df (pd.DataFrame): DataFrame containing data for cell phenotype.
   - palette (dict, optional): Color palette for different cell phenotype.
   - show_title (bool, optional): Whether to show the title on the plot.

   Returns:
   matplotlib.axes._subplots.AxesSubplot: The subplot with the cell phenotype distribution plot.
   """

    if type(ax) != matplotlib.axes._axes.Axes:
       fig,ax = plt.subplots(1,1)

    # Filter out the rows where phenotype is "Discarded"
    df_phenotype = df_phenotype[df_phenotype['phenotype'] != 'Discarded']

    # Count the number of rows for each phenotype
    phenotype_counts = df_phenotype['phenotype'].value_counts().reset_index()
    phenotype_counts.columns = ['phenotype', 'Cell count']
    phenotype_counts = phenotype_counts.sort_values(
        'phenotype', ascending=False)
    phenotype_counts['Phenotype proportion in %'] = 100*phenotype_counts['Cell count']/np.sum(phenotype_counts['Cell count'])

    
    # Barplot
    palette = dict(df_phenotype[['phenotype','phenotype_color']].drop_duplicates('phenotype').to_numpy(dtype='str'))
   
    ax = sns.barplot(x='Phenotype proportion in %', y='phenotype', data=phenotype_counts, orient='h',
                ax=ax, hue='phenotype',
                palette=palette, width = 0.8)
    # ax.legend_.remove()
    # Layout
    if show_title:
        ax.set_title('\n\n\n' + r'$\mathbf{Phenotype\ distribution}$')
    # print(ax.patches)
    for i, (p,phen) in enumerate(zip(ax.patches,range(phenotype_counts.shape[0]))):
        # print(phenotype_counts.iloc[:,1],i)
        # axs[3,1].annotate(f'{p.get_width():.2f}', (p.get_width(),  p.get_y() + p.get_height() / 2), ha='left', va='center')
        ax.annotate(f'{int(phenotype_counts.iloc[i,1])}', (p.get_width() / 2, p.get_y() + p.get_height() / 2),
                    ha='left', va='center', fontweight='bold')

    ax.set_ylabel(r'$\mathbf{Phenotype}$')
    ax.set_xlabel(r'$\mathbf{Phenotype\ proportion\ in\ \%}$')
 
    return ax


def add_phenotype_proportion_barplot(ax, df,  loc):
    # Calculate proportions
    nb_cell_tol = df[df['phenotype'] == 'Tolerant'].shape[0]
    nb_cell_sen = df[df['phenotype'] == 'Sensitive'].shape[0]
    nb_cell_tol_and_sen = nb_cell_tol + nb_cell_sen
    proportion_tol = nb_cell_tol / nb_cell_tol_and_sen
    proportion_sen = nb_cell_sen / nb_cell_tol_and_sen

    # Set colors
    palette_phenotype = dict(df[['phenotype','phenotype_color']].drop_duplicates('phenotype').to_numpy(dtype='str'))
    try:
        color1 = palette_phenotype['Tolerant']
    except KeyError:
        color1 = 'b'
    try:
        color2 = palette_phenotype['Sensitive']
    except KeyError:
        color2 = 'r'

    # Create a subplot inside a subplot
    inset_axs = inset_axes(ax, width="40%", height=0.25, loc=loc)
    inset_axs.xaxis.set_ticks_position('top')
    locator = MaxNLocator(nbins=5)
    inset_axs.xaxis.set_major_locator(locator)

    # Create the bar plots
    inset_axs.barh(y=0, width=proportion_tol, color=color1)
    inset_axs.barh(y=0, width=proportion_sen, left=proportion_tol, color=color2)

    # Add text labels
    inset_axs.text(proportion_tol / 2, 0, f"{nb_cell_tol} ", ha="center", va='center', color='white', fontweight='bold', fontsize=8)
    inset_axs.text(proportion_tol + (proportion_sen / 2), 0, f"{nb_cell_sen}", ha="center", va='center', color='white', fontweight='bold', fontsize=8)

    # Remove x-ticks and y-ticks in the inset_axes
    inset_axs.set_xticks([0,0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1],['0%','','','','50','','','','','','100%'])
    inset_axs.set_yticks([])
    inset_axs.set_xlim(0, 1)

    return ax, inset_axs

def generate_fig_data_visualization_across_wells(df,
                                                 tt_columns_names_list_for_phenotype,
                                                 tt_columns_names_list_for_fate,
                                                 time_vector_phenotype,
                                                 time_vector_fate,
                                                 time_phenotyping_in_min, 
                                                 print_track_lost, time_step,
                                                 cutoff_time):
    """
    Plot a comparison across wells of ech important feature to check (phenotype & fate
      distribution, k and slope boxplots, death time density, MSB scatter plot
      et time traj according to phenotype and fate)

    Parameters
    ----------
    df : panda DataFrame
        df with all features for all cells of experiments
    tt_columns_names_list_for_phenotype : list of str
        df columns names corresponding to FRET points
        to plot traj according to phenotype
    tt_columns_names_list_for_fate : list of str
        df columns names corresponding to FRET points
        to plot traj according to fate
    time_vector_phenotype : list or numpy array
        time points to plot FRET traj according to phenotype
    time_vector_fate : list or numpy array
        time points to plot FRET traj according to phenotype
    time_phenotyping_in_min : DOUBLE, optional
        Time at which FRET traj are cut to compute phenotype & other fetaures.
        The default is 360.
    palette_phenotype (dict):
        Color palette for different phenotypes., optional
        The default is {'Sensitive':'r', 'Tolerant':'b', 'Discarded': 'grey'}.
    palette_fate : (dict):
        Color palette for different phenotypes., optional
        The default is  {'Dead':'m','Surviving':'k', 'Discarded': 'grey'}.

    Returns
    -------
    dict_plots : dict, key = type of plots, values = tuple (fig, ax)

    """
    df_Wells_info = df[[col for col in df.columns if isinstance(
        col, str)]].drop_duplicates('Well')

    # subplots grid
    nb_wells = df_Wells_info.shape[0]
    nb_cols = 3
    nb_rows = nb_wells // 3
    if np.mod(nb_wells, 3) != 0:
        nb_rows += 1

    # create fig
    fig_distribution_phenotype, axs_distribution_phenotype = \
        plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_distribution_phenotype.suptitle(
        r'$\mathbf{Distribution\ of\ phenotypes}$')
    fig_distribution_fate, axs_distribution_fate = \
        plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_distribution_fate.suptitle(r'$\mathbf{Distribution\ of\ fates}$')

    fig_plot_traj_phenotype, axs_plot_traj_phenotype = \
        plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_plot_traj_phenotype.suptitle(
        r'$\mathbf{FRET\ trajectories\ according\ to\ phenotypes}$')
    fig_plot_traj_fate, axs_plot_traj_fate = \
        plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_plot_traj_fate.suptitle(
        r'$\mathbf{FRET\ trajectories\ according\ to\ fates}$')

    fig_boxplot_slope, axs_boxplot_slope = plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_boxplot_slope.suptitle(r'$\mathbf{Boxplot\ slope\ max\ distribution}$')
    
    fig_boxplot_slope_mean_four_last_frames, axs_boxplot_slope_mean_four_last_frames = plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_boxplot_slope_mean_four_last_frames.suptitle(r'$\mathbf{Boxplot\ slope\ last\ frame\ distribution}$')
    
    fig_boxplot_k, axs_boxplot_k = plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_boxplot_k.suptitle(r'$\mathbf{Boxplot\ k\ distribution}$')
    fig_scatter_plot_MSB, axs_scatter_plot_MSB = plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_scatter_plot_MSB.suptitle(
        r'$\mathbf{Scatter\ plot\ k\ vs\ max\ C8\ activity}$')
    fig_density_death_time, axs_density_death_time = plt.subplots(nb_rows, nb_cols, figsize=(8.27, 11.69))
    fig_density_death_time.suptitle(r'$\mathbf{Death\ time\ density\ plot}$')

    df_Wells_info = df_Wells_info.sort_values('Well')
    
    
        

    # Read well infos
    for i, ind in enumerate(df_Wells_info.index):
        well = df_Wells_info['Well'][ind]
        df_traj_per_well = df[df['Well'] == well]
        title = create_subtitle(df, well)

        # Phenotype
        axs_distribution_phenotype.flat[i] = distribution_plot_phenotype(ax=axs_distribution_phenotype.flat[i],
                                                                         df_phenotype=df_traj_per_well,
                                                                         show_title=False)

        axs_distribution_phenotype.flat[i].set_title(title, ha='left', va='top', loc='left')

        # Fate
        axs_distribution_fate.flat[i] = distribution_plot_fate(ax=axs_distribution_fate.flat[i],
                                                               df_fate=df_traj_per_well,show_title=False)

        axs_distribution_fate.flat[i].set_title(title, ha='left', va='top', loc='left')

        # Traj phenotype
        # plot tt according to phenotype
        #Compute ylim
        df_tmp = pd.DataFrame(df_traj_per_well.loc[:, tt_columns_names_list_for_phenotype])
        
        df_tmp = df_tmp.dropna(how='all')
       
        #Min / Max for each traj
        test_max = np.nanmax(df_tmp[~np.isnan(df_tmp)], axis = 1)
        test_max = np.sort(test_max[~np.isnan(test_max)])
        
        test_min = np.nanmin(df_tmp[~np.isnan(df_tmp)], axis = 1)
        test_min = np.sort(test_min[~np.isnan(test_min)])
        # print(np.percentile(test_max,95))
        
     
     
        y_lim = [-np.percentile(-test_min,95),np.percentile(test_max,95)]#[y_min, y_max]
        # print(y_lim)
        # repeat for fate
        
        # print(y_lim, [top_percentile,-bot_percentile])
        axs_plot_traj_phenotype.flat[i] = plot_tt_according_to_phenotype(ax=axs_plot_traj_phenotype.flat[i],
                                                                         df=df_traj_per_well,
                                                                         time_vector=time_vector_phenotype,
                                                                         tt_columns_names_list=tt_columns_names_list_for_phenotype,
                                                                         show_title=False,
                                                                         y_lim = y_lim)

        axs_plot_traj_phenotype.flat[i].set_title(title, ha='left', va='top',loc='left')
        axs_plot_traj_phenotype.flat[i], _ = add_phenotype_proportion_barplot(ax=axs_plot_traj_phenotype.flat[i],
                                                                              df=df_traj_per_well, loc='upper left')

        # Traj fate
        # plot tt according to fate
        df_tmp = pd.DataFrame(df_traj_per_well.loc[:, tt_columns_names_list_for_fate])
        df_tmp = df_tmp.dropna(how='all')
       
        test_max = np.nanmax(df_tmp, axis = 1)
        test_max = np.sort(test_max[~np.isnan(test_max)])
        
        test_min = np.nanmin(df_tmp, axis = 1)
        test_min = np.sort(test_min[~np.isnan(test_min)])
        # print(np.percentile(test_max,95))
        
     
      
        y_lim_fate = [-np.percentile(-test_min,95),np.percentile(test_max,95)]
       
        axs_plot_traj_fate.flat[i] = plot_tt_according_to_fate(ax=axs_plot_traj_fate.flat[i],
                                                               df=df_traj_per_well,
                                                               time_vector=time_vector_fate,
                                                               tt_columns_names_list=tt_columns_names_list_for_fate,
                                                               show_title=False,
                                                               y_lim = y_lim_fate)
        axs_plot_traj_fate.flat[i].set_title(title, ha='left', va='top', loc='left')
        axs_plot_traj_fate.flat[i], _ = add_phenotype_proportion_barplot(
            ax=axs_plot_traj_fate.flat[i],
            df=df_traj_per_well,loc='upper left')

        # Slope
        axs_boxplot_slope.flat[i] = boxplot_for_slope_max(ax=axs_boxplot_slope.flat[i],
                                  time_phenotyping_in_min=time_phenotyping_in_min,
                                  df=df_traj_per_well, show_title=False)

        axs_boxplot_slope.flat[i].set_title(title, ha='left', va='top', loc='left')

        axs_boxplot_slope.flat[i], _ = add_phenotype_proportion_barplot(
            ax=axs_boxplot_slope.flat[i],
            df=df_traj_per_well, loc='upper left')
        
        axs_boxplot_slope_mean_four_last_frames.flat[i] = boxplot_for_slope_mean_four_last_frames(ax=axs_boxplot_slope_mean_four_last_frames.flat[i],
                                  time_phenotyping_in_min=time_phenotyping_in_min,
                                  df=df_traj_per_well, show_title=False)

        axs_boxplot_slope_mean_four_last_frames.flat[i].set_title(title, ha='left', va='top', loc='left')

        axs_boxplot_slope_mean_four_last_frames.flat[i], _ = add_phenotype_proportion_barplot(
            ax=axs_boxplot_slope_mean_four_last_frames.flat[i],
            df=df_traj_per_well, loc='upper left')

        # k
        axs_boxplot_k.flat[i] = boxplot_for_k(
            ax=axs_boxplot_k.flat[i],
            time_phenotyping_in_min=time_phenotyping_in_min,
            df=df_traj_per_well, show_title=False)

        axs_boxplot_k.flat[i].set_title(title, ha='left', va='top', loc='left')

        axs_boxplot_k.flat[i], _ = add_phenotype_proportion_barplot(
            ax=axs_boxplot_k.flat[i],
            df=df_traj_per_well, loc='upper right')

        # MSB
        # scatter plot

        axs_scatter_plot_MSB.flat[i] = scatter_plot_MSB(ax=axs_scatter_plot_MSB.flat[i],
                                                        df=df_traj_per_well, show_title=False)
        axs_scatter_plot_MSB.flat[i].set_title(title, ha='left', va='top',
                                               horizontalalignment='left', verticalalignment='top',
                                               loc='left')
        axs_scatter_plot_MSB.flat[i], _ = add_phenotype_proportion_barplot(ax=axs_scatter_plot_MSB.flat[i],
                                         df=df_traj_per_well, loc='upper left')

        # Density plot of death time
        axs_density_death_time.flat[i] = density_plot_death_time(ax=axs_density_death_time.flat[i],
                                                                 df=df_traj_per_well, show_title=False)

        axs_density_death_time.flat[i].set_title(title, ha='left', va='top',
                                                 horizontalalignment='left', verticalalignment='top',
                                                 loc='left')

        axs_density_death_time.flat[i], sub =  add_phenotype_proportion_barplot(ax=axs_density_death_time.flat[i],
                                             df=df_traj_per_well, loc='center right')

        # sub.set_xticks([])

    # Ensure axs_ arrays are 2-dimensional for consistency
    def ensure_2d_axes(axs):
        if axs.ndim == 1:
            axs = axs[np.newaxis, :]  # Add a new axis to make it 2-dimensional
        return axs

    # Apply the function to each axs_ array
    axs_distribution_phenotype = ensure_2d_axes(axs_distribution_phenotype)
    axs_distribution_fate = ensure_2d_axes(axs_distribution_fate)
    axs_boxplot_slope = ensure_2d_axes(axs_boxplot_slope)
    axs_boxplot_slope_mean_four_last_frames = ensure_2d_axes(axs_boxplot_slope_mean_four_last_frames)
    axs_boxplot_k = ensure_2d_axes(axs_boxplot_k)
    axs_scatter_plot_MSB = ensure_2d_axes(axs_scatter_plot_MSB)
    axs_density_death_time = ensure_2d_axes(axs_density_death_time)
    axs_plot_traj_phenotype = ensure_2d_axes(axs_plot_traj_phenotype)
    axs_plot_traj_fate = ensure_2d_axes(axs_plot_traj_fate)
    # Remove repeated x and y labels
    for k in range(nb_cols):
        for j in range(nb_rows):
            if k > 0:
                axs_distribution_phenotype[j, k].set_ylabel('')
                axs_distribution_fate[j, k].set_ylabel('')
                axs_boxplot_slope[j, k].set_ylabel('')
                axs_boxplot_slope_mean_four_last_frames[j, k].set_ylabel('')
                axs_boxplot_k[j, k].set_ylabel('')
                axs_scatter_plot_MSB[j, k].set_ylabel('')
                axs_density_death_time[j, k].set_ylabel('')
                axs_plot_traj_phenotype[j, k].set_ylabel('')
                axs_plot_traj_fate[j, k].set_ylabel('')

    for l in range(nb_wells - nb_cols):
        axs_distribution_phenotype.flat[l].set_xlabel('')
        axs_distribution_fate.flat[l].set_xlabel('')
        axs_boxplot_slope.flat[l].set_xlabel('')
        axs_boxplot_slope_mean_four_last_frames.flat[l].set_xlabel('')
        axs_boxplot_k.flat[l].set_xlabel('')
        axs_scatter_plot_MSB.flat[l].set_xlabel('')
        axs_density_death_time.flat[l].set_xlabel('')
        axs_plot_traj_phenotype.flat[l].set_xlabel('')
        axs_plot_traj_fate.flat[l].set_xlabel('')

    # remove unused subplots
    if i < nb_rows * nb_cols:
        for j in range(i + 1, nb_rows * nb_cols):
            axs_distribution_phenotype.flat[j].remove()
            axs_distribution_fate.flat[j].remove()
            axs_boxplot_slope.flat[j].remove()
            axs_boxplot_slope_mean_four_last_frames.flat[j].remove()
            axs_boxplot_k.flat[j].remove()
            axs_scatter_plot_MSB.flat[j].remove()
            axs_density_death_time.flat[j].remove()
            axs_plot_traj_phenotype.flat[j].remove()
            axs_plot_traj_fate.flat[j].remove()

    # Layout
   
    # Your plotting code that triggers the warning
    plt.tight_layout()

    fig_distribution_phenotype.tight_layout()
    fig_distribution_fate.tight_layout()
    fig_boxplot_slope.tight_layout()
    fig_boxplot_slope_mean_four_last_frames.tight_layout()
    fig_boxplot_k.tight_layout()
    fig_scatter_plot_MSB.tight_layout()
    fig_density_death_time.tight_layout()
    fig_plot_traj_phenotype.tight_layout()
    fig_plot_traj_fate.tight_layout()
    
    plt.draw()

    dict_plots = {'distribution_phenotype': (fig_distribution_phenotype, axs_distribution_phenotype),
                  'distribution_fate': (fig_distribution_fate, axs_distribution_fate),
                  'plot_traj_phenotype': (fig_plot_traj_phenotype, axs_plot_traj_phenotype),
                  'plot_traj_fate': (fig_plot_traj_fate, axs_plot_traj_fate),
                  'boxplot_slope_max': (fig_boxplot_slope, axs_boxplot_slope),
                  'boxplot_slope_mean_four_last_frames': (fig_boxplot_slope_mean_four_last_frames, axs_boxplot_slope_mean_four_last_frames),
                  'boxplot_k': (fig_boxplot_k, axs_boxplot_k),
                  'scatter_plot_MSB': (fig_scatter_plot_MSB, axs_scatter_plot_MSB),
                  'density_plot_death_time': (fig_density_death_time, axs_density_death_time)}
    return dict_plots

def create_subtitle(df, well):
    df_tmp = df[df['phenotype']!='Discarded']
    row = df_tmp[df_tmp['Well'] == well].iloc[0]
    nb_cell_total = df_tmp.shape[0]
    nb_cell_in_the_well = df_tmp[df_tmp['Well'] == well].shape[0]
    # Create title for comparison accross wells
    title = (r"$\mathbf{Well}$: " + str(row['Well']) +r" - $\mathbf{CTRL}$: " + str(row['Control Well']) + '\n' +
             r"$\mathbf{\#\ of\ cells}$: "+f'{nb_cell_in_the_well}'+
             '\n'
             r"$\mathbf{Drug}$: " + str(row['Treatment']) + ' ' +
             str(row['Dose']) + ' ' + str(row['Unit'])+ '\n' )

    if not pd.isna(row['Treatment2']):
        title += (r"$\mathbf{Drug\ 2}$: " + str(row['Treatment2']) + ' ' +
                  str(row['Dose2']) +
                  ' ' + str(row['Unit2']))

    return title

def generate_fig_data_visualization_per_well(df,
                                             tt_columns_names_list_for_phenotype, tt_columns_names_list_for_fate,
                                             time_vector_phenotype, time_vector_fate,
                                             time_phenotyping_in_min,
                                             nb_cell_total):

    # Plot
    fig, axs = plt.subplots(4, 2, figsize=(8.27, 11.69))
    
    

    well = df['Well'].drop_duplicates().iloc[0]
    row = df[df['Well'] == well].iloc[0]

    # Create suptitle - Exp set up info
    if 'Cell Type' in df.columns:
        cell_line_column_name = 'Cell Type'
    else:
        cell_line_column_name = 'Cell Line'
    title_1 = r"$\mathbf{Well}$: " + row['Well'] +\
        '\n' + r"$\mathbf{CTRL\ well}$: " + row['Control Well'] +\
        '\n' + r"$\mathbf{Cell\ line}$: " + \
        row[cell_line_column_name] + ' - ' + \
        row['Clone']

    text_object = plt.figtext(0.01, 0.97, title_1, ha='left', va='center',
                              backgroundcolor='lightgray',
                              horizontalalignment='left', verticalalignment='top')
    # Get the extent of the text in display coordinates
    extent = text_object.get_window_extent(plt.gcf().canvas.get_renderer())

    # Extract the width and height of the text in pixels to get the x_shift
    text_width = extent.width

    # Suptitle drug 1

    title_drug_1 = r"$\mathbf{Drug\ 1}$: " + row['Treatment'] +\
        '\n' + r"$\mathbf{Drug\ 1\ dose}$: " + str(row['Dose']) + ' ' + \
        row['Unit'] + '\n' + \
        r"$\mathbf{\#\ of\ Cells\ }$: " + f"{int(df[df['phenotype']!='Discarded'].shape[0])}/{int(nb_cell_total)}" 

    text_object_2 = plt.figtext(0.01 + 0.01 + text_width / 8.27 / 100, 0.97,
                                title_drug_1, ha='left', va='center',
                                backgroundcolor='lightgray',
                                horizontalalignment='left', verticalalignment='top')

    if str(row['Treatment2']) != str(np.nan):
        title_drug_2 = r"$\mathbf{Drug\ 2}$: " + str(row['Treatment2']) +\
            '\n' + r"$\mathbf{Drug\ 2\ dose}$: " + str(row['Dose2']) + ' ' + \
            str(row['Unit2']) + '\n'
        # Get the extent of the text in display coordinates
        extent_2 = text_object_2.get_window_extent(
            plt.gcf().canvas.get_renderer())

        # Extract the width and height of the text in pixels to get the x_shift
        text_width_2 = extent_2.width
        plt.figtext(0.01 + 0.02 + text_width / 8.27 / 100 + text_width_2 / 8.27 / 100, 0.97, title_drug_2, ha='left', va='center',
                    backgroundcolor='lightgray',
                    horizontalalignment='left', verticalalignment='top')

    # Increase the top margin by adjusting subplots_adjust
    # Increase the top margin by 0.2 (adjust as needed)
    top_margin_increase = 0.5
    fig.subplots_adjust(top=1 - top_margin_increase)

    # Scientific format for ticks
    y_formatter = ticker.ScalarFormatter(useMathText=True, useOffset=True)
    plt.gca().yaxis.set_major_formatter(y_formatter)
    plt.gca().ticklabel_format(axis='y', style='sci', scilimits=(0, 0))

    # distribution phenotype
    axs[0, 0] = distribution_plot_phenotype(ax=axs[0, 0], df_phenotype=df)

    # distribution fate
    axs[0, 1] = distribution_plot_fate(ax=axs[0, 1], df_fate=df)

    # plot tt according to phenotype
    axs[1, 0] = plot_tt_according_to_phenotype(ax=axs[1, 0], df=df,
                                               time_vector=time_vector_phenotype,
                                               tt_columns_names_list=tt_columns_names_list_for_phenotype)

    # plot tt according to fate
    axs[1, 1] = plot_tt_according_to_fate(ax=axs[1, 1], df=df,
                                          time_vector=time_vector_fate,
                                          tt_columns_names_list=tt_columns_names_list_for_fate)

    # Boxplot for slope
    axs[2, 0] = boxplot_for_both_slopes(ax=axs[2, 0], df=df,
                                      time_phenotyping_in_min=time_phenotyping_in_min)

    # Boxplot for k
    axs[2, 1] = boxplot_for_k(ax=axs[2, 1], df=df,
                              time_phenotyping_in_min=time_phenotyping_in_min)

    # scatter plot
    axs[3, 0] = scatter_plot_MSB(ax=axs[3, 0], df=df)

    # Density plot of death time
    axs[3, 1] = density_plot_death_time(ax=axs[3, 1], df=df)
    fig.tight_layout()
    # Layout and saving
    plt.draw()

    return fig, axs


def generate_fig_data_visualization_all_wells(df,
                                              tt_columns_names_list_for_phenotype,
                                              tt_columns_names_list_for_fate,
                                              time_vector_phenotype, 
                                              time_vector_fate,
                                              print_track_lost, time_step,
                                              time_phenotyping_in_min,
                                              cutoff_time):
    df_Wells_info = df[[col for col in df.columns if isinstance(
        col, str)]].drop_duplicates('Well')
    nb_cell_total = df.shape[0]
    dict_wells_fig = {}
    # Read well infos
    for i, ind in enumerate(df_Wells_info.index):
        well = df_Wells_info['Well'][ind]
     
        df_traj_per_well = df[df['Well'] == well]

        fig, axs = generate_fig_data_visualization_per_well(df=df_traj_per_well,
                                                            time_vector_fate=time_vector_fate,
                                                            time_vector_phenotype=time_vector_phenotype,
                                                            time_phenotyping_in_min=time_phenotyping_in_min,
                                                            tt_columns_names_list_for_phenotype=tt_columns_names_list_for_phenotype,
                                                            tt_columns_names_list_for_fate=tt_columns_names_list_for_fate,
                                                            nb_cell_total = nb_cell_total)
        dict_wells_fig['well'] = (fig, axs)
    return dict_wells_fig

  # merge pdf


def merge_and_save_pdf(name_merged_pdf="LCM_report.pdf",
                       merged_pdf_pathway='',
                       pdfs=['first_page_test.pdf', 'fig_output.pdf'],
                       pdf_pathways=['', '']):
    merger = PdfWriter()

    for pdf, pathway in zip(pdfs, pdf_pathways):
        merger.append(pathway + pdf)

    merger.write(merged_pdf_pathway.replace('.pkl','') + name_merged_pdf)
    merger.close()

    # # Optionally, remove the temporary plot PDF

    os.remove("first_page_test.pdf")
    os.remove("fig_output.pdf")

# save all open figs


def save_all_open_figs_in_pdf(name_pdf_fig, pdf_pathway='',):

    # Save all fig in a pdf
    pdf = plt_b_pdf.PdfPages(pdf_pathway + name_pdf_fig)

    for fig in plt.get_fignums():
        pdf.savefig(fig)
    pdf.close()
 # Generate report first page


def create_first_page(df, time_step, time_limit_minutes_phenotyping,
                      cutoff_time,
                      pdf_filename='first_page_test.pdf', pdf_pathway=''):
    # Create a PDF document
    c = canvas.Canvas(pdf_pathway + pdf_filename, pagesize=A4)
    # print(list(df.columns))
    # Add title
    # Check that date makes sense
    formats = ["%Y-%m-%d", "%Y%m%d", "%Y/%m/%d"]
    date_object = None
    for fmt in formats:
        try:
            
            if type(df['Date'].drop_duplicates()[0]) != str:
                dte = str(df['Date'].drop_duplicates()[0])
            else:
                dte = df['Date'].drop_duplicates()[0]
            date_object = datetime.strptime(dte, fmt)
            break  # If successful, exit the loop
        except ValueError:
            # print('Value error', fmt)
            pass
            # No need to use 'pass' here, as the loop will continue automatically

    # Check if date_object is set
    if date_object:
        # Use strftime to format the date with full letters for day, month, and year
        formatted_date = date_object.strftime("%d %B %Y")
        c.setFont('Helvetica-Bold', 12)
        c.drawCentredString(300, 750, f"LCM report - {formatted_date}")
    else:
        # Handle case where date_object is not set
        formatted_date = "Unknown Date"
        c.setFont('Helvetica-Bold', 12)
        c.drawCentredString(300, 750, f"LCM report - {formatted_date}")

    # Set font to Arial Bold
    c.setFont("Helvetica", 12)

    hours_phenotyping = int(time_limit_minutes_phenotyping/60)
    mins_phenotyping = time_limit_minutes_phenotyping - hours_phenotyping*60
    phenotyping_time = str(hours_phenotyping) + "h "
    if mins_phenotyping > 0:
        phenotyping_time += str(mins_phenotyping) + "m"

    # Get Info
    dict_info = {
        'Folder': df['Folder'].drop_duplicates()[0],
        'Scientist': df['Scientist'].drop_duplicates()[0],
        'Hypothesis': df['Hypothesis'].drop_duplicates()[0],
        'Time of treatment': df['Time of Treatment'].drop_duplicates()[0],
        'Time of acquisition': df['Time of Acquisition'].drop_duplicates()[0],
        'Cutoff Time for feature computation': str(cutoff_time)+' min',
        'Assay': df['Assay'].drop_duplicates()[0],
        "Time step": str(time_step)+"m",
        "Phenotyping time": phenotyping_time,
        "Cell-events-pipeline version": "2023.4",
        "Trajectory analysis version": analyzeTrajectories.__version__,
        "PDF plot version": __version__}
    #Counts cells
    
    wells_df = df.drop_duplicates('Well').copy()
    # 'Cell event filter': df['Cell Event Filter'].drop_duplicates()[0],
    nb_cell_total = df[df['phenotype']!='Discarded'].shape[0]
    for ind,well in zip(list(wells_df.index),wells_df['Well']):
        df_without_discarded = df[df['phenotype']!='Discarded']
        nb_cell_in_the_well = df_without_discarded[df_without_discarded['Well'] == well].shape[0]
        wells_df.loc[ind,"# of cells"] =  nb_cell_in_the_well

    # Add information from the DataFrame
    y_position = 700
    for k, v in dict_info.items():
        info_string = f"{k}: {str(v)}"
        c.drawString(50, y_position, info_string)
        y_position -= 20

    y_position -= 40
    c.setFont('Helvetica-Bold', 12)
    c.drawString(50, y_position, f'Wells info:')
    c.setFont('Helvetica', 12)
    y_position -= 20

     # Define the table parameters
     
    col_widths = [30, 30, 60, 60, 60, 120, 120, 100]  # Adjust column widths as needed
    row_height = 20
    table_start_x = 50
    table_start_y = y_position  # Adjust the starting y-coordinate as needed

    # Draw the table rows
    if 'Cell Type' in wells_df.columns:
        cell_line_column_name = 'Cell Type'
    else:
        cell_line_column_name = 'Cell Line'

    # Draw the table headers
    if wells_df['Treatment2'].isna().all():
        headers = ["Well", "Ctrl", "Cell line", "Clone", "# of cells", "Drug 1", "Event filter"]
        colnames = ['Well','Control Well', cell_line_column_name, 'Clone',"# of cells",'Treatment','Cell Event Filter']
    else:
        headers = ["Well", "Ctrl", "Cell line", "Clone", "# of cells", "Drug 1", "Drug 2", "Event filter"]
        colnames = ['Well','Control Well', cell_line_column_name, 'Clone',"# of cells",'Treatment','Treatment2','Cell Event Filter']

    for i, header in enumerate(headers):
        c.drawString(table_start_x + sum(col_widths[:i]), table_start_y, header)

    for row, w in enumerate(wells_df.sort_values(by = 'Well').index):
        for col, value in enumerate(colnames):
            if value =="Treatment":
                drug1 = wells_df['Treatment'][w]
                drug1_dose = wells_df['Dose'][w]
                unit1 = wells_df['Unit'][w]
                info_to_plot = f"{drug1} {drug1_dose} {unit1}"
            elif value == 'Treatment2':
                drug2 = wells_df['Treatment2'][w]
                drug2_dose = wells_df['Dose2'][w]
                unit2 = wells_df['Unit2'][w]
                if pd.isna(drug2):
                    info_to_plot = " - "
                else:
                    info_to_plot = f"{drug2} {drug2_dose} {unit2}" 
            elif value == "# of cells":
                nb_cell_well = wells_df[value][w]
                info_to_plot = f'{int(nb_cell_well)}/{int(nb_cell_total)}'
            else:
                info_to_plot = str( wells_df[value][w])
            c.drawString(
                table_start_x + sum(col_widths[:col]),
                table_start_y - (row + 1) * row_height,
                info_to_plot,
            )
    # Footnote
    c.setFont("Helvetica", 8) 
    # Get the current date and time
    current_date_time = datetime.now()

    # Get the day, month, and year
    day = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")
    
    
    signature_dict = get_report_signature()
    c.drawString(10, A4[1] - A4[1]*0.99, signature_dict['report_signature_first_line'] +", "+ signature_dict['report_signature_second_line'] + f', report generated the {day} {month} {year}')
    # Save the PDF
    # c.showPage()
    c.save()
    return c

def parse_arguments():
    parser = argparse.ArgumentParser(description='Create PDF report with plots from DataFrame and save to pdf file')

    parser.add_argument('path_to_pickle', help='Path to the pickle file')
    parser.add_argument('config_path', help='Configuration file')
    return parser.parse_args()


def generate_pdf_plot(pathway_pickle_file, config_path=None, group_by='Well', progress_callback= None):
    plt.rcParams['font.sans-serif'] = "Arial"
    # ALWAYS use sans-serif fonts
    plt.rcParams['font.family'] = "sans-serif"
    # Read pickle file
    df_all_exp = pd.read_pickle(pathway_pickle_file)
    # if progress_callback:
    #     progress_callback(10, 'Analyzing Trajectories')
    df, fig_arguments = process_traj_all_wells(df_all_exp, config_path)

    # Comparison across wells
    dict_plot_across_wells = generate_fig_data_visualization_across_wells(df, 
                                                                          **fig_arguments)

    # all features per well
    # if progress_callback:
    #     progress_callback(75, 'Generating Plots Across ' + group_by)
    dict_plot_all_wells = generate_fig_data_visualization_all_wells(df, **fig_arguments)

    # Create the first page of the PDF report
    c = create_first_page(df, fig_arguments['time_step'],
                          fig_arguments['time_phenotyping_in_min'],
                          fig_arguments['cutoff_time'])

    # Save all figs open in a pdf
    save_all_open_figs_in_pdf(name_pdf_fig="fig_output.pdf",
                              pdf_pathway='')
    # if progress_callback:
    #     progress_callback(95, 'Generating pdf')
    # Create the report by merging fisrt page with fig pdf
    merge_and_save_pdf(name_merged_pdf=".pdf",
                       merged_pdf_pathway=pathway_pickle_file,
                       pdfs=['first_page_test.pdf', 'fig_output.pdf'],
                       pdf_pathways=['', ''])
    # if progress_callback:
    #     progress_callback(100, 'Done!')

# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    plt.close('all')
# =============================================================================
# Define parameters
# =============================================================================
    args = parse_arguments()

    # Pathway to data
    pathway_pickle_file = args.path_to_pickle
   
    # PDF output parameters
    # The default sans-serif font is ...
    plt.rcParams['font.sans-serif'] = "Arial"
    # ALWAYS use sans-serif fonts
    plt.rcParams['font.family'] = "sans-serif"
    # Read pickle file
    df_all_exp = pd.read_pickle(pathway_pickle_file)
    df, fig_arguments = process_traj_all_wells(df_all_exp, args.config_path)

    # Comparison across wells
    dict_plot_across_wells = generate_fig_data_visualization_across_wells(df, 
                                                                          **fig_arguments)

    # all features per well
    dict_plot_all_wells = generate_fig_data_visualization_all_wells(df, **fig_arguments)

    # Create the first page of the PDF report
    c = create_first_page(df, fig_arguments['time_step'],
                          fig_arguments['time_phenotyping_in_min'],
                          fig_arguments['cutoff_time'])

    # Save all figs open in a pdf
    save_all_open_figs_in_pdf(name_pdf_fig="fig_output.pdf",
                              pdf_pathway='')

    # Create the report by merging fisrt page with fig pdf
    merge_and_save_pdf(name_merged_pdf=".pdf",
                       merged_pdf_pathway=pathway_pickle_file,
                       pdfs=['first_page_test.pdf', 'fig_output.pdf'],
                       pdf_pathways=['', ''])
