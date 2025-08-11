#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Aug 11 12:33:23 2025

@author: mpere
"""

import numpy as np
import pandas as pd
import os
import sys
import argparse
import configparser
import subprocess
import shutil
# =============================================================================
# FUNCTIONS
# =============================================================================

def execute_command(command):
    print("\nExecuting", command)
    result = subprocess.run(command, shell=True, text=True)
    if result.returncode != 0:
        print(f"Erreur lors de l'exécution de la commande : {command}")
        sys.exit(result.returncode)
def get_final_time_frame_folds_and_training_dataset_path_for_PP():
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
    final_time_frame = config_glow.getint('PhenotypePrediction','final_time_frame')
    training_dataset_path = config_glow.get('Paths','path_to_training_PP_folder')
    folds_list = dict(config_glow.items('TrainingNNFolds')).values()
    
    return final_time_frame ,training_dataset_path,folds_list
    
def copy_config_ini(config_file_path_src, config_file_path_dst, model_name):

    # Step 1: Copy the config.ini file
    shutil.copy(config_file_path_src, config_file_path_dst)
    
    # Step 2: Modify values in [Sequence]
    config = configparser.ConfigParser()
    config.read(config_file_path_dst)
    
  
    
    config['RankingParameters']['model_name'] = model_name
    
    
    # Step 3: Save the modified config
    with open(config_file_path_dst, 'w') as configfile:
        config.write(configfile)
if __name__ == "__main__":
    final_time_frame, training_dataset_path = get_final_time_frame_folds_and_training_dataset_path_for_PP()
    
    root_dir  = os.path.join(training_dataset_path,'PP_NN_original_dataset'
                             )
    parser = argparse.ArgumentParser(description='Train all folds')
    parser.add_argument('name', type=str, help='Dataset name: dataset_train_{name}.npz')
    parser.add_argument('--last_frame', type=str, help='last frame used in training dataset', default = 17)
   
    parser.add_argument('--layers', type=str, help='Layer configuration, e.g., "512,256"',
                        default = "512,256")
    args = parser.parse_args()
    name = args.name
    
    final_time_frame, training_dataset_path, folds_list =  get_final_time_frame_folds_and_training_dataset_path_for_PP()
    
   
    # create saving folder
    name_saving_dir = f'cross_validation_model_{name}_{args.last_frame}_'+args.layers.replace(',','_')
    path_saving_folder = os.path.join(root_dir,name_saving_dir)
    os.makedirs(path_saving_folder, exist_ok=True) 
    # find all corresponding folds
    list_fold = [f for f in os.listdir(root_dir) if f.startswith(f'dataset_train_{name}_fold') and f.endswith('.npz')]
    
    # train model and save it
    for fold in list_fold[:2]:
        fold_number = fold.split('_')[-2]
        print('Training ',fold,' with layers ', args.layers)
        # # Activation de l'environnement virtuel 
        train_fold_cmd = (
                          f"python ScPARK/phenotype_prediction/train_NN/train_and_evaluate_model.py --name {name}_fold_{fold_number} --last_frame {args.last_frame} --layers {args.layers} --saving_model_directory {name_saving_dir}")
        
      
        execute_command(train_fold_cmd)
        copy_config_ini(config_file_path_src = 'ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_uDIS_plot.ini', 
                        config_file_path_dst =  os.path.join(path_saving_folder,f'config_uDIS_plot_fold_{fold_number}.ini'), 
                        model_name = f'model_{name}_fold_{fold_number}_{args.last_frame}')
        
        
    
      
    for fold in list_fold[:]:
        # find exp folder
        
        test_on_fold_cmd = (
                          f"python ScPARK/phenotype_prediction/test_and_predict/model_test.py {exp_folder} {os.path.join(path_saving_folder,f'config_uDIS_plot_fold_{fold_number}.ini')}  --saving_model_directory {name_saving_dir}")
        
      
        execute_command(test_on_fold_cmd)
    # create corresponding config file and save it in folder name_model_;ast_frame_config_files
 