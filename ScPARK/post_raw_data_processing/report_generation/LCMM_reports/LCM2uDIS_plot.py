# -*- coding: utf-8 -*-
"""
Created on Sat March 30 13:44:17 2024

@author: mpere
"""
# =============================================================================
# IMPORT
# =============================================================================
import pandas as pd
# from plotly.subplots import make_subplots
import os
import numpy as np
import copy
import re
from datetime import datetime
from json_any.task.storage import LoadFromJSON
import configparser
from aicsimageio import AICSImage
import tifffile
import czifile
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import webbrowser
from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells
import ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories as analyze_trajectories
from skimage import exposure
import argparse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.lib import colors
import csv
from pathlib import Path
import tempfile
import warnings


from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.datavalidation import DataValidation
   

__version__ = '1.0.1'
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

def open_czexp_and_get_reference_points(path_to_czexp):
    """
    Parses a .czexp file and extracts reference points and coordinates.

    This function reads the contents of a .czexp XML file, identifies the `StageReferencePoint`, 
    and extracts the corresponding x and y coordinates. It also identifies points with 
    their corresponding names and coordinates within the XML structure, organizing them 
    into a dictionary.

    Args:
        path_to_czexp (str): The file path to the .czexp file to be parsed.

    Returns:
        dict: A dictionary containing the extracted coordinates of the `StageReferencePoint` 
              with keys 'x' and 'y'.
              
        The dictionary `dict_point` is created but not returned, which contains:
            - 'Point_name': A list of names for each identified point.
            - 'x': A list of x coordinates for each point.
            - 'y': A list of y coordinates for each point.
    """
    
    import xml.etree.ElementTree as ET
    # Function to parse the .czexp file
    
    # Open the file in read mode
    with open(path_to_czexp, 'r', encoding='utf-8') as file:
        # Read the content of the file
        file_content = file.read()
    
    # Get StageReferencePoint
    # Split the content into lines
    lines = file_content.splitlines()
    
    # Find lines starting with '<StageReferencePoint'
    StageReferencePoint_line = [line for line in lines if line.strip().startswith('<StageReferencePoint')]
    
    # Get stage ref point coordinates
    # Use regular expression to extract numbers
    StageReferencePoint_coordinates = re.findall(r'-?\d+\.?\d*', StageReferencePoint_line[0])
    StageReferencePoint_coordinates = [float(coord) for coord in StageReferencePoint_coordinates]
  
    # x_correction, y_correction = StageReferencePoint_coordinates[0]-346,StageReferencePoint_coordinates[1] + 256#StageReferencePoint_coordinates
    #-143113.3, 
                  # y_correction = 
    
    # Get point coordinates
    # Get corresponding lines
    Point_name_lines = [line for line in lines if line.strip().startswith('<SingleTileRegion Name=')]
    x_lines = [line for line in lines if line.strip().startswith('<X>')]
    y_lines = [line for line in lines if line.strip().startswith('<Y>')]
    
 
    # Get points from lines
    Point_name_list = [re.search(r'Name="([^"]+)"', line).group(1) for line in  Point_name_lines]
    x_list = [float(line.split('<X>')[1].split('</X>')[0]) for line in  x_lines]
    y_list = [float(line.split('<Y>')[1].split('</Y>')[0]) for line in  y_lines]
    
  
    
    # X and Y list are longer with 0 and NAN values
    x_list = x_list[:len(Point_name_list)]
    y_list = y_list[:len(Point_name_list)]
    
  
    
    # Create dict
    dict_point = {'Point_name':Point_name_list,
                  'x': x_list,
                   'y': y_list}
    
    return dict_point


def save_fig_as_html_and_open_it(fig, pathway_html_file):
    '''Save the fig into an html file and open it in a browser'''
    fig.write_html(pathway_html_file)
    webbrowser.open(pathway_html_file)


def read_czi_metadata(czi_file_path, dim):
    """
    Extracts and processes point coordinates from a CZI (Carl Zeiss Image) file's metadata.

    This function reads the metadata from a given CZI file, extracts the coordinates of points 
    labeled as `SingleTileRegion`, and organizes them into a dictionary. The function then 
    translates these coordinates relative to a reference stage point (if necessary) and returns 
    them in two separate pandas DataFrames: one with the original coordinates and another with 
    the translated coordinates.

    Args:
        czi_file_path (str): The file path to the .czi file to be parsed.
        dim (str): A placeholder argument, though not currently used in the function. 

    Returns:
        tuple: A tuple containing two pandas DataFrames:
            - df_zen_points: DataFrame with original point names and coordinates (`x`, `y`).
            - df_zen_points_in_container: DataFrame with point names and translated coordinates 
              (`x`, `y`), relative to the reference stage point.

    The function performs the following steps:
    1. Opens and reads the metadata from the specified CZI file.
    2. Extracts point names and their corresponding x and y coordinates.
    3. Filters out invalid or unnecessary data (e.g., zeros or NaNs).
    4. Translates coordinates relative to a reference stage point, if necessary.
    5. Returns the results as two pandas DataFrames.

    Note:
        - The `dim` argument is included but not utilized within the function.
        - The function prints the original and translated coordinates for verification.
    """
    # Open Zen points txt file
    # Specify the path to your .txt file
    # Open the file in read mode
    with czifile.CziFile(czi_file_path) as czi:
        metadata = czi.metadata()

    # Split the content into lines
    lines = metadata.splitlines()

 
    # Get point coordinates
    # Get corresponding lines
    point_name_lines = [
        line for line in lines if line.strip().startswith('<SingleTileRegion Name=')]
    x_lines = [line for line in lines if line.strip().startswith('<X>')]
    y_lines = [line for line in lines if line.strip().startswith('<Y>')]

    # Get points from lines
    point_name_list = [
        re.search(
            r'Name="([^"]+)"',
            line).group(1) for line in point_name_lines]
    x_list = [float(line.split('<X>')[1].split('</X>')[0]) for line in x_lines if
              is_float(line.split('<X>')[1].split('</X>')[0])]
    y_list = [float(line.split('<Y>')[1].split('</Y>')[0]) for line in y_lines if
              is_float(line.split('<Y>')[1].split('</Y>')[0])]

    # X and Y list are longer with 0 and NAN values
    # print(point_name_list)
    x_list = x_list[:len(point_name_list)]
    y_list = y_list[:len(point_name_list)]

    # Create dict
    dict_point = {'Point_name': point_name_list,
                  'x': x_list,
                  'y': y_list}

    # print('Coordinates in Zen')
    # print(pd.DataFrame(dict_point))

    # Translate coordinates from reference stage point
    dict_point_container = copy.deepcopy(dict_point)

    # if translation between Zen and Palm is necessary
    if dim['frame_slide_or_ring'] == 'ring':
        for i in range(len(dict_point_container['x'])):
            dict_point_container['x'][i] = dict_point_container['x'][i] 
            dict_point_container['y'][i] = dict_point_container['y'][i] 
    else:
        for i in range(len(dict_point_container['x'])):
            dict_point_container['x'][i] = dict_point_container['x'][i] - dim['x_reference_stage_point']
            dict_point_container['y'][i] = dict_point_container['y'][i] - dim['y_reference_stage_point']
    # print('Local Coordinates with Reference Stage point translation in Zen')
    # print(pd.DataFrame(dict_point_container))
    # create df
    df_zen_points = pd.DataFrame(dict_point)
    df_zen_points = df_zen_points.set_index('Point_name')
    df_zen_points_in_container = pd.DataFrame(dict_point_container)
    df_zen_points_in_container = df_zen_points_in_container.set_index(
        'Point_name')
    return df_zen_points, df_zen_points_in_container


def flip_according_to_vertical_axis(x, coordinates_symmetry_ax):
    """
    Calculate x coordinates after a flip around the vertical axis

    Parameters
    ----------
    x : double
        x coordinate of the point.
    coordinates_symmetry_ax : double, optional
        symmetry axis x coordinate. The default is 41500.

    Returns
    -------
    x_new : double,
    x coordinate post flip.

    """
    # print(x,type(coordinates_symmetry_ax))
    if x < coordinates_symmetry_ax:
        len_between_x_and_sym_ax = np.abs(coordinates_symmetry_ax - x)
        x_new = coordinates_symmetry_ax + len_between_x_and_sym_ax
    else:
        len_between_x_and_sym_ax = np.abs(coordinates_symmetry_ax - x)
        x_new = coordinates_symmetry_ax - len_between_x_and_sym_ax
    return x_new


def flip(df_point, coordinates_symmetry_ax):
    """
    For each of the points in df_point_palm, calculate x coordinate after
    flip arounf a vertical axis defined by its x coordinate coordinates_symmetry_ax

    Parameters
    ----------
    df_point_palm : pandas dataframe that must contain two columns
            for x & y centroid coordinates.
    coordinates_symmetry_ax : double, optional
        symmetry axis x coordinate. The default is 41500.

    Returns
    -------
    df_point_palm_post_flip : pandas dataframe that must contain two columns
    for x & y centroid coordinates with x coordinates post flip.

    """
    df_point_post_flip = copy.deepcopy(df_point)
    for i, ind in enumerate(df_point_post_flip.index):
        df_point_post_flip.loc[ind, 'x'] = flip_according_to_vertical_axis(
            df_point_post_flip.loc[ind, 'x'], coordinates_symmetry_ax)
    df_point_post_flip.index = [
        name + '_pf' for name in df_point_post_flip.index]

    return df_point_post_flip


def create_palm_txt_file(df_palm_point, output_file):
    """
    Generates a PALMRobo-compatible text file from a DataFrame of point coordinates.

    This function takes a DataFrame containing point coordinates and other relevant 
    information and formats it into a text file compatible with PALMRobo software. 
    The output file includes metadata such as the current date and time, as well as 
    the coordinates of each point adjusted for PALMRobo's coordinate system.

    Args:
        df_palm_point (pandas.DataFrame): A DataFrame containing the point coordinates 
            ('x' and 'y') and other necessary data. The DataFrame's index should contain 
            point identifiers.
        output_file (str): The file path where the generated text file will be saved.

    Returns:
        None: The function writes the formatted content to a text file and does not 
              return any value.

    The function performs the following steps:
    1. Retrieves the current date and time.
    2. Formats the date and time according to PALMRobo's expected format.
    3. Iterates through the DataFrame to extract and adjust the coordinates for each point.
    4. Constructs the content string in PALMRobo's specific format.
    5. Writes the formatted content to the specified output file.

    Note:
        - The x-coordinates are adjusted by adding an offset of 556 units (316, 150 and 90) to account for the shift betzeen Palm window and Zen's.
        - The y-coordinates are used directly, with potential future adjustments as needed.
        - The file is saved with UTF-8 encoding.
    """
    # Get the current date
    current_date = datetime.now()

    # Format the date as %d.%m.%y
    formatted_date = current_date.strftime("%d.%m.%y")

    # Get the current time
    current_time = datetime.now().strftime("%H:%M:%S")

    content = f"""PALMRobo Elements
Version:    V 4.9.0.0
Date, Time :    {formatted_date}    {current_time}

MICROMETER
Elements :

Type    Color    Thickness    No    Laser function    CutShot    Area    Z    Well    Objective    Comment    Coordinates"""

    for i in range(df_palm_point.shape[0]):
        # +150 #decalage carré Zen dans rectangle palm
        x = np.round(df_palm_point['x'].iloc[i], 1) + 90 + 150 + 316
        y = np.round(df_palm_point['y'].iloc[i], 1) + 50 # Ã+70
        No = int(df_palm_point.index[i][1:].split('_')[0])
        if No < 10:
            content = content + \
                f"""\n\nDot    blue    11    {No}    RoboLPC    0,0    0.000    5915    manual    20x - LD Plan-Neofluar 20x/0.4 Korr M27 Ph 1    .\n.    {x},{y}"""
        else:
            content = content + \
                f"""\n\nDot    blue    11    {No}   RoboLPC    0,0    0.000    5915    manual    20x - LD Plan-Neofluar 20x/0.4 Korr M27 Ph 1    .\n.    {x},{y}"""

    content = content + """\n\n\n\n"""

    with open(output_file, "w", encoding="utf-8") as file:
        file.write(content)
    print(f"Text file '{output_file}' created successfully.")


