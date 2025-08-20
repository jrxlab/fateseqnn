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
from ScPARK.post_raw_data_processing.report_generation.comparison_across_experiments.nn_results_plot import compute_color_counts,assign_color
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
    folds_list = list(dict(config_glow.items('TrainingNNFolds')).values())
    analyzed_LCM_folder = config_glow.get('Paths','path_to_analyzed_LCM_folder')
    
    return final_time_frame ,training_dataset_path,folds_list,analyzed_LCM_folder
    
def copy_config_ini(config_file_path_src, config_file_path_dst, model_name, last_frame):

    # Step 1: Copy the config.ini file
    shutil.copy(config_file_path_src, config_file_path_dst)
    
    # Step 2: Modify values in [Sequence]
    config = configparser.ConfigParser()
    config.read(config_file_path_dst)
    
  
    
    config['RankingParameters']['model_name'] = model_name
    # print(last_frame,type(config['TimeInMinutes'][ 'time_step']),last_frame *config['TimeInMinutes'][ 'time_step'])
    config['TimeInMinutes'][ 'time_limit_cutoff'] = str(int(last_frame) *config.getint('TimeInMinutes', 'time_step'))
    
    
    # Step 3: Save the modified config
    with open(config_file_path_dst, 'w') as configfile:
        config.write(configfile)
        
def find_folders_starting_with(starting_folder_name, search_root='.'):
    matching_folders = []
    for folder in os.listdir(search_root):
            if folder.startswith(starting_folder_name) and 'LCM_' in folder:
                matching_folders.append(folder)
    return matching_folders


