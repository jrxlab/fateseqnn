#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Aug  1 10:39:46 2025

@author: mpere
"""
import os
import configparser
from datetime import datetime
import pandas as pd
import numpy as np


def get_path_to_image_analysis_and_cell_lines():
    home_dir = os.environ.get('HOME', "~")
    # Get config gui file
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
        
    
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    # print( config_glow_file)
    print(home_dir)
    print(os.path.join(current_folder, config_glow_file))
    config_glow.read(os.path.join(current_folder, config_glow_file))
    config_glow.read(config_glow_file)
    analyzed_images_folder = config_glow.get('Paths','path_to_analyzed_LCM_folder')
    cell_line_list = dict(config_glow.items('CellLines'))
    
    return analyzed_images_folder, cell_line_list.values()

def longest_string(lst):
    '''
    Return the element of the list lst with the longest length.

    Parameters
    ----------
    lst : TYPE
        DESCRIPTION.

    Returns
    -------
    TYPE
        DESCRIPTION.

    '''
    if not lst:
        return None  # Return None if the list is empty
    return max(lst, key=len)
def get_corrected_pkl_path(result_path):
    '''
    Get the .pkl with the biggest number of '_corrected" in it inside result_path."

    Parameters
    ----------
    result_path : TYPE
        DESCRIPTION.

    Raises
    ------
    ValueError
        DESCRIPTION.

    Returns
    -------
    pkl_path : TYPE
        DESCRIPTION.

    '''

 
    list_corrected_pkl = [os.path.join(result_path,f) for f in os.listdir(result_path) if f.endswith('corrected*.pkl') ]
    
    if len(list_corrected_pkl)>0 :
       pkl_path =  longest_string(list_corrected_pkl)
    else:
       list_pkl = [os.path.join(result_path,f) for f in os.listdir(result_path) if f.endswith('.pkl') and f.startswith('20') ]
       pkl_path =  longest_string(list_pkl)
       if pkl_path:
           if os.path.exists(pkl_path):
               return pkl_path
           else:
               print(f'No pkl in {result_path}')
               return None
       else:
           print(result_path)
           print(pkl_path)
           multiple_analysis_folder = [os.path.join(result_path,f) for f in os.listdir(result_path) if '.' not in f]
           if len(multiple_analysis_folder)>0: 
               choose_first_folder_path = multiple_analysis_folder[0]
               pkl = get_corrected_pkl_path(choose_first_folder_path)
               return pkl
           else:
               return None
           print(pkl)
           
            
    
        
        
def count_phenotype_from_pkl_df(pkl_df):
    # print(pkl_df['Death Time'])
    pkl_df['Death Time'] = pkl_df['Death Time'].astype(float)
    disc = pkl_df[np.isnan(pkl_df['Death Time'])].shape[0]
    t = pkl_df[pkl_df['Death Time']==np.inf].shape[0]
    div = pkl_df[pkl_df['Death Time']<0].shape[0]
    s = pkl_df[(pkl_df['Death Time']!= np.inf) & (pkl_df['Death Time']>0)].shape[0]
    total = pkl_df.shape[0]
    return total,t, s, div, disc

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
        print(f"Multiple matching .xlsx files found, {matches[0]} returned.")
        return pd.read_excel(matches[0], header = 0)
    else:
        return pd.read_excel(matches[0], header = 0)
if __name__ == "__main__":
    analyzed_images_folder, cell_line_list = get_path_to_image_analysis_and_cell_lines()
    
    now = datetime.now()
    current_date = now.strftime("%Y/%m/%d")
    text_to_be_saved = f"Cell count - {current_date}\n"
    
    
    # Get year folder
    year_dirs = [ d for d in os.listdir(analyzed_images_folder)
    if os.path.isdir(os.path.join(analyzed_images_folder, d))
    ]
    for year_folder in year_dirs:
        print('Year: ', year_folder)
        text_to_be_saved = text_to_be_saved + f"\n\n[{year_folder}]"
    # Get all directories with LCMM and LCM names
        year_folder_path = os.path.join(analyzed_images_folder,year_folder)
        
        for cell_line in cell_line_list :
            text_to_be_saved = text_to_be_saved + f"\n//{cell_line}//\n"
            print('Cell Line:', cell_line)
            LCM_list = [os.path.join(year_folder_path,LCM_exp) for LCM_exp in os.listdir(year_folder_path) if ('_LCM_' in LCM_exp) and (cell_line in LCM_exp)]
            LCMM_list = [os.path.join(year_folder_path,LCMM_exp) for LCMM_exp in os.listdir(year_folder_path) if ('_LCMM_' in LCMM_exp) and (cell_line in LCMM_exp)]
        # For LCM
            text_to_be_saved = text_to_be_saved + "LCM:\n"
            lcm_s_cell = 0
            lcm_t_cell = 0
            lcm_disc_cell = 0
            lcm_div_cell = 0
            for lcm_exp_path in LCM_list:
                # get corrected pkl
                pkl_lcm = get_corrected_pkl_path(lcm_exp_path)
                print('Reading ',lcm_exp_path)
                if pkl_lcm :
                    pkl_df = pd.read_pickle(pkl_lcm)
                    total,t, s, div, disc = count_phenotype_from_pkl_df(pkl_df)
                    lcm_s_cell += s
                    lcm_t_cell += t
                    lcm_disc_cell += disc
                    lcm_div_cell += div
                
            lcm_cell_total = lcm_disc_cell + lcm_s_cell + lcm_t_cell + lcm_div_cell
            text_to_be_saved = text_to_be_saved + f"Total: {lcm_cell_total} cells.\nSensitive: {lcm_s_cell} cells.\nTolerant: {lcm_t_cell} cells.\nDividing: {lcm_div_cell} cells.\nDiscarded: {lcm_disc_cell} cells.\n"
        
        
        # For LCMM
            text_to_be_saved = text_to_be_saved + "-\nLCMM:\n"
            lcmm_disc_cell = 0
            lcmm_cell_total = 0
            pred_s_and_isolated = 0
            pred_t_and_isolated = 0
            for lcmm_exp_path in LCMM_list:
                # get corrected pkl
                
                pkl_lcmm = get_corrected_pkl_path(lcmm_exp_path)
                print('Reading ',lcmm_exp_path)
                if pkl_lcmm:
                    pkl_df = pd.read_pickle(pkl_lcmm)
                    total,t, s, div, disc = count_phenotype_from_pkl_df(pkl_df)
                    lcmm_disc_cell += disc
                    lcmm_cell_total += total            
                    # read microdissection_cell_selection + get number of isolated cells
                    udis_selection_df = find_unique_microdissection_file(lcmm_exp_path)
                    if  type(udis_selection_df)!=list:
                        # print(udis_selection_df['Capsule Number'].fillna('').astype(str).str.strip())
                        # print(list(udis_selection_df.columns))
                        # print('Capsule Number' in udis_selection_df.columns)
                        if 'Capsule Number' in udis_selection_df.columns:
                            cells_selected_df = udis_selection_df[udis_selection_df['Capsule Number'].fillna('').astype(str).str.strip()!='']
                        elif 'Capsule Number ' in udis_selection_df.columns:
                            cells_selected_df = udis_selection_df[udis_selection_df['Capsule Number '].fillna('').astype(str).str.strip()!='']
                        else:
                            cells_selected_df = udis_selection_df[udis_selection_df['WELL ID of Sequencing 96w-PLATE'].fillna('').astype(str).str.strip()!='']
                        pred_t = cells_selected_df[cells_selected_df['Predicted Phenotype'] == 'T'].shape[0]
                        pred_s = cells_selected_df[cells_selected_df['Predicted Phenotype'] == 'S'].shape[0]
                        pred_s_and_isolated += pred_s
                        pred_t_and_isolated += pred_t
                   
                 
            text_to_be_saved = text_to_be_saved + f"Total: {lcmm_cell_total} cells.\nDiscarded: {lcmm_disc_cell} cells.\nPred. Sensitive and Isolated: {pred_s_and_isolated} cells.\nPred. Tolerant and Isolated: {pred_t_and_isolated} cells.\n"
    
    # Save to a text file
    with open(os.path.join(analyzed_images_folder,"cell_count.txt"), "w") as file:
        file.write(text_to_be_saved)