def draw_container_and_selection_features_values(
        dim, fig, row, col, shift_second_plot = 2,  Zen_point=[], Zen_point_post_flip=[]):
    """
    Create a figure representing the container and the ring along zith the position before et after flip
    If type(Zen_point) == pandas dataframe, draw also the fields before and after flip

    Parameters
    ----------
    Zen_point : list if empty, pandas dataframe otherwise, optional
        If pandas dataframe, must contains two columns for x & y centroid coordinates.
        The name of each point is given by the index.
        The default is [].

    Returns
    -------
    fig : plotly figure.
    """
    
    # Plot ring center
    frame_slide_or_ring = dim[ 'frame_slide_or_ring']
    if frame_slide_or_ring == 'ring' :
        rotation_axis_x = dim['ring_center_x']
        fig.add_trace(
                go.Scatter(
                    x=[dim['ring_center_x']],
                    y=[dim['ring_center_y']],
                    mode='markers',
                    marker=dict(
                        symbol="x",
                        color="red"),
                    showlegend=False),
                row=row,
                col=col)

        fig.add_trace(
                go.Scatter(
                    x=[dim['ring_center_x']],
                    y=[dim['ring_center_y']],
                    mode='markers',
                    marker=dict(
                        symbol="x",
                        color="red"),
                    showlegend=False),
                row=row,
                col=col+shift_second_plot)
        # Plot rotation axis
        fig.add_shape(
            type="line",
            x0=rotation_axis_x,
            y0=-dim['height_container'],
            x1=rotation_axis_x,
            y1=dim['height_container'],
            line=dict(
                color="black",
                width=1,
                dash="dash"),
            row=row,
            col=col + shift_second_plot)
        fig.add_shape(
            type="line",
            x0=rotation_axis_x,
            y0=-dim['height_container'],
            x1=rotation_axis_x,
            y1=dim['height_container'],
            line=dict(
                color="black",
                width=1,
                dash="dash"),
            row=row ,
            col=col)
        # Add rings
        theta = np.linspace(0, 2 * np.pi, 100)
        radius_inner_ring = dim["diameter_inner_ring"] / 2

        radius_external_ring = dim['diameter_external_ring'] / 2
        radius_ring_holder = dim['diameter_ring_holder'] / 2

        # Generate circle points
        x_inner_ring = radius_inner_ring * np.cos(theta) + dim['ring_center_x']
        y_inner_ring = radius_inner_ring * np.sin(theta) + dim['ring_center_y']
        x_external_ring = radius_external_ring * np.cos(theta) + dim['ring_center_x']
        y_external_ring = radius_external_ring * np.sin(theta) + dim['ring_center_y']

        # Create a line plot with Plotly Express
        hover_name_external_ring = ['External ring'] * 100
        fig_line = px.line(
            x=x_external_ring,
            y=y_external_ring, hover_name=hover_name_external_ring,
            width=512, height=512
        )

        # Update the line's appearance (color, width) and remove the legend
        fig_line.update_traces(line=dict(color='black'), mode='lines', showlegend=False)

        # Add the trace from the Plotly Express figure to the existing figure
        for trace in fig_line.data:
            trace.showlegend = False
            fig.add_trace(trace, row=row, col=col)
            fig.add_trace(trace, row=row, col=col + shift_second_plot)

        hover_name_inner_ring = ['Inner ring'] * 100
        fig_line = px.line(
            x=x_inner_ring,
            y=y_inner_ring, hover_name=hover_name_external_ring,
            width=512, height=512
        )

        # Update the line's appearance (color, width) and remove the legend
        fig_line.update_traces(line=dict(color='black'), mode='lines', showlegend=False)

        # Add the trace from the Plotly Express figure to the existing figure
        for trace in fig_line.data:
            trace.showlegend = False
            fig.add_trace(trace, row=row, col=col)
            fig.add_trace(trace, row=row, col=col + shift_second_plot)

        # # # If Position/ field points to print
 

        plot_fields(dim, fig, Zen_point, row=row, col=col)
        plot_fields(dim, fig, Zen_point_post_flip, row=row, col=col + shift_second_plot)

        # Zoom only on the ring
        fig.update_yaxes(range=[dim['ring_center_y'] + dim["diameter_external_ring"] / 2, \
                                dim['ring_center_y'] - dim["diameter_external_ring"] / 2],
                         row=row, col=col)
        fig.update_yaxes(range=[dim['ring_center_y'] + dim["diameter_external_ring"] / 2, \
                                dim['ring_center_y'] - dim["diameter_external_ring"] / 2],
                         row=row, col=col + shift_second_plot)

        fig.update_yaxes(col=col, row=row, scaleratio=1)
        fig.update_xaxes(col=col + shift_second_plot, row=1, scaleratio=1)
    elif frame_slide_or_ring == 'frame_slide':
        
        # Container
        left_top_corner_container_x = - \
            dim["dist_container_left_frame_x"] - dim["dist_frame_membrane_x"]
        left_top_corner_container_y = - \
            dim["dist_frame_membrane_y_from_up"] - dim['dist_container_frame_slide_y']

        # Calculate the coordinates of the container
        x_coords = [
            left_top_corner_container_x,
            left_top_corner_container_x + dim["len_container"],
            left_top_corner_container_x + dim["len_container"],
            left_top_corner_container_x,
            left_top_corner_container_x
        ]

        y_coords = [
            left_top_corner_container_y,
            left_top_corner_container_y,
            left_top_corner_container_y + dim["height_container"],
            left_top_corner_container_y + dim["height_container"],
            left_top_corner_container_y
        ]

        # Add the container as a closed polygon
        fig.add_trace(go.Scatter(
            x=x_coords,
            y=y_coords,
            mode='lines',
            line=dict(color='black'),
            fill='toself', name="Container"
        ), row=row, col=col)
      

        # Frame slides
        for col_add in [0]:
            # Plot 3 frame slides
            col_tmp = col + col_add
            x = 0
            y = 0
            fig.add_trace(
                go.Scatter(
                    x=[x],
                    y=[y],
                    mode='markers',
                    marker=dict(
                        symbol="x",
                        color="red"),
                    showlegend=False),
                row=row,
                col=col_tmp)
            if dim['frame_slide_position_in_container'] == 'center':
                i_slide_of_interest = 1
            elif dim['frame_slide_position_in_container'] =='left':
                i_slide_of_interest = 0
            else:
                i_slide_of_interest = 2
                
                
            for i in range(3):
                if i == i_slide_of_interest:
                    color_frame = 'red'
                    for col_shift in [0,1]:
                        col_zoom = col + shift_second_plot + col_shift
                        # Plot membrane
                        fig.add_shape(
                            type="line",
                            x0=x,
                            y0=y,
                            x1=x,
                            y1=y +
                            dim["height_membrane"],
                            line=dict(
                                color=color_frame,
                                width=2),
                            row=row,
                            col=col_zoom)
                        fig.add_shape(
                            type="line",
                            x0=x +
                            dim["len_membrane"],
                            y0=y,
                            x1=x +
                            dim["len_membrane"],
                            y1=y +
                            dim["height_membrane"],
                            line=dict(
                                color=color_frame,
                                width=2),
                            row=row,
                            col=col_zoom)
                        fig.add_shape(
                            type="line",
                            x0=x,
                            y0=y,
                            x1=x +
                            dim["len_membrane"],
                            y1=y,
                            line=dict(
                                color=color_frame,
                                width=2),
                            row=row,
                            col=col_zoom)
                        fig.add_shape(
                            type="line",
                            x0=x,
                            y0=y +
                            dim["height_membrane"],
                            x1=x +
                            dim["len_membrane"],
                            y1=y +
                            dim["height_membrane"],
                            line=dict(
                                color= color_frame,
                                width=2),
                            row=row,
                            col=col_zoom)
                else:
                    color_frame = 'white'
                
                # Plot membrane
                fig.add_shape(
                    type="line",
                    x0=x,
                    y0=y,
                    x1=x,
                    y1=y +
                    dim["height_membrane"],
                    line=dict(
                        color=color_frame,
                        width=2),
                    row=row,
                    col=col_tmp)
                fig.add_shape(
                    type="line",
                    x0=x +
                    dim["len_membrane"],
                    y0=y,
                    x1=x +
                    dim["len_membrane"],
                    y1=y +
                    dim["height_membrane"],
                    line=dict(
                        color=color_frame,
                        width=2),
                    row=row,
                    col=col_tmp)
                fig.add_shape(
                    type="line",
                    x0=x,
                    y0=y,
                    x1=x +
                    dim["len_membrane"],
                    y1=y,
                    line=dict(
                        color=color_frame,
                        width=2),
                    row=row,
                    col=col_tmp)
                fig.add_shape(
                    type="line",
                    x0=x,
                    y0=y +
                    dim["height_membrane"],
                    x1=x +
                    dim["len_membrane"],
                    y1=y +
                    dim["height_membrane"],
                    line=dict(
                        color= color_frame,
                        width=2),
                    row=row,
                    col=col_tmp)

                # Plot frameslide
                x_frame = x - dim["dist_frame_membrane_x"]
                y_frame = y - dim["dist_frame_membrane_y_from_up"]
                fig.add_shape(
                    type="line",
                    x0=x_frame,
                    y0=y_frame,
                    x1=x_frame,
                    y1=y_frame +
                    dim["height_big_frame"],
                    line=dict(
                        color="blue",
                        width=2),
                    row=row,
                    col=col_tmp)
                fig.add_shape(
                    type="line",
                    x0=x_frame +
                    dim["len_big_frame"],
                    y0=y_frame,
                    x1=x_frame +
                    dim["len_big_frame"],
                    y1=y_frame +
                    dim["height_big_frame"],
                    line=dict(
                        color="blue",
                        width=2),
                    row=row,
                    col=col_tmp)
                fig.add_shape(
                    type="line",
                    x0=x_frame,
                    y0=y_frame,
                    x1=x_frame +
                    dim["len_big_frame"],
                    y1=y_frame,
                    line=dict(
                        color="blue",
                        width=2),
                    row=row,
                    col=col_tmp)
                fig.add_shape(
                    type="line",
                    x0=x_frame,
                    y0=y_frame +
                    dim["height_big_frame"],
                    x1=x_frame +
                    dim["len_big_frame"],
                    y1=y_frame +
                    dim["height_big_frame"],
                    line=dict(
                        color="blue",
                        width=2),
                    row=row,
                    col=col_tmp)

                # Shift to next frame
                x += dim['dist_container_between_2_frame_slides_x'] + \
                    2 * dim["dist_frame_membrane_x"] + dim["len_membrane"]

        # Plot Zoom on membrane of interest   
        # Zen_point_container = copy.deepcopy(Zen_point)
        # for i, row in Zen_point_container.iterrows():
        #     row['x'] = row['x'] + dim['x_reference_stage_point']
            
        # Zen_point_container_post_flip = copy.deepcopy(Zen_point_post_flip)
       
        # for i, row in Zen_point_container_post_flip.iterrows():
        #     row['x'] = row['x'] + dim['x_reference_stage_point']
        
        plot_fields(dim, fig, Zen_point, row=row, col=col + shift_second_plot)# + shift_second_plot
        plot_fields(dim, fig, Zen_point_post_flip, row=row, col=col + shift_second_plot + 1)

        # Plot rotation axis
        if dim['frame_slide_position_in_container'] == 'right':
            rotation_axis_x = 2.5 * dim['len_membrane']+\
            2* dim['dist_container_between_2_frame_slides_x']+\
            4*dim['dist_frame_membrane_x']
        elif dim['frame_slide_position_in_container'] == 'center':
            rotation_axis_x = 1.5 * dim['len_membrane']+\
            1* dim['dist_container_between_2_frame_slides_x']+\
            2*dim['dist_frame_membrane_x']
        else:
            rotation_axis_x = 0.5 * dim['len_membrane']
            
        fig.add_shape(
            type="line",
            x0=rotation_axis_x,
            y0=-dim['height_container'],
            x1=rotation_axis_x,
            y1=dim['height_container'],
            line=dict(
                color="black",
                width=1,
                dash="dash"),
            row=row,
            col=col + shift_second_plot)
        fig.add_shape(
            type="line",
            x0=rotation_axis_x,
            y0=-dim['height_container'],
            x1=rotation_axis_x,
            y1=dim['height_container'],
            line=dict(
                color="black",
                width=1,
                dash="dash"),
            row=row,
            col=col + shift_second_plot + 1)
        fig.add_shape(
            type="line",
            x0=rotation_axis_x,
            y0=-dim['height_container'],
            x1=rotation_axis_x,
            y1=dim['height_container'],
            line=dict(
                color="black",
                width=1,
                dash="dash"),
            row=row,
            col=col)

        # fig.update_yaxes(scaleanchor="x", scaleratio=1, row=row, col=col)
        # fig.update_xaxes(scaleanchor="y", scaleratio=1, row=row, col=col)

        # fig.update_xaxes(range=[0,
        #                         float(dim['len_membrane'])],
        #                  col=2, row=1,scaleratio=1)
        # fig.update_xaxes(range=[0, float(dim['len_membrane'])],
        #                   col=2, row=2)

        # autorange="reversed",

        fig.update_yaxes(range=[dim['height_membrane'], 0], row=row, col=col + shift_second_plot)
        fig.update_yaxes(range=[dim['height_membrane'], 0], row=row, col=col + shift_second_plot + 1)

        fig.update_yaxes(range=[dim['height_membrane'] +
                                dim['dist_frame_membrane_y_from_bottom'] +
                                dim['dist_container_frame_slide_y'], -
                                dim['dist_frame_membrane_y_from_up'] -
                                dim['dist_container_frame_slide_y']], row=row, col=col)
    else:
        raise ValueError('Unknown type of slide, choose between frame_slide or ring')


    


    return fig


def is_float(value):
    try:
        float_value = float(value)
        return True
    except ValueError:
        return False


def plot_fields(dim, fig, centroid_points, row, col):
    """
    Plot the fields around the centroids points

    Parameters
    ----------
    fig : plotly figure
    centroid_points : pandas dataframe that must contain two columns
                      for x & y centroid coordinates.
                      The name of each point is given by the index.

    Returns
    -------
    None.
    """

    # Get container, frame slide & membrane dimension
    # dim = frame_slide_dimensions(pathway_config_file=pathway_config_file)

    for i in range(centroid_points.shape[0]):
        # Plot center
        fig.add_trace(go.Scatter(x=[centroid_points.iloc[i, 0]],
                                 y=[centroid_points.iloc[i, 1]],
                                 mode='markers',
                                 marker=dict(symbol="x", color="black"),
                                 name=str(centroid_points.index[i]),
                                 text=str(centroid_points.index[i]),
                                 showlegend=False), row=row, col=col)

        # Plot field around
        top_left_corner_field_x = centroid_points.iloc[i,
                                                       0] - 0.5 * dim['len_field']
        top_left_corner_field_y = centroid_points.iloc[i,
                                                       1] - 0.5 * dim['len_field']
        fig.add_shape(
            type="line",
            x0=top_left_corner_field_x,
            y0=top_left_corner_field_y,
            x1=top_left_corner_field_x,
            y1=top_left_corner_field_y +
            dim['len_field'],
            line=dict(
                color="magenta",
                width=2),
            row=row,
            col=col)
        fig.add_shape(
            type="line",
            x0=top_left_corner_field_x,
            y0=top_left_corner_field_y,
            x1=top_left_corner_field_x +
            dim['len_field'],
            y1=top_left_corner_field_y,
            line=dict(
                color="magenta",
                width=2),
            row=row,
            col=col)
        fig.add_shape(
            type="line",
            x0=top_left_corner_field_x +
            dim['len_field'],
            y0=top_left_corner_field_y,
            x1=top_left_corner_field_x +
            dim['len_field'],
            y1=top_left_corner_field_y +
            dim['len_field'],
            line=dict(
                color="magenta",
                width=2),
            row=row,
            col=col)
        fig.add_shape(
            type="line",
            x0=top_left_corner_field_x,
            y0=top_left_corner_field_y +
            dim['len_field'],
            x1=top_left_corner_field_x +
            dim['len_field'],
            y1=top_left_corner_field_y +
            dim['len_field'],
            line=dict(
                color="magenta",
                width=2),
            row=row,
            col=col)


