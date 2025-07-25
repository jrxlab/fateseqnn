#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on %(date)s

@author: %(Marielle Péré)s
"""

import pandas as pd
import numpy as np
import os
import sys
from tqdm import tqdm
from json_any.task.storage import LoadFromJSON
import argparse
from scipy.io import savemat, loadmat
from pathlib import Path
import os
import shutil

def ensure_directory_exists(data_pathway):
    # Check if the directory exists
    if not os.path.exists(data_pathway):
        # Directory does not exist, so create it
        os.makedirs(data_pathway)
        print(f"Directory '{data_pathway}' created.")
    # else:
        # Directory exists
        # print(f"Directory '{data_pathway}' already exists.")
def longest_string(lst):
    if not lst:
        return None  # Return None if the list is empty
    return max(lst, key=len)
        
def get_corrected_pkl_path(result_path):

    endframe_index = result_path.find('EndFrame')


    list_corrected_pkl = [os.path.join(result_path,f) for f in os.listdir(result_path) if f.endswith('corrected.pkl') ]
    
    if len(list_corrected_pkl)>0 :
       pkl_path =  longest_string(list_corrected_pkl)
    else:
       list_pkl = [os.path.join(result_path,f) for f in os.listdir(result_path) if f.endswith('.pkl') ]
       pkl_path =  longest_string(list_pkl)

    if os.path.exists(pkl_path):
        return pkl_path
    else:
        raise ValueError(f'No pkl in {result_path}')        

def parse_arguments():
    parser = argparse.ArgumentParser(description='Read result JSON files, get FRET, and save to pickle')
    parser.add_argument('--list_of_excels', help='Path to the Excel metadata files, must be a list',
                        default = ['/mnt/nas/02_Analyzed_data/Image_analysis/2024/20240710_LCMM_PANC01KC8_CT_petridish35/metadata_EndFrame241.xlsx',
                                   '/mnt/nas/02_Analyzed_data/Image_analysis/2024/20240710_LCMM_PANC01KC8_CT_petridish35/metadata_EndFrame241.xlsx'])
    parser.add_argument('--saving_folder', 
                        help = 'Directory where to save all .mat, repeated in matlab',
                        default = '/mnt/nas/08_Workspace/Marielle/03_Data/test_json2mat')
    parser.add_argument('--list_of_features', 
                        help = 'List of all the features we want to extract',
                        default = ['Edginess',"avg(CFP⊖bckgnd÷YFP⊖bckgnd)",
                                   'centroid',
                                   "CFP⊖bckgnd", "POL", "POL entropy",
                                   "YFP⊖bckgnd", "area",
                                    "area_convex", "axis_major_length", 
                                    "axis_minor_length",
                                    "feret_diameter_max", "inertia_tensor",
                                    "perimeter_crofton"])


    return parser.parse_args()

def json2matlab(list_of_excels, saving_folder,
                list_of_features ):
    
   
    # Create folder if it doesn't exist
    ensure_directory_exists(saving_folder)
   
    # Check if the variable is a list
    if not isinstance(list_of_excels, list):
        # Initialize an empty list to store the results
        new_list = []
        list_comma = list_of_excels.split(',')
        # print('\nlist_comma = ', list_comma)
        for l in list_comma:
            new_list.append(str(l))
        list_of_excels = new_list
        
    
   
    for path_to_excel in list_of_excels:
        print('Path to metadata xl: ',path_to_excel)
        path_to_excel = path_to_excel.replace("[", "").replace("]", "")
      
        #get parent name 
        parent_path = Path(path_to_excel).parent
        
        #Get pkl
        pkl_path = get_corrected_pkl_path(str(parent_path))
        print('Path to .pkl: ',pkl_path)
        pkl_df = pd.read_pickle(pkl_path)
        death_time = pkl_df['Death Time']
       
        # create a directory inside saving forlder for each exp
        print('Experiment directory for .mat = ',os.path.join(saving_folder,path_to_excel.split('/')[-2]))
        exp_directory = os.path.join(saving_folder,path_to_excel.split('/')[-2])
        ensure_directory_exists(exp_directory)
        
        # Copy meatadata.xl
        # Copy the Excel file
        destination_file = os.path.join(exp_directory,path_to_excel.split('/')[-1])
        shutil.copyfile(path_to_excel, destination_file)
        
        
      
        # Load metadata from Excel passed as the first argument
        metadata_path = path_to_excel 
        metadata_df = pd.read_excel(metadata_path)


    
        all_data = []
        missing_files = []
    
        # First, check if all feature files exist
        for _, row in metadata_df.iterrows():
            individual_result_folder = row['result_folder']
            # print(individual_result_folder)
            feature_file_path = os.path.join(individual_result_folder, "json", "feature-book.json.bz2")
    
            if not os.path.isfile(feature_file_path):
                missing_files.append(feature_file_path)
    
        # If there are missing files, fail the script
        if missing_files:
            print("Error: The following feature files are missing:")
            for file_path in missing_files:
                print(file_path)
            sys.exit(1)
    
        # Get prefix for pickle file
        result_path = metadata_df.iloc[0]['result_folder']
        # Extract up to "_treat"
        treat_index = result_path.find('_treat')
        # Extract from "EndFrame" to the end
        endframe_index = result_path.find('EndFrame')
        output_file_path = result_path[:treat_index] + result_path[endframe_index:] + '.pkl'
    
        # for each position
        dict_all_positions = {}
        for _, row in tqdm(metadata_df.iterrows(), 
                                  total=metadata_df.shape[0],
                                  desc="Processing"):
            
            
            # Construct the feature_file_path
            ind_row = row['Filename']
            position =  row['Position']
            position_folder = os.path.join(exp_directory,ind_row)
            print('Position folder = ', position_folder )
            # Create a folder for each position
            ensure_directory_exists( position_folder)
            print('Position: ',ind_row)
            individual_result_folder = row['result_folder']
            feature_file_path = os.path.join(individual_result_folder, "json", "feature-book.json.bz2")
    
            # Load features for the current row = current sequence
            features = LoadFromJSON(feature_file_path)
            
           
            dict_feat = {}
            for feat in list_of_features:
                try:
                    # Extract the input feature
                    avg_CFP_by_YFP = features.loc[:, feat]
                    
                except KeyError:
                    feature_names = features.columns.get_level_values(0).unique()
                    print(
                        f"Error: The feature '{feat}' is not available. Available features are: {', '.join(feature_names)}")
                    exit(1)
        
                # Transpose (stored initially frames by cells, want cells by frames)
                avg_CFP_by_YFP = avg_CFP_by_YFP.T
              
                
        
                # Add the Original Cell ID based on the index; in the JSON these are the index and called 'Track Label'
                avg_CFP_by_YFP.insert(0, 'Original Cell ID', avg_CFP_by_YFP.index)
                
                # Read Death time fro; pkl
                pkl_df_position = pkl_df[pkl_df['Position'] == position]
 
        
                
                # avg_CFP_by_YFP.insert(1, 'Death Time', avg_CFP_by_YFP.index)
              
        
            
                
        
                # Repeat the metadata row for each row in desired_feature
                repeated_metadata = pd.DataFrame([row] * avg_CFP_by_YFP.shape[0])
                repeated_metadata['Feature'] = feat
                # Combine the metadata with the features for the current set of cells
                combined_data = pd.concat([repeated_metadata.reset_index(drop=True), 
                                           avg_CFP_by_YFP.reset_index(drop=True), pkl_df_position['Death Time'] ], axis=1)
                # print(pkl_df_position['Original Cell ID'],combined_data['Original Cell ID'])

                # turn data frame into dict & save the dict into a .mat
                # data_dict = {col.replace(' ','_'): combined_data[col].values if type(col) == str else 'Frame_'+str(col):combined_data[col].values for col in combined_data.columns }
                data_dict = {
                        (col.replace(' ', '_') if isinstance(col, str) else 'Frame_' + str(col)): combined_data[col].values 
                        for col in combined_data.columns
                    }
                # print(data_dict.keys())
                print('Feat folder = ',os.path.join(position_folder, feat+'.mat'))
                
                # print(data_dict.keys())
                savemat(file_name = os.path.join(position_folder, feat+'.mat'), 
                        mdict =  data_dict )
                
                
                
if __name__ == "__main__":
    
    args = parse_arguments()
    
    json2matlab(args.list_of_excels, args.saving_folder,
                    args.list_of_features)
    
  
   
   
  
   
