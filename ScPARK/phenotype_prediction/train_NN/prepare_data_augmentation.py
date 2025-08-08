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
import numpy as np
def get_analyzed_LCM_folder_and_last_frame_phenotyping():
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
    last_frame_phenotyping = config_glow.getint('PhenotypePrediction','final_time_frame')
    default_raw_data_folder = config_glow.get('Paths','default_raw_data_folder')
    return analyzed_LCM_folder, last_frame_phenotyping, default_raw_data_folder

def find_folders_starting_with(starting_folder_name, search_root='.'):
    matching_folders = []
    for folder in os.listdir(search_root):
            if folder.startswith(starting_folder_name):
                matching_folders.append(folder)
    return matching_folders

def find_unique_microdissection_file(folder_path):
    matches = [
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.endswith('microdissection_cell_selection.xlsx')
    ]

    if len(matches) == 0:
        print("No matching .xlsx file found.")
        return []
        
    elif len(matches) > 1:
        print("Multiple matching .xlsx files found, first one returned.")
        return pd.read_excel(matches[0], header = 0)
    else:
        return pd.read_excel(matches[0], header = 0)


        




def copy_config_ini(config_file_path_src, config_file_path_dst, first_frame, 
                    last_frame):

    # Step 1: Copy the config.ini file
    shutil.copy(config_file_path_src, config_file_path_dst)
    
    # Step 2: Modify values in [Sequence]
    config = configparser.ConfigParser()
    config.read(config_file_path_dst)
    
    if 'Sequence' not in config:
        config['Sequence'] = {}
    
    config['Sequence']['first_frame'] = first_frame
    config['Sequence']['last_frame'] = last_frame
    
    
    config['Pipeline']['result_folder'] = os.path.dirname(config_file_path_dst) 
    
    config['Segmentation']['networks'] =  """["ScPARK/cell-events-pipeline/model/Hela_PANC_DLD_segmentation_model"]"""
    import json
    config['Channels']['ratio_channels'] = json.dumps([['CFP', 'YFP']]) 
    config['Registration']['target_channel'] ='CFP'
    
    # Step 3: Save the modified config
    with open(config_file_path_dst, 'w') as configfile:
        config.write(configfile)

def generate_slurm_script( row,result_path ,end_frame):
        # Extract relevant data
        folder = row['Folder']
        filename = row['Filename']
        trust = row['Cell Event Filter'].lower()
        sequence = os.path.join(folder, filename)

        # Define job_name from sequence
        job_name = os.path.splitext(filename)[0]  # remove .czi extension

        
        config_file = os.path.join(result_path, "config.ini")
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
            'ScPARK','cell-events-pipeline', 'run_pipeline.py'
        ]
        pipeline_path = os.path.join( *pipeline_subpath)
        fateseq_venv_path = os.path.join( *fateseq_venv_subpath)


        # Base command
        command = (f"python {pipeline_path} "
                   f"--config {config_file} --sequence {sequence} --trust division")

       

        individual_result_folder = os.path.join(result_path, job_name + "EndFrame" + str(end_frame))
        command += f" --result_folder {individual_result_folder}"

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

        return temp_slurm_script, individual_result_folder
 