def read_czi_and_get_polarized_image(czi_pathway, folder=''):
    """
  Reads a CZI file and extracts polarized image data along with metadata.

  This function loads a CZI file, extracts relevant metadata, and processes the 
  last frame of the polarized image channel. The processed image is returned along 
  with its vertically flipped version. The function also retrieves metadata 
  including the file path, folder, well, and position information.

  Args:
      czi_pathway (str): The file path to the .czi file to be read.
      folder (str, optional): The folder name or path where the .czi file is located. 
                              Defaults to an empty string.

  Returns:
      tuple: A tuple containing:
          - img (AICSImage): The loaded AICSImage object from the .czi file.
          - metadata (dict): A dictionary containing metadata such as:
              - 'Filename': The path to the CZI file.
              - 'Folder': The specified folder name or path.
              - 'Well': The well information extracted from the scene name.
              - 'Position': The position information extracted from the scene name.
          - last_frame_array (ndarray): The processed last frame of the polarized image.
          - last_frame_flip_array (ndarray): The processed and vertically flipped last 
                                             frame of the polarized image.

  The function performs the following steps:
  1. Loads the .czi file using AICSImage.
  2. Extracts the position and well information from the scene name.
  3. Retrieves the last frame of the polarized image channel (assumed to be channel 2).
  4. Processes the last frame using adaptive histogram equalization for contrast enhancement.
  5. Vertically flips the last frame and applies the same contrast enhancement.
  6. Returns the processed image data along with the metadata.

  Note:
      - The function assumes that the polarized image data is in the third channel (C=2).
      - The adaptive histogram equalization is applied with a clip limit of 0.01.
      - The function prints the CZI file path for verification.
  """
    # Read file
    print(czi_pathway)
    img = AICSImage(czi_pathway)
    position, well = img.current_scene.split("-")

    # Initialize the metadata dictionary
    metadata = {
        "Filename": czi_pathway,
        "Folder": folder,
        "Well": well,
        "Position": position
    }
    # Get last frame
    # Get the last frame
    last_frame_index = img.shape[0] - 1
    c1 = img.get_image_data("ZYX", C=2, T=last_frame_index)

    last_frame_array = c1[0, :, :]
    last_frame_array = exposure.equalize_adapthist(
        last_frame_array, clip_limit=0.01)
    # ax.imshow(c1[0,:,:], cmap='gray')

    # Flip around vertical axis
    c1_flip = c1[0, :, ::-1]
    last_frame_flip_array = exposure.equalize_adapthist(
        c1_flip, clip_limit=0.01)
    # ax_flip.imshow(c1_flip, cmap = 'gray')

    # editMetadat.py line 109 to 124, AICSImage can read tiff too
    return img, metadata, last_frame_array, last_frame_flip_array


def read_tiff_and_get_sequence_annotation(tiff_pathway):
    """
  Reads a multi-dimensional TIFF file and extracts specific image frames along with their annotations.

  This function loads a TIFF file, extracts the last frame from a specific channel, and returns 
  the original and vertically flipped versions of this frame. It also returns the entire TIFF data 
  for further analysis or processing.

  Args:
      tiff_pathway (str): The file path to the TIFF file to be read.

  Returns:
      tuple: A tuple containing:
          - tiff_data (ndarray): The full TIFF data array loaded from the file.
          - last_frame_array (ndarray): The last frame from channel 2 of the TIFF data.
          - last_frame_flip_array (ndarray): The vertically flipped version of the last frame 
                                             from channel 2.

  The function performs the following steps:
  1. Loads the TIFF file using `tifffile.imread`.
  2. Extracts the last frame from the third channel (index 2) of the TIFF data.
  3. Flips the last frame around the vertical axis.
  4. Returns the full TIFF data, the last frame, and its flipped version.

  Note:
      - The function assumes that the TIFF file has at least four dimensions, 
        with the third dimension being the channel.
      - The last frame extraction is based on the assumption that the relevant data 
        is in the last frame of the first sequence (index -1), first channel (index 0), 
        and third channel (index 2).
      - The function prints the TIFF file path for verification.
  """
    # img = TiffReader(tiff_pathway)
    # print(img.__dict__)
    # # print(img.shape)
    # print( img.xarray_data[-1,0,2,:,:])
    # c1 = img.get_image_data()
    # print(c1.shape)
    # Read the TIFF file using tifffile
    print(tiff_pathway)
    tiff_data = tifffile.imread(tiff_pathway)

    # Get the shape of the TIFF data
    shape = tiff_data.shape

    last_frame_array = tiff_data[-1, 0, 2, :, :]

    # # Flip around vertical axis
    last_frame_flip_array = tiff_data[-1, 0, 2, :, ::-1]

    return tiff_data, last_frame_array, last_frame_flip_array


def read_json_and_get_FRET_traj_and_cell_centroid_coordinates(json_pathway,
                                                              position):
    """
   Extracts FRET trajectories and cell centroid coordinates from a JSON file.

   This function reads a JSON file containing cellular data, specifically FRET trajectories and cell 
   centroid coordinates. It processes the data to transpose it, adjust labels, and combine it into 
   a single DataFrame that includes information about cell trajectories, centroids, death times, 
   and position.

   Args:
       json_pathway (str): The file path to the JSON file containing the cellular data.
       position (str or int): The positional identifier (e.g., a well or field identifier) to be added 
                              to the output DataFrame.

   Returns:
       pandas.DataFrame: A DataFrame containing the following columns:
           - 'Original Cell ID': The original identifier for each cell from the JSON file.
           - 'Death Time': The mapped death time for each cell.
           - 'Position': The position identifier passed to the function.
           - 'Centroid Last Frame': The centroid coordinates for the last frame of each cell.
           - 'centroid_*': The centroid coordinates for each frame, with one column per frame.
           - FRET trajectories (various columns based on the data structure).

   The function performs the following steps:
   1. Loads the JSON data using `LoadFromJSON`.
   2. Extracts the FRET trajectory data (`avg(CFP⊖bckgnd÷YFP⊖bckgnd)`) and cell centroids.
   3. Transposes the data so that cells are indexed by frames.
   4. Adjusts column names for centroids to indicate the frame number.
   5. Adds the original cell ID, death time, position, and the centroid from the last frame to the DataFrame.
   6. Merges the centroid data with the FRET trajectory data.
   7. Resets the index for the final DataFrame and returns it.

   Note:
       - The JSON file must contain specific columns: `"avg(CFP⊖bckgnd÷YFP⊖bckgnd)"`, `"centroid"`, and `"death time"`.
       - The function assumes the centroid data is organized with cells as rows and frames as columns.
   """
    # Load features for the current row = current sequence
    features = LoadFromJSON(json_pathway)
    # Extract the FRET
    # print(features.columns)
    avg_cfp_by_yfp = features.loc[:, "avg(CFP⊖bckgnd÷YFP⊖bckgnd)"]
    centroid = features.loc[:, "centroid"]

    # Transpose (stored initially frames by cells, want cells by frames)
    avg_cfp_by_yfp = avg_cfp_by_yfp.T
    centroid = centroid.T
    centroid.columns = ['centroid_' + str(col) for col in centroid.columns]

    # Add the Original Cell ID based on the index; in the JSON these are the
    # index and called 'Track Label'
    centroid.insert(0, 'Original Cell ID', centroid.index)

    death_time_column = features['death time'].iloc[0]
    # Map the death times to avg_CFP_by_YFP and insert it at position 1 in the
    # DataFrame
    death_time_mapped = centroid.index.map(death_time_column.to_dict())

    centroid.insert(1, 'Death Time', death_time_mapped)
    centroid.insert(2, 'Position', position)
    centroid.insert(2, 'Centroid Last Frame', centroid.iloc[:, -1])

    # Merge centroid, x_centroid, and y_centroid data with avg_CFP_by_YFP
    final_df = centroid.join(avg_cfp_by_yfp)
    # Reset index
    final_df.index = np.arange(0, final_df.shape[0])

    return final_df


def rank_and_select_according_to_one_feature(
        df_features,
        ranking_feature,
        selection_parameters,
        cutoff_time):
    """
    Ranks cells based on a specified feature and selects subsets according to defined parameters.

    This function ranks cells in a DataFrame based on a given feature, selects a specified number 
    of sensitive and tolerant cells, and assigns predicted phenotypes. It also applies a cutoff 
    time to exclude cells based on their death time.

    Args:
        df_features (pd.DataFrame): A DataFrame containing cell features, including the ranking 
                                    feature and death time.
        ranking_feature (str): The name of the feature to be used for ranking cells.
        selection_parameters (dict): A dictionary containing the number of cells to select for 
                                     sensitive and tolerant categories. Keys should include:
                                     - 'predicted_sensitive_cells_to_select': Number of sensitive 
                                       cells to select.
                                     - 'predicted_tolerant_cells_to_select': Number of tolerant 
                                       cells to select.
        cutoff_time (float): The cutoff time in minutes. Cells with a death time earlier than this 
                             cutoff are excluded from the ranking process.

    Returns:
        tuple: A tuple containing:
            - df_ranked (pd.DataFrame): The ranked DataFrame with an added 'Predicted Phenotype' column 
                                        indicating the cell phenotype (Sensitive, Tolerant, Undefined, Dead).
            - list_sensitive (list): A list of identifiers for the selected sensitive cells.
            - list_tolerant (list): A list of identifiers for the selected tolerant cells.

    The function performs the following steps:
    1. Creates a deep copy of the input DataFrame to avoid modifying the original data.
    2. Removes rows with NaN values in the ranking feature.
    3. Excludes cells with a death time earlier than the specified cutoff time, unless the death 
       time is NaN.
    4. Ranks the remaining cells based on the specified ranking feature in descending order.
    5. Selects the top cells as sensitive and the bottom cells as tolerant based on the provided 
       selection parameters.
    6. Assigns predicted phenotypes ('S' for Sensitive, 'T' for Tolerant, 'U' for Undefined) and 
       corresponding colors ('red', 'blue', 'grey').
    7. Appends cells with NaN values in the ranking feature back to the DataFrame, labeling them 
       as dead ('D') with the color 'green'.
    8. Returns the ranked DataFrame and the lists of selected sensitive and tolerant cells.

    Raises:
        ValueError: If the number of cells to be selected exceeds the total number of cells available.

    Note:
        - The 'Original Cell ID' and 'Position' columns are used to generate unique cell identifiers.
        - Cells that do not fall into the sensitive or tolerant categories are labeled as undefined.
    """
    # Ranking
    df_tmp = copy.deepcopy(df_features)
    
    # print(df_tmp[[col for col in df_tmp.columns if 'Label' in str(col)]])

    # Remove NaN value
    # print(df_tmp.shape)
    df_nan = df_tmp[np.isnan(df_tmp[ranking_feature])]
    df_tmp = df_tmp[~np.isnan(df_tmp[ranking_feature])]
    pd.set_option('display.max_rows', None)
    # print('post anan',df_tmp['death_time_in_min'])

    # df_tmp = df_tmp.loc[df_tmp['death_time_in_min']<cutoff_time,:]
    df_tmp = df_tmp.loc[(df_tmp['death_time_in_min'].isna()) | (
        df_tmp['death_time_in_min'] >= cutoff_time), :]

    # print('post_cutoof', df_tmp.shape)
    df_ranked = df_tmp.sort_values(by = ranking_feature, ascending=False)
    
    # if selection_parameters[
    #     'predicted_sensitive_cells_to_select'] + selection_parameters[
    #         'predicted_tolerant_cells_to_select'] > df_tmp.shape[0]:
    #             raise ValueError("The number of cells to be selected is higher than the number of cells in experiment, modify SelectionParameters in config file")
    
    # nb_predicted_sensitive_cells_to_select = selection_parameters[
    #     'predicted_sensitive_cells_to_select']
    # nb_predicted_tolerant_cells_to_select = selection_parameters[
    #     'predicted_tolerant_cells_to_select']
    label_ranking_feature = 'Label_'+ ranking_feature

    
  
    
     # Create list color phenotype
     # CREATE LIST SENSITIVE
 
    list_sensitive = []
    list_tolerant = []
    
    list_pred_phen = []
    list_phe_color = []

    for ind, row in df_ranked.iterrows():
        # print(row['Predicted Phenotype'])
        if row[label_ranking_feature ] == 'Sensitive':
            list_sensitive.append(str(row['Original Cell ID']) + '_' +
                              row['Position'])
            list_pred_phen.append('S')
            list_phe_color.append('red')
            df_ranked.loc[ind,'Predicted Phenotype'] = 'S'
            df_ranked.loc[ind,'Predicted Phenotype_color'] = 'red'
        elif row[label_ranking_feature ] == 'Tolerant':
            list_tolerant.append(str(row['Original Cell ID']) + '_' +
                              row['Position'])
            df_ranked.loc[ind,'Predicted Phenotype'] = 'T'
            df_ranked.loc[ind,'Predicted Phenotype_color'] = 'blue'
            list_pred_phen.append('T')
            list_phe_color.append('blue')
        else:
            list_pred_phen.append('U')
            list_phe_color.append('grey')
            df_ranked.loc[ind,'Predicted Phenotype'] = 'U'
            df_ranked.loc[ind,'Predicted Phenotype_color'] = 'grey'

  

    # df_ranked['Predicted Phenotype'] = list_pred_phen
    # df_ranked['Predicted Phenotype_color'] = list_phe_color 
    df_nan['Predicted Phenotype'] = 'D'
    df_nan['Predicted Phenotype_color'] = "green"
   
    # print(df_ranked['Predicted Phenotype'])
    df_ranked = pd.concat((df_ranked,df_nan), axis = 0)

    return df_ranked, list_sensitive, list_tolerant

def get_frame_and_carrier_dimensions(config_features):
    ring_center =  dict(config_features.items('RingCenter'))
    for key, coor in ring_center.items():
          # Simple check to convert strings that represent integers
          ring_center[key] = float(coor)

    frame_slide_or_ring = config_features.get('ExperimentSetUpLCMM','frame_slide_or_ring')
    x_reference_stage_point = config_features.getfloat('FrameSlideLCMM', 'x_reference_stage_point')
    y_reference_stage_point = config_features.getfloat('FrameSlideLCMM', 'y_reference_stage_point')
    frame_slide_position_in_container =  config_features.get('FrameSlideLCMM','frame_slide_position_in_container')

    
    
    dim = {
        "height_big_frame": float(75.97e3),
        "len_big_frame": float(26e3),
        "height_membrane": float(45e3),
        "len_membrane": float(17e3),
        "dist_frame_membrane_x": float(4.5e3),

        "dist_frame_membrane_y_from_bottom": float(7.47e3),
        "dist_frame_membrane_y_from_up": float(23.5e3),
        "height_container": float(86e3),
        "len_container": float(128e3),
        "dist_container_left_frame_x": float(18e3),
        "dist_container_between_2_frame_slides_x": float(7e3),
        "dist_container_frame_slide_y": float(5e3),
        "len_field": float(512),
        "ring_center_x": ring_center['x'],
        "ring_center_y": ring_center['y'],
        "diameter_inner_ring":22e3,
        "diameter_external_ring":27e3,
        "diameter_ring_holder":float(60e3),
        "x_delta_in_palm":0,
        "y_delta_in_palm":0,
        "frame_slide_or_ring": frame_slide_or_ring,
        "x_reference_stage_point": x_reference_stage_point,
        "y_reference_stage_point": y_reference_stage_point,
        "frame_slide_position_in_container":frame_slide_position_in_container}
    return dim

    
