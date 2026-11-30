#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 31 15:44:53 2025

@author: mpere
"""

import pandas as pd
# from plotly.subplots import make_subplots
import os
import sys
import numpy as np
import copy
import shutil
import shlex
import configparser
import argparse
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor

DOCKER_IMAGE = os.environ.get("FATESEQ_IMAGE", "fateseq:latest")
CPUS_PER_JOB = 1
MEM_PER_JOB_GB = 25
SLURM_PARTITION = "main"


def slurm_available():
    if shutil.which("sbatch") is None or shutil.which("sinfo") is None:
        return False
    try:
        result = subprocess.run(["sinfo", "-h"], capture_output=True, text=True, timeout=10)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def local_parallel_jobs():
    try:
        with open("/proc/meminfo") as f:
            meminfo = {line.split(":")[0]: int(line.split()[1]) for line in f}
        available_gb = meminfo["MemAvailable"] / 1024 ** 2
    except (OSError, KeyError, ValueError):
        available_gb = 16
    by_cpu = (os.cpu_count() or 1) // CPUS_PER_JOB
    by_ram = int(available_gb * 0.9 // MEM_PER_JOB_GB)
    return max(1, min(by_cpu, by_ram))


def read_config_glow():
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    config_glow = configparser.ConfigParser()
    config_glow.read(os.path.join(current_folder, config_glow_file), encoding='utf-8')
    config_glow.read(config_glow_file, encoding='utf-8')
    return config_glow


def get_analyzed_LCM_folder_and_final_time_frame():
    # Get configuration for processing trajectories
    config_glow = read_config_glow()
    analyzed_LCM_folder = config_glow.get('Paths','path_to_analyzed_LCM_folder')
    final_time_frame = config_glow.getint('PhenotypePrediction','final_time_frame')
  
 
    return analyzed_LCM_folder,final_time_frame

def find_folders_starting_with(starting_folder_name, search_root='.'):
    matching_folders = []
    for folder in os.listdir(search_root):
            if folder.startswith(starting_folder_name) and 'P19' not in folder:# pbm in our database only
                matching_folders.append(folder)
    return matching_folders


def get_pipeline_path_and_fateseq_path():
    fateseq_path = read_config_glow().get('Paths','path_to_fateseq_code')
    pipeline_path = os.path.join(fateseq_path,
                                 'ScPARK','post_raw_data_processing','data_aggregation','json_features_to_npz.py')
    return pipeline_path, fateseq_path


def generate_slurm_script( result_path, lcm_folder_path):
       
        # Define job_name from sequence
        job_name = os.path.basename(os.path.normpath(lcm_folder_path))  # remove .czi extension


        log_path = os.path.join(result_path, 'log')
        scripts_path = os.path.join(result_path, 'scripts')

        pipeline_path, fateseq_path = get_pipeline_path_and_fateseq_path()

        mounts = sorted({os.path.abspath(p) for p in (fateseq_path, lcm_folder_path)})
        volumes = " ".join(f"-v {shlex.quote(p)}:{shlex.quote(p)}" for p in mounts)

        # Base command
        command = (f"docker run --rm --user $(id -u):$(id -g) --cpus={CPUS_PER_JOB} --memory={MEM_PER_JOB_GB}g "
                   f"-e PYTHONPATH={shlex.quote(fateseq_path)} -e CUDA_VISIBLE_DEVICES= -e HOME=/tmp "
                   f"{volumes} -w {shlex.quote(fateseq_path)} {DOCKER_IMAGE} "
                   f"python {shlex.quote(pipeline_path)} {shlex.quote(lcm_folder_path)}")

       



        # Create SLURM script content
        slurm_script = f"""#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --output={log_path}/{job_name}-%j.out
#SBATCH --error={log_path}/{job_name}-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task={CPUS_PER_JOB}
#SBATCH --mem={MEM_PER_JOB_GB}G
#SBATCH --partition={SLURM_PARTITION}

