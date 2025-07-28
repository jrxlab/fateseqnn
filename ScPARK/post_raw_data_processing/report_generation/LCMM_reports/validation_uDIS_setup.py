#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jun 11 09:34:55 2025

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
import configparser
import argparse
from pathlib import Path
from datetime import datetime


import interactive_LCM2uDIS_outputs as microdissection_plot 

# =============================================================================
# FUNCTIONS
# =============================================================================


def parse_arguments_validation_microdissection_setup():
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
    parser.add_argument('path_to_czexp', help='Path to metadata xlsx file')
    

    return parser.parse_args()





    
if __name__ == "__main__":


    args = parse_arguments_validation_microdissection_setup()
    
    path_to_czexp = args.path_to_czexp
    
    
    # Get Zen positions
    dict_Zen_positions_coordinates =  microdissection_plot.open_czexp_and_get_reference_points(path_to_czexp)
    
    df_Zen_positions_coordinates = pd.DataFrame(dict_Zen_positions_coordinates)
    df_Zen_positions_coordinates.set_index('Point_name', inplace=True)
    
    # Get frames dimensions
    config_file = "ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_uDIS_plot.ini"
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

    
    
    dim = microdissection_plot.get_frame_and_carrier_dimensions(config_features)
    
    
    # Compute symetry axis for flip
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
    df_zen_coordinates_post_flip = microdissection_plot.flip(df_Zen_positions_coordinates, symmetry_axis_x)
    
 
    # Turn coordinates in Palm .txt format
    df_palm_coordinates_post_flip = -df_zen_coordinates_post_flip
    
    


    # Save coordinates in .txt for Palm in same directory than czexp
    folder = Path(path_to_czexp).parent
    
    now = datetime.now()
    custom_format = now.strftime("%Y%m%d_%H%M%S")
 
    
    output_path_unique_id = os.path.join(folder, f'test_PALM_output_{custom_format}.txt')
    
    print(f'{output_path_unique_id} test_PALM_output.txt has been created')
    microdissection_plot.create_palm_txt_file(
        df_palm_coordinates_post_flip,
        output_path_unique_id)
    
    