def read_files_compute_coordinates_and_rank_cells(
        path_to_metadata, config_file, troubleshooting_mode):
    """
    Process experimental data, compute necessary coordinates, and rank cells based on specific features.

    Args:
        path_to_metadata (str): The file path to the metadata Excel file.
        config_file (str): The configuration file containing settings for processing trajectories.

    Returns:
        dict_all_positions (dict): A dictionary containing the last frame data for polarized images and sequence annotations for each position.
        df_ranked (pd.DataFrame): A DataFrame with ranked cells based on the specified feature, including predicted phenotypes and additional metadata.
        list_sensitive (list): A list of cell IDs and positions for cells predicted to be sensitive.
        list_tolerant (list): A list of cell IDs and positions for cells predicted to be tolerant.
        config_features (ConfigParser): The configuration settings loaded from the provided config file.
        df_zen_points (pd.DataFrame): DataFrame containing the original Zen points coordinates.
        df_zen_coordinates_post_flip (pd.DataFrame): DataFrame containing the Zen points coordinates after flipping in the microscope coordinates.
        df_zen_points_translation (pd.DataFrame): DataFrame containing the translated Zen points coordinates.
        df_zen_coordinates_post_flip_translation (pd.DataFrame): DataFrame containing the Zen points coordinates after flipping in the container coordinates.
        dim (dict): A dictionary containing the experimental dimensions and coordinate-related parameters.
        df_all_positions (pd.DataFrame): A DataFrame with all positions and corresponding prediction data.
        dict_figure_one_position (dict): A dictionary containing parameters for generating figures related to cell tracking and fate/phenotype analysis.
        symmetry_axis_in_container (float): The x-coordinate of the symmetry axis in the container coordinates.
    """
    # Get configuration for processing trajectories
    config_features = configparser.ConfigParser()
    # print(config_file)
    config_features.read(config_file)
    
    ring_center =  dict(config_features.items('RingCenter'))
    for key, coor in ring_center.items():
          # Simple check to convert strings that represent integers
          ring_center[key] = float(coor)

    frame_slide_or_ring = config_features.get('ExperimentSetUpLCMM','frame_slide_or_ring')
    x_reference_stage_point = config_features.getfloat('FrameSlideLCMM', 'x_reference_stage_point')
    y_reference_stage_point = config_features.getfloat('FrameSlideLCMM', 'y_reference_stage_point')
    frame_slide_position_in_container =  config_features.get('FrameSlideLCMM','frame_slide_position_in_container')

    
    
    dim = get_frame_and_carrier_dimensions(config_features)

    # # Select metadata
    # xl_metadata_path = [l for l in list_files_json_path if 'metadata_EndFrame' in str(l) and 'xlsx' in str(l)][0]

    # Get a list of all files in the folder
    df_xl_metadata = pd.read_excel(path_to_metadata)

    all_files = df_xl_metadata['Filename']
    all_folder = df_xl_metadata['Folder']
    
    # Get parent folder of metadata.xlsl
    path = Path(path_to_metadata)
    if troubleshooting_mode:
        output_path = os.path.join(path.parent,'troubleshooting_post_microdissection')
    else:   
        output_path = path.parent
    
    
    
    
  
   
    
    # Create unique name for report
    date = df_xl_metadata['Date'].iloc[0].replace('-','')
    time_of_treatment = df_xl_metadata['Time of Treatment'].iloc[0].replace(':','_')
    
    output_path_unique_id = os.path.join(output_path, date+'_'+time_of_treatment+'_')
  
    # Get position coordinates
    first_position_file_name = all_files[0]
    first_position_folder_name = all_folder[0]
    

    czi_pathway_first_position = os.path.join(
        first_position_folder_name, first_position_file_name)

    # print( czi_pathway_first_position)
    df_zen_points, df_zen_points_translation = read_czi_metadata(
        czi_file_path=czi_pathway_first_position,
        dim = dim)
    
 
   
        
  
    if dim['frame_slide_or_ring'] == 'ring':
        symmetry_axis_x = ring_center['x']
        symmetry_axis_in_container =   symmetry_axis_x
    else:
        if dim['frame_slide_position_in_container'] == 'left':
            symmetry_axis_x = dim['x_reference_stage_point'] +0.5*dim['len_membrane']
        elif dim['frame_slide_position_in_container'] == 'center':
            symmetry_axis_x = dim['x_reference_stage_point'] + 1.5 * dim['len_membrane']+\
            1* dim['dist_container_between_2_frame_slides_x']+\
            2*dim['dist_frame_membrane_x']
        else:
            symmetry_axis_x = dim['x_reference_stage_point'] +\
            2.5 * dim['len_membrane']+\
            2* dim['dist_container_between_2_frame_slides_x']+\
            4*dim['dist_frame_membrane_x']
        symmetry_axis_in_container =   0.5*dim['len_membrane']
   


 
    # Flip in microscope coordinates
    df_zen_coordinates_post_flip = flip(df_zen_points, symmetry_axis_x)
    
    # print('Coordinates post flip in Zen')
    # print(df_zen_coordinates_post_flip)

    # Flip in container coordinates
    df_zen_coordinates_post_flip_translation = flip(df_zen_points_translation,
                                                    symmetry_axis_in_container)
    
    # Rescale x coordinates to adapt to Palm shift
    df_zen_coordinates_post_flip_translation['x'] =\
        df_zen_coordinates_post_flip_translation['x'] + dim['x_delta_in_palm']

    # Turn coordinates in Palm .txt format
    df_palm_coordinates_post_flip = -df_zen_coordinates_post_flip


    # Save coordinates in .txt for Palm
    print(f'{output_path_unique_id}Palm_output.txt has been created')
    create_palm_txt_file(
        df_palm_coordinates_post_flip,
        output_path_unique_id + 'Palm_output.txt')

    # Get values for each position
    dict_all_positions = {}
    df_all_positions = pd.DataFrame()

    for i, row in df_xl_metadata.iterrows():

        czi_path = row['Folder'] + '/'
        czi_file_name = row['Filename']

        json_tiff_folder = row['result_folder']
        # exp_name = file.split("EndFrame")[0]

        # Read files and images
        img_czi, metadata_czi, polarized_last_frame, polarized_last_frame_flipped = \
            read_czi_and_get_polarized_image(czi_pathway=czi_path + czi_file_name,
                                             folder=czi_path)
        # print(json_tiff_path + file + '/json/feature-book.json')
        # df_from_json = read_json_and_get_FRET_traj_and_cell_centroid_coordinates(
        #     json_pathway=json_tiff_folder + '/json/feature-book.json.bz2',
        #     position=metadata_czi['Position'])
        
        
        tiff_data, sequence_annotation_last_frame, sequence_annotation_last_frame_flipped = \
            read_tiff_and_get_sequence_annotation(tiff_pathway=json_tiff_folder + '/tiff/sequence_annotations.tiff')
        
        
        # Gonna be replaced by Nevas prediction.csv output
        # df_all_features_one_position, dict_figure_one_position = process_traj_all_wells(
        #     df_from_json, config_path=config_file)
        
        
        
        # print(list(df_all_features_one_position.columns))
       
        dict_one_position = {
            'polarized_last_frame': polarized_last_frame,
            'polarized_last_frame_flipped': polarized_last_frame_flipped,
            'sequence_annotation_last_frame': sequence_annotation_last_frame,
            'sequence_annotation_last_frame_flipped': sequence_annotation_last_frame_flipped}

        dict_all_positions[json_tiff_folder] = dict_one_position
        # df_all_positions = pd.concat(
        #     (df_all_positions, df_all_features_one_position), axis=0)
        
        
  
    

    
    
    # df_all_positions.index = np.arange(0, df_all_positions.shape[0])
    
    
    # Get pkl with predictions
    model_name = config_features.get('RankingParameters','model_name')
    path_to_pkl_predictions = os.path.join(path.parent, 'predictions_'+model_name+'.pkl')
  
    # df_all_positions['NN_confidence'] = 1
    
    # Read prediction file
    df_predictions = pd.read_pickle(path_to_pkl_predictions) 
    # df_predictions =  df_predictions[df_predictions['Position'].isin(['P1', 'P2', 'P3'])]
    # df_predictions.insert(1,'Centroid Last Frame',df_all_positions['Centroid Last Frame'])
    df_all_positions = df_predictions
  
    
    
    # Ranking
    # Analyze traj
    ranking_feature = config_features.get(
        'RankingParameters', 'ranking_feature')
    cutoff_time = float(
        config_features.get(
            'TimeInMinutes',
            'time_limit_cutoff'))
    time_limit_phenotype = float(
        config_features.get(
            'TimeInMinutes',
            'time_limit_phenotype'))
    minimization_time = float(
        config_features.get(
            'TimeInMinutes',
            'time_limit_minimum'))
    time_step = float(
        config_features.get(
            'TimeInMinutes',
            'time_step'))
    
    print_track_lost = config_features.get(
            'Flags',
            'print_track_lost')
    
    time_limit_fate = config_features.get('TimeInMinutes', 'time_limit_fate')
    if time_limit_fate.isdigit():
        time_limit_fate = int(time_limit_fate)
        indice_fate = int(time_limit_fate / time_step)
        if indice_fate not in df_all_positions.columns:
            indice_fate = df_all_positions.columns[-1]
    elif time_limit_fate.lower() in ['none', 'null']:
        indice_fate = df_all_positions.columns[-1]
        warnings.warn(
            f"Fate time limit given {time_limit_fate} is beyond the last frame. Using last frame {indice_fate}",
            UserWarning)

    else:
        raise ValueError("Invalid value for time_limit_fate")
        

    
    #Create dict figure
    # Create time vectors for fate and phenotype
    time_vector_fate = time_step * np.array([col for col in df_all_positions if not isinstance(col, str)])#[:indice_fate])
    time_vector_phenotype = time_step * np.array([col for col in df_all_positions  if not isinstance(col, str)])#[:indice_phenotyping])

    # Define names for columns to plot
    name_frames_plot_traj_fate = ['plot_traj_' + str(col) for col in df_all_positions  if not isinstance(col, str)]#[:indice_fate]
    name_frames_plot_traj_phenotype = ['plot_traj_' + str(col) for col in df_all_positions  if not isinstance(col, str)]#[:indice_phenotyping]

    # Create a dictionary of arguments for figure generation
    dict_figure_one_position = {
        'print_track_lost': print_track_lost,
        'time_step': time_step,
        'time_vector_fate': time_vector_fate,
        'time_vector_phenotype': time_vector_phenotype,
        'time_phenotyping_in_min': time_limit_phenotype,
        'cutoff_time': cutoff_time,
        'minimization_time':minimization_time,
        'tt_columns_names_list_for_phenotype': name_frames_plot_traj_phenotype,
        'tt_columns_names_list_for_fate': name_frames_plot_traj_fate
    }
    
  
    # SelectionParameters
    selection_parameters = dict(config_features.items('SelectionParameters'))
    
    for key, value in selection_parameters.items():
        if value.isdigit():  # Simple check to convert strings that repres
            selection_parameters[key] = int(value)
        else:
            pass

    df_ranked, list_sensitive, list_tolerant = \
        rank_and_select_according_to_one_feature(df_features=df_all_positions,
                                                 ranking_feature=ranking_feature,
                                                 selection_parameters=selection_parameters,
                                                 cutoff_time=cutoff_time)

    # Plot easidrug results
    df_ranked['Original Cell ID + Position'] = [
        str(ID) + '_' + position for ID,
        position in zip(
            df_ranked['Original Cell ID'],
            df_ranked['Position'])]
    df_ranked['Ind. in old index'] = df_ranked.index
    df_ranked.index = np.arange(0, df_ranked.shape[0])
    df_ranked['hover_text'] = ['Pred.: ' + pp +
                               '\nCell: ' + str(ID) + '-' + position +
                               '\nRank:' + str(ind) for pp, ID, position, ind
                               in zip(df_ranked['Predicted Phenotype'],
                                      df_ranked['Original Cell ID'],
                                      df_ranked['Position'], df_ranked.index)]

    return dict_all_positions, df_ranked, list_sensitive, list_tolerant, config_features, df_zen_points, df_zen_coordinates_post_flip, df_zen_points_translation, df_zen_coordinates_post_flip_translation, dim, df_all_positions, dict_figure_one_position, symmetry_axis_in_container




