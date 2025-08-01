#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 31 15:44:53 2025

@author: mpere
"""

import pandas as pd
# from plotly.subplots import make_subplots
import os
import numpy as np
import copy
import configparser
import argparse
from pathlib import Path
def parse_arguments():
    """
    Parses command line arguments for a script that creates interactive plots from czi, json and tiff and saves to an HTML file.

    This function sets up command line argument parsing and associates the expected arguments with their corresponding
    actions in the script. It uses Python's argparse library to define expected arguments, set defaults, and handle
    user input from the command line.

    The function assumes a default configuration file named 'config_plot.ini' located in the same directory as the script.
    Users can provide a custom configuration file if desired.

    Arguments:
    - path_to_czexp (str): Mandatory argument specifying the path to the Excel file containing path data.


    Returns:
    - Namespace: A Namespace object containing the arguments and their values as parsed from the command line.

    Example usage:
    python3.10 microdissection_plot.py path_to_data.xlsx --config_path custom_config.ini
    """
    script_dir = Path(__file__).parent.resolve()
    parser = argparse.ArgumentParser(
        description='Create data augmnetation folder')
    parser.add_argument('--path_to_excel', help='Path to xlsx file containing all dates to use for NN training',
                        default = '/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/Database/training_phenotype_prediction_NN/filter_criteria_HeLa_PANC_DLD_SW_HPAF.xlsx')
    

    return parser.parse_args()





    
if __name__ == "__main__":


    args = parse_arguments()
    
    excel_path = args.path_to_excel
    
    # read excell
    datasets_df = pd.read(excel_path) 
    
    # for each date read metadata.xlsx
    
    # remove row from not control wells
    
    # save the new metadata in data_augmentation folder + config.ini modified first frame and last frame
    
    # launch cell-event-pipeline between 0 and 50 min (_50min), 50 min and 100 min (100min), 100 and 150, 150 and 200, 200 and 250, 250 and 300
    