{command}
"""

        # Write content to the temporary SLURM script
        temp_slurm_script = os.path.join(scripts_path, job_name)
        with open(temp_slurm_script, 'w', encoding='utf-8') as f:
            f.write(slurm_script)

        return temp_slurm_script


def run_job_locally(result_path, lcm_folder_path):
    job_name = os.path.basename(os.path.normpath(lcm_folder_path))
    log_path = os.path.join(result_path, 'log')
    pipeline_path, fateseq_path = get_pipeline_path_and_fateseq_path()

    env = dict(os.environ)
    env['PYTHONPATH'] = fateseq_path + os.pathsep + env.get('PYTHONPATH', '')
    env['CUDA_VISIBLE_DEVICES'] = ''

    print(f'Started: {job_name}', flush=True)
    with open(os.path.join(log_path, job_name + '.out'), 'w') as out, \
            open(os.path.join(log_path, job_name + '.err'), 'w') as err:
        result = subprocess.run([sys.executable, pipeline_path, lcm_folder_path],
                                stdout=out, stderr=err, env=env, cwd=fateseq_path)
    status = 'OK' if result.returncode == 0 else f'FAILED (exit code {result.returncode}), see log/{job_name}.err'
    print(f'Finished: {job_name} - {status}', flush=True)
    return result.returncode == 0

 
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
        datasets_df = pd.read_excel(path_to_excel) 
        results = []
        folders_to_process = []

        
        analyzed_LCM_folder, final_time_frame = get_analyzed_LCM_folder_and_final_time_frame()
        
        # for each date 
        # generate excel with list of folders
        for i_r, row in datasets_df.iterrows():
            # for each date, 
            parsed_date = pd.to_datetime(row['Date'], errors='coerce')
            if pd.isna(parsed_date):
                print(f"Row {i_r + 2} skipped: '{row['Date']}' is not a date.")
                continue
            date = parsed_date.strftime('%Y-%m-%d')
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
                        print("Part of selected cell lines :",any(cell_line in exp_folder for cell_line in cell_lines))
                        if any(cell_line.lower() in exp_folder.lower() for cell_line in cell_lines):
                            lcm_folder_path = os.path.join( year_folder ,exp_folder)
                            print('LCM folder: ',lcm_folder_path)
                            npz = os.path.join(lcm_folder_path,f'dataset_{final_time_frame}.npz')
                            pkl = os.path.join(lcm_folder_path,f'dataset_fret_{final_time_frame}.pkl')
                            # If the file already exists, no need to recompute
                            if os.path.isfile(npz) and os.path.isfile (pkl): #and 'DLD' not in lcm_folder_path:
                                print(f'dataset_{final_time_frame}.npz and dataset_fret_{final_time_frame}.pkl already exist for {exp_folder}')
                            else:
                                folders_to_process.append((exp_folder, lcm_folder_path))
            else:
                print(f'Folder not found: {year_folder}')

        if not folders_to_process:
            print('Nothing to compute.')
        elif slurm_available():
            print(f'SLURM available: submitting {len(folders_to_process)} jobs.')
            for exp_folder, lcm_folder_path in folders_to_process:
                # create the script, writing it to a file at script_path and saving the result folder
                script_path = generate_slurm_script(result_path, lcm_folder_path)
    
                # Submit the SLURM script and capture the output
                result = subprocess.run(["sbatch", script_path], capture_output=True, text=True)
                if result.returncode == 0:  # If sbatch was successful
                    success_count += 1
                    # Extract job ID from the sbatch output
                    job_id = result.stdout.strip().split()[-1]
                    job_ids.append(job_id)
                    results.append({'LCM': exp_folder, 'Success': True})
                else:
                    print(f'sbatch failed for {exp_folder}: {result.stderr.strip()}')
                    results.append({'LCM': exp_folder, 'Success': False})
        else:
            n_parallel = local_parallel_jobs()
            print(f'No SLURM: running {len(folders_to_process)} jobs on this machine, '
                  f'{n_parallel} at a time ({CPUS_PER_JOB} CPU and {MEM_PER_JOB_GB} GB each).')
            with ThreadPoolExecutor(max_workers=n_parallel) as executor:
                successes = list(executor.map(lambda item: run_job_locally(result_path, item[1]),
                                              folders_to_process))
            for (exp_folder, _), success in zip(folders_to_process, successes):
                success_count += int(success)
                results.append({'LCM': exp_folder, 'Success': success})
            print(f'{success_count}/{len(folders_to_process)} jobs succeeded.')

        df_result = pd.DataFrame(results, columns = ['LCM','Success'])
        df_result.to_excel(os.path.join(result_path, 'success_create_npz_training.xlsx'))
        return success_count,df_result
        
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
    parser.add_argument('--cell_lines', nargs='+', help='List of cell lines to keep',
                        default = ['PANC','Hela','SW837','DLD','HPAFII']) #['PANC','Hela','SW837','DLD','HPAFII']
    

    return parser.parse_args()      
if __name__ == "__main__":


    args = parse_arguments()
    
    excel_path = args.path_to_excel

    if not os.path.isfile(excel_path):
        print(f'Excel file not found: {excel_path}')
        sys.exit(1)
    
    
    
    # create folder to save augmented dataset
    parent_dir = os.path.dirname(excel_path)   
    
    result_path = os.path.join(parent_dir,'PP_NN_original_dataset')
    
    submit_jobs_from_excel(path_to_excel = excel_path, result_path = result_path, cell_lines = args.cell_lines )
