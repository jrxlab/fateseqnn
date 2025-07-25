#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu May 22 12:31:32 2025

@author: mpere
"""

# =============================================================================
# IMPORT
# =============================================================================
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
import os
import numpy.ma as ma
import random
import pickle
from matplotlib.ticker import FormatStrFormatter
 

# =============================================================================
# FUNCTIONS# 
# =============================================================================
def ensure_directory_exists(data_pathway):
    """
    Check if data_pathway exits and if it doesn't create it.

    Parameters
    ----------
    data_pathway : str
        Pathway to folder to be created

    Returns
    -------
    None.

    """
    # Check if the directory exists
    if not os.path.exists(data_pathway):
        # Directory does not exist, so create it
        os.makedirs(data_pathway)
        print(f"Directory '{data_pathway}' created.")
def z_score(cell1,cell2, mean,std):
    """
    Compute z score between two cells

    Parameters
    ----------
    cell1 : numpy vector or float
        cell 1 value.
    cell2 : numpy vector or float
        cell 2 value.
    mean : numpy vector or float
            mean value for all cells.
    std : numpy vector or float
            std value for all cells.
    Returns
    -------
    numpy vector or float
        z score.
"""
    
    z1 = (cell1 - mean) / std
    z2 = (cell2 - mean) / std
    z_distance = abs(z1 - z2)
    return z_distance

def similarity_score(cell1,cell2):
    """
    Compute similarity score between two cells

    Parameters
    ----------
    cell1 : numpy vector or float
        cell 1 value.
    cell2 : numpy vector or float
        cell 2 value.

    Returns
    -------
    numpy vector or float
        similarity score.

    """
    # 
    return 1 - abs(cell1 - cell2) / (abs(cell1) + abs(cell2) + 1e-8)

def find_sister_cells(ratio_df):
    """
    Identify sister cells and attribute a sister cell group number.

    Parameters
    ----------
    ratio_df : pandas DataFrame,
        df containing pickle values..

    Returns
    -------
    groups_sisters : Dict
       Keys: sister gorup number.
       Values: sister indices in original pickle.

    """
    i = 0
    frames_number = [col for col in ratio_df.columns if type(col)==int]

    
   
    
    ind_group = 0
    groups_sisters = {0:[]}
    
    first_frame = frames_number[0]
    
    # id sister cells
    for i, (ind_row, row) in enumerate(ratio_df.iterrows()):
        if i< ratio_df.shape[0]-1:
            next_ind = ratio_df.index[i+1]
            if ratio_df.loc[next_ind, first_frame] == row[first_frame]:
                groups_sisters[ind_group]= groups_sisters[ind_group] + [ind_row, next_ind]
                # ind_group +=1
                # groups_sisters[ind_group] = []
            else:
                ind_group +=1
                groups_sisters[ind_group] = []
        
    # Remove entries with empty lists
    groups_sisters = {k: v for k, v in groups_sisters.items() if v}
    
    # Remove double entry
    for k,v in groups_sisters.items():
        groups_sisters[k] =  list(set(v))
        # print(f'{k}: { groups_sisters[k]}')   
    
    # Renumber keys from 1 to n
    groups_sisters = {i + 1: v for i, v in enumerate(groups_sisters.values())}
    return groups_sisters
    

def plot_lineage(df, figure_folder):
    """
    For each drug dose used, reconstruct lineage trajectories using fluorescent trajectories saved in df.
    Attribute a sister group number.
    
    A lineage trajectory starts with the same values for each cell (sister group number - 0.4). 
    Each time there is a division (the two sister cells fluorescent trajectories diverged), 
    the values of the lineage vector for the second cell change starting from the division frame.
    The computation is done backward starting from the end of trajectory where all the sister cells have a different value between [sister_group -0.4, sister_group + 0.4].
    
    The cell lineage is plotted in a figure, each subplot represents a drug dose and saved in 
    Figures/F_correlation_sister_cells.

    Parameters
    ----------
    df : pandas DataFrame,
        df containing pickle values.
    figure_folder : str,
        Path to Figures folder.

    Returns
    -------
    fig : matplotlib fig
        Cell lineage figure.
    axs : Matplotlib subplot axs.
        List of Cell lineage subplot axes.
    dict_lineage_cell : Dict,
        Keys: cell indices in original pickle.
        Values: Dict with sister group, list of sister indices, raw fluorescent trajectories
                lineage_traj', 'fate', 'death_time' and corresponding color.

    """
    # Get sisters cells per Well
    doses = list(df.Dose.drop_duplicates())
    
    # Get frame names
    frames_number = [col for col in df.columns if type(col)==int]
    
    group_total = {}
    
    dict_lineage_cell = {}
    fig, axs = plt.subplots(1,len(doses), figsize = (15,8))
    for dose, col_plot in zip(doses, range(len(doses))):
        group_per_dose = {}
        axs[col_plot].set_title(dose, fontweight ='bold')
        df_dose = df[df.Dose == dose]
      
        df_dose = df_dose[~np.isnan(df_dose['Death Time']) ]
     
        print('\ndose: ', dose)
 
        # Id different group of sisters cells
        groups_ratio = find_sister_cells(df_dose)
        
        
    
        # For each group
        for (group, sisters_ind) in groups_ratio.items():
            dict_per_group = {}
            
            min_val = group - 0.4
            max_val = group + 0.4            
            x_values = frames_number
            nb_sister_cells = len(sisters_ind)
            dict_per_group['sisters_ind'] = sisters_ind
            
            values = np.linspace(min_val,max_val,nb_sister_cells)
             # Get trajetcories
            traj_sisters = df_dose.loc[sisters_ind,frames_number].to_numpy()
            traj_lineage = np.ones(df_dose.loc[sisters_ind,frames_number].shape) * values[:, np.newaxis]

            for col in frames_number[::-1]:
                
                for i_cell in range(len(sisters_ind)):
                    
                    
                     
                     for j_cell in range(len(sisters_ind)):
                         if traj_sisters[j_cell,col]==traj_sisters[i_cell, col]:
                             traj_lineage[j_cell, col] = traj_lineage[i_cell, col]
                     death_time_i = df_dose.loc[sisters_ind[i_cell], 'Death Time']
                     if death_time_i == np.inf:
                         color_i = 'blue'
                         fate_i = 'Tolerant'
                     elif np.isnan(death_time_i):
                         color_i = 'grey'
                         fate_i = 'Discarded'
                     else:
                         color_i = 'red'
                         fate_i = 'Sensitive'
                     dict_lineage_cell[sisters_ind[i_cell]] = {'group':group,
                                                            'sisters_ind': sisters_ind,
                                                            'raw_traj':traj_sisters[i_cell],
                                                            'lineage_traj':traj_lineage[i_cell],
                                                            'fate':fate_i,
                                                            'death_time': death_time_i,
                                                            'color':color_i}
            dict_per_group['traj_lineage'] = traj_lineage
            dict_per_group['raw_traj'] =  traj_sisters
            
            
            for i in range(len(sisters_ind)):
                 ind_cell_i = sisters_ind[i]
                 death_time_i = df_dose.loc[ind_cell_i, 'Death Time']
                 if death_time_i == np.inf:
                     color_i = 'blue'
                 elif np.isnan(death_time_i):
                     color_i = 'grey'
                 else:
                     color_i = 'red'
                 axs[col_plot].plot(x_values, traj_lineage[i,:], color_i)
                 axs[col_plot].text(x_values[-1], traj_lineage[i,-1], ind_cell_i, fontsize = 5 )
         
                 if color_i =='red':
                     axs[col_plot].scatter(death_time_i, traj_lineage[i,int(death_time_i)], color = 'k', marker = 'x')
                 
                       
                      
                    
            axs[col_plot].set_yticks(np.arange(1,list(groups_ratio.keys())[-1]+1))
            axs[col_plot].set_ylabel('Sister cells group')

      
            # print(df_dose.loc[sisters_ind,frames_number])
            group_per_dose [group] = dict_per_group
        group_total[dose] = group_per_dose
    ensure_directory_exists(os.path.join(figure_folder,'Figure_S_comparison_sister_cells'))
    fig.savefig(os.path.join(figure_folder,'Figure_S_comparison_sister_cells','Figure_lineage.pdf'))

    return fig, axs, dict_lineage_cell

def build_lineage_df(mCH_df,
                     ratio_df,
                     dict_lineage_cell_cherry,
                     dict_lineage_cell_ratio):
    """
    Reconstruct cell lineage and generate a DataFrame containing important values for each sister cells:
        fate and corresponding plotting color, sister group per drug dose, index in original pickle, death time,
        lineage, mCHerry trajectory, CFP/YFP trajectory and derivative of CFP/YFP.

    Parameters
    ----------
    mCH_df : pandas DataFrame,
        contains only mCherry trajectories for sister cells.
    ratio_df : pandas DataFrame,
        contains only CFP/YFP trajectories for sister cells.
    dict_lineage_cell_cherry : dict,
        containes for each sister group, the sister indices in original pickle and lineage values built using mCherry.
    dict_lineage_cell_ratio : dict,
        containes for each sister group, the sister indices in original pickle and lineage values built using CFP/YFP. Use to check consistency between mCherry and CFP/YFP trajectories.

    Returns
    -------
    df_cell : pandas DataFrame,
        Contains important values for each sister cells:
        fate and corresponding plotting color, sister group per drug dose, index in original pickle, death time,
        lineage, mCHerry trajectory, CFP/YFP trajectory and derivative of CFP/YFP.
        DESCRIPTION.

    """
    # Get frame names
    frames_number = [col for col in ratio_df.columns if type(col)==int]
    # generate df from dict_lineage_cell_ratio:
    col_df = ['cell_index','sisters_group','sisters_ind',\
              'fate','death_time','color']+\
            ['lineage_'+str(col) for col in frames_number]+\
            ['mcherry_'+str(col) for col in frames_number]+\
            ['cfp_yfp_'+str(col) for col in frames_number]+\
            ['derivative_cfp_yfp_'+str(col) for col in frames_number[:-1]]
            
        
    # remove discarded cells
    mCH_df = mCH_df[~np.isnan(mCH_df['Death Time'])]
    ratio_df = ratio_df[~np.isnan(ratio_df['Death Time'])]
                           
                           
    df_cell = pd.DataFrame(index = mCH_df.index,
                           columns = col_df)
        
    for (cell_index, mch_row), (cell_ind_2, r_row) in zip(mCH_df.iterrows(), ratio_df.iterrows()):
        death_time_i = mch_row['Death Time']
        if death_time_i == np.inf:
            color_i = 'blue'
            fate_i = 'Tolerant'
        elif np.isnan(death_time_i):
            color_i = 'grey'
            fate_i = 'Discarded'
        else:
            color_i = 'red'
            fate_i = 'Sensitive'
        df_cell.loc[cell_index,'well'] = mch_row['Well']
        df_cell.loc[cell_index,'fate'] = fate_i
        df_cell.loc[cell_index,'dose'] = mch_row['Dose']
        df_cell.loc[cell_index,'color'] = color_i
        df_cell.loc[cell_index,'death_time'] = death_time_i
        df_cell.loc[cell_index,'cell_index'] = cell_index
        df_cell.loc[cell_index, ['mcherry_'+str(col) for col in frames_number]]\
            = mch_row[frames_number].to_numpy()
        df_cell.loc[cell_index, ['cfp_yfp_'+str(col) for col in frames_number]]\
            = r_row[frames_number].to_numpy()
            
        # compute derivative (without smoothing)
        df_cell.loc[cell_index,['derivative_cfp_yfp_'+str(col) for col in frames_number[:-1]]]\
            = np.diff(r_row[frames_number].to_numpy())
            
        if cell_index in list(dict_lineage_cell_ratio.keys()):
            df_cell.loc[cell_index,['lineage_'+str(col) for col in frames_number]]\
                = dict_lineage_cell_ratio[cell_index]['lineage_traj']
            df_cell.loc[cell_index,'sisters_group']\
                = dict_lineage_cell_ratio[cell_index]['group']
            # df_cell.loc[cell_index,'sisters_ind']\
            #    = dict_lineage_cell_ratio[cell_index]['sisters_ind']
    return df_cell



def find_division_time(traj1, traj2, threshold=0):
    diff = np.abs(traj1 - traj2)
    diverged = np.where(diff > threshold)[0]
    return diverged[0] if diverged.size > 0 else None       
# =============================================================================
# MAIN
# =============================================================================

def compare_sister_cells_material(figure_folder,data_folder,
                                  load_data = True):
    """
    Reconstruct cell lineage, identify division time and compare mCherry and CFP/YFP values
    between sisters cells post-division, 2h after division and at the end of experiments.
    Generate all the subplots for the Figure S# on sister correlations.

    Parameters
    ----------
    figure_folder : str,
        Path to Figure folder.
    data_folder : str,
        Path to Data folder.
    load_data : Bool, optional
        True to load directly vectors of mCherry and CFP/YFP value post division 
        for selected cells, False to recompute those values. 
        The default is True.

    Returns
    -------
    None.

    """
  
    # Get the current working directory
    current_directory = Path.cwd()
    
    # Get the parent directory
    current_directory = current_directory.parent.parent
    
    
   # Load pkl
    exp_data_folder = os.path.join(data_folder,'Experimental_data','Comparison_sister_cells_data','Raw_data')
    mCH_df = pd.read_pickle(os.path.join(exp_data_folder,'20250513_LCM_HeLaRIPK3_T05_T10_TREAT-01-mCH_EndFrame47EndFrame478_corrected.pkl'))
    
    ratio_df = pd.read_pickle(os.path.join(exp_data_folder,'20250513_LCM_HeLaRIPK3_T05_T10_TREAT-01_CFP_YFP_EndFrame478.pkl'))
    
    
    
    # Correct death time in ratio df too
    ratio_df['Death Time'] = mCH_df['Death Time']
    
    # Get frame names
    frames_number = [col for col in ratio_df.columns if type(col)==int]
    dict_correlation = {}
    exp_data_folder = os.path.join(data_folder,'Experimental_data','Comparison_sister_cells_data')
   
    
    if load_data:
        df_cell = pd.read_pickle(os.path.join(exp_data_folder,'df_cell.pkl'))
    else:
        fig_ratio, axs_ratio, dict_lineage_cell_ratio = plot_lineage(ratio_df, figure_folder)
        
        fig_cherry, axs_cherry, dict_lineage_cell_cherry = plot_lineage(mCH_df,figure_folder)
        
        # Create summary df
        df_cell =  build_lineage_df(mCH_df,ratio_df,dict_lineage_cell_cherry,dict_lineage_cell_ratio)
        
        df_cell.to_pickle(os.path.join(exp_data_folder,'df_cell.pkl'))
        
    

    print('Nb sister cells = ',df_cell.shape[0])
    print('Nb cells total = ', ratio_df.shape[0])
    
    # Count number of diverging cells
    groups = df_cell.sisters_group.drop_duplicates().to_list()
    doses = list(df_cell['dose'].drop_duplicates())
   
    
    divergent_cells = {}
    for dose in doses:
        df_cell_dose = df_cell[df_cell.dose == dose]
        print('Dose of TRAIL used: ', int(dose))
        print('NB cell total', ratio_df[ratio_df.Dose == dose].shape[0])
        list_div = []
        nb_diverging_cells = 0
        for gr in groups:
            dg = df_cell_dose[df_cell_dose.sisters_group == gr]
            # print(dg)
            # print(dg.fate)
            phen_list = dg.fate.drop_duplicates()
            # print(phen_list)
            if len(phen_list) >=2:
                nb_diverging_cells += len(phen_list)
                list_div+= list(dg.index)
        divergent_cells[dose] = list_div
        print('Nb sister cell per dose', df_cell_dose.shape[0])  
        print('NB diverging cells', nb_diverging_cells)
    for k, v in divergent_cells.items():
        print(f'Dose: {int(k)} - Sister cells indices: {v}')
    

        
    
    
    
   
    

    
   
    if not load_data:
        fig, axs = plt.subplots(2,len(doses), figsize = (18,12))
        axs[1,0].set_ylabel('Compared cell value\nDerivative')
        axs[0,0].set_ylabel('Compared cell value\nmCherry')
        
    
    
    # for i_well, well in enumerate(wells):
    for i_dose, dose in enumerate(doses):
       if not load_data: 
           axs[0,i_dose].set_title(str(int(dose))+' ng/mL of TRAIL', fontweight='bold')
           axs[1,i_dose].set_xlabel('Reference cell C8 level')
           axs[0,i_dose].set_xlabel('Reference cell mCherry level')
       df_cell_well = df_cell[df_cell.dose == dose]
       list_of_sister_groups = df_cell_well.sisters_group.drop_duplicates().to_list()
       
       print('\n\nLoad data',load_data,'\n\n')
       
       if load_data:
           data_path = os.path.join(data_folder,'Experimental_data','Comparison_sister_cells_data')
           # Chargement des fichiers
           with open(os.path.join(data_path, f'diverging_mch_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl'), 'rb') as f:
                diverging_mch_cell_ref_2h_post_div_comp_sis = pickle.load(f)
            
           with open(os.path.join(data_path, f'diverging_mch_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl'), 'rb') as f:
                diverging_mch_cell_comp_2h_post_div_comp_sis = pickle.load(f)
            
           with open(os.path.join(data_path, f'diverging_c8_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl'), 'rb') as f:
                diverging_c8_cell_ref_2h_post_div_comp_sis = pickle.load(f)
            
           with open(os.path.join(data_path, f'diverging_c8_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl'), 'rb') as f:
                diverging_c8_cell_comp_2h_post_div_comp_sis = pickle.load(f)
            
           with open(os.path.join(data_path, f'diverging_c8_cell_ref_post_div_comp_rd_{int(dose)}.pkl'), 'rb') as f:
                diverging_c8_cell_ref_post_div_comp_rd = pickle.load(f)
            
           with open(os.path.join(data_path, f'diverging_c8_cell_comp_post_div_comp_rd_{int(dose)}.pkl'), 'rb') as f:
                diverging_c8_cell_comp_post_div_comp_rd = pickle.load(f)
            
           with open(os.path.join(data_path, f'diverging_mch_cell_ref_post_div_comp_rd_{int(dose)}.pkl'), 'rb') as f:
                diverging_mch_cell_ref_post_div_comp_rd = pickle.load(f)
            
           with open(os.path.join(data_path, f'diverging_mch_cell_comp_post_div_comp_rd_{int(dose)}.pkl'), 'rb') as f:
                diverging_mch_cell_comp_post_div_comp_rd = pickle.load(f)
           
           with open(os.path.join(data_path,f'mch_cell_ref_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               mch_cell_ref_post_div_comp_sis = pickle.load(f)
               # print(mch_cell_ref_post_div_comp_sis)
               
           with open(os.path.join(data_path,f'mch_cell_comp_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               mch_cell_comp_post_div_comp_sis = pickle.load(f)
               # print(mch_cell_comp_post_div_comp_sis)
               
               
           with open(os.path.join(data_path,f'mch_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               mch_cell_ref_2h_post_div_comp_sis = pickle.load(f)
               # print(mch_cell_ref_2h_post_div_comp_sis)
               
           with open(os.path.join(data_path,f'mch_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               mch_cell_comp_2h_post_div_comp_sis = pickle.load(f)
               # print(mch_cell_comp_2h_post_div_comp_sis)
               
               
           with open(os.path.join(data_path,f'mch_cell_ref_post_div_same_sis_{int(dose)}.pkl'),'rb') as f:
               mch_cell_ref_post_div_same_sis = pickle.load(f)
               # print(mch_cell_ref_post_div_same_sis)
               
           with open(os.path.join(data_path,f'mch_cell_ref_2h_post_div_same_sis_{int(dose)}.pkl'),'rb') as f:
               mch_cell_ref_2h_post_div_same_sis = pickle.load(f)
               # print(mch_cell_ref_2h_post_div_same_sis)
               
               
           with open(os.path.join(data_path,f'mch_cell_ref_post_div_comp_rd_{int(dose)}.pkl'),'rb') as f:
               mch_cell_ref_post_div_comp_rd = pickle.load(f)
               # print(mch_cell_ref_post_div_comp_rd)
               
           with open(os.path.join(data_path,f'mch_cell_comp_post_div_comp_rd_{int(dose)}.pkl'),'rb') as f:
               mch_cell_comp_post_div_comp_rd = pickle.load(f)
               # print(mch_cell_comp_post_div_comp_rd)
               
           with open(os.path.join(data_path,f'c8_cell_ref_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               c8_cell_ref_post_div_comp_sis = pickle.load(f)
               # print(c8_cell_ref_post_div_comp_sis)
               
           with open(os.path.join(data_path,f'c8_cell_comp_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               c8_cell_comp_post_div_comp_sis = pickle.load(f)
               # print(c8_cell_comp_post_div_comp_sis)
               
               
           with open(os.path.join(data_path,f'c8_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               c8_cell_ref_2h_post_div_comp_sis = pickle.load(f)
               # print(c8_cell_ref_2h_post_div_comp_sis)
               
           with open(os.path.join(data_path,f'c8_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl'),'rb') as f:
               c8_cell_comp_2h_post_div_comp_sis = pickle.load(f)
               # print(c8_cell_comp_2h_post_div_comp_sis)
               
               
           with open(os.path.join(data_path,f'c8_cell_ref_post_div_same_sis_{int(dose)}.pkl'),'rb') as f:
               c8_cell_ref_post_div_same_sis = pickle.load(f)
               # print(c8_cell_ref_post_div_same_sis)
               
           with open(os.path.join(data_path,f'c8_cell_ref_2h_post_div_same_sis_{int(dose)}.pkl'),'rb') as f:
               c8_cell_ref_2h_post_div_same_sis = pickle.load(f)
               # print(c8_cell_ref_2h_post_div_same_sis)
               
               
           with open(os.path.join(data_path,f'c8_cell_ref_post_div_comp_rd_{int(dose)}.pkl'),'rb') as f:
               c8_cell_ref_post_div_comp_rd = pickle.load(f)
               # print(c8_cell_ref_post_div_comp_rd)
               
           with open(os.path.join(data_path,f'c8_cell_comp_post_div_comp_rd_{int(dose)}.pkl'),'rb') as f:
               c8_cell_comp_post_div_comp_rd = pickle.load(f)
               # print(c8_cell_comp_post_div_comp_rd)
               
           mch_cell_ref_2h_post_division_same_cell_diverging_pkl = os.path.join(data_path, f'mch_cell_ref_2h_post_division_same_cell_diverging_{int(dose)}.pkl')
           mch_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl = os.path.join(data_path, f'mch_cell_ref_end_of_exp_post_division_same_cell_diverging_{int(dose)}.pkl')
           c8_cell_ref_2h_post_division_same_cell_diverging_pkl = os.path.join(data_path, f'c8_cell_ref_2h_post_division_same_cell_diverging_{int(dose)}.pkl')
           c8_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl = os.path.join(data_path, f'c8_cell_ref_end_of_exp_post_division_same_cell_diverging_{int(dose)}.pkl')
            
           mch_cell_ref_2h_post_division_same_cell_same_phen_pkl = os.path.join(data_path, f'mch_cell_ref_2h_post_division_same_cell_same_phen_{int(dose)}.pkl')
           mch_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl = os.path.join(data_path, f'mch_cell_ref_end_of_exp_post_division_same_cell_same_phen_{int(dose)}.pkl')
           c8_cell_ref_2h_post_division_same_cell_same_phen_pkl = os.path.join(data_path, f'c8_cell_ref_2h_post_division_same_cell_same_phen_{int(dose)}.pkl')
           c8_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl = os.path.join(data_path, f'c8_cell_ref_end_of_exp_post_division_same_cell_same_phen_{int(dose)}.pkl')
            
            # Load pickle files
           with open(mch_cell_ref_2h_post_division_same_cell_diverging_pkl, 'rb') as f:
                mch_cell_ref_2h_post_division_same_cell_diverging = pickle.load(f)
            
           with open(mch_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl, 'rb') as f:
                mch_cell_ref_end_of_exp_post_division_same_cell_diverging = pickle.load(f)
            
           with open(c8_cell_ref_2h_post_division_same_cell_diverging_pkl, 'rb') as f:
                c8_cell_ref_2h_post_division_same_cell_diverging = pickle.load(f)
            
           with open(c8_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl, 'rb') as f:
                c8_cell_ref_end_of_exp_post_division_same_cell_diverging = pickle.load(f)
            
           with open(mch_cell_ref_2h_post_division_same_cell_same_phen_pkl, 'rb') as f:
                mch_cell_ref_2h_post_division_same_cell_same_phen = pickle.load(f)
            
           with open(mch_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl, 'rb') as f:
                mch_cell_ref_end_of_exp_post_division_same_cell_same_phen = pickle.load(f)
            
           with open(c8_cell_ref_2h_post_division_same_cell_same_phen_pkl, 'rb') as f:
                c8_cell_ref_2h_post_division_same_cell_same_phen = pickle.load(f)
            
           with open(c8_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl, 'rb') as f:
                c8_cell_ref_end_of_exp_post_division_same_cell_same_phen = pickle.load(f)
               
          
               
       else:
           
           # Init list
           mch_cell_ref_post_div_comp_sis = []
           mch_cell_comp_post_div_comp_sis = []
           mch_cell_ref_2h_post_div_comp_sis = []
           mch_cell_comp_2h_post_div_comp_sis = []
           
           mch_cell_ref_post_div_same_sis = []
           mch_cell_ref_2h_post_div_same_sis = []
           
           mch_cell_ref_post_div_comp_rd = []
           mch_cell_comp_post_div_comp_rd = []
           
           c8_cell_ref_post_div_comp_sis = []
           c8_cell_comp_post_div_comp_sis = []
           
           
           c8_cell_ref_2h_post_div_comp_sis = []
           c8_cell_comp_2h_post_div_comp_sis = []
           
           c8_cell_ref_post_div_same_sis = []
           c8_cell_ref_2h_post_div_same_sis = []
           
           c8_cell_ref_post_div_comp_rd = []
           c8_cell_comp_post_div_comp_rd = []
           
           diverging_mch_cell_ref_2h_post_div_comp_sis = []
           diverging_mch_cell_comp_2h_post_div_comp_sis = []
           diverging_c8_cell_ref_2h_post_div_comp_sis = []
           diverging_c8_cell_comp_2h_post_div_comp_sis = []
           
           diverging_mch_cell_ref_post_div_comp_rd = []
           diverging_mch_cell_comp_post_div_comp_rd = []
           diverging_c8_cell_ref_post_div_comp_rd = []
           diverging_c8_cell_comp_post_div_comp_rd = []
           
           mch_cell_ref_2h_post_division_same_cell_diverging = []
           mch_cell_ref_end_of_exp_post_division_same_cell_diverging = []
           mch_cell_ref_2h_post_division_same_cell_same_phen = []
           mch_cell_ref_end_of_exp_post_division_same_cell_same_phen = []
           
           c8_cell_ref_2h_post_division_same_cell_diverging = []
           c8_cell_ref_end_of_exp_post_division_same_cell_diverging = []
           c8_cell_ref_2h_post_division_same_cell_same_phen = []
           c8_cell_ref_end_of_exp_post_division_same_cell_same_phen = []
           
       
       
           # for each group
           derivative_range = [0,1,2,3]
           legend = 0
           for gr in list_of_sister_groups:
               df_sisters = df_cell_well[df_cell_well.sisters_group == gr]
               
               # Get ref sister cell values
               for i_1,(ind_sis, sis_row) in enumerate(df_sisters.iterrows()):
                   mch_cell_1 = sis_row[['mcherry_'+str(col) for col in frames_number]]
                   lin_cell_1 = sis_row[['lineage_'+str(col) for col in frames_number]]
                   ratio_cell_1 = sis_row[['derivative_cfp_yfp_'+str(col) for col in frames_number[:-1]]]
                   
                   
                   # Find first division time
                   if i_1 ==0:
                       # get division time
                       first_div_times = frames_number[-1]
                       for i_2,(ind_sis_2, sis_row_2) in enumerate(df_sisters.iterrows()):
                           
                           if ind_sis_2>ind_sis:
                               lin_cell_2 = sis_row_2[['lineage_'+str(col) for col in frames_number]]
                              # comparison post-division
                               division_frame = find_division_time(lin_cell_1, lin_cell_2, threshold=0)
                               if division_frame < first_div_times:
                                   first_div_times = int(division_frame)
                   
                   # Get other sister cell values and compare it with reference sister cell
                   for i_2,(ind_sis_2, sis_row_2) in enumerate(df_sisters.iterrows()):
                       # print(ind_sis,ind_sis_2)
                       mch_cell_2 = sis_row_2[['mcherry_'+str(col) for col in frames_number]]
                       lin_cell_2 = sis_row_2[['lineage_'+str(col) for col in frames_number]]
                       ratio_cell_2 = sis_row_2[['derivative_cfp_yfp_'+str(col) for col in frames_number[:-1]]]
                       
                       if first_div_times + 120 < frames_number[-1]:
                           if ind_sis_2 in divergent_cells[dose]:
                               mch_cell_ref_2h_post_division_same_cell_diverging.append(mch_cell_2.iloc[first_div_times])
                               mch_cell_ref_end_of_exp_post_division_same_cell_diverging.append(mch_cell_2.iloc[-1])
                               c8_cell_ref_2h_post_division_same_cell_diverging.append(np.max(ratio_cell_2.iloc[first_div_times:first_div_times+4]))
                               c8_cell_ref_end_of_exp_post_division_same_cell_diverging.append(np.max(ratio_cell_2.iloc[-4:]))
                              
                           else:
                               mch_cell_ref_2h_post_division_same_cell_same_phen.append(mch_cell_2.iloc[first_div_times])
                               mch_cell_ref_end_of_exp_post_division_same_cell_same_phen.append(mch_cell_2.iloc[-1])
                           
                               c8_cell_ref_2h_post_division_same_cell_same_phen.append(np.max(ratio_cell_2.iloc[first_div_times:first_div_times+4]))
                               c8_cell_ref_end_of_exp_post_division_same_cell_same_phen.append(np.max(ratio_cell_2.iloc[-4:]))
                           
                           
                       
                       if ind_sis_2>ind_sis:
                              
                              # if find_division_time(lin_cell_1, lin_cell_2, threshold=0):
                              if legend ==0:
                                  reveal_leg = ''
                              else:
                                  reveal_leg = '_'
                                  
                             # comparison post-division
                              division_frame = find_division_time(lin_cell_1, lin_cell_2, threshold=0)
                              axs[0,i_dose].scatter(mch_cell_1.iloc[int(division_frame)],
                                                  mch_cell_2.iloc[int(division_frame)],
                                                  color = 'magenta',
                                                  marker = 'o', label = reveal_leg+'sisters aft. div.')
                              axs[1,i_dose].scatter(np.max(ratio_cell_1.iloc[int(division_frame):int(division_frame)+4]),
                                                  np.max(ratio_cell_2.iloc[int(division_frame):int(division_frame)+4]),
                                                  color = 'magenta',
                                                  marker = 'o', label = reveal_leg+'sisters aft. div.')
                              
                              mch_cell_ref_post_div_comp_sis.append(mch_cell_1.iloc[int(division_frame)])
                              mch_cell_comp_post_div_comp_sis.append( mch_cell_2.iloc[int(division_frame)])
    
                              c8_cell_ref_post_div_comp_sis.append(np.max(ratio_cell_1.iloc[int(division_frame):int(division_frame)+4]),)
                              c8_cell_comp_post_div_comp_sis.append(np.max(ratio_cell_2.iloc[int(division_frame):int(division_frame)+4]))
                              
                              
                                  
                              
                              
                              
                            
                            # comparison thre hours post division
                              division_frame_3h = int(division_frame) + 40
                              if division_frame_3h> frames_number[-1]:
                                  division_frame_3h = frames_number[-1]
                              axs[0,i_dose].scatter(mch_cell_1.iloc[int(division_frame_3h)],
                                                  mch_cell_2.iloc[int(division_frame_3h)],
                                                  color = 'orange',
                                                  marker = 's', label = reveal_leg+'sisters 3h aft. div.')
                              axs[1,i_dose].scatter(np.max(ratio_cell_1.iloc[int(division_frame_3h):int(division_frame_3h)+4]),
                                                  np.max(ratio_cell_2.iloc[int(division_frame_3h):int(division_frame_3h)+4]),
                                                  color = 'orange',
                                                  marker = 's', label = reveal_leg+'sisters 3h aft. div.')
                              
                              
                              
                             
                              
                             
                        
                              if ind_sis in divergent_cells[dose] and ind_sis_2 in divergent_cells[dose]:
                                  diverging_mch_cell_ref_2h_post_div_comp_sis.append(mch_cell_1.iloc[int(division_frame_3h)])
                                  diverging_mch_cell_comp_2h_post_div_comp_sis.append(mch_cell_2.iloc[int(division_frame_3h)])
                                  diverging_c8_cell_ref_2h_post_div_comp_sis.append(np.max(ratio_cell_1.iloc[int(division_frame_3h):int(division_frame_3h)+4]))
                                  diverging_c8_cell_comp_2h_post_div_comp_sis.append( np.max(ratio_cell_2.iloc[int(division_frame_3h):int(division_frame_3h)+4]))
                              else:
                                  mch_cell_ref_2h_post_div_comp_sis.append(mch_cell_1.iloc[int(division_frame_3h)])
                                  mch_cell_comp_2h_post_div_comp_sis.append(mch_cell_2.iloc[int(division_frame_3h)])
                                  c8_cell_ref_2h_post_div_comp_sis.append(np.max(ratio_cell_1.iloc[int(division_frame_3h):int(division_frame_3h)+4]))
                                  c8_cell_comp_2h_post_div_comp_sis.append( np.max(ratio_cell_2.iloc[int(division_frame_3h):int(division_frame_3h)+4]))
                                   
    
                            # comparison same cell
                              axs[0,i_dose].scatter(mch_cell_1.iloc[int(division_frame)],
                                                  mch_cell_1.iloc[int(division_frame_3h)],
                                                  color = 'purple',
                                                  marker = '^', label = reveal_leg+'same cell 3h aft. div.')
                              axs[1,i_dose].scatter(np.max(ratio_cell_1.iloc[int(division_frame):int(division_frame)+4]),
                                                  np.max(ratio_cell_1.iloc[int(division_frame_3h):int(division_frame_3h)+4]),
                                                  color = 'purple',
                                                  marker = '^', label = reveal_leg+'same cell 3h aft. div.')
                              
                              mch_cell_ref_post_div_same_sis.append(mch_cell_1.iloc[int(division_frame)])
                              mch_cell_ref_2h_post_div_same_sis.append(mch_cell_1.iloc[int(division_frame_3h)])
                              c8_cell_ref_post_div_same_sis.append(np.max(ratio_cell_1.iloc[int(division_frame):int(division_frame)+4]))
                              c8_cell_ref_2h_post_div_same_sis.append( np.max(ratio_cell_1.iloc[int(division_frame_3h):int(division_frame_3h)+4]))
    
                            
                            # random
                              ind_random = random.choice(list(df_cell_well[np.isnan(df_cell_well.sisters_group.to_numpy(dtype = float))].index))
                              # ind_random = random.choice(list(df_cell_well.index))
                              sis_row_rd = df_cell_well.loc[ind_random,:]
                              mch_cell_rd = sis_row_rd[['mcherry_'+str(col) for col in frames_number]]
                              lin_cell_rd = sis_row_rd[['lineage_'+str(col) for col in frames_number]]
                              ratio_cell_rd = sis_row_rd[['derivative_cfp_yfp_'+str(col) for col in frames_number[:-1]]]
                            
                            
                              axs[0,i_dose].scatter(mch_cell_1.iloc[int(division_frame)],
                                                  mch_cell_rd.iloc[int(division_frame)],
                                                  color = 'gray',
                                                  marker = '^', label = reveal_leg+'rd cell 3h aft. div.')
                              axs[1,i_dose].scatter(np.max(ratio_cell_1.iloc[int(division_frame):int(division_frame)+4]),
                                                  np.max(ratio_cell_rd.iloc[int(division_frame):int(division_frame)+4]),
                                                  color = 'gray',
                                                  marker = '^', label = reveal_leg+ 'rd cell 3h aft. div.')
                              
                              
                              
                              if ind_sis in divergent_cells[dose] and ind_sis_2 in divergent_cells[dose]:
                                  diverging_mch_cell_ref_post_div_comp_rd.append(mch_cell_1.iloc[int(division_frame)])
                                  diverging_mch_cell_comp_post_div_comp_rd.append(mch_cell_rd.iloc[int(division_frame)])
                                  
                                  diverging_c8_cell_ref_post_div_comp_rd.append(np.max(ratio_cell_1.iloc[int(division_frame):int(division_frame)+4]))
                                  diverging_c8_cell_comp_post_div_comp_rd.append(np.max(ratio_cell_rd.iloc[int(division_frame):int(division_frame)+4]))
                              else:
                                  mch_cell_ref_post_div_comp_rd.append(mch_cell_1.iloc[int(division_frame)])
                                  mch_cell_comp_post_div_comp_rd.append(mch_cell_rd.iloc[int(division_frame)])
                                  
                                  c8_cell_ref_post_div_comp_rd.append(np.max(ratio_cell_1.iloc[int(division_frame):int(division_frame)+4]))
                                  c8_cell_comp_post_div_comp_rd.append(np.max(ratio_cell_rd.iloc[int(division_frame):int(division_frame)+4]))
                                  
                              
                              legend +=1
       # save data   

           data_path = os.path.join(data_folder,'Experimental_data','Comparison_sister_cells_data')
           diverging_mch_cell_ref_2h_post_div_comp_sis_pkl\
               = os.path.join(data_path,
                               f'diverging_mch_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl')
           with open(diverging_mch_cell_ref_2h_post_div_comp_sis_pkl,'wb') as f:
               pickle.dump(diverging_mch_cell_ref_2h_post_div_comp_sis, f) 
               
           diverging_mch_cell_comp_2h_post_div_comp_sis_pkl\
               = os.path.join(data_path,
                              f'diverging_mch_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl')
           with open(diverging_mch_cell_comp_2h_post_div_comp_sis_pkl,'wb') as f:
               pickle.dump(diverging_mch_cell_comp_2h_post_div_comp_sis, f) 
               
           diverging_c8_cell_ref_2h_post_div_comp_sis_pkl\
               = os.path.join(data_path,
                              f'diverging_c8_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl')
           with open(diverging_c8_cell_ref_2h_post_div_comp_sis_pkl,'wb') as f:
               pickle.dump(diverging_c8_cell_ref_2h_post_div_comp_sis, f) 
               
           diverging_c8_cell_comp_2h_post_div_comp_sis_pkl\
               = os.path.join(data_path,
                             f'diverging_c8_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl')
           with open(diverging_c8_cell_comp_2h_post_div_comp_sis_pkl,'wb') as f:
               pickle.dump(diverging_c8_cell_comp_2h_post_div_comp_sis, f) 
               
               
               
               
               
           diverging_c8_cell_ref_post_div_comp_rd_pkl\
               = os.path.join(data_path,
                             f'diverging_c8_cell_ref_post_div_comp_rd_{int(dose)}.pkl')
           with open(diverging_c8_cell_ref_post_div_comp_rd_pkl,'wb') as f:
               pickle.dump(diverging_c8_cell_ref_post_div_comp_rd, f) 
           diverging_c8_cell_comp_post_div_comp_rd_pkl\
               = os.path.join(data_path,
                               f'diverging_c8_cell_comp_post_div_comp_rd_{int(dose)}.pkl')
           with open(diverging_c8_cell_comp_post_div_comp_rd_pkl,'wb') as f:
               pickle.dump(diverging_c8_cell_comp_post_div_comp_rd, f) 
               
           diverging_mch_cell_ref_post_div_comp_rd_pkl\
               = os.path.join(data_path,
                               f'diverging_mch_cell_ref_post_div_comp_rd_{int(dose)}.pkl')
           with open(diverging_mch_cell_ref_post_div_comp_rd_pkl,'wb') as f:
               pickle.dump(diverging_mch_cell_ref_post_div_comp_rd, f) 
           diverging_mch_cell_comp_post_div_comp_rd_pkl\
               = os.path.join(data_path,
                               f'diverging_mch_cell_comp_post_div_comp_rd_{int(dose)}.pkl')
           with open(diverging_mch_cell_comp_post_div_comp_rd_pkl,'wb') as f:
               pickle.dump(diverging_mch_cell_comp_post_div_comp_rd, f) 
               
            # same cell
            
           mch_cell_ref_2h_post_division_same_cell_diverging_pkl\
               = os.path.join(data_path,
                              f'mch_cell_ref_2h_post_division_same_cell_diverging_{int(dose)}.pkl')
           with open(mch_cell_ref_2h_post_division_same_cell_diverging_pkl,'wb') as f:
               pickle.dump(mch_cell_ref_2h_post_division_same_cell_diverging, f)
               
           mch_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl\
               = os.path.join(data_path,
                              f'mch_cell_ref_end_of_exp_post_division_same_cell_diverging_{int(dose)}.pkl')
           with open(mch_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl,'wb') as f:
               pickle.dump(mch_cell_ref_end_of_exp_post_division_same_cell_diverging, f)
               
               
           c8_cell_ref_2h_post_division_same_cell_diverging_pkl\
               = os.path.join(data_path,
                               f'c8_cell_ref_2h_post_division_same_cell_diverging_{int(dose)}.pkl')
           with open(c8_cell_ref_2h_post_division_same_cell_diverging_pkl,'wb') as f:
               pickle.dump(c8_cell_ref_2h_post_division_same_cell_diverging, f)
             
           c8_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl\
               = os.path.join(data_path,
                              f'c8_cell_ref_end_of_exp_post_division_same_cell_diverging_{int(dose)}.pkl')
           with open(c8_cell_ref_end_of_exp_post_division_same_cell_diverging_pkl,'wb') as f:
               pickle.dump(c8_cell_ref_end_of_exp_post_division_same_cell_diverging, f)
               
               
               
               
           mch_cell_ref_2h_post_division_same_cell_same_phen_pkl\
               = os.path.join(data_path,
                              f'mch_cell_ref_2h_post_division_same_cell_same_phen_{int(dose)}.pkl')
        
           with open(mch_cell_ref_2h_post_division_same_cell_same_phen_pkl,'wb') as f:
               pickle.dump(mch_cell_ref_2h_post_division_same_cell_same_phen, f)
            
           mch_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl\
               = os.path.join(data_path,
                              f'mch_cell_ref_end_of_exp_post_division_same_cell_same_phen_{int(dose)}.pkl')
           with open(mch_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl,'wb') as f:
               pickle.dump(mch_cell_ref_end_of_exp_post_division_same_cell_same_phen, f)
            
            
           c8_cell_ref_2h_post_division_same_cell_same_phen_pkl\
               = os.path.join(data_path,
                              f'c8_cell_ref_2h_post_division_same_cell_same_phen_{int(dose)}.pkl')
           with open(c8_cell_ref_2h_post_division_same_cell_same_phen_pkl,'wb') as f:
               pickle.dump(c8_cell_ref_2h_post_division_same_cell_same_phen, f)
          
           c8_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl\
               = os.path.join(data_path,
                              f'c8_cell_ref_end_of_exp_post_division_same_cell_same_phen_{int(dose)}.pkl')
           with open(c8_cell_ref_end_of_exp_post_division_same_cell_same_phen_pkl,'wb') as f:
               pickle.dump(c8_cell_ref_end_of_exp_post_division_same_cell_same_phen, f)
            
                 
             
        
           
           
       
           
           
           
           axs[1,0].legend(fontsize = 8)
           axs[0,0].legend(fontsize = 8) 
       
       # Create comaprative figure
       ensure_directory_exists(os.path.join(figure_folder,'Figure_S_comparison_sister_cells'))
       data_path = os.path.join(data_folder,'Experimental_data','Comparison_sister_cells_data')
       if int(dose)==0 or int(dose)==10:
           
           
           # Same cell comaprisons for mCherry
           fig_sc, ax_sc = plt.subplots(1,1, figsize = (6,6))
           ax_sc.scatter(mch_cell_ref_2h_post_division_same_cell_same_phen,
                            mch_cell_ref_end_of_exp_post_division_same_cell_same_phen,
                            color = 'blue', label = 'Same phenotype')
           ax_sc.scatter(mch_cell_ref_2h_post_division_same_cell_diverging,
                            mch_cell_ref_end_of_exp_post_division_same_cell_diverging,
                            color = 'red', label = 'Diverging phenotype')
           # Compute linear regression
           # diverging sisters
           a=ma.masked_invalid(mch_cell_ref_2h_post_division_same_cell_same_phen+mch_cell_ref_2h_post_division_same_cell_diverging)
           b=ma.masked_invalid(mch_cell_ref_end_of_exp_post_division_same_cell_same_phen+mch_cell_ref_end_of_exp_post_division_same_cell_diverging)
           msk = (~a.mask & ~b.mask)
           # Ajustement linéaire : y = m*x + b
           slope, intercept = np.polyfit(
                a[msk], b[msk], 1 )
           
            # Génère une gamme de x pour tracer la droite
           x_vals = np.linspace(
                min(a[msk]), 
                max(a[msk]), 
                100
            )
           y_vals = slope * x_vals + intercept
            # Trace la courbe de régression
           ax_sc.plot(x_vals, y_vals, color='k', linestyle='--', 
                            label=f'Linear fit - Both phenotypes\ncorr = {ma.corrcoef(a[msk], b[msk])[0, 1]:.3f}')
           formatter = FormatStrFormatter('%.2f')
           ax_sc.xaxis.set_major_formatter(formatter)
           ax_sc.tick_params(axis='x', labelsize=6)
           ax_sc.yaxis.set_major_formatter(formatter)
           ax_sc.tick_params(axis='y', labelsize=6)
           ax_sc.set_xlabel('Reference cell 2h after division')
           ax_sc.set_ylabel('Reference cell end of experiment')
           ax_sc.set_title(f'Same cell comparison - mCHERRY - {int(dose)} ng/mL of TRAIL', fontweight='bold')
           ax_sc.legend(fontsize = 8)
           
           path_to_fig = os.path.join(figure_folder,'Figure_S_comparison_sister_cells','Optional')
           ensure_directory_exists(path_to_fig)
           fig_sc.savefig(os.path.join(path_to_fig,f'Same_cell_comparison_rik3_{int(dose)}'))
           fig_sc.savefig(os.path.join(path_to_fig,f'Same_cell_comparison_rik3_{int(dose)}.pdf'))
           
           
           with open(os.path.join(path_to_fig,f'Same_cell_comparison_rik_{int(dose)}.pkl'), 'wb') as f:
               pickle.dump(fig_sc, f)
           
           
           fig_ripk3, ax_ripk3 = plt.subplots(1,2, figsize = (12,6))
           fig_ripk3.suptitle('RIPK3-Cherry expression level')
           # ax_ripk3[0].scatter(mch_cell_ref_post_div_comp_sis,
           #                     mch_cell_comp_post_div_comp_sis, 
           #                     label = 'Sister cells - post-division')
           # classic sisters
           a=ma.masked_invalid(mch_cell_ref_2h_post_div_comp_sis)
           b=ma.masked_invalid(mch_cell_comp_2h_post_div_comp_sis)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           
           dict_correlation[f'correlation_sisters_2h_mcherry_same_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           ax_ripk3[0].scatter(mch_cell_ref_2h_post_div_comp_sis,
                               mch_cell_comp_2h_post_div_comp_sis,
                               color = 'blue',
                               label = f'Same phenotype')
           
           
           
           
           
           # diverging sisters
           a=ma.masked_invalid(diverging_mch_cell_ref_2h_post_div_comp_sis)
           b=ma.masked_invalid(diverging_mch_cell_comp_2h_post_div_comp_sis)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           dict_correlation[f'correlation_sisters_2h_mcherry_diverging_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           ax_ripk3[0].scatter(diverging_mch_cell_ref_2h_post_div_comp_sis,
                               diverging_mch_cell_comp_2h_post_div_comp_sis,
                               color = 'red',
                               label = f'Diverging phenotype')
           
          
           # both
           # diverging sisters
           a=ma.masked_invalid(diverging_mch_cell_ref_2h_post_div_comp_sis+mch_cell_ref_2h_post_div_comp_sis)
           b=ma.masked_invalid(diverging_mch_cell_comp_2h_post_div_comp_sis+mch_cell_comp_2h_post_div_comp_sis)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           dict_correlation[f'correlation_sisters_2h_mcherry_both_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
           # Ajustement linéaire : y = m*x + b
           slope, intercept = np.polyfit(
                a[msk], 
                b[msk], 
                1
            )
            # Génère une gamme de x pour tracer la droite
           x_vals = np.linspace(
                min(a[msk]), 
                max(a[msk]), 
                100
            )
           y_vals = slope * x_vals + intercept
           
           
           
            # Trace la courbe de régression
           ax_ripk3[0].plot(x_vals, y_vals, color='k', linestyle='--', 
                            label=f'Linear fit - Both phenotypes\ncorr = {ma.corrcoef(a[msk], b[msk])[0, 1]:.3f}')
           
           
           ax_ripk3[0].set_title(f'{int(dose)} ng/mL of TRAIL\nSister cells - 2h after division',
                                 fontweight = 'bold')
           
           # ax_ripk3[2].scatter(mch_cell_ref_post_div_same_sis,
           #                     mch_cell_ref_2h_post_div_same_sis, 
           #                     label = 'Same cell - post-division/2h aft. division')
           
          

            # Formatter avec 3 chiffres après la virgule
           formatter = FormatStrFormatter('%.2f')
            
            # Axe x
           ax_ripk3[0].set_ylim([np.nanmin(mch_cell_comp_2h_post_div_comp_sis),np.nanmax(mch_cell_comp_2h_post_div_comp_sis)])
           ax_ripk3[0].xaxis.set_major_formatter(formatter)
           ax_ripk3[0].tick_params(axis='x', labelsize=6)
            
            # Axe y
           ax_ripk3[0].yaxis.set_major_formatter(formatter)
           ax_ripk3[0].tick_params(axis='y', labelsize=6)
           
         
           
           
           
           
           
           # classic random
           a=ma.masked_invalid(mch_cell_ref_post_div_comp_rd)
           b=ma.masked_invalid(mch_cell_comp_post_div_comp_rd)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           ax_ripk3[1].scatter(mch_cell_ref_post_div_comp_rd,
                               mch_cell_comp_post_div_comp_rd, 
                               color = 'grey',
                               label = f'_Same phenotype')
           
           dict_correlation[f'correlation_random_2h_mcherry_same_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
           
           # deal with nan
           x = np.array(mch_cell_ref_post_div_comp_rd)
           y = np.array(mch_cell_comp_post_div_comp_rd)
           mask = ~np.isnan(x) & ~np.isnan(y)
           x_clean = x[mask]
           y_clean = y[mask]
    
           # diverging random
           a=ma.masked_invalid(diverging_mch_cell_ref_post_div_comp_rd)
           b=ma.masked_invalid(diverging_mch_cell_comp_post_div_comp_rd)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           ax_ripk3[1].scatter(diverging_mch_cell_ref_post_div_comp_rd,
                               diverging_mch_cell_comp_post_div_comp_rd, 
                               color = 'grey',
                               label = f'_Diverging phenotype')
           
           dict_correlation[f'correlation_random_2h_mcherry_diverging_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
           
           # Convertis en arrays (si ce ne sont pas déjà des np.array)
           x = np.array(diverging_mch_cell_ref_post_div_comp_rd)
           y = np.array(diverging_mch_cell_comp_post_div_comp_rd)
         
            # Masque les NaN
           mask = ~np.isnan(x) & ~np.isnan(y)
           x_clean = x[mask]
           y_clean = y[mask]
        
           
           ax_ripk3[1].set_title(f'{int(dose)} ng/mL of TRAIL\nRandom cells - 2h after division',
                                 fontweight = 'bold')
           
           ax_ripk3[1].set_ylim([np.nanmin(mch_cell_comp_post_div_comp_rd),np.nanmax(mch_cell_comp_post_div_comp_rd)])
           ax_ripk3[1].xaxis.set_major_formatter(formatter)
           ax_ripk3[1].tick_params(axis='x', labelsize=6)
            
            # Axe y
           ax_ripk3[1].yaxis.set_major_formatter(formatter)
           ax_ripk3[1].tick_params(axis='y', labelsize=6)
           
           # both
           # diverging sisters
           a=ma.masked_invalid(diverging_mch_cell_ref_post_div_comp_rd+mch_cell_ref_post_div_comp_rd)
           b=ma.masked_invalid(diverging_mch_cell_comp_post_div_comp_rd+mch_cell_comp_post_div_comp_rd)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           dict_correlation[f'correlation_rd_post_div_mcherry_both_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
       
           # Ajustement linéaire : y = m*x + b
           slope, intercept = np.polyfit(
                a[msk], 
                b[msk], 
                1
            )
            # Génère une gamme de x pour tracer la droite
           x_vals = np.linspace(
                min(a[msk]), 
                max(a[msk]), 
                100
            )
           y_vals = slope * x_vals + intercept
           
           
           
            # Trace la courbe de régression
           ax_ripk3[1].plot(x_vals, y_vals, color='k', linestyle='--', 
                            label=f'Linear fit - Both phenotypes\ncorr = {ma.corrcoef(a[msk], b[msk])[0, 1]:.3f}')
           
           
          
           
           
           ax_ripk3[0].set_xlabel('of sister cell 1')
           ax_ripk3[0].set_ylabel('of sister cell 2')
           ax_ripk3[0].set_xlabel('of randomly chosen cell 1\n(among dividing cells)')
           ax_ripk3[0].set_ylabel('of randomly chosen cell 2')
           ax_ripk3[0].legend(fontsize = 8, loc = 'upper right') 
           ax_ripk3[1].legend(fontsize = 8, loc = 'upper right') 
           fig_ripk3.tight_layout()
           
           if int(dose) ==0:
           
               path_to_fig = os.path.join(figure_folder,'Figure_S_comparison_sister_cells','Optional')
               ensure_directory_exists(path_to_fig)
           else:
               path_to_fig = os.path.join(figure_folder,'Figure_S_comparison_sister_cells')
               ensure_directory_exists(path_to_fig)
          
           fig_ripk3.savefig(os.path.join(path_to_fig,f'RIPK3_{int(dose)}.pdf'))
           with open(os.path.join(path_to_fig, f'RIPK3_{int(dose)}.pkl'), 'wb') as f:
               pickle.dump(fig_ripk3, f)
             
                
               
       if int(dose)==10:
           fig_c8, ax_c8 = plt.subplots(1,2, figsize = (12,6))
           fig_sc, ax_sc = plt.subplots(1,1, figsize = (6,6))
           ax_sc.scatter(c8_cell_ref_2h_post_division_same_cell_same_phen,
                            c8_cell_ref_end_of_exp_post_division_same_cell_same_phen,
                            color = 'blue', label = 'Same phenotype')
           ax_sc.scatter(c8_cell_ref_2h_post_division_same_cell_diverging,
                            c8_cell_ref_end_of_exp_post_division_same_cell_diverging,
                            color = 'red', label = 'Diverging phenotype')
           
          
           
           # diverging sisters
           a=ma.masked_invalid(c8_cell_ref_2h_post_division_same_cell_same_phen+c8_cell_ref_2h_post_division_same_cell_diverging)
           b=ma.masked_invalid(c8_cell_ref_end_of_exp_post_division_same_cell_same_phen+c8_cell_ref_end_of_exp_post_division_same_cell_diverging)
           msk = (~a.mask & ~b.mask)
          
           # Ajustement linéaire : y = m*x + b
           slope, intercept = np.polyfit(
                a[msk], 
                b[msk], 
                1
            )
            # Génère une gamme de x pour tracer la droite
           x_vals = np.linspace(
                min(a[msk]), 
                max(a[msk]), 
                100
            )
           y_vals = slope * x_vals + intercept
           
           
           
            # Trace la courbe de régression
           ax_sc.plot(x_vals, y_vals, color='k', linestyle='--', 
                            label=f'Linear fit - Both phenotypes\ncorr = {ma.corrcoef(a[msk], b[msk])[0, 1]:.3f}')
           
           ax_sc.xaxis.set_major_formatter(formatter)
           ax_sc.tick_params(axis='x', labelsize=6)
           ax_sc.yaxis.set_major_formatter(formatter)
           ax_sc.tick_params(axis='y', labelsize=6)
           ax_sc.set_xlabel('Reference cell 2h after division')
           ax_sc.set_ylabel('Reference cell end of experiment')
           ax_sc.legend(fontsize = 8)
           ax_sc.set_title(f'Same cell comparison - C8 - {int(dose)} ng/mL of TRAIL', fontweight='bold')
           
           
           
           fig_sc.savefig(os.path.join(figure_folder,'Figure_S_comparison_sister_cells',f'Same_cell_comparison_c8_{int(dose)}.png'))
           fig_sc.savefig(os.path.join(figure_folder,'Figure_S_comparison_sister_cells',f'Same_cell_comparison_c8_{int(dose)}.pdf'))
           with open(os.path.join(figure_folder,'Figure_S_comparison_sister_cells',f'Same_cell_comparison_c8_{int(dose)}.pkl'), 'wb') as f:
               pickle.dump(fig_sc, f)
           
           # ax_c8[0].scatter(c8_cell_ref_post_div_comp_sis,
           #                     c8_cell_comp_post_div_comp_sis, 
           #                     label = 'Sister cells - post-division')4
           # classic sisters
           a=ma.masked_invalid(c8_cell_ref_2h_post_div_comp_sis)
           b=ma.masked_invalid(c8_cell_comp_2h_post_div_comp_sis)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           ax_c8[0].scatter(c8_cell_ref_2h_post_div_comp_sis,
                               c8_cell_comp_2h_post_div_comp_sis, 
                               color = 'blue',
                               label = f'Same phenotype')
           
           dict_correlation[f'correlation_sisters_2h_c8_same_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
           
           # Ajustement linéaire : y = m*x + b
          # Convertis en arrays (si ce ne sont pas déjà des np.array)
           x = np.array(c8_cell_ref_2h_post_div_comp_sis)
           y = np.array(c8_cell_comp_2h_post_div_comp_sis)
        
           # Masque les NaN
           mask = ~np.isnan(x) & ~np.isnan(y)
           x_clean = x[mask]
           y_clean = y[mask]
        

           # diverging sisters
           a=ma.masked_invalid(diverging_c8_cell_ref_2h_post_div_comp_sis)
           b=ma.masked_invalid(diverging_c8_cell_comp_2h_post_div_comp_sis)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           ax_c8[0].scatter(diverging_c8_cell_ref_2h_post_div_comp_sis,
                            diverging_c8_cell_comp_2h_post_div_comp_sis,
                            color = 'red',
                               label = f'Diverging phenotype')
           dict_correlation[f'correlation_sisters_2h_c8_diverging_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
        
           
           ax_c8[0].xaxis.set_major_formatter(formatter)
           ax_c8[0].tick_params(axis='x', labelsize=6)
            
            # Axe y
           ax_c8[0].yaxis.set_major_formatter(formatter)
           ax_c8[0].tick_params(axis='y', labelsize=6)
           
           # both
           # diverging sisters
           a=ma.masked_invalid(diverging_c8_cell_ref_2h_post_div_comp_sis+c8_cell_ref_2h_post_div_comp_sis)
           b=ma.masked_invalid(diverging_c8_cell_comp_2h_post_div_comp_sis+c8_cell_comp_2h_post_div_comp_sis)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           dict_correlation[f'correlation_sisters_2h_c8_both_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
           # Ajustement linéaire : y = m*x + b
           slope, intercept = np.polyfit(
                a[msk], 
                b[msk], 
                1
            )
            # Génère une gamme de x pour tracer la droite
           x_vals = np.linspace(
                min(a[msk]), 
                max(a[msk]), 
                100
            )
           y_vals = slope * x_vals + intercept
           
           
           
            # Trace la courbe de régression
           ax_c8[0].plot(x_vals, y_vals, color='k', linestyle='--', 
                            label=f'Linear fit - Both phenotypes\ncorr = {ma.corrcoef(a[msk], b[msk])[0, 1]:.3f}')
           
           
           
           
           # ax_c8[2].scatter(c8_cell_ref_post_div_same_sis,
           #                     c8_cell_ref_2h_post_div_same_sis, 
           #                     label = 'Same cell - post-division/2h aft. division')
           # classic random
           a=ma.masked_invalid(c8_cell_ref_post_div_comp_rd)
           b=ma.masked_invalid( c8_cell_comp_post_div_comp_rd)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           fig_c8.suptitle('RIPK3-Cherry expression level')
           
           ax_c8[1].scatter(c8_cell_ref_post_div_comp_rd,
                               c8_cell_comp_post_div_comp_rd, 
                               color = 'grey',
                               label = f'_Same phenotype')
           
           dict_correlation[f'correlation_random_2h_c8_same_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
           
           x = np.array(c8_cell_ref_post_div_comp_rd)
           y = np.array(c8_cell_comp_post_div_comp_rd)
        
           # Masque les NaN
           mask = ~np.isnan(x) & ~np.isnan(y)
           x_clean = x[mask]
           y_clean = y[mask]
        
    
           # diverging random
           a=ma.masked_invalid(diverging_c8_cell_ref_post_div_comp_rd)
           b=ma.masked_invalid( diverging_c8_cell_comp_post_div_comp_rd)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           
           ax_c8[1].scatter(diverging_c8_cell_ref_post_div_comp_rd,
                               diverging_c8_cell_comp_post_div_comp_rd, 
                               color = 'grey',
                               label = f'_Diverging phenotype')
           
           dict_correlation[f'correlation_random_2h_c8_diverging_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           
           
           
           x = np.array(diverging_c8_cell_ref_post_div_comp_rd)
           y = np.array(diverging_c8_cell_comp_post_div_comp_rd)
        
           # Masque les NaN
           mask = ~np.isnan(x) & ~np.isnan(y)
           x_clean = x[mask]
           y_clean = y[mask]
        
           
           ax_c8[0].set_title(f'{int(dose)} ng/mL of TRAIL\nSister cells - 2h after division',
                                 fontweight = 'bold')
           ax_c8[1].set_title(f'{int(dose)} ng/mL of TRAIL\nRandom cells - 2h after division',
                                 fontweight = 'bold')
           
           
           ax_c8[1].xaxis.set_major_formatter(formatter)
           ax_c8[1].tick_params(axis='x', labelsize=6)
            
            # Axe y
           ax_c8[1].yaxis.set_major_formatter(formatter)
           ax_c8[1].tick_params(axis='y', labelsize=6)
           
           
           # diverging sisters
           a=ma.masked_invalid(diverging_c8_cell_ref_post_div_comp_rd+c8_cell_ref_post_div_comp_rd)
           b=ma.masked_invalid(diverging_c8_cell_comp_post_div_comp_rd+c8_cell_comp_post_div_comp_rd)
           msk = (~a.mask & ~b.mask)
           # print(ma.corrcoef(a[msk],b[msk]))
           dict_correlation[f'correlation_rd_post_div_c8_both_phenotype_{int(dose)}'] = ma.corrcoef(a[msk], b[msk])[0, 1]
           # Ajustement linéaire : y = m*x + b
           slope, intercept = np.polyfit(
                a[msk], 
                b[msk], 
                1
            )
            # Génère une gamme de x pour tracer la droite
           x_vals = np.linspace(
                min(a[msk]), 
                max(a[msk]), 
                100
            )
           y_vals = slope * x_vals + intercept
           
           
           
            # Trace la courbe de régression
           ax_c8[1].plot(x_vals, y_vals, color='k', linestyle='--', 
                            label=f'Linear fit - Both phenotypes\ncorr = {ma.corrcoef(a[msk], b[msk])[0, 1]:.3f}')
           
           # for i in range(3):
           #      ax_c8[i].set_xlabel('Reference cell C8 value')
           for i in range(2):
               ax_c8[i].legend(fontsize = 8, loc = 'upper right') 
           ax_c8[0].set_xlabel('of sister cell 1')
           ax_c8[0].set_ylabel('of sister cell 2')
           ax_c8[1].set_xlabel('of randomly chosen cell 1\n(among dividing cells)')
           ax_c8[1].set_ylabel('of randomly chosen cell 2')
           fig_c8.tight_layout()
           fig_c8.savefig(os.path.join(figure_folder,'Figure_S_comparison_sister_cells',f'C8_{int(dose)}.pdf'))
           with open(os.path.join(figure_folder,'Figure_S_comparison_sister_cells',f'C8_{int(dose)}.pkl'), 'wb') as f:
               pickle.dump(fig_c8, f)
               
               
       # compute correlation
       print(str(int(dose))+' ng/mL of TRAIL')
       print('RIPK3')
       
       print('\nCorrelation between sister cells post divisions')
     
       a=ma.masked_invalid(mch_cell_ref_post_div_comp_sis)
       b=ma.masked_invalid(mch_cell_comp_post_div_comp_sis)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       mch_cell_ref_post_div_comp_sis_pkl = os.path.join( data_path,
                                                        f'mch_cell_ref_post_div_comp_sis_{int(dose)}.pkl')
       with open(mch_cell_ref_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(mch_cell_ref_post_div_comp_sis, f)
           
       mch_cell_comp_post_div_comp_sis_pkl = os.path.join( data_path,
                                                       f'mch_cell_comp_post_div_comp_sis_{int(dose)}.pkl')
       with open(mch_cell_comp_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(mch_cell_comp_post_div_comp_sis, f)
      
       print('\nCorrelation between sister cells 2h after divisions')
       a=ma.masked_invalid(mch_cell_ref_2h_post_div_comp_sis)
       b=ma.masked_invalid(mch_cell_comp_2h_post_div_comp_sis)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       mch_cell_ref_2h_post_div_comp_sis_pkl = os.path.join( data_path,
                                                        f'mch_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl')
       with open(mch_cell_ref_2h_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(mch_cell_ref_2h_post_div_comp_sis, f)
           
       mch_cell_comp_2h_post_div_comp_sis_pkl = os.path.join(data_path,
                                                       f'mch_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl')
       with open(mch_cell_comp_2h_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(mch_cell_comp_2h_post_div_comp_sis, f)
           
           
       
       print('\nCorrelation between same cell post division and 2h after divisions')
       a=ma.masked_invalid(mch_cell_ref_post_div_same_sis)
       b=ma.masked_invalid(mch_cell_ref_2h_post_div_same_sis)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       mch_cell_ref_post_div_same_sis_pkl = os.path.join( data_path,f'mch_cell_ref_post_div_same_sis_{int(dose)}.pkl')
       with open(mch_cell_ref_post_div_same_sis_pkl,'wb') as f:
           pickle.dump(mch_cell_ref_post_div_same_sis, f)
           
       mch_cell_ref_2h_post_div_same_sis_pkl = os.path.join( data_path,f'mch_cell_ref_2h_post_div_same_sis_{int(dose)}.pkl')
       with open(mch_cell_ref_2h_post_div_same_sis_pkl,'wb') as f:
           pickle.dump(mch_cell_ref_2h_post_div_same_sis, f)
       
       
       

       print('\nCorrelation between ref cell post division with random cell')
       a=ma.masked_invalid(mch_cell_ref_post_div_comp_rd)
       b=ma.masked_invalid(mch_cell_comp_post_div_comp_rd)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       
      
       mch_cell_comp_post_div_comp_rd_pkl = os.path.join( data_path,f'mch_cell_comp_post_div_comp_rd_{int(dose)}.pkl')
       with open(mch_cell_comp_post_div_comp_rd_pkl,'wb') as f:
           pickle.dump(mch_cell_comp_post_div_comp_rd, f)
           
       mch_cell_ref_post_div_comp_rd_pkl = os.path.join( data_path,f'mch_cell_ref_post_div_comp_rd_{int(dose)}.pkl')
       with open(mch_cell_ref_post_div_comp_rd_pkl,'wb') as f:
           pickle.dump(mch_cell_ref_post_div_comp_rd, f)
       
       print('\n\n\nC8 level')
       
       a=ma.masked_invalid(c8_cell_ref_post_div_comp_sis)
       b=ma.masked_invalid(c8_cell_comp_post_div_comp_sis)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       c8_cell_ref_post_div_comp_sis_pkl = os.path.join( data_path,
                                                        f'c8_cell_ref_post_div_comp_sis_{int(dose)}.pkl')
       with open(c8_cell_ref_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(c8_cell_ref_post_div_comp_sis, f)
           
       c8_cell_comp_post_div_comp_sis_pkl = os.path.join( data_path,
                                                       f'c8_cell_comp_post_div_comp_sis_{int(dose)}.pkl')
       with open(c8_cell_comp_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(c8_cell_comp_post_div_comp_sis, f)
      
       print('\nCorrelation between sister cells 2h after divisions')
       a=ma.masked_invalid(c8_cell_ref_2h_post_div_comp_sis)
       b=ma.masked_invalid(c8_cell_comp_2h_post_div_comp_sis)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       c8_cell_ref_2h_post_div_comp_sis_pkl = os.path.join( data_path,
                                                        f'c8_cell_ref_2h_post_div_comp_sis_{int(dose)}.pkl')
       with open(c8_cell_ref_2h_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(c8_cell_ref_2h_post_div_comp_sis, f)
           
       c8_cell_comp_2h_post_div_comp_sis_pkl = os.path.join( data_path,
                                                       f'c8_cell_comp_2h_post_div_comp_sis_{int(dose)}.pkl')
       with open(c8_cell_comp_2h_post_div_comp_sis_pkl,'wb') as f:
           pickle.dump(c8_cell_comp_2h_post_div_comp_sis, f)
           
           
       
       print('\nCorrelation between same cell post division and 2h after divisions')
       a=ma.masked_invalid(c8_cell_ref_post_div_same_sis)
       b=ma.masked_invalid(c8_cell_ref_2h_post_div_same_sis)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       c8_cell_ref_post_div_same_sis_pkl = os.path.join( data_path,f'c8_cell_ref_post_div_same_sis_{int(dose)}.pkl')
       with open(c8_cell_ref_post_div_same_sis_pkl,'wb') as f:
           pickle.dump(c8_cell_ref_post_div_same_sis, f)
           
       c8_cell_ref_2h_post_div_same_sis_pkl = os.path.join( data_path,f'c8_cell_ref_2h_post_div_same_sis_{int(dose)}.pkl')
       with open(c8_cell_ref_2h_post_div_same_sis_pkl,'wb') as f:
           pickle.dump(c8_cell_ref_2h_post_div_same_sis, f)
       
       
       

       print('\nCorrelation between ref cell post division with random cell')
       a=ma.masked_invalid(c8_cell_ref_post_div_comp_rd)
       b=ma.masked_invalid(c8_cell_comp_post_div_comp_rd)
       msk = (~a.mask & ~b.mask)
       print(ma.corrcoef(a[msk],b[msk]))
       
       data_path = os.path.join(data_folder,'Experimental_data','Comparison_sister_cells_data')
       c8_cell_comp_post_div_comp_rd_pkl = os.path.join(data_path ,f'c8_cell_comp_post_div_comp_rd_{int(dose)}.pkl')
       with open(c8_cell_comp_post_div_comp_rd_pkl,'wb') as f:
           pickle.dump(c8_cell_comp_post_div_comp_rd, f)
           
       c8_cell_ref_post_div_comp_rd_pkl = os.path.join(data_path ,f'c8_cell_ref_post_div_comp_rd_{int(dose)}.pkl')
       with open(c8_cell_ref_post_div_comp_rd_pkl,'wb') as f:
           pickle.dump(c8_cell_ref_post_div_comp_rd, f)
           
    for k,v in dict_correlation.items():
        print(k,v)
        
    pd.Series(dict_correlation).to_excel(os.path.join(data_path ,'correlation_sister_cells_ripk3_c8.xlsx'))

     
           
           
         
    plt.show()
       
       
    
                              
    

if __name__=='__main__': 
    
    # Get the current working directory
    current_directory = Path.cwd()
    
    # Get the parent directory
    current_directory = current_directory.parent
    
    
 
    data_folder = os.path.join(current_directory,'Data')
    figure_folder = os.path.join(current_directory,'Figures')
    
    compare_sister_cells_material(figure_folder,data_folder)
    
    

           
                           
                       
                       
                       
                       
              
               
               
            
               
           
       
       
    
    
    
    
       
        
        
       
       
     
        
        
        
   
  
    
    
            
            
            
                
            
           
            
            
            
           
        
        
        # print('mCHERRY')
        # groups_cherry = find_sister_cells(df_well_ratio)
    
    
 