def submit_jobs_from_xlsx(excel_file, result_path, end_frame):
        log_path = os.path.join(result_path, 'log')
        scripts_path = os.path.join(result_path, 'scripts')

        # Create log directory if it doesn't exist
        if not os.path.exists(log_path):
            os.makedirs(log_path)
        if not os.path.exists(scripts_path):
            os.makedirs(scripts_path)

        df = pd.read_excel(excel_file)
        df['result_folder'] = ''  # Initialize the new column with empty strings

        success_count = 0
        job_ids = []  # List to hold all the job IDs
        
        for ir, row in df.iterrows():
            # create the script, writing it to a file at script_path and saving the result folder
            script_path, individual_result_folder = generate_slurm_script(row, result_path,end_frame)


            print('script_path, individual_result_folder',script_path, individual_result_folder)
            # Update the DataFrame with the result_folder
            df.loc[ir, 'result_folder'] = individual_result_folder

            # Submit the SLURM script and capture the output
            result = subprocess.run(f"sbatch {script_path}", shell=True, capture_output=True, text=True)
            if result.returncode == 0:  # If sbatch was successful
                success_count += 1
                # Extract job ID from the sbatch output
                job_id = result.stdout.strip().split()[-1]
                job_ids.append(job_id)

        # Write out the new column and previous data
        # Modify the file name to include 'EndFrame'
        base_name, extension = os.path.splitext(excel_file)

        new_excel_file = f"{base_name}_EndFrame{end_frame}{extension}"

        # Write out the new column and previous data to the new file
        df.to_excel(new_excel_file, index=False)

        # After all jobs are submitted, create a dependency string for SLURM
        dependency = ":".join(job_ids)
        dependency_str = f"--dependency=afterok:{dependency}"



        config_glow_file = "config_glow.ini"
        current_folder = os.getcwd()
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        # print(config_file)
        config_glow.read( config_glow_file)
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        fateseq_path = config_glow.get('Paths','path_to_fateseq_code')
        fateseq_venv_path = os.path.join(fateseq_path, 'fateseq_venv', 'bin', 'activate')
        script_path_base = os.path.join(fateseq_path,"ScPARK",'post_raw_data_processing')


        # Get prefix for pickle file
        result = df.loc[ir,'result_folder']
        # Extract up to "_treat"
        treat_index = result.find('_treat')
        # Extract from "EndFrame" to the end
        endframe_index = result.find('EndFrame')
        prefix1 = result[:treat_index] + result[endframe_index:] + '.pkl'
        pickle_file = os.path.join(result_path, prefix1)
        python_path = f"export PYTHONPATH={fateseq_path}:$PYTHONPATH"
        # ranking feature as 4 different choices
        # fix little things in config_interactive and launch_pipeline. possibly need to go to IPMC.

        # Update the subsequent steps to use the new Excel file
        read_jsons_cmd = (f"source {fateseq_venv_path} && "
                          f"python3.10 {script_path_base}/data_aggregation/read_jsons.py {new_excel_file}")
       


        # Define the readJsons.py execution script
        read_jsons_script = f"""#!/bin/bash
#SBATCH --job-name=readJsons
#SBATCH --output={log_path}/readJsons-%j.out
#SBATCH --error={log_path}/readJsons-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=10G
#SBATCH --partition=main
{read_jsons_cmd}
"""

        # Write the read_jsons script to a file
        read_jsons_script_path = os.path.join(scripts_path, 'readJsons_slurm_script.sh')
        with open(read_jsons_script_path, 'w') as f:
            f.write(read_jsons_script)

        # Submit the read_jsons SLURM script and capture the output
        result = subprocess.run(f"sbatch {dependency_str} {read_jsons_script_path}", shell=True, capture_output=True,
                                text=True)
        
        if result.returncode == 0:  # If sbatch was successful
            success_count += 1
            # Extract job ID from the sbatch output
            job_id = result.stdout.strip().split()[-1]
            job_ids.append(job_id)

        # Write out the new column and previous data
     
    
        # After all jobs are submitted, create a dependency string for SLURM
        dependency = ":".join(job_ids)
        dependency_str = f"--dependency=afterok:{dependency}"

        
        
        # generate dataset.npz and dataset_fret.pkl
        jsons_to_npz_script_path = os.path.join(scripts_path, 'json_features_to_npz_slurm_script.sh')
        fateseq_venv_subpath = [ fateseq_path , 'fateseq_venv', 'bin', 'activate']

        pipeline_subpath = [ fateseq_path ,
            'ScPARK','post_raw_data_processing','data_aggregation','json_features_to_npz.py',
        ]
        pipeline_path = os.path.join( *pipeline_subpath)
        fateseq_venv_path = os.path.join( *fateseq_venv_subpath)


        # Base command
        command = (f"python {pipeline_path} "
                   f"{result_path}")

       

        

        # Create SLURM script content
        slurm_script = f"""#!/bin/bash
#SBATCH --job-name=json_to_npz
#SBATCH --output={log_path}/json_to_npz-%j.out
#SBATCH --error={log_path}/json_to_npz-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=25G
#SBATCH --partition=main

export CUDA_VISIBLE_DEVICES=""
source {fateseq_venv_path}
{command}
"""

        # Write content to the temporary SLURM script
        
        with open(jsons_to_npz_script_path, 'w') as f:
            f.write(slurm_script)
            
        # Submit the read_jsons SLURM script and capture the output
        result = subprocess.run(f"sbatch {dependency_str} {jsons_to_npz_script_path}", shell=True, capture_output=True,
                                text=True)

 
        return result
        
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
                        default = '/mnt/nas/02_Analyzed_data/Training_NN/Training_NN_MP_082025/filter_criteria_HeLa_PANC_DLD_SW_HPAF_relaunch_20250807.xlsx')
    parser.add_argument('--cell_lines', help='List of cell lines to keep',
                        default = ['PANC','HeLa','SW837','DLD','HPAFII'])

    
    
    

    return parser.parse_args()      
