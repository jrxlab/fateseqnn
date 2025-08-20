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
import shutil
import os
import configparser
import argparse
from pathlib import Path
import subprocess

def get_analyzed_LCM_folder_and_final_time_frame():
    home_dir = os.environ.get('HOME', "~")
    # Get config gui file
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    
    config_glow.read(os.path.join(current_folder, config_glow_file))
    config_glow.read(config_glow_file)
    analyzed_LCM_folder = config_glow.get('Paths','path_to_analyzed_LCM_folder')
    final_time_frame = config_glow.getint('PhenotypePrediction','final_time_frame')
  
 
    return analyzed_LCM_folder,final_time_frame

def find_folders_starting_with(starting_folder_name, search_root='.'):
    matching_folders = []
    for folder in os.listdir(search_root):
            if folder.startswith(starting_folder_name) and 'P19' not in folder:# pbm in our database only
                matching_folders.append(folder)
    return matching_folders




def generate_slurm_script( result_path, lcm_folder_path):
       
        # Define job_name from sequence
        job_name = os.path.basename(os.path.normpath(lcm_folder_path))  # remove .czi extension


        log_path = os.path.join(result_path, 'log')
        scripts_path = os.path.join(result_path, 'scripts')

        config_glow_file = "config_glow.ini"
        current_folder = os.getcwd()
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        # print(config_file)
        config_glow.read(config_glow_file)
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        fateseq_path = config_glow.get('Paths','path_to_fateseq_code')

        # fateseq_venv_subpath = ['Workspace', '01-Software', 'fateseq', 'fateseq_venv', 'bin', 'activate']

        # pipeline_subpath = [
        #     'Workspace', '01-Software', 'fateseq',
        #     'cell_events_pipeline', 'run_pipeline.py'
        # ]
        # home_dir = os.environ['HOME']
        # pipeline_path = os.path.join(home_dir, *pipeline_subpath)
        # fateseq_venv_path = os.path.join(home_dir, *fateseq_venv_subpath)

        fateseq_venv_subpath = [ fateseq_path , 'fateseq_venv', 'bin', 'activate']

        pipeline_subpath = [ fateseq_path ,
            'ScPARK','post_raw_data_processing','data_aggregation','json_features_to_npz.py',
        ]
        pipeline_path = os.path.join( *pipeline_subpath)
        fateseq_venv_path = os.path.join( *fateseq_venv_subpath)


        # Base command
        command = (f"python {pipeline_path} "
                   f"{lcm_folder_path}")

       



        # Create SLURM script content
        slurm_script = f"""#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --output={log_path}/{job_name}-%j.out
#SBATCH --error={log_path}/{job_name}-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=25G
#SBATCH --partition=main

export CUDA_VISIBLE_DEVICES=""
source {fateseq_venv_path}
{command}
"""

        # Write content to the temporary SLURM script
        temp_slurm_script = os.path.join(scripts_path, job_name)
        with open(temp_slurm_script, 'w') as f:
            f.write(slurm_script)

        return temp_slurm_script
 
def submit_jobs_from_excel(path_to_excel, result_path, cell_lines):
        if not os.path.exists(result_path):
            os.makedirs(result_path)
    
        log_path = os.path.join(result_path, 'log')
        scripts_path = os.path.join(result_path, 'scripts')

        # Create log directory if it doesn't exist
        if not os.path.exists(log_path):
            os.makedirs(log_path)
        if not os.path.exists(scripts_path):
            os.makedirs(scripts_path)

        
        success_count = 0
        job_ids = []  # List to hold all the job IDs

        # read excell
        datasets_df = pd.read_excel(excel_path) 
        df_result = pd.DataFrame(columns = ['LCM','Success'], index = datasets_df.index)

        
        analyzed_LCM_folder, final_time_frame = get_analyzed_LCM_folder_and_final_time_frame()
        
        # for each date 
        # generate excel with list of folders
        for i_r, row in datasets_df.iterrows():
            # for each date, 
            date = row['Date']
            year = date[:4]
            year_folder = os.path.join(analyzed_LCM_folder,year)
            if os.path.isdir(year_folder):
            
                # serach corresponding folder in database
                starting_folder_name = date.replace('-','')+'_LCM_'
                list_of_corresponding_folders = find_folders_starting_with(starting_folder_name,
                                                                           search_root=year_folder)
                
                if list_of_corresponding_folders:
                    for exp_folder in list_of_corresponding_folders:
                        print('Exp name:', exp_folder)
                        print("Part of selected cell lines :",any(cell_line in exp_folder for cell_line in args.cell_lines))
                        if any(cell_line.lower() in exp_folder.lower() for cell_line in args.cell_lines):
                            lcm_folder_path = os.path.join( year_folder ,exp_folder)
                            print('LCM folder: ',lcm_folder_path)
                            npz = os.path.join(lcm_folder_path,f'dataset_{final_time_frame}.npz')
                            pkl = os.path.join(lcm_folder_path,f'dataset_fret_{final_time_frame}.pkl')
                            # If the file already exists, no need to recompute
                            if os.path.isfile(npz) and os.path.isfile (pkl): #and 'DLD' not in lcm_folder_path:
                                print(f'dataset_{final_time_frame}.npz and dataset_fret_{final_time_frame}.pkl already exist for {exp_folder}')
                                result = None
                            else:
                                # create the script, writing it to a file at script_path and saving the result folder
                                script_path = generate_slurm_script(result_path, lcm_folder_path)
                    
                                # Submit the SLURM script and capture the output
                                result = subprocess.run(f"sbatch {script_path}", shell=True, capture_output=True, text=True)
                                if result.returncode == 0:  # If sbatch was successful
                                    success_count += 1
                                    # Extract job ID from the sbatch output
                                    job_id = result.stdout.strip().split()[-1]
                                    job_ids.append(job_id)
                                    df_result.loc[i_r,'LCM'] = exp_folder
                                    df_result.loc[i_r,'Success'] = True
                                else:
                                     df_result.loc[i_r,'LCM'] = exp_folder
                                     df_result.loc[i_r,'Success'] = False

        df_result.to_excel(os.path.join(result_path, 'success_create_npz_training.xlsx'))
        return result,df_result
        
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
                        default = '/mnt/nas/02_Analyzed_data/Training_NN/Training_NN_MP_082025/filter_criteria_HeLa_PANC_DLD_SW_HPAF.xlsx')
    parser.add_argument('--cell_lines', help='List of cell lines to keep',
                        default = ['PANC','Hela','SW837','DLD','HPAFII']) #['PANC','Hela','SW837','DLD','HPAFII']
    

    return parser.parse_args()      
if __name__ == "__main__":


    args = parse_arguments()
    
    excel_path = args.path_to_excel
    
    
    
    # create folder to save augmented dataset
    parent_dir = os.path.dirname(excel_path)   
    
    result_path = os.path.join(parent_dir,'PP_NN_original_dataset')
    
    submit_jobs_from_excel(path_to_excel = excel_path, result_path = result_path, cell_lines = args.cell_lines )

  
    

    
        