if __name__ == "__main__":

    final_time_frame, training_dataset_path, folds_list,analyzed_LCM_folder =  get_final_time_frame_folds_and_training_dataset_path_for_PP()
    
    root_dir  = os.path.join(training_dataset_path,'PP_NN_original_dataset'
                             )
    parser = argparse.ArgumentParser(description='Train all folds')
    parser.add_argument('name', type=str, help='Dataset name: dataset_train_{name}.npz')
    parser.add_argument('--last_frame', type=str, help='last frame used in training dataset', default = 17)
   
    parser.add_argument('--layers', type=str, help='Layer configuration, e.g., "512,256"',
                        default = "512,256")
    args = parser.parse_args()
    name = args.name
    
    
   
    # create saving folder
    name_saving_dir = f'cross_validation_model_{name}_{args.last_frame}_'+args.layers.replace(',','_')
    path_saving_folder = os.path.join(root_dir,name_saving_dir)
    os.makedirs(path_saving_folder, exist_ok=True) 
    # find all corresponding folds
    # list_fold = [f for f in os.listdir(root_dir) if f.startswith(f'dataset_train_{name}_fold') and f.endswith('.npz')]
    print('Folds date list: ',folds_list)
    # # train model and save it
    # for fold, date_fold in enumerate(sorted(folds_list)):
    #     fold_number = fold+1
    #     print('\n\nTraining fold #',fold_number,f'removing {date_fold}, with layers ', args.layers)
    #     # # Activation de l'environnement virtuel 
    #     train_fold_cmd = (
    #         f"python ScPARK/phenotype_prediction/train_NN/train_and_evaluate_model.py --name {name}_fold_{fold_number} --last_frame {args.last_frame} --layers {args.layers} --saving_model_directory {name_saving_dir}")
        
      
    #     execute_command(train_fold_cmd)
    #     copy_config_ini(config_file_path_src = 'ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_LCM_plot.ini', 
    #                     config_file_path_dst =  os.path.join(path_saving_folder,f'config_uDIS_plot_fold_{fold_number}.ini'), 
    #                     model_name = f'{name}_fold_{fold_number}_{args.last_frame}', last_frame=args.last_frame)
        
        
    
    #   # Test model on each fold
    # for fold, date_fold in enumerate(sorted(folds_list)):
    #     fold_number = fold+1
    #     # find exp folder
    #     year = date_fold[:4]
    #     print('\n\nTesting fold #',fold_number,f'removing {date_fold}, with layers ', args.layers)
    #     path_to_year_analyzed_data = os.path.join(analyzed_LCM_folder,year)
    #     list_matching_folder = find_folders_starting_with(date_fold.replace('-',''), search_root=path_to_year_analyzed_data)
    #     exp_folder = os.path.join(path_to_year_analyzed_data, list_matching_folder[0])
    #     print(f'\nReading .pkl and npz from {exp_folder}.')
    #     test_on_fold_cmd = (
    #                       f"python ScPARK/phenotype_prediction/test_and_predict/model_test.py {exp_folder} {os.path.join(path_saving_folder,f'config_uDIS_plot_fold_{fold_number}.ini')}  --saving_model_directory {name_saving_dir}")
        
    #     # debug
    #     root_directory = os.path.join(training_dataset_path,'PP_NN_original_dataset')
      
       
    #     test_pkl = os.path.join(exp_folder, f"dataset_fret_{final_time_frame}.pkl")
    #     pk = pd.read_pickle(test_pkl)
    #     print(fold, list(pk.columns))
    #     execute_command(test_on_fold_cmd)
        
    
    
    # Print into html the results of model testing
    df_result= pd.DataFrame(index = ['fold_'+str(i+1) for i in range(len(folds_list))])
    
    parameters = [
        ('Label_NN_confidence', 'NN_confidence'),
        ('Label_slope_max', 'slope_max'),
        ('Label_slope_mean_four_last_frames', 'slope_mean_four_last_frames'),
        ('Label_k', 'k')
    ]
    # print([f for f in os.listdir(path_saving_folder) ])
    for prediction_pkl in [f for f in sorted(os.listdir(path_saving_folder)) if f.startswith('prediction') and f.endswith('.pkl')][1:]:
       
        print_test_cmd = (
        f"python ScPARK/post_raw_data_processing/report_generation/comparison_across_experiments/nn_results_plot.py {os.path.join(path_saving_folder,prediction_pkl)}")
        execute_command(print_test_cmd)
        df_pred = pd.read_pickle(os.path.join(path_saving_folder,prediction_pkl))
        fold = prediction_pkl.split('_')[-2]
        date = df_pred['Date'][0]
        if 'Cell Line' in df_pred.columns:
            cell_line = df_pred['Cell Line'][0]
        else:
            cell_line = df_pred['Cell Type'][0]
            
        for i, (label, parameter) in enumerate(parameters):
            df_pred['Label'] = df_pred[label]

            # Apply color assignment
            df_pred['plot_color'] = df_pred.apply(assign_color, axis=1)
            color_counts = compute_color_counts(df_pred)
            df_result.loc['fold_'+str(fold),'Date'] = date
            df_result.loc['fold_'+str(fold),'Cell Line'] = cell_line
            for k,v in color_counts.items():
                df_result.loc['fold_'+str(fold),str(parameter)+' - '+str(k)] = v
            
    df_result.to_excel(os.path.join(path_saving_folder,'result_cross_validation.xlsx'))
        
        


        
  #   # create corresponding config file and save it in folder name_model_;ast_frame_config_files
  # pkl_training = '/mnt/nas/02_Analyzed_data/Training_NN/Training_NN_MP_082025/PP_NN_original_dataset/dataset_train_20250807_test_MP_fold_1_17.pkl'
  # pkl_test = '/mnt/nas/02_Analyzed_data/Image_analysis/2024/20240709_LCM_PANC_KC8_TRAIL/dataset_fret_30.pkl'
  
  # tr = pd.read_pickle(pkl_training)
  # te = pd.read_pickle( pkl_test)
  
  # npz_training = '/mnt/nas/02_Analyzed_data/Training_NN/Training_NN_MP_082025/PP_NN_original_dataset/dataset_train_20250807_test_MP_fold_1_17.npz'
  # npz_test = '/mnt/nas/02_Analyzed_data/Image_analysis/2024/20240709_LCM_PANC_KC8_TRAIL/dataset_30.npz'
  
  # nr = np.load(npz_training)
  # ne = np.load(npz_test)