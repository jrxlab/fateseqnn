#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Aug 21 10:54:42 2024

@author: mpere
"""

import subprocess
import os
import sys
import configparser

def execute_command(command):
    print("\nExecuting", command)
    result = subprocess.run(command, shell=True, text=True)
    if result.returncode != 0:
        print(f"Erreur lors de l'exécution de la commande : {command}")
        sys.exit(result.returncode)
# def _update_progress(self, progress, message=""):
#     """
#     Updates the progress bar and the accompanying text message.

#     This method is intended to be used as a callback to reflect the progress of a long-running task.

#     Parameters:
#         progress (int): The progress percentage to be displayed on the progress bar.
#         message (str): The text message to be displayed alongside the progress bar.
#     """
#     # Update the progress bar value
#     self.progress_bar['value'] = progress
#     # Update the label text
#     self.progress_label.config(text=message)
def launch_lcmm_post_cell_event_pipeline(new_excel_file,config_plot_file, progress_callback):
    
    # Get configuration for guii
    config_glow_file = "config_glow.ini"
    current_folder = os.getcwd()
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    config_glow = configparser.ConfigParser()
    # print(config_file)
    config_glow.read(config_glow_file)
    # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
    default_folder = config_glow.get('Paths','default_saving_folder')
    fateseq_path = config_glow.get('Paths','path_to_fateseq_code')
    
    
    # script_subpath1 = [
    #     'Workspace', '01-Software', 'fateseq', 'post_processing'
    # ]
    # home_dir = os.environ['HOME']
    # script_path_base = os.path.join(home_dir, *script_subpath1)
    # script_subpath2 = [
    #     'Workspace', '01-Software', 'fateseq', 'prediction'
    # ]
    # # Remplacez les variables ci-dessous par les chemins appropriés
    # venv_subpath = ['Workspace', '01-Software', 'fateseq', 'venv', 'bin', 'activate']
    # venv_path = os.path.join(home_dir, *venv_subpath)
    # script_path_prediction = os.path.join(home_dir, *script_subpath2)
    
    # req_subpath = ['Workspace', '01-Software', 'fateseq','requirements.txt']
    # req_path = os.path.join(home_dir, *req_subpath)
    
    
    script_path_base = os.path.join(fateseq_path,'ScPARK','post_raw_data_processing')
    venv_path = os.path.join(fateseq_path, 'fateseq_venv', 'bin', 'activate')
    script_path_prediction = os.path.join(fateseq_path,'ScPARK','phenotype_prediction')
  
   
    result_path = os.path.dirname(new_excel_file)

    # # Activation de l'environnement virtuel
    read_jsons_cmd = (f"source {venv_path} && "
                      f"python3.10 {script_path_base}/data_aggregation/read_jsons.py {new_excel_file}")
    
    # # venv_activate = os.path.join(venv_path, "bin", "activate") if os.name != 'nt' else os.path.join(venv_path, "Scripts", "activate")
    # # activate_command = f"source {venv_activate}" if os.name != 'nt' else f"{venv_activate}"

    # execute_command(read_jsons_cmd)
    read_jsons_cmd = (f"bash -c 'source {venv_path}'")
    execute_command(read_jsons_cmd)
    

    
    
    # command0 = f"""python3.10 {script_path_base}/data_aggregation/read_jsons.py {new_excel_file} --feature 'avg(CFP⊖bckgnd÷YFP⊖bckgnd)'"""
    # execute_command(command0)

   

    # Exécution du premier script
    command1 = f"python3.10 {os.path.join(script_path_base, 'data_aggregation/json_features_to_npz.py')} {result_path}"
    execute_command(command1)
    
    if progress_callback:
        progress_callback(20, 'Data Aggregation from jsons and database')
    print('Data Aggregation from jsons and database')

    # Exécution du deuxième script
    if progress_callback:
        progress_callback(30, 'Drug-response phenotype prediction')
    print('Drug-response phenotype prediction')
    command2 = f"python3.10 {os.path.join(script_path_prediction, 'test_and_predict/model_predict.py')} {result_path} {config_plot_file}"
    execute_command(command2)
   
    if progress_callback:
        progress_callback(60, 'HTML report generation and Palm txt')
    print('HTML report generation and Palm .txt')
    #execute_command("pip install /home/jrxlab/anaconda3/envs/spyder-dev/lib/python3.10/site-packages/czifile")
    # Exécution du troisième script
    command3 = f"python3.10 {os.path.join(script_path_base, 'report_generation/LCMM_reports/LCM2uDIS_plot.py')} {new_excel_file} {config_plot_file} "
    execute_command(command3)
    print('End of Predictions.')
 
   
    return True

if __name__ == "__main__":
    config_plot_file = "/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/Database/02_Analyzed_data/Image_analysis/2025/20250709_LCMM_PANC01_KC8_TRAIL/config_microdissection.ini" # Chemin vers le fichier de configuration de tracé
    new_excel_file = "/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/Database/02_Analyzed_data/Image_analysis/2025/20250709_LCMM_PANC01_KC8_TRAIL/metadata_EndFrame400.xlsx"  # Chemin vers le fichier Excel
    
    launch_lcmm_post_cell_event_pipeline(new_excel_file,config_plot_file,
                                progress_callback = None)
    