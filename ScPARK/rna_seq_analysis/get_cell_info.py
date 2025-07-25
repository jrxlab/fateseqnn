#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jan  7 14:31:28 2025

@author: mpere
"""
# =============================================================================
# IMPORT
# 
# =============================================================================
import pandas as pd
import os
import re
import numpy as np
# =============================================================================
# FUNCTIONS
# =============================================================================
# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    path_to_excel = '/mnt/nas/10_scRNAseq/PANC_1_KC8/20250115_FateSeq_2_PANC_KC8/PANC_1_KC8_Seq_cells_info.xlsx'
    path_to_excel_final = '/mnt/nas/10_scRNAseq/PANC_1_KC8/20250115_FateSeq_2_PANC_KC8/PANC_1_KC8_Seq_cells_info_completed.xlsx' 
    parent_directory = '/mnt/nas/02_Analyzed_data/Image_analysis'
    df_xl = pd.read_excel(path_to_excel)
   
    df_xl['Sample Name'] = [df_xl['Sample Name'].loc[i].replace(' ','') for i in df_xl.index]
    df_xl.index = df_xl['Sample Name']
    # Get date from sample Name column
    dates = list(set([name.split('_')[0] for name in df_xl['Sample Name']]))
    
    # Get all microdissection_cell_selection xl sheets corresponding to these dates
    date_to_folders = {}
    folder_to_xlsx_files = {}
    folder_to_prediction_pkl_files = {}
    for date in dates:
        # List all folders in the directory starting with the date
        dir_path = os.path.join(parent_directory,date[:4])
        matching_folders = [
            folder for folder in os.listdir(dir_path)
            if os.path.isdir(os.path.join(dir_path, folder)) and folder.startswith(date) and 'LCMM' in folder
        ]
        if len(matching_folders)>0:
            # Get microdissection_cell_selection.xlsx inside each folder
            folder_path = os.path.join(dir_path, matching_folders[0])
        
            # Check if it's a folder
            if os.path.isdir(folder_path):
                # Find .xlsx files with "microdissection_cell_selection" in their names
                matching_files = [
                    file for file in os.listdir(folder_path)
                    if file.endswith(".xlsx") and "microdissection_cell_selection" in file
                ]
                
                # If there are matching files, add them to the dictionary
                if matching_files:
                    folder_to_xlsx_files[date] = [
                        os.path.join(folder_path, file) for file in matching_files
                    ][0]
                    
                # Find .xlsx files with "microdissection_cell_selection" in their names
                matching_files_pkl = [
                    file for file in os.listdir(folder_path)
                    if file.endswith(".pkl") and "predictions_1h_HeLa_PANC_fold_4" in file
                ]
                
                # If there are matching files, add them to the dictionary
                if matching_files_pkl:
                    folder_to_prediction_pkl_files[date] = [
                        os.path.join(folder_path, file) for file in matching_files_pkl
                    ][0]
         
    
    
 
    # For each date:
    nb_cell_not_CT = 0
    nb_cell_captured_in_total = 0
    for date, xl_uDIS in  folder_to_xlsx_files.items():
        print(f"Date: {date}")
        print(F"Matching .xlsx Files:{xl_uDIS}")
        # Open microdissection_xl
        df_xl_uDIS = pd.read_excel(xl_uDIS)
        df_xl_uDIS.index =  df_xl_uDIS['Unique ID']
        # Fo each cell id in df-xl, find the info necessary
        if date[:4]>'2024':
            list_columns_to_copy = ['Cell response phenotype (hi, lo)',
                                    'last-4-frame_mean_slope (a.u.)',
                                    'Overall experiment quality (good, ok)',	'Cell Specific Notes (LCMM)']
            corresponding_name_in_uDIS_xl = ['Cell response phenotype (hi, lo)', 'slope_mean_four_last_frames',
                                             'Overall experiment quality (good, ok)',	'Cell Specific Notes (LCMM)'
                                             ]
            # gather all cells starting with this date
            cells_captured_this_date = [df_xl['Sample Name'].loc[i].replace(" ", "") for i in df_xl.index if df_xl['Sample Name'].loc[i].startswith(date)]
            
            # Filter rows where 'Unique ID' is in the list 'cells_captured_this_date'
            df_xl_uDIS_filtered = df_xl_uDIS[df_xl_uDIS['Unique ID'].isin(cells_captured_this_date)]
            nb_cell_not_CT += df_xl_uDIS_filtered.shape[0]
            nb_cell_captured_in_total += len(cells_captured_this_date)

            # Check that the capsule number cell matches
            for cell in df_xl_uDIS_filtered.index:
                cell_id = df_xl_uDIS_filtered['Unique ID'].loc[cell]
                cell_in_final_xl = df_xl[df_xl['Sample Name']== cell_id+' ']
                if len(cell_in_final_xl) == 0:
                    cell_in_final_xl = df_xl[df_xl['Sample Name']== cell_id]
                
                
                # Match all letters
                letters_during = ''.join(re.findall(r'[a-zA-Z]', df_xl_uDIS_filtered['Capsule Number'].loc[cell]))
                # Match all numbers
                numbers_during = ''.join(re.findall(r'[0-9]', df_xl_uDIS_filtered['Capsule Number'].loc[cell]))
                
                # Match all letters
                letters_post = ''.join(re.findall(r'[a-zA-Z]', df_xl['Capsule Number'].loc[cell]))
                # Match all numbers
                numbers_post = ''.join(re.findall(r'[0-9]', df_xl['Capsule Number'].loc[cell]))
                
                if letters_during != letters_post or numbers_during!= numbers_post:
                    print(f'Cell {cell_id} deleted, wrong well')
                    print('Well during uDIS = ', df_xl_uDIS_filtered['Capsule Number'].loc[cell])
                    print('Well post uDIS = ', cell_in_final_xl['WELL ID of Sequencing 96w-PLATE'].to_list())
                    df_xl_uDIS_filtered =  df_xl_uDIS_filtered.drop(index=cell)
                    
                # Find the index of the row where 'Unique ID' matches
                row_index_in_df_xl = df_xl.index[df_xl['Sample Name'] ==  cell_id].tolist()
                for col_total, col_uDIS in zip( list_columns_to_copy, corresponding_name_in_uDIS_xl):
                        
                        df_xl.loc[row_index_in_df_xl,col_total] = df_xl_uDIS_filtered.loc[cell,col_uDIS]
                        
                # Find all columns starting with 'FRET Frame'
                fret_columns = [col for col in df_xl_uDIS_filtered.columns if col.startswith('FRET Frame')]
                for fret_col in fret_columns:
                    df_xl.loc[row_index_in_df_xl,fret_col] = df_xl_uDIS_filtered.loc[cell,fret_col]

                
                    
        else:
            df_prediction_pkl = pd.read_pickle(folder_to_prediction_pkl_files[date])
            print('hahah',df_prediction_pkl.index)
            
            # gather all cells starting with this date
            cells_captured_this_date = [df_xl['Sample Name'].loc[i].replace(" ", "") for i in df_xl.index if df_xl['Sample Name'].loc[i].startswith(date)]

            # Check if the  cell is in df_xl_uDIS
            # Filter rows where 'Unique ID' is in the list 'cells_captured_this_date'
            df_xl_uDIS_filtered = df_xl_uDIS[df_xl_uDIS['Unique ID'].isin(cells_captured_this_date)]
            nb_cell_not_CT += df_xl_uDIS_filtered.shape[0]
            nb_cell_captured_in_total += len(cells_captured_this_date)
            # print('index',df_xl_uDIS_filtered.index)
            # print(' df_xl_uDIS_filtered ', df_xl_uDIS_filtered.index)
            # Check that the capsule number cell matches
            for cell in df_xl_uDIS_filtered.index:
              
                cell_id = df_xl_uDIS_filtered['Unique ID'].loc[cell]
                # print(cell, cell_id,df_xl[df_xl['Sample Name']== cell_id]['Sample Name'])
                cell_in_final_xl = cell_id
                # cell_in_final_xl = df_xl[df_xl['Sample Name']== cell_id]['Sample Name'].iloc[0]
                
                # print(  cell_id,cell_in_final_xl)
                sample_name = cell_id+' '
                if len(cell_in_final_xl) == 0:
                    cell_in_final_xl = df_xl[df_xl['Sample Name']== cell_id]
                    sample_name = cell_id
                
                
                # Match all letters
                # print( df_xl['WELL ID of Sequencing 96w-PLATE'].index)
                # print(cell,df_xl_uDIS_filtered.columns,df_xl_uDIS_filtered['Capsule Number'].loc[cell])
                letters_during = ''.join(re.findall(r'[a-zA-Z]', df_xl_uDIS_filtered['Capsule Number'].loc[cell]))
                # Match all numbers
                numbers_during = ''.join(re.findall(r'[0-9]', df_xl_uDIS_filtered['Capsule Number'].loc[cell]))
                
                # Match all letters
                letters_post = ''.join(re.findall(r'[a-zA-Z]',  df_xl['WELL ID of Sequencing 96w-PLATE'].loc[cell]))
                # Match all numbers
                numbers_post = ''.join(re.findall(r'[0-9]',  df_xl['WELL ID of Sequencing 96w-PLATE'].loc[cell]))
                
                # print( letters_during,    numbers_during,letters_post,numbers_post , df_xl['WELL ID of Sequencing 96w-PLATE'].loc[cell],df_xl_uDIS_filtered['Capsule Number'].loc[cell] )
                # print(cell)
                # print( df_xl.loc[cell,:])
                # print( df_xl_uDIS_filtered.loc[cell,:])
                
                if letters_during != letters_post or numbers_during!= numbers_post:
                    
                    if not 'bis' in  df_xl['WELL ID of Sequencing 96w-PLATE'].loc[cell]:
                        print(f'Cell {cell_id} deleted, wrong well')
                        print('Well during uDIS = ', df_xl_uDIS_filtered['Capsule Number'].loc[cell])
                        print('Well post uDIS = ',df_xl['WELL ID of Sequencing 96w-PLATE'].loc[cell])
                        df_xl_uDIS_filtered =  df_xl_uDIS_filtered.drop(index=cell)
                    
                    
                # Find the index of the row where 'Unique ID' matches
                row_index_in_df_xl = df_xl.index[df_xl['Sample Name'] ==  sample_name].tolist()
                # print('bef',df_xl.loc[row_index_in_df_xl,'Cell response phenotype (hi, lo)'],df_xl_uDIS_filtered.loc[cell,'Predicted Phenotype'])
                if df_xl_uDIS_filtered.loc[cell,'Predicted Phenotype'] == 'S':
                    df_xl.loc[row_index_in_df_xl,'Cell response phenotype (hi, lo)'] = 'hi' 
                elif df_xl_uDIS_filtered.loc[cell,'Predicted Phenotype'] == 'T':
                    df_xl.loc[row_index_in_df_xl,'Cell response phenotype (hi, lo)'] = 'lo' 
                else:
                    df_xl.loc[row_index_in_df_xl,'Cell response phenotype (hi, lo)'] = np.nan
                # print(df_xl.loc[row_index_in_df_xl,'Cell response phenotype (hi, lo)'],df_xl_uDIS_filtered.loc[cell,'Predicted Phenotype'])
                df_xl.loc[row_index_in_df_xl,'Cell Specific Notes (LCMM)'] =    df_xl_uDIS_filtered.loc[cell,'Comment']
                
                # Find  'last-4-frame_max_slope (a.u.)' and FRET frames
                df_prediction_pkl['Unique ID'] = [str(date).replace('-','')+'_'+tot+'_'+pos+'_'+str(ocid) for date,tot,pos,ocid in zip(df_prediction_pkl['Date'],
                                                                                                             df_prediction_pkl['Time of Treatment'],
                                                                                                             df_prediction_pkl['Position'],
                                                                                                             df_prediction_pkl['Original Cell ID'])]
        
                row_index_in_pkl = df_prediction_pkl.index[df_prediction_pkl['Unique ID'] ==  sample_name.replace(' ',"")].tolist()
                
                # print('bef', df_xl.loc[row_index_in_df_xl,'last-4-frame_max_slope (a.u.)'])
                
                # print('val to insert',df_prediction_pkl.loc[row_index_in_pkl,'slope_mean_four_last_frames'])
              
                df_xl.loc[cell,'last-4-frame_mean_slope (a.u.)'] = df_prediction_pkl['slope_mean_four_last_frames'].loc[row_index_in_pkl[0]]
                
                # if df_prediction_pkl['slope_mean_four_last_frames'].loc[row_index_in_pkl[0]] :
        
                if df_prediction_pkl['Label_slope_mean_four_last_frames'].loc[row_index_in_pkl[0]] == 'Tolerant':
                    df_xl.loc[cell,'Cell response phenotype (hi, lo)'] = 'lo'
                elif df_prediction_pkl['Label_slope_mean_four_last_frames'].loc[row_index_in_pkl[0]] == 'Sensitive':
                    df_xl.loc[cell,'Cell response phenotype (hi, lo)'] = 'hi'
                else:
                    df_xl.loc[cell,'Cell response phenotype (hi, lo)'] = np.nan
                df_xl.loc[cell,'last-4-frame_mean_slope (a.u.)'] = df_prediction_pkl['slope_mean_four_last_frames'].loc[row_index_in_pkl[0]]
                # print('test2',df_xl.loc[row_index_in_df_xl,:])
                # print('aft', df_xl.loc[cell,'last-4-frame_max_slope (a.u.)'])
                raw_fret_columns = [i for i in  df_prediction_pkl.columns if type(i) == int]
                # print(raw_fret_columns)
                df_xl['ICRP Trajectory/ (FRET Ratio, [a.u.]) - processed for slope'] = np.nan
                for col in raw_fret_columns[:-1]:
                    # print( 'b',df_prediction_pkl.loc[ row_index_in_pkl,f'slope_{col}'])
                    # print(row_index_in_df_xl[0])
                    # print(sample_name, col,df_prediction_pkl[f'slope_{col}'].loc[ row_index_in_pkl[0]] )
                    # print(df_xl.loc[row_index_in_df_xl,:])
                    df_xl.loc[cell,f'FRET Frame {col}'] = df_prediction_pkl[f'slope_{col}'].loc[ row_index_in_pkl[0]]
                
                
    
    df_xl.to_excel(path_to_excel_final)
    # df_xl = pd.read_excel(path_to_excel, index_col=0)    
