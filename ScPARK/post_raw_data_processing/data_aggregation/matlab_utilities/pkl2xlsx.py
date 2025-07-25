#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Apr  1 16:36:15 2025

@author: jrxlab
"""
import pandas as pd
import numpy as np
import os
import argparse
import re
import configparser
import sys
import subprocess

def execute_command(command):
    print("\nExecuting", command)
    result = subprocess.run(command, shell=True, text=True)
    if result.returncode != 0:
        print(f"Erreur lors de l'exécution de la commande : {command}")
        sys.exit(result.returncode)

def get_latest_corrected_pkl(folder_path, features_to_extract):
    """
    Finds the .pkl file with the highest 'corrected' number in its name in the given folder.

    Parameters:
    -----------
    folder_path : str
        Path to the folder to search.

    Returns:
    --------
    str
        Full path to the .pkl file with the highest 'corrected' number.

    Raises:
    -------
    ValueError
        If no matching .pkl files are found.
    """
    pkl_files = [f for f in os.listdir(folder_path) if f.endswith('.pkl')]
    pattern = 'corrected'
    if len(pkl_files)>0:
        count_biggest_number_of_pattern = 0
        selected_file = pkl_files[0]
        for fname in pkl_files[1:]:
            match = len(re.findall(pattern, fname))
            if match >  count_biggest_number_of_pattern:
                count_biggest_number_of_pattern = match
                selected_file = fname
        return os.path.join(folder_path, selected_file)
    else:
        # generate the pkl before launching the tranformation into xlsx
        # Get configuration for guii
        config_gui_file = "config_gui.ini"
        current_folder = os.getcwd()
        if not os.path.isfile(os.path.join(current_folder, config_gui_file)):
            config_gui_file = "user_interfaces/config_gui.ini"
        config_gui = configparser.ConfigParser()
        # print(config_file)
        config_gui.read(config_gui_file)
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        default_folder = config_gui.get('Paths','default_saving_folder')
        fateseq_path = config_gui.get('Paths','path_to_fateseq_code')
        script_path_base = os.path.join(fateseq_path,'post_processing')
        venv_path = os.path.join(fateseq_path, 'venv', 'bin', 'activate')
        fateseq_path = config_gui.get('Paths','path_to_fateseq_code')
        
        # get Metadate_EndFRame
        metadata_EndFrame_xlsx = [os.path.join(folder_path,f) for f in os.listdir(folder_path) if f.endswith('.xlsx') and 'EndFrame' in f][0]
        print('Data Aggregation from jsons and database: Calling read_json.py to generate a .pkl.')
        command0 = f"""python3.10 {script_path_base}/data_aggregation/read_jsons.py {metadata_EndFrame_xlsx} --feature '{features_to_extract[0]}'"""
        execute_command(command0)
        print('Correct the .pkl before using pkl2xlsx again.')
        raise ValueError("No corrected .pkl files found in the folder. Calling read_json.py to generate a .pkl. Correct the .pkl with edit_death_time before using pkl2xlsx.py again.")




def fateseqnn2matlab(folder_path, features_to_extract):
    # read pkl with the biggest number of corrected
    path_to_pickle = get_latest_corrected_pkl(folder_path = folder_path,
                                              features_to_extract = features_to_extract )
    pkl = pd.read_pickle(path_to_pickle)
    original_feature_extracted = pkl['Feature'].drop_duplicates().to_list()[0]
    print('Reading: ',path_to_pickle)
    print('Original feature extracted: ', original_feature_extracted)
    if features_to_extract == None or (len(features_to_extract)==1 and features_to_extract[0]== original_feature_extracted):
        path_to_xlsx = path_to_pickle.replace('.pkl','.xlsx')
        # Init
        col_time_series = [col for col in pkl if type(col) == int]
        # rename cols according to original feature
        rename_col_time_series_dict = {col: original_feature_extracted+'_'+str(col) for col in col_time_series}
        # Rename columns using a mapping
        pkl = pkl.rename(columns=rename_col_time_series_dict)
        pkl.to_excel(path_to_xlsx, index=False)
        print(f'{path_to_xlsx} created')
    else:
        # Init
        col_time_series = [col for col in pkl if type(col) == int]
        # rename cols according to original feature
        rename_col_time_series_dict = {col: original_feature_extracted+'_'+str(col) for col in col_time_series}
        # Rename columns using a mapping
        pkl = pkl.rename(columns=rename_col_time_series_dict)
        
        # Create cols for new features 
        # for col in col_time_series:
        #     for feat in features_to_extract:
        #         name_col = f'{feat}_{col}'
        #         if name_col not in pkl.columns:
        #             pkl.insert(loc=pkl.shape[1], column=name_col, value=np.nan)
        # Get all positions
        positions_recorded = pkl['Position'].drop_duplicates().to_list()
        
        for position in  positions_recorded:
            # get features-cells.xlsx
            print(f'Position: {position}')
            result_folder = pkl[pkl.Position == position]['result_folder'].iloc[0]
            path_to_features_cells_xlsx = os.path.join(result_folder,'xlsx','features-cell.xlsx')
            
            print(f'Reading {path_to_features_cells_xlsx}.')
            # Read all sheets into a dictionary of DataFrames
            all_sheets = pd.read_excel(path_to_features_cells_xlsx, sheet_name=None, header=None)
            
            # Parcourir chaque feature
            for feature in features_to_extract:
                print(f'Extracting {feature}.')
                # read xslx
                df_excel = all_sheets[feature]
                # Set index to start at 1
                df_excel.index = range(1, df_excel.shape[0] + 1)
                for ind_row, row in pkl[pkl.Position==position].iterrows():
                    line_in_excel = row['Original Cell ID']
                    feature_cols = [f'{feature}_{col}' for col in col_time_series]
                    # print(df_excel.loc[line_in_excel,col_time_series])
                    pkl.loc[ind_row,feature_cols] = df_excel.loc[line_in_excel,col_time_series].to_numpy()
                    # print(pkl.loc[ind_row,feature_cols])
                
        print(list(pkl.columns))
        path_to_xlsx = path_to_pickle.replace('.pkl','.xlsx')
        pkl.to_excel(path_to_xlsx, index=False)
        print(f'{path_to_xlsx} created')
        
        
        
            
        
    
    
    
    
    

def parse_arguments():
    parser = argparse.ArgumentParser(description='Read pkl corrected and save the selected feature into an xlsx')
    parser.add_argument('--folder_path', help='Path to experiment folder',
                        default = '/mnt/nas/02_Analyzed_data/Image_analysis/2025/20250318_LCM_HeLaSG_RSL3_margin_50')
    parser.add_argument('--features_to_extract', help='Features to extract', 
                        default=["avg(YFP⊖bckgnd÷RFP⊖bckgnd)", 'POL entropy'],nargs='+', type=str)

    return parser.parse_args()

if __name__ == "__main__" :
    args = parse_arguments()
    
    print(args.features_to_extract, type(args.features_to_extract))
    
    fateseqnn2matlab(folder_path = args.folder_path,
                     features_to_extract = args.features_to_extract)