def create_first_page_html_report(df_ranked,
                                  df_zen_points,
                                  df_zen_coordinates_post_flip,
                                  config_features, dim, symmetry_axis_in_container,
                                  pdf_version):
    """
    Generate the first page of an HTML report containing visualizations of cell tracking data, including boxplots, FRET trajectories, and ring diagrams.

    Args:
        df_ranked (pd.DataFrame): Ranked DataFrame containing cell data including predicted phenotypes, slopes, NN confidence, and other metrics.
        df_zen_points (pd.DataFrame): DataFrame containing the original coordinates of Zen points.
        df_zen_coordinates_post_flip (pd.DataFrame): DataFrame containing the Zen points coordinates after flipping along the symmetry axis.
        config_features (ConfigParser): Configuration file settings related to the experiment, including time step and cutoff.
        dim (tuple): Dimensions of the image or experimental setup.
        symmetry_axis_in_container (float): The x-coordinate of the symmetry axis within the container coordinates.

    Returns:
        fig_first_page (plotly.graph_objs._figure.Figure): A Plotly figure object representing the first page of the HTML report with multiple subplots.
    """
    # Create the fig
    ranking_feature = config_features.get(
        'RankingParameters', 'ranking_feature')
    
    if dim['frame_slide_or_ring'] == 'ring' :
        fig_first_page = make_subplots(
            rows=3, cols=5,
            specs=[[{'colspan': 2}, None, {'colspan': 2}, None, {}],
                   [{'colspan': 1}, {'colspan': 1}, {'colspan': 2}, None, {}],
                   [{}, {}, {}, {}, {}]],
            subplot_titles=(
                'Ring',
                'Ring post-flip', "",
                'FRET trajectories and predicted phenotype','Raw FRET trajectories',
                'Zoom on selected cells (by ' + ranking_feature + ')', "",
                'max slope', 'k', 'mean slope', 'NN conf.', ""
            ),
            vertical_spacing=0.1,
            column_widths=[0.175, 0.175, 0.175, 0.175, 0.3])
    else:
        fig_first_page = make_subplots(
            rows=3, cols=5,
            specs=[[{'colspan': 2}, None, {}, {}, {}],
                   [{'colspan': 1}, {'colspan': 1}, {'colspan': 2}, None, {}],
                   [{}, {}, {}, {}, {}]],
            subplot_titles=(
                'Container',
                'Frame Slide', "Frame Slide Post-Flip", "",
                'FRET trajectories and predicted phenotype','Raw FRET trajectories',
                'Zoom on selected cells (by ' + ranking_feature + ')', "",
                'max slope', 'k', 'mean slope', 'NN conf.', ""
            ),
            vertical_spacing=0.1,
            column_widths=[0.175, 0.175, 0.175, 0.175, 0.3])

    # Ring pre and post-flip with ranking features
    draw_container_and_selection_features_values(
        dim,
        fig_first_page,
        row=1,
        col=1,
        shift_second_plot = 2,
        Zen_point=df_zen_points,
        Zen_point_post_flip=df_zen_coordinates_post_flip)

    # k boxplot
    list_predicted_phenotype = list(
        df_ranked['Predicted Phenotype'].drop_duplicates())
    
    width_boxplot = 300
    height_boxplot = 300

    for pp in list_predicted_phenotype:
        df_pp = df_ranked[df_ranked['Predicted Phenotype'] == pp]
        color_map = dict(zip(df_pp['Predicted Phenotype'], df_pp['Predicted Phenotype_color']))
        # print(color_map)
        df_pp.loc[:,'k'] = df_pp.loc[:,'k'] * 1e4
        fig_boxplot_k = px.box(df_pp, x='Predicted Phenotype', y='slope_max', 
                               title='Boxplot of Values by Category',
                               color = 'Predicted Phenotype',
                               color_discrete_map=color_map, points='all',
                               hover_name='hover_text', 
                               width = width_boxplot, height = height_boxplot)
        fig_boxplot_k.update_layout(showlegend=False)
        for trace in fig_boxplot_k.data:
            trace.showlegend = False
            fig_first_page.add_trace(trace, row = 3, col = 1)
            
        color_map = dict(zip(df_pp['Predicted Phenotype'], df_pp['Predicted Phenotype_color']))
        fig_boxplot_slope_max = px.box(df_pp, x='Predicted Phenotype', y='k', 
                               title='Boxplot of Values by Category',
                               color = 'Predicted Phenotype', 
                               color_discrete_map=color_map, 
                               points = 'all',
                               hover_name='hover_text',width = width_boxplot, height = height_boxplot)
        fig_boxplot_slope_max.update_layout(showlegend=False)
        for trace in fig_boxplot_slope_max.data:
            trace.showlegend = False
            fig_first_page.add_trace(trace, row = 3, col = 2)
            
        fig_boxplot_slope_mean = px.box(df_pp, x='Predicted Phenotype', 
                                y='slope_mean_four_last_frames', 
                               title='Boxplot of Values by Category',
                               color = 'Predicted Phenotype', 
                               color_discrete_map=color_map, 
                               points = 'all', 
                               hover_name='hover_text',width = width_boxplot, height = height_boxplot)
        fig_boxplot_slope_mean.update_layout(showlegend=False)
        for trace in fig_boxplot_slope_mean.data:
            trace.showlegend = False
            fig_first_page.add_trace(trace, row = 3, col = 3)
            
        fig_boxplot_nn = px.box(df_pp, x='Predicted Phenotype', 
                                y='NN_confidence', 
                               title='Boxplot of Values by Category',
                               color = 'Predicted Phenotype', 
                               color_discrete_map=color_map, 
                               points = 'all',
                               hover_name='hover_text',
                               width = width_boxplot, height = height_boxplot)
        
        fig_boxplot_nn.update_layout(showlegend=False)
        for trace in fig_boxplot_nn.data:
            trace.showlegend = False
            fig_first_page.add_trace(trace, row = 3, col = 4)
       
        # fig_first_page.add_trace(
        #     go.Box(
        #         y=df_pp['slope_mean_four_last_frames'],
        #         name='slope_mean_four_last_frames',
        #         marker_color=df_pp['Predicted Phenotype_color'].iloc[0],
        #         boxpoints='all',
        #         jitter=0.6,
        #         pointpos=0,
        #         marker_size=4,
        #         hovertext=df_ranked['hover_text'],
        #         showlegend=False, width=512),
        #     row=3,
        #     col=3)
        # fig_first_page.add_trace(
        #     go.Box(
        #         y=df_pp['NN_confidence'],
        #         name='NN Confidence',
        #         marker_color=df_pp['Predicted Phenotype_color'].iloc[0],
        #         boxpoints='all',
        #         jitter=0.6,
        #         pointpos=0,
        #         marker_size=4,
        #         hovertext=df_ranked['hover_text'],
        #         showlegend=False, width=256),
        #     row=3,
        #     col=4)
    # Update layout to remove x-axis label for the specified subplot
    # fig_first_page.update_xaxes(showticklabels=False, row=3, col=1)

    
    # fig_first_page.update_xaxes(showticklabels=False, row=3, col=2)
    
    # fig_first_page.update_xaxes(showticklabels=False, row=3, col=3)
   
    
    # fig_first_page.update_xaxes(showticklabels=False, row=3, col=4)
    
   
    
    

    # FRET traj
    # Get pathways
    time_step = \
        config_features.getfloat('TimeInMinutes', 'time_step')
    ind_cutoff = int(
        config_features.getfloat(
            'TimeInMinutes',
            'time_limit_cutoff') /
        time_step)

    time_vector = [
        time_step * col for col in df_ranked.columns if isinstance(col, int)][:ind_cutoff]
    if ranking_feature == 'k':
        tt_columns_names = [
            col for col in df_ranked.columns if 'C8_model' in str(col)]
    else:
        tt_columns_names = [col for col in df_ranked.columns if 'slope_' in str(col) and 'deriv' not in str(col) and 'max' not in str(col) and 'mean' not in str(col) ]
  
    tt_columns_names_raw_fret = [col for col in df_ranked.columns if type(col)==int]
    color_column = 'Predicted Phenotype_color'
  

    list_phenotype = list(
        df_ranked['Predicted Phenotype'].drop_duplicates().sort_values(
            ascending=False))

    max_vals = []
    min_vals = []
    for phenotype in list_phenotype:

        df = df_ranked[df_ranked['Predicted Phenotype'] == phenotype]
        for i, row_data in df.iterrows():
            if phenotype != 'U' and phenotype !='D':
                fig_first_page.add_trace(
                    go.Scatter(
                        x=time_vector,
                        y=row_data[tt_columns_names],
                        mode='lines',
                        name=row_data['hover_text'],
                        hovertext=row_data['hover_text'],
                        showlegend=True,
                        line=dict(
                            color=row_data[color_column])),
                    row=2,
                    col=1)
                fig_first_page.add_trace(
                    go.Scatter(
                        x=time_vector,
                        y=row_data[tt_columns_names_raw_fret],
                        mode='lines',
                        name=row_data['hover_text'],
                        hovertext=row_data['hover_text'],
                        showlegend=True,
                        line=dict(
                            color=row_data[color_column])),
                    row=2,
                    col=2)
                fig_first_page.add_trace(
                    go.Scatter(
                        x=time_vector,
                        y=row_data[tt_columns_names],
                        mode='lines',
                        name=row_data['hover_text'],
                        hovertext=row_data['hover_text'],
                        showlegend=False,
                        line=dict(
                            color=row_data[color_column])),
                    row=2,
                    col=3)
            else:
                fig_first_page.add_trace(
                    go.Scatter(
                        x=time_vector,
                        y=row_data[tt_columns_names],
                        mode='lines',
                        name=row_data['hover_text'],
                        hovertext=row_data['hover_text'],
                        showlegend=False,
                        line=dict(
                            color=row_data[color_column])),
                    row=2,
                    col=1)
                fig_first_page.add_trace(
                    go.Scatter(
                        x=time_vector,
                        y=row_data[tt_columns_names_raw_fret],
                        mode='lines',
                        name=row_data['hover_text'],
                        hovertext=row_data['hover_text'],
                        showlegend=False,
                        line=dict(
                            color=row_data[color_column])),
                    row=2,
                    col=2)
            # if phenotype == 'T':
            # print('T', row_data[tt_columns_names])

            try:
                max_vals.append(np.nanmax(row_data[tt_columns_names]))
                min_vals.append(np.nanmin(row_data[tt_columns_names]))
            except AttributeError:
                # print(row_data[tt_columns_names])
                continue

    # fig_first_page.update_xaxes(range=[0, time_vector[-1]], col=1, row=3)
    fig_first_page.update_yaxes(
        range=[
            np.nanmin(min_vals),
            np.nanmax(max_vals)],
        col=1,
        row=2)
    fig_first_page.update_yaxes(title='FRET ratio (CFP/YFP)', col=1,
                                row=2, title_font=dict(size=7))
    fig_first_page.update_xaxes(title='Time (in min)', col=1,
                                row=2, title_font=dict(size=7))
    
    fig_first_page.update_yaxes(title='Raw FRET ratio (CFP/YFP)', col=2,
                                row=2, title_font=dict(size=7))
    fig_first_page.update_xaxes(title='Time (in min)', col=2,
                                row=2, title_font=dict(size=7))

    fig_first_page.update_yaxes(title='FRET ratio (CFP/YFP)', col=3,
                                row=2, title_font=dict(size=7))
    fig_first_page.update_xaxes(title='Time (in min)', col=3,
                                row=2, title_font=dict(size=7))
    fig_first_page.update_layout(
                                 legend=dict(
                                     x=1,
                                     # Position x-axis (0 is left, 1 is right)
                                     y=1,
                                     # Position y-axis (0 is bottom, 1 is top)
                                     xanchor="right",  # Anchor legend at the center
                                     yanchor="top",  # Anchor legend at the middle
                                     orientation="v",  # Horizontal legend orientation
                                     title_text="Selected cells",
                                     traceorder="grouped",
                                     font=dict(size=7),
                                     itemwidth=30,
                                     itemsizing="constant"
                                 ),
                                 legend_tracegroupgap=5)
    
    # Update font size for all subplot titles
    for annotation in fig_first_page['layout']['annotations']:
        annotation['font'] = dict(size=8)  # Set font size to 8
  
    # # Set the overall size of the figure
    fig_first_page.update_layout(
        height=A4[1], # Height of the entire figure in pixels
        autosize=True,
    )
    
    # Put fontsize of ticks label to 7
    for i in range(1,4):
        for j in range(1,5):
            fig_first_page.update_xaxes( tickfont=dict(size=7),row = i, col = j)
            fig_first_page.update_yaxes( tickfont=dict(size=7),row = i, col = j)
   
   
    if pdf_version:
        fig_first_page.update_layout(
            width=2480,
            height=3508)
        fig_first_page.update_yaxes(title='FRET ratio (CFP/YFP)', col=1,
                                    row=2, title_font=dict(size=20))
        fig_first_page.update_xaxes(title='Time (in min)', col=1,
                                    row=2, title_font=dict(size=20))
        
        fig_first_page.update_yaxes(title='FRET ratio (CFP/YFP)', col=2,
                                    row=2, title_font=dict(size=20))
        fig_first_page.update_xaxes(title='Time (in min)', col=2,
                                    row=2, title_font=dict(size=20))

        fig_first_page.update_yaxes(title='FRET ratio (CFP/YFP)', col=3,
                                    row=2, title_font=dict(size=20))
        fig_first_page.update_xaxes(title='Time (in min)', col=3,
                                    row=2, title_font=dict(size=20))
        fig_first_page.update_layout(
                                     legend=dict(
                                         x=1,
                                         # Position x-axis (0 is left, 1 is right)
                                         y=1,
                                         # Position y-axis (0 is bottom, 1 is top)
                                         xanchor="right",  # Anchor legend at the center
                                         yanchor="top",  # Anchor legend at the middle
                                         orientation="v",  # Horizontal legend orientation
                                         title_text="Selected cells",
                                         traceorder="grouped",
                                         font=dict(size=20),
                                         itemwidth=30,
                                         itemsizing="constant"
                                     ),
                                     legend_tracegroupgap=5)
        
        # Update font size for all subplot titles
        for annotation in fig_first_page['layout']['annotations']:
            annotation['font'] = dict(size=20)  # Set font size to 8
         # Put fontsize of ticks label to 7
        for i in range(1,4):
            for j in range(1,5):
                fig_first_page.update_xaxes( tickfont=dict(size=20),row = i, col = j)
                fig_first_page.update_yaxes( tickfont=dict(size=20),row = i, col  = j)
    else:
        pass
    return fig_first_page