if __name__ == "__main__":


    args = parse_arguments()
    
    excel_path = args.path_to_excel
    
    # read excell
    datasets_df = pd.read_excel(excel_path) 
    
    # create folder to save augmented dataset
    parent_dir = os.path.dirname(excel_path)   
    os.makedirs(os.path.join(parent_dir,'PP_NN_augmented_dataset'), exist_ok=True)
    
    # get path to config.ini template
    config_file_path_src = 'ScPARK/cell-events-pipeline/config/config.ini'
    
    analyzed_LCM_folder, last_frame_phenotyping, default_raw_data_folder  =  get_analyzed_LCM_folder_and_last_frame_phenotyping()
    
    
    # 120 = nb frames betzeen 0 and 6hr
    list_sample_frames = np.arange(0,120,last_frame_phenotyping)
    
    augmentation_dict = {}
    for i,j in zip(list_sample_frames[1:-1],list_sample_frames[2:]):
        augmentation_dict[f'{i*3}_{j*3}min']= [i,j]
    

    # for each date 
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
                        print('LCM folder: ',os.path.join( year_folder ,exp_folder))
                        # open metadata
                        try:
                            metadata_df = pd.read_excel(os.path.join( year_folder ,exp_folder,'metadata.xlsx'))
                            print('old folder: ',metadata_df['Folder'].iloc[0])
                            # mODIFY PATH TO FOLDER If IT IS NOT FROM THE DATABASE!
                            if metadata_df['Folder'].iloc[0].split('/')[0]!=analyzed_LCM_folder.split('/')[0]:
                                metadata_df['Folder']= os.path.join(default_raw_data_folder,year,exp_folder)
                            print('new folder: ',metadata_df['Folder'].iloc[0])
                            wells_str = row['Control Wells']  # e.g., 'B1' or 'B1,B2'
                            CT_wells  = [w.strip() for w in wells_str.split(',') if w.strip()] 
                            metadata_df = metadata_df[metadata_df['Well'].isin(CT_wells)]                       
                            for k,v in augmentation_dict.items():
                                name_folder = exp_folder+'_'+k
                                # create folder
                                print('Folder ',os.path.join(parent_dir,'pp_NN_augmented_dataset',name_folder),' created')
                                os.makedirs(os.path.join(parent_dir,'pp_NN_augmented_dataset',name_folder), exist_ok=True)
                              
                                print('Reading: ',os.path.join(parent_dir,'pp_NN_augmented_dataset',name_folder,'metadata.xlsx'))
                                # save metadata with only ct wells
                                metadata_df.to_excel(os.path.join(parent_dir,'pp_NN_augmented_dataset',name_folder,'metadata.xlsx'),index = False)
                                # save config file
                                config_file_path_src = os.path.join( year_folder ,exp_folder,'config.ini')
                                copy_config_ini(config_file_path_src,
                                                config_file_path_dst = os.path.join(parent_dir,'pp_NN_augmented_dataset',name_folder,'config.ini'), 
                                                first_frame = str(v[0]), last_frame = str(v[1]))
                        except FileNotFoundError:
                            print(f'{name_folder} does not include any metadata.xlsx')
                        
            else:
                print(f'No corresponding folder found for {date}')
        else:
            print(f'No corresponding folder for year {year}')

    print('Launch Cell Event pipeline')
    # launch cell-event-pipeline between 0 and end_frame min (_end_framemin), end_frame min and end_frame min (end_framemin)
    for folder in os.listdir(os.path.join(parent_dir,'pp_NN_augmented_dataset')):
       
        if folder[:8] in [d.replace('-','') for d in list(datasets_df['Date'])]:
            print('Folder - Cell events pipeline: ', folder)
            # launch cell event pipeline using metadata and config
            excel_file = os.path.join(parent_dir,'pp_NN_augmented_dataset',folder,'metadata.xlsx')
            config_ini = os.path.join(parent_dir,'pp_NN_augmented_dataset',folder,'config.ini')
            
            # open  config
            config_cep = configparser.ConfigParser()
            # print(config_file)
            config_cep.read( config_ini)
            
            result_path = config_cep.get('Pipeline', 'result_folder')
            end_frame = config_cep.getint('Sequence','last_frame')
            
            submit_jobs_from_xlsx(excel_file, result_path, end_frame)

    

    
        