# -*- coding: utf-8 -*-
"""
Created on Wed Jan 31 12:24:41 2024

@author: mpere
"""

# =============================================================================
# IMPORT
# =============================================================================
import pandas as pd
import os
import numpy as np
import matplotlib.pyplot as plt
import copy
import post_processing.analysis.analyze_trajectories as analyzeTrajectories
import configparser
import re
import os

#import ast

# =============================================================================
# FUNCTIONS
# =============================================================================
def read_pkl_and_process_traj(pathway_pickle_file, config_path_process_traj,
                               keep_all_wells = True, wells_to_keep = None):

    # Get processing arguments
    config = configparser.ConfigParser()
    config.read(config_path_process_traj)
    # Time step between frames
    time_step = config.getint('TimeInMinutes', 'time_step')

    # Read pkl
    total_df = pd.read_pickle(pathway_pickle_file)
    df_all_exp, fig_args =\
        analyzeTrajectories.process_traj_all_wells(total_df, config_path_process_traj)


    # Keep only tolerant & sensitive cells
    df_all_exp = df_all_exp[df_all_exp.phenotype != 'Discarded']
    df_all_exp = df_all_exp[df_all_exp.phenotype != 'Lost']

    name_cell_type = 'Cell Type'
    if name_cell_type not in  list(df_all_exp.columns):
        name_cell_type = 'Cell Line'

    # List columns_to_keep
    list_columns_to_keep = ['phenotype',
     'fate',
     'death_time_indice',
     'death_time_in_min',
     'phenotype_color',
     'fate_color',
     'Folder',
     'Filename',
     'Date',
     'Scientist',
     'Time of Treatment',
     'Time of Acquisition',
     'Hypothesis',
     'Assay',
     'Well',
     'Position',
     name_cell_type,
     'Clone',
     'Treatment',
     'Dose',
     'Unit',
     'Control Well',
     'Cell Event Filter',
     'Treatment2',
     'Dose2',
     'Unit2',
     'result_folder',
     'Original Cell ID',
     'Death Time'] + ['k','slope_max','slope_mean_four_last_frames'] + [col for col in df_all_exp.columns if 'plot_traj' in str(col)] 

    df_all_exp = df_all_exp.loc[:,list_columns_to_keep]
    df_all_exp.insert(2,'Cell_Type_Treatment_Dose',
                      [df_all_exp[name_cell_type].iloc[i]+'_'+str(df_all_exp['Treatment'].iloc[i])+'_'+ str(df_all_exp['Dose'].iloc[i]) for i in range(df_all_exp.shape[0])])

    dict_time_column_names = {col:'T='+str(time_step*int(re.search(r'\d+',col).group()))+'min'\
                              for col in df_all_exp.columns if 'plot_traj' in col}



    # Rename the columns using the dictionary
    df_all_exp.rename(columns=dict_time_column_names, inplace=True)
    print( keep_all_wells)
    if not keep_all_wells:
       print(wells_to_keep)
       df_all_exp = df_all_exp[df_all_exp['Well'].isin(wells_to_keep)]




    return df_all_exp

def split_all_exp_df_into_drug_dose_df(df_all_exp):
    #get Treatment dose
    treatment_dose_list = df_all_exp['Well'].drop_duplicates()
    df_dict = {treat_dose:df_all_exp[df_all_exp['Well']== treat_dose] for treat_dose in treatment_dose_list}
    return df_dict

def save_dict_of_df_as_tsv(df_dict, saving_folder_pathway):
    for k,v in df_dict.items():
        v.to_csv(saving_folder_pathway+'CFP_YFP_'+k+'.tsv', na_rep = 'NaN',sep = '\t')


def create_folder_if_not_exists(folder_path):
    # Check if the folder exists
    if not os.path.exists(folder_path):
        # Create the folder
        os.makedirs(folder_path)
        print(f"Folder '{folder_path}' created.")
    else:
        print(f"Folder '{folder_path}' already exists.")

# this is overkill most likely, let's talk
#def str_to_bool(s):
#    try:
#        return ast.literal_eval(s)
#    except (SyntaxError, ValueError):
#        return None  # Handle the case when the string is not a valid boolean representation

def pkl_to_tsv(exp_to_analyse_config_path, config_path_process_traj):


    # Load pathways to experiments:
    # Create a ConfigParser object
    config_msb = configparser.ConfigParser()


    config_msb.read(exp_to_analyse_config_path)
    # Create saving folder
    saving_folder = config_msb.get('SavingFolder','saving_folder')


    exp_info_dict = dict(config_msb.items('PathwaysExperimentalData'))



    for exp_name, exp_info in exp_info_dict.items():
        print(exp_name)
        pathway, keep_all_wells, wells_to_keep  = exp_info.split(',')
        wells_to_keep = wells_to_keep[1:-1].split(' ')
        #keep_all_wells = str_to_bool(keep_all_wells)
        keep_all_wells = True
        # Read pkl file
        df = read_pkl_and_process_traj(pathway_pickle_file = pathway,
                                       config_path_process_traj = config_path_process_traj,
                                       keep_all_wells = keep_all_wells,
                                       wells_to_keep = wells_to_keep)

        # Sort according to Treatement + dose
        df_dict = split_all_exp_df_into_drug_dose_df(df)


        create_folder_if_not_exists(saving_folder)

        # get experiment name
        exp_name = pathway.split('/')[-1].split('.')[0]

        # Create a folder for it
        saving_folder_exp = saving_folder + '/' + exp_name + '/'
        create_folder_if_not_exists(saving_folder_exp )
        save_dict_of_df_as_tsv(df_dict = df_dict,
                               saving_folder_pathway =  saving_folder_exp)


        # Plot all exp data
        fig,ax = plt.subplots(1,1)
        for i in range(df.shape[0]):
            if df.phenotype.iloc[i] == 'Tolerant':
                ax.plot(df.iloc[i,31:], c = df.phenotype_color.iloc[i])
        for i in range(df.shape[0]):
            if df.phenotype.iloc[i] == 'Sensitive':
                ax.plot(df.iloc[i,31:], c = df.phenotype_color.iloc[i])
        fig.suptitle(exp_name)

if __name__ == "__main__" :
    plt.close('all')
    pkl_to_tsv(exp_to_analyse_config_path = '/home/jrxlab/Workspace/01-Software/fateseq/post_processing/matlab_utilities/config_pkl2tsv.ini',
               config_path_process_traj = '/home/jrxlab/Workspace/01-Software/fateseq/post_processing/matlab_utilities/config_plot_py2mat.ini')