def create_position_page(position,
                         dict_all_positions,
                         df_ranked,
                         config_features,
                         pdf_version):
    """
    Generate a visualization page for a specific position containing images, segmentation masks, and FRET trajectories.

    Args:
        position (str): The specific position identifier to create the page for.
        dict_all_positions (dict): A dictionary where keys are position identifiers and values are dictionaries containing image and mask data.
        df_ranked (pd.DataFrame): Ranked DataFrame containing cell data including predicted phenotypes, centroids, and other metrics.
        config_features (ConfigParser): Configuration file settings related to the experiment, including time step and cutoff.

    Returns:
        fig_position (plotly.graph_objs._figure.Figure): A Plotly figure object representing the visualization page for the specified position.
    """
    # print(position)
    # print(dict_all_positions.keys())
    # print(df_ranked['Position'].drop_duplicates())
    key_position = [
        key for key in list(dict_all_positions) if '-' +
        position +
        '-' in key][0]
    dict_position = dict_all_positions[key_position]
    df_position = df_ranked[df_ranked['Position'] == position]

    fig_position = make_subplots(3, 2,
                                 specs=[[{}, {}],
                                        [{}, {}],
                                        [{'colspan': 2}, None]],
                                 subplot_titles=['Polarized Channel video',
                                                 'Polarized Channel Post-flip',
                                                 'Segmentation Mask video',
                                                 'Segmentation Mask Post-flip',
                                                 'FRET trajectories and predicted phenotype'],
                                 vertical_spacing=0.1)

    # video
    # polarized
    # Show images
    # Before flipp
    polarized_last_frame = dict_position['polarized_last_frame']
    fig_polarized_tmp = px.imshow(polarized_last_frame,
                                  contrast_rescaling='infer',
                                  binary_string=True,
                                  width=512, height=512)
    fig_polarized_tmp.update_layout(
        xaxis_title="X Axis polarized",  # Replace with your x-axis label
        yaxis_title="Y Axis polarized"  # Replace with your y-axis label
    )
    # After flip
    polarized_last_frame_flipped = dict_position['polarized_last_frame_flipped']
    fig_polarized_flipped_tmp = px.imshow(polarized_last_frame_flipped,
                                          contrast_rescaling='infer',
                                          binary_string=True,
                                          width=512, height=512)  # ,
    fig_polarized_flipped_tmp.update_layout(
        xaxis_title="X Axis polarized flipped",  # Replace with your x-axis label
        yaxis_title="Y Axis polarized flipped"  # Replace with your y-axis label
    )

    # Add image as a subplot
    fig_position.add_trace(fig_polarized_tmp.data[0],
                           row=1, col=1)
    fig_position.add_trace(fig_polarized_flipped_tmp.data[0],
                           row=1, col=2)
    
    

    # Segmentation
    # Open segmentation mask
    # Before flip
    sequence_annotation_last_frame = dict_position['sequence_annotation_last_frame']
    fig_sequence_annotation_tmp = px.imshow(sequence_annotation_last_frame,
                                            contrast_rescaling='infer',

                                            binary_string=False,
                                            width=512, height=512)
    fig_sequence_annotation_tmp.update_layout(
        xaxis_title="X Axis mask",  # Replace with your x-axis label
        yaxis_title="Y Axis mask"  # Replace with your y-axis label
    )

    # # After flip
    sequence_annotation_last_frame_flipped = dict_position['sequence_annotation_last_frame_flipped']
    fig_sequence_annotation_flipped_tmp = px.imshow(
        sequence_annotation_last_frame_flipped,
        contrast_rescaling='infer',
        width=512,
        height=512,
        binary_string=False)

    fig_sequence_annotation_flipped_tmp.update(
        layout_coloraxis_showscale=False)

    fig_sequence_annotation_flipped_tmp.update_layout(
        xaxis_title="X Axis mask flipped",  # Replace with your x-axis label
        yaxis_title="Y Axis mask flipped"  # Replace with your y-axis label
    )
    # for trace in  sequence_annotation_last_frame_flipped.data:
    #     fig_position.add_trace(trace, row = 2, col = 2)

    # Add centroid coordinates
    df_rank_position = df_ranked[df_ranked['Position'] == position]

    # Create annoation list with centroid coordinates
    annotations = []
    annotations_post_flip = []
    for index, row in df_rank_position.iterrows():
        original_cell_id = row['Original Cell ID']
        centroid_last_frame = row['Centroid Last Frame']
        # print()
        if isinstance(centroid_last_frame, tuple):
            x = centroid_last_frame[1]
            x_flipped = flip_according_to_vertical_axis(x,
                                                        256)
            y = centroid_last_frame[0]

            if not isinstance(centroid_last_frame, float):
                # print(row['Original Cell ID'],
                #       x, x_flipped,
                #      y , row['Predicted Phenotype_color'] )
                # Put labels in yellow if unpredictable
                if row['Predicted Phenotype'] != 'U' and row['Predicted Phenotype'] != 'D':
                    fig_polarized_tmp.add_trace(
                        go.Scatter(
                            x=[x],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color=row['Predicted Phenotype_color'],
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))
                    fig_sequence_annotation_tmp.add_trace(
                        go.Scatter(
                            x=[x],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color=row['Predicted Phenotype_color'],
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))
                    fig_polarized_flipped_tmp.add_trace(
                        go.Scatter(
                            x=[x_flipped],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color=row['Predicted Phenotype_color'],
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))
                    fig_sequence_annotation_flipped_tmp.add_trace(
                        go.Scatter(
                            x=[x_flipped],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color=row['Predicted Phenotype_color'],
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))
                else:
                    
                    fig_polarized_tmp.add_trace(
                        go.Scatter(
                            x=[x],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color='yellow',
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))
                    fig_sequence_annotation_tmp.add_trace(
                        go.Scatter(
                            x=[x],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color='yellow',
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))
                    fig_polarized_flipped_tmp.add_trace(
                        go.Scatter(
                            x=[x_flipped],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color='yellow',
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))
                    fig_sequence_annotation_flipped_tmp.add_trace(
                        go.Scatter(
                            x=[x_flipped],
                            y=[y],
                            mode='text',
                            text=[
                                row['Original Cell ID']],
                            textposition='middle center',
                            textfont=dict(
                                color='yellow',
                                size=14,
                                family='Arial Bold, sans-serif'),
                            showlegend=False,
                            hovertext=row['hover_text'],
                            name=row['hover_text']))

    # save_fig_as_html_and_open_it(fig=fig_sequence_annotation_flipped_tmp,
    #                               pathway_html_file="fig_sequence_annotation_flipped_tmpn.html")

    for trace in fig_sequence_annotation_tmp.data:
        fig_position.add_trace(trace, row=2, col=1)
    for trace in fig_sequence_annotation_flipped_tmp.data:
        fig_position.add_trace(trace, row=2, col=2)
    for trace in fig_polarized_tmp.data:
        fig_position.add_trace(trace, row=1, col=1)
    for trace in fig_polarized_flipped_tmp.data:
        fig_position.add_trace(trace, row=1, col=2)

    fig_position.update_layout(height=512 * 3, width=512 * 2)

    fig_position.update(layout_coloraxis_showscale=False)

    fig_position.update_yaxes(autorange='reversed', col=2, row=2)
    fig_position.update_yaxes(autorange='reversed', col=1, row=2)

    # FRET traj & rank
    # Get pathways
    time_step = \
        config_features.getfloat('TimeInMinutes', 'time_step')
    ind_cutoff = int(
        config_features.getfloat(
            'TimeInMinutes',
            'time_limit_cutoff') /
        time_step)

    time_vector = [
        time_step * col for col in df_ranked.columns if isinstance(col, int)][:ind_cutoff]
    
    ranking_feature = config_features.get(
        'RankingParameters', 'ranking_feature')
    if ranking_feature == 'k':
        tt_columns_names = [
            col for col in df_ranked.columns if 'C8_model' in str(col)]
    else:
        tt_columns_names = [col for col in df_ranked.columns if 'slope_' in str(col) and 'deriv' not in str(col) and 'max' not in str(col) and 'mean' not in str(col) ]
  

    color_column = 'Predicted Phenotype_color'

    list_phenotype = list(
        df_ranked['Predicted Phenotype'].drop_duplicates().sort_values(
            ascending=False))

    list_phenotype = list(
        df_ranked['Predicted Phenotype'].drop_duplicates().sort_values(
            ascending=False))

    max_vals = []
    min_vals = []
    for phenotype in list_phenotype:

        df = df_ranked[df_ranked['Predicted Phenotype'] == phenotype]
        df = df[df['Position']==position]
        for i, row_data in df.iterrows():
            if  phenotype != 'D':
                if pdf_version:
                    text_label = len(time_vector)*['']
                    text_label[-1] = row_data['hover_text']
                    # print(text_label)
                    fig_position.add_trace(
                        go.Scatter(
                            x=time_vector,
                            y=row_data[tt_columns_names],
                            mode='lines+text',
                            name = row_data['hover_text'],
                            showlegend=True,
                            text = text_label,
                            textfont=dict(size=16, color='black') ,
                            textposition='top right',
                            line=dict(
                                color=row_data[color_column])),
                        row=3,
                        col=1)
                    # print(time_vector[-1],row_data[tt_columns_names[-1]])
                    text = row_data['Original Cell ID']
                    fig_position.add_annotation(x=time_vector[-1],
                                                y=row_data[tt_columns_names[-1]], 
                                                text=text, arrowcolor=row_data[color_column],
                                                showarrow=True, arrowhead=2, ax = 15,
                                                row = 3, col = 1,visible = True,)
                    # fig_position.update_traces(textposition='outside',row = 3, col = 1)
                    

                else:
                    fig_position.add_trace(
                        go.Scatter(
                            x=time_vector,
                            y=row_data[tt_columns_names],
                            mode='lines',
                            name=row_data['hover_text'],
                            hovertext=row_data['hover_text'],
                            showlegend=True,
                            textposition='top right',
                            line=dict(
                                color=row_data[color_column])),
                        row=3,
                        col=1)    
                
            else:
                fig_position.add_trace(
                    go.Scatter(
                        x=time_vector,
                        y=row_data[tt_columns_names],
                        mode='lines',
                        name=row_data['hover_text'],
                        showlegend=False,
                        line=dict(
                            color=row_data[color_column])),
                    row=3,
                    col=1)
            # if phenotype == 'T':
            # print('T', row_data[tt_columns_names])

            try:
                max_vals.append(np.nanmax(row_data[tt_columns_names]))
                min_vals.append(np.nanmin(row_data[tt_columns_names]))
            except AttributeError:
                # print(row_data[tt_columns_names])
                print()

    fig_position.update_xaxes(range=[0, time_vector[-1]], col=1, row=3)
    fig_position.update_yaxes(
        range=[
            np.nanmin(min_vals),
            np.nanmax(max_vals)],
        col=1,
        row=3)
    fig_position.update_yaxes(title='FRET ratio (CFP/YFP)', col=1,
                              row=3, title_font=dict(size=7))
    fig_position.update_xaxes(title='Time (in min)', col=1,
                              row=3, title_font=dict(size=7))
    fig_position.update_layout(title_text=position, title_x=0.5)

    # if pdf_version:
    #     fig_position.show()
    return fig_position

def create_xlsl_from_df_with_drop_down_lists(df_to_export, output_file,sheet_name, \
                                             dict_columns_with_drop_down_lists =\
                                                 {"Selected (True/False)":'"True,False"',\
                                                  "Capsule Number":'"A1,A2,A3"'}):
    """
  Create an Excel file from a DataFrame with specific columns having drop-down lists.

  Args:
      df_to_export (pd.DataFrame): The DataFrame to be exported to Excel.
      output_file (str): Path to the output Excel file.
      sheet_name (str): Name of the sheet to be created in the Excel file.
      dict_columns_with_drop_down_lists (dict, optional): A dictionary where keys are column names and values are comma-separated lists of options for drop-down menus. Default is:
          {
              "Selected (True/False)": '"True,False"',
              "Capsule Number": '"A1,A2,A3"'
          }

  Returns:
      None
  """
    # Create a workbook and select the active worksheet
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    
    # Append the DataFrame to the worksheet
    for r in dataframe_to_rows(df_to_export, index=False, header=True):
        # print(r)
        ws.append(r)
    
    # # Create a data validation object with a drop-down list
    # for column_name, drop_down_list in dict_columns_with_drop_down_lists.items():
    #     dv = DataValidation(
    #     type="list",
    #     formula1= drop_down_list,
    #     showDropDown=True
    #     )
    
    #     # Add the data validation to the "selected" column cells
    #     selected_column = df_to_export.columns.get_loc(column_name) + 1  # Get the correct column number (1-indexed)
    #     for row in range(2, len(df_to_export) + 2):  # Start from row 2 to skip the header
    #         cell = ws.cell(row=row, column=selected_column)
    #         cell.value = 'poor, fair, perfect'  # Set default value to 'True'
    #         dv.add(cell)  # Add data validation to each cell
        
    #     # Add the data validation object to the worksheet
    #     ws.add_data_validation(dv)
    
    # Save the workbook
    wb.save(output_file)
    print(f'{output_file} has been created')

def microdissection_plot(path_to_metadata, config_path, troubleshooting_mode):
    """
Generates microdissection plots and reports based on metadata and configuration files.

This function reads metadata and configuration files to perform the following tasks:
- Computes predictions and cell rankings.
- Creates an Excel file with drop-down lists for cell selection.
- Generates HTML and PDF reports with visualizations of cell positions and rankings.
- Aggregates cell data for detailed reporting.

Args:
    path_to_metadata (str): Path to the Excel file containing metadata about the experiment.
    config_path (str): Path to the configuration file used for feature extraction and ranking.

Returns:
    None
"""
    
  
    # read xlsl with metadata from launch_pipeline
    df_xl_metadata = pd.read_excel(path_to_metadata)
    
    
    # Get parent folder name
    path = Path(path_to_metadata)
    if troubleshooting_mode:
        output_path = os.path.join(path.parent,'troubleshooting_post_microdissection')
    else:   
        output_path = path.parent
    
   
   
    
    # Get unique name for future reports
    date = df_xl_metadata['Date'].iloc[0].replace('-','')
    time_of_treatment = df_xl_metadata['Time of Treatment'].iloc[0].replace(':','_')
    

    # read all czi, tiff and compute predictions and cell ranking
    dict_all_positions, df_ranked, list_sensitive, list_tolerant, config_features, \
        df_zen_points, df_zen_coordinates_post_flip, df_zen_points_in_container, \
        df_zen_coordinates_post_flip_in_container, dim, df_all_positions, dict_figure,\
        symmetry_axis_in_container= \
        read_files_compute_coordinates_and_rank_cells(path_to_metadata, 
                                                      config_file=config_path,
                                                      troubleshooting_mode=troubleshooting_mode)

    # save for each cell, cell ID + position, predicted phenotype, selectected (True/False),
    # comment, k, slope_max,, rank, capsule ID
    # List to store files
    files = []
    
    # Get pkl
    for dirpath, dirnames, filenames in os.walk(path.parent):
        for filename in filenames:
            if '.pkl' in filename:
                files.append(os.path.join(dirpath, filename))
            
    
    # Create a df with all experiment info for report generation
    df_pkl_info = pd.read_pickle(files[0])
    df_csv = copy.deepcopy(df_ranked[['Original Cell ID',
                                      'Position',
                                      'Centroid Last Frame',
                                      'k',
                                      't0',
                                      'slope_max',
                                      'slope_mean_four_last_frames',
                                      'successfully_optimized',
                                      'goodness_of_fit_r2',
                                      'Predicted Phenotype',
                                      'phenotype']])
    df_csv['Rank'] = df_csv.index
    df_csv['Date'] = date
    df_csv['Time of Treatment']= df_pkl_info['Time of Treatment'].drop_duplicates()[0]
    df_csv['Feature']= df_pkl_info['Feature'].drop_duplicates()[0]
    df_csv['Centroid Last Frame'] = df_csv['Centroid Last Frame'].astype(str)
    # Analyze traj
    
    df_csv['Cutoff Time']  = float(
        config_features.get(
            'TimeInMinutes',
            'time_limit_cutoff'))
    df_csv['Ranking_feature'] = config_features.get(
        'RankingParameters', 'ranking_feature')
    df_csv['Selected (True/False)'] = False
    df_csv['Cell Specific Notes (LCMM)'] = np.nan
    df_csv['WELL ID of Sequencing 96w-PLATE'] = np.nan
    df_csv['Cell Line'] = df_pkl_info['Cell Line'].drop_duplicates()[0]
    
    
    
    df_csv['Unique ID'] = df_csv['Date'].astype(str) + '_'+df_csv['Time of Treatment'].astype(str).replace(':','') +\
        '_'+df_csv['Position'].astype(str)+'_'+df_csv['Original Cell ID'].astype(str)
    # df_csv_to_export = df_csv[df_csv['Predicted Phenotype'] != 'U' and df_csv['Predicted Phenotype'] != 'D']
   
    df_csv['Cell response phenotype (hi, lo)'] = ['hi' if df_csv['Predicted Phenotype'].loc[i] == 'S' else 'lo' for i in df_csv.index]
    df_csv['Overall experiment quality (good, ok)'] = "poor, fair, perfect"
    df_csv['Notes of the Overall Experiment'] = np.nan
    
    # print(list(df_ranked.columns))
    raw_fret_columns = [i for i in df_ranked.columns if type(i) == int]
    # print(raw_fret_columns)
    df_csv['ICRP Trajectory/ (FRET Ratio, [a.u.]) - processed for slope'] = np.nan
    for col in raw_fret_columns[:-1]:
        try:
            df_csv[f'FRET Frame {col}'] = df_ranked[f'slope_{col}']
        except KeyError:
            print(f'Cutoff time inferior to {col*3} min.')
    df_csv_to_export = df_csv[(df_csv['Predicted Phenotype'] != 'U') & (df_csv['Predicted Phenotype'] != 'D')]
    capsule_number_list = '"'
    for letter in ['A','B','C','D','E','F','G','H']:
        for i in range(1,13):
            capsule_number_list += letter+str(i)+','
    capsule_number_list = capsule_number_list[:-1]+'"'

    create_xlsl_from_df_with_drop_down_lists(df_to_export = df_csv_to_export, 
                                             output_file=os.path.join(
                                                 output_path,
                                                 date+'_'+time_of_treatment+"_microdissection_cell_selection.xlsx"),
                                             sheet_name = date+'_'+time_of_treatment, \
                                                 dict_columns_with_drop_down_lists =\
                                                     {'Overall experiment quality (good, ok)':'"poor,fair,perfect"'})
    
    # print(os.path.join(
    #     output_path,
    #     date+'_'+time_of_treatment+"_microdissection_cell_selection_test.xlsx"))
    
    # df_csv_to_export.to_excel(
    #     os.path.join(
    #         output_path,
    #         date+'_'+time_of_treatment+ "_microdissection_cell_selection.xlsx"))

    # Create first page of html report 
    fig_first_page = create_first_page_html_report(
        df_ranked,
        df_zen_points_in_container,
        df_zen_coordinates_post_flip_in_container,
        config_features,
        dim, symmetry_axis_in_container, pdf_version=False)
    
    fig_first_page_pdf = create_first_page_html_report(
        df_ranked,
        df_zen_points_in_container,
        df_zen_coordinates_post_flip_in_container,
        config_features,
        dim, symmetry_axis_in_container, pdf_version=True)
    
    current_date_time = datetime.now()

    # Get the day, month, and year
    day = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")
    signature_dict = get_report_signature()
    dataframe_html = """</table><br>""" 
    dataframe_html +=  signature_dict['report_signature_first_line']
    dataframe_html += signature_dict['report_signature_second_line']
    dataframe_html += f""", report generated the {day} {month} {year}"""
    # dataframe_html = f"""</table><br>J&eacute;r&eacute;mie Roux team, &eacute;quipe G&eacute;nome non-codant & Pathologies pulmonaires,"""
    # dataframe_html += f""" IPMC (CNRS), Sophia-Antipolis, report generated the {day} {month} {year}"""
   

    # save_fig_as_html_and_open_it(fig=fig_first_page,
    # pathway_html_file= output_path + "fig_first_page.html")
    name_first_page = df_xl_metadata['Date'].iloc[0] + \
        '_LCMM_' + df_xl_metadata['Cell Line'].iloc[0]

    dict_figs_html = {
        name_first_page: fig_first_page.to_html(
            full_html=False,
            include_plotlyjs='cdn')+dataframe_html}
    
   
    # fig_first_page_pdf.update_layout(height = A4[1], width = 512*2)
    dict_fig_pdf = {name_first_page: fig_first_page_pdf}

    positions = list(df_csv_to_export['Position'].drop_duplicates())
    for pos in positions:
        fig_position = create_position_page(pos,
                                            dict_all_positions,
                                            df_ranked,
                                            config_features,
                                            pdf_version = False)
        dict_figs_html['Position_' +
                        pos] = fig_position.to_html(full_html=False, include_plotlyjs='cdn')
        
        fig_position_for_pdf = create_position_page(pos,
                                            dict_all_positions,
                                            df_ranked,
                                            config_features,
                                            pdf_version = True)
        dict_fig_pdf['Position_' + pos] = fig_position_for_pdf 
    # print(dict_figs)
    
   
   
    # Filter out 'Discarded' cells first
    df_pkl = copy.deepcopy(df_ranked)
    df_pkl['Date'] = date
    df_pkl['Folder'] = df_pkl_info['Folder'].drop_duplicates()[0]
    df_pkl['Ranking Feature'] = config_features.get(
        'RankingParameters', 'ranking_feature')
    df_pkl['Cutoff Time']  = float(
        config_features.get(
            'TimeInMinutes',
            'time_limit_cutoff'))

    # print(list(df_pkl_info.columns))
    
    df_pkl['Scientist']= df_pkl_info['Scientist'].drop_duplicates()[0]
    df_pkl['Hypothesis']= df_pkl_info['Hypothesis'].drop_duplicates()[0]
    df_pkl['Time of Treatment']= df_pkl_info['Time of Treatment'].drop_duplicates()[0]
    df_pkl[ 'Time of Acquisition']= df_pkl_info['Time of Acquisition'].drop_duplicates()[0]
    df_pkl['Assay']= df_pkl_info['Assay'].drop_duplicates()[0]
    df_pkl['Treatment2'] = np.nan
    df_pkl['Cell Line'] = df_pkl_info['Cell Line'].drop_duplicates()[0]
    df_pkl['Clone'] = df_pkl_info['Clone'].drop_duplicates()[0]
    df_pkl['Event Filter'] = df_pkl_info['Cell Event Filter'].drop_duplicates()[0]
    df_pkl['Cell Event Filter'] = df_pkl_info['Cell Event Filter'].drop_duplicates()[0]
    df_pkl['Treatment']= df_pkl_info['Treatment'].drop_duplicates()[0]
    df_pkl['Dose']= df_pkl_info['Dose'].drop_duplicates()[0]
    df_pkl['Dose2']= np.nan
    df_pkl['Unit']= df_pkl_info['Unit'].drop_duplicates()[0]
    df_pkl['Unit2']= np.nan
    # df_pkl['Event filter'] = df_pkl_info['Cell Event Filter'].drop_duplicates()[0]
  
   
    
    
    df_filtered = df_pkl[df_pkl['phenotype'] != 'Discarded']

    # Aggregate to get count of cells per well
    cells_per_well = df_filtered.groupby('Position').size().reset_index(name='# of cells')

    # Create a dataframe with unique wells
    filenames_df = df_pkl.drop_duplicates('Position').copy()

    # Merge the count back to filenames_df based on 'Well'
    filenames_df = filenames_df.merge(cells_per_well, on='Position', how='left')
    
    
    generate_html_from_microdissection_plot(
        fig_dict=dict_figs_html,
        title_html=name_first_page +
        '_LCM2uDIS_report',
        output_file=os.path.join(
            output_path,
            date+'_'+time_of_treatment+'_'+ 'microdissection_plot.html'),
        wells_df = filenames_df,
        print_track_lost=dict_figure['print_track_lost'],
        time_step = dict_figure['time_step'],
        time_limit_minutes_phenotyping = dict_figure['time_phenotyping_in_min'],
        cutoff_time = dict_figure['cutoff_time'],
        minimization_time = dict_figure['minimization_time'])
    
    generate_pdf_from_microdissection_plot(
        dict_fig_pdf,
        output_file=os.path.join(
            output_path,
            date+'_'+time_of_treatment+'_'+ 'microdissection_plot.pdf'),
        title_pdf=name_first_page +
        'microdissection_plot.pdf',
        df = filenames_df, time_step = dict_figure['time_step'],
        time_limit_minutes_phenotyping = dict_figure['time_phenotyping_in_min'],
        cutoff_time = dict_figure['cutoff_time'],
        print_track_lost=dict_figure['print_track_lost'],
        minimization_time=dict_figure['minimization_time'])

    return os.path.join(
        output_path,
        date+'_'+time_of_treatment+'_'+ 'microdissection_plot.html')


    
def generate_pdf_from_microdissection_plot(
        dict_fig_pdf, output_file, title_pdf,
        df, time_step, time_limit_minutes_phenotyping,
                              cutoff_time,  print_track_lost, minimization_time):
    """
        Generates a PDF report containing interactive plots and experiment details.

        This function creates a PDF document with the following components:
        1. A title page with the formatted date and experiment information.
        2. A summary table with details about the experiment, including treatments and phenotyping parameters.
        3. Plot images from the `dict_fig_pdf` dictionary, each on a separate page.

        Args:
            dict_fig_pdf (dict): Dictionary where keys are plot names and values are Plotly figures. Each figure will be converted to an image and added to the PDF.
            output_file (str): Path to the output PDF file to be created.
            title_pdf (str): Title to be used in the PDF document.
            df (pd.DataFrame): DataFrame containing information about wells, cells, and experimental conditions, used to generate the summary table and experiment details.
            time_step (float): Time step in minutes used in the experiment, included in the PDF report.
            time_limit_minutes_phenotyping (float): Time limit for phenotyping in minutes, included in the PDF report.
            cutoff_time (float): Cutoff time in minutes used for filtering or selection criteria in the experiment.

        Returns:
            None
        """

    # Create a ReportLab PDF document
    c = canvas.Canvas(output_file, pagesize=A4)
    # print(df.columns)
 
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
        c.drawCentredString(300, 750, f"LCMM report - {formatted_date}")
    else:
        # Handle case where date_object is not set
        formatted_date = "Unknown Date"
        c.setFont('Helvetica-Bold', 12)
        c.drawCentredString(300, 750, f"LCMM report - {formatted_date}")

    # Set font to Arial Bold
    c.setFont("Helvetica", 10)

    hours_phenotyping = int(time_limit_minutes_phenotyping/60)
    mins_phenotyping = time_limit_minutes_phenotyping - hours_phenotyping*60
    phenotyping_time = str(hours_phenotyping) + "h "
    if mins_phenotyping > 0:
        phenotyping_time += str(mins_phenotyping) + "m"

    # Draw the table rows
    if 'Cell Type' in df.columns:
        cell_line_column_name = 'Cell Type'
    else:
        cell_line_column_name = 'Cell Line'
        
    if mins_phenotyping > 0:
        phenotyping_time += str(mins_phenotyping) + "m"
    if "Feature" in df.columns:
        feature = df['Feature'].drop_duplicates()[0]
    else:
        feature = "avg(CFP⊖bckgnd÷YFP⊖bckgnd)"
    # Get Info
    
    
    dict_info = {
        'Date': formatted_date,
        'Folder': df['Folder'].drop_duplicates()[0],
        'Scientist': df['Scientist'].drop_duplicates()[0],
        'Hypothesis': df['Hypothesis'].drop_duplicates()[0],
        'Time of treatment': df['Time of Treatment'].drop_duplicates()[0],
        'Time of acquisition': df['Time of Acquisition'].drop_duplicates()[0],
        cell_line_column_name: df[cell_line_column_name].drop_duplicates()[0],
        "Clone":df['Clone'].drop_duplicates()[0],
        "Drug":  str(df['Dose'].drop_duplicates()[0])+''+str(df['Unit'].drop_duplicates()[0])+' of '+str(df['Treatment'].drop_duplicates()[0]),
        "Event filter": df['Cell Event Filter'].drop_duplicates()[0],
        'Cutoff Time for feature computation': str(cutoff_time)+' min',
         'Time for min(FRET)' :  str(minimization_time)+' min',
        'Ranking Feature':df['Ranking Feature'].drop_duplicates()[0],
        'Assay': df['Assay'].drop_duplicates()[0],
        "Time step": str(time_step)+"m",
        "Treat lost as sensitive": print_track_lost,
        "Feature for trajectories": feature,
        "Phenotyping time": phenotyping_time,
        "Cell-events-pipeline version": "2024.6",
        "Trajectory analysis version": analyze_trajectories.__version__,
        "PDF plot version": __version__}
    #Counts cells
    
    wells_df = df.drop_duplicates('Position').copy()
    # 'Cell Event Filter': df['Cell Event Filter'].drop_duplicates()[0],
    nb_cell_total = df[df['phenotype']!='Discarded'].shape[0]
    for ind,well in zip(list(wells_df.index),wells_df['Position']):
        df_without_discarded = df[df['phenotype']!='Discarded']
        nb_cell_in_the_well = df_without_discarded[df_without_discarded['Position'] == well].shape[0]
        wells_df.loc[ind,"# of cells"] =  nb_cell_in_the_well

    # Print information from the DataFrame in the first page
    y_position = 700
    for k, v in dict_info.items():
        info_string = f"{k}: {str(v)}"
        c.drawString(50, y_position, info_string)
        y_position -= 20

    

     # Define the table parameters
     
  


    # Footnote
    c.setFont("Helvetica", 8) 
    # Get the current date and time
    current_date_time = datetime.now()

    # Get the day, month, and year
    day = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")
    
    signature_dict = get_report_signature()
    
    c.drawString(10, A4[1] - A4[1]*0.99, f"{signature_dict['report_signature_first_line']}, {signature_dict['report_signature_second_line']}, report generated the {day} {month} {year}")
   
    
    # Add an empty page before adding the text
    c.showPage()
    c.setFont('Helvetica-Bold', 12)
    c.drawCentredString(300, 750, f"Summary cell distribution")
    # Set font to Arial Bold

    
    if df['Treatment2'].isna().all():
        headers = ["Position",  "Cell line", "Clone", "# of cells", "Treatment"]
        colnames = ['Position', cell_line_column_name, 'Clone', "# of cells", 'Treatment']
     
    else:
        headers = ["Position",  "Cell line", "Clone", "# of cells", "Treatment 1", "Treatment 2"]
        colnames = ['Position', cell_line_column_name, 'Clone', "# of cells", 'Treatment', 'Treatment2']
    nb_cell_total = sum(df["# of cells"])
  
    # Function to split the header text into multiple lines
    def split_header_text(text, max_width):
            words = text.split(' ')
            lines = []
            current_line = words[0]
            for word in words[1:]:
                if c.stringWidth(current_line + ' ' + word, "Helvetica", 9) < max_width:
                    current_line += ' ' + word
                else:
                    lines.append(current_line)
                    current_line = word
            lines.append(current_line)
            return lines
        
    
    df_extract = df[colnames]
    df_extract.loc[:,'# of cells']  = [str(cells)+f'/{nb_cell_total}' for cells in df_extract['# of cells']]
    
    df_extract.loc[:,'Treatment']  = [f"{drug1} {drug1_dose} {unit1}" for drug1, drug1_dose, unit1 in zip(df['Treatment'],df['Dose'],df['Unit'])]
    nb_pages_needed = 1 + df_extract.shape[0]//34
    
    num_rows, num_cols = 34,df_extract.shape[1]
    
    # Define table settings
    table_padding = 10
    col_width = (A4[0] - 2 * table_padding) / (num_cols+1)
    row_height = 20
    for i in range(nb_pages_needed):  
        # Draw headers with multi-line support
        # Set font and font size
        c.setFont("Helvetica-Bold", 9)
        for col in range(num_cols):
            header_lines = split_header_text(df_extract.columns[col], col_width)
            for line_num, line in enumerate(header_lines):
                c.drawString(table_padding + col * col_width+col_width/2, A4[1]-90 - table_padding - row_height - (line_num * row_height / 2), line)
        c.setFont("Helvetica", 10)
        # Draw data rows
        for row in range(num_rows):
            # print(row + i*30)
            if row + i*30< df_extract.shape[0]:
                for col in range(num_cols):
                    c.drawString(table_padding + col * col_width+col_width/2, A4[1]-90 - table_padding - ((row + 1) * row_height) - row_height, str(df_extract.iloc[row+i*30, col]))
                
        c.setFont("Helvetica", 8)
        signature_dict = get_report_signature()
        
        c.drawString(10, A4[1] - A4[1]*0.99, f"{signature_dict['report_signature_first_line']}, {signature_dict['report_signature_second_line']}, report generated the {day} {month} {year}")
       
        # c.drawString(10, A4[1] - A4[1]*0.99, f'Jérémie Roux team, équipe Génome non-codant & Pathologies pulmonaires, IPMC (CNRS), Sophia-Antipolis, report generated the {day} {month} {year}')
        c.showPage()  # Finalize the second page
    



    # Loop through each Plotly figure and add it to the PDF
    for name_fig, fig in dict_fig_pdf.items():
        a4_width_px = 2480
        a4_height_px = 3508
        # Convert Plotly figure to PNG image
        img_data = fig.to_image(format="jpeg",width=a4_width_px, height=a4_height_px, scale=1)

        # Save PNG image to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpeg') as tmp_file:
            tmp_file.write(img_data)

        # Get the file path of the temporary image file
        img_path = tmp_file.name

        # Draw the image onto the PDF canvas
        c.drawImage(img_path, 0, 0, width=A4[0], height=A4[1])
        c.showPage()  # Add a new page for the next figure

        # Delete the temporary image file
        os.remove(img_path)

    # Save the PDF document
    c.save()






def generate_html_from_microdissection_plot(fig_dict, 
                                            output_file,
                                            title_html,
                                            wells_df,
                                            time_limit_minutes_phenotyping,
                                            cutoff_time,
                                            time_step,
                                            print_track_lost,
                                            minimization_time):
    """
    Generates an HTML file containing interactive tabs with microdissection plots and experiment information.

    This function creates an HTML report with tabs for different plots and experiment details. Each tab contains a plot from the `fig_dict` dictionary, and there is a summary of experiment information and cell data presented in tabular format.

    Args:
        fig_dict (dict): Dictionary where keys are tab names and values are HTML representations of plots.
        output_file (str): Path to the output HTML file to be created.
        title_html (str): Title to be used in the HTML document.
        wells_df (pd.DataFrame): DataFrame containing information about wells and cells, used for generating experiment details and cell tables.
        time_limit_minutes_phenotyping (float): Time limit in minutes for phenotyping.
        cutoff_time (float): Cutoff time in minutes for cell selection.
        time_step (float): Time step in minutes used in the experiment.
        print_track_lost (bool): Flag indicating whether to print lost tracks as sensitive.

    Returns:
        None
    """
    # HTML template with tabs
    html_template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>""" + title_html + """</title>
        <style>
            .tab {{
                overflow: hidden;
                border: 1px solid #ccc;
                background-color: #f1f1f1;
            }}
            .tab button {{
                background-color: inherit;
                float: left;
                border: none;
                outline: none;
                cursor: pointer;
                padding: 14px 16px;
                transition: 0.3s;
            }}
            .tab button:hover {{
                background-color: #ddd;
            }}
            .tab button.active {{
                background-color: #ccc;
            }}
            .tabcontent {{
                display: none;
                padding: 6px 12px;
                border-top: none;
            }}
        </style>
    </head>
    <body>

    <div class="tab">
        {tabs}
    </div>

    {tab_contents}

    <script>
        function openTab(evt, tabName) {{
            var i, tabcontent, tablinks;
            tabcontent = document.getElementsByClassName("tabcontent");
            for (i = 0; i < tabcontent.length; i++) {{
                tabcontent[i].style.display = "none";
            }}
            tablinks = document.getElementsByClassName("tablinks");
            for (i = 0; i < tablinks.length; i++) {{
                tablinks[i].className = tablinks[i].className.replace(" active", "");
            }}
            document.getElementById(tabName).style.display = "block";
            evt.currentTarget.className += " active";
        }}

        document.getElementById("defaultOpen").click();
    </script>

    </body>
    </html>
    """
   
    time_phenotyping_in_min = time_limit_minutes_phenotyping
    wells_df = wells_df.drop_duplicates('Position').copy()
    
    formats = ["%Y-%m-%d", "%Y%m%d", "%Y/%m/%d"]
    date_object = None
    for fmt in formats:
        try:
            if type(wells_df['Date'].drop_duplicates()[0]) != str:
                dte = str(wells_df['Date'].drop_duplicates()[0])
            else:
                dte = wells_df['Date'].drop_duplicates()[0]
            date_object = datetime.strptime(dte, fmt)
            break  # If successful, exit the loop
        except ValueError:
            pass

    # Check if date_object is set
    if date_object:
        # Use strftime to format the date with full letters for day, month, and year
        formatted_date = date_object.strftime("%d %B %Y")
    else:
        # Handle case where date_object is not set
        formatted_date = "Unknown Date"
    hours_phenotyping = int(time_phenotyping_in_min / 60)
    mins_phenotyping = time_phenotyping_in_min - hours_phenotyping * 60
    phenotyping_time = str(hours_phenotyping) + "h "
    if mins_phenotyping > 0:
        phenotyping_time += str(mins_phenotyping) + "m"
    if "Feature" in wells_df.columns:
        feature = wells_df['Feature'].drop_duplicates()[0]
    else:
        feature = "avg(CFP⊖bckgnd÷YFP⊖bckgnd)"

    # Draw the table rows
    if 'Cell Type' in wells_df.columns:
        cell_line_column_name = 'Cell Type'
    else:
        cell_line_column_name = 'Cell Line'
        
    # Get Info
    dict_info = {
        'Date': formatted_date,
        'Folder': wells_df['Folder'].drop_duplicates()[0],
        'Scientist': wells_df['Scientist'].drop_duplicates()[0],
        'Hypothesis': wells_df['Hypothesis'].drop_duplicates()[0],
        'Time of treatment': wells_df['Time of Treatment'].drop_duplicates()[0],
        'Time of acquisition': wells_df['Time of Acquisition'].drop_duplicates()[0],
        cell_line_column_name: wells_df[cell_line_column_name].drop_duplicates()[0],
        "Clone":wells_df['Clone'].drop_duplicates()[0],
        "Drug":  str(wells_df['Dose'].drop_duplicates()[0])+''+str(wells_df['Unit'].drop_duplicates()[0])+' of '+str(wells_df['Treatment'].drop_duplicates()[0]),
        "Event filter": wells_df['Cell Event Filter'].drop_duplicates()[0],
        'Cutoff Time for feature computation': str(cutoff_time)+' min',
        'Time for min(FRET)' :  str(minimization_time)+' min',
        "Ranking feature": wells_df['Ranking Feature'].drop_duplicates()[0],
        'Assay': wells_df['Assay'].drop_duplicates()[0],
        "Time step": str(time_step) + "m",
        "Phenotyping time": phenotyping_time,
        "Treat lost as sensitive": print_track_lost,
        "Feature for trajectories": feature,
        "Cell-events-pipeline version": "2024.6",
        "Trajectory analysis version": analyze_trajectories.__version__}

    dataframe_html = f"""
        <div>
            <h3>Experiment Information</h3>
            <table>
            """
    for k, v in dict_info.items():
        dataframe_html += f"""<tr><td><b>{k}</b></td><td>{v}</td></tr>"""
    dataframe_html += f"""</table><br><br>"""
    # Draw the table rows
    if 'Cell Type' in wells_df.columns:
        cell_line_column_name = 'Cell Type'
    else:
        cell_line_column_name = 'Cell Line'

    
# Draw the table headers
    if wells_df['Treatment2'].isna().all():
        headers = ["Position",  "Cell line", "Clone", "# of cells", "Drug 1", "Event filter"]
        colnames = ['Position', cell_line_column_name, 'Clone', "# of cells", 'Treatment',
                    'Cell Event Filter']
    else:
        headers = ["Position",  "Cell line", "Clone", "# of cells", "Drug 1", "Drug 2", "Event filter"]
        colnames = ['Position', cell_line_column_name, 'Clone', "# of cells", 'Treatment', 'Treatment2',
                    'Cell Event Filter']
    nb_cell_total = sum(wells_df["# of cells"])

    # Write per cell table
    dataframe_html += f"""<table><tr>"""
    for i, header in enumerate(headers):
        dataframe_html += f"""<th>{header}</th>"""
    dataframe_html += f"""</tr>"""
    for row, w in enumerate(wells_df.sort_values(by='Position').index):
        dataframe_html += f"""<tr>"""
        for col, value in enumerate(colnames):
            if value == "Treatment":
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
                info_to_plot = str(wells_df[value][w])
            dataframe_html += f"""<td>{info_to_plot}</td>"""
        dataframe_html += f"""</tr>"""

    current_date_time = datetime.now()

    # Get the day, month, and year
    day = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")
    
    signature_dict = get_report_signature()
    dataframe_html +=  signature_dict['report_signature_first_line']
    dataframe_html += signature_dict['report_signature_second_line']
    dataframe_html += f""", report generated the {day} {month} {year}"""
    # dataframe_html += f"""</table><br>J&eacute;r&eacute;mie Roux team, &eacute;quipe G&eacute;nome non-codant & Pathologies pulmonaires,"""
    # dataframe_html += f""" IPMC (CNRS), Sophia-Antipolis, report generated the {day} {month} {year}"""
    
    # Generate HTML for tabs and tab contents
    tabs_html = '<button class="tablinks" onclick="openTab(event, \'tabInfo\')" id="defaultOpen"><b>Experiment Info</b></button>\n'
    tab_contents_html =  f'<div id="tabInfo" class="tabcontent">{dataframe_html}</div>\n'
    
    tab_contents_html =""
    tabs_html = ""
    
   
    
    
    
    for i, (tab_name, fig) in enumerate(fig_dict.items()):
       
        if i ==0:
            
            # Create the tab button
            tabs_html += f'<button class="tablinks" onclick="openTab(event, \'{tab_name}\')" id="defaultOpen"><b>{tab_name}<b></button>\n'
    
            # Create the tab content
            tab_contents_html += f'<div id="{tab_name}" class="tabcontent">\n{fig}\n</div>\n'
        else:
            # Create the tab button
            tabs_html += f'<button class="tablinks" onclick="openTab(event, \'{tab_name}\')"><b>{tab_name}<b></button>\n'

            # Create the tab content
            tab_contents_html += f'<div id="{tab_name}" class="tabcontent">\n{fig}\n</div>\n'
        
    tabs_html += '<button class="tablinks" onclick="openTab(event, \'tabInfo\')"><b>Experiment Info</b></button>\n'

    tab_contents_html +=  f'<div id="tabInfo" class="tabcontent">\n{dataframe_html}\n</div>\n'
    
  

    # Combine the template with the generated HTML
    html_output = html_template.format(
        tabs=tabs_html, tab_contents=tab_contents_html)

    # Save to an HTML file
    with open(output_file, 'w', encoding="utf-8") as file:
        file.write(html_output)

        print(f"HTML file '{output_file}' has been created.")

def parse_arguments_microdissection_plot():
    """
    Parses command line arguments for a script that creates interactive plots from czi, json and tiff and saves to an HTML file.

    This function sets up command line argument parsing and associates the expected arguments with their corresponding
    actions in the script. It uses Python's argparse library to define expected arguments, set defaults, and handle
    user input from the command line.

    The function assumes a default configuration file named 'config_plot.ini' located in the same directory as the script.
    Users can provide a custom configuration file if desired.

    Arguments:
    - path_to_xlsx (str): Mandatory argument specifying the path to the Excel file containing path data.
    - --config_path (str): Optional argument specifying the path to the configuration file; defaults to 'config_plot.ini'
      in the script's directory.

    Returns:
    - Namespace: A Namespace object containing the arguments and their values as parsed from the command line.

    Example usage:
    python3.10 microdissection_plot.py path_to_data.xlsx --config_path custom_config.ini
    """
    script_dir = Path(__file__).parent.resolve()
    parser = argparse.ArgumentParser(
        description='Create interactive plots from czi, tiff & json for cell selection during microdissection and '
                    'save to html file')
    parser.add_argument('path_to_metadata', help='Path to metadata xlsx file')
    parser.add_argument(
        'config_path',
        help='Configuration file')

    return parser.parse_args()





    
if __name__ == "__main__":


    args = parse_arguments_microdissection_plot()
    microdissection_plot(
        path_to_metadata=args.path_to_metadata,
        config_path=args.config_path,
        troubleshooting_mode= False)
    