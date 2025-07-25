#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Oct 11 10:17:51 2024

@author: Marielle Pere
"""
# =============================================================================
# IMPORT
# =============================================================================
import os
import shutil
from post_processing.report_generation.microdissection_plot import microdissection_plot
import pandas as pd
from post_processing.analysis.analyze_trajectories import process_traj_all_wells

import matplotlib.pyplot as plt
import configparser
import numpy as np
from scipy.ndimage import uniform_filter1d as filt


# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    result_path = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241010_LCMM_PANC01_KC8_TRAIL/"
    config_plot_file = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241010_LCMM_PANC01_KC8_TRAIL/config_plot.ini"
    metadata_excel_file = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241010_LCMM_PANC01_KC8_TRAIL/metadata_EndFrame31.xlsx"
    pkl_file = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241022_LCMM_PANC01_KC8_TRAIL/20241022_LCMM_PANC01_KC8_TRAILEndFrame31_corrected.pkl"
    path_to_pkl_predictions = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241022_LCMM_PANC01_KC8_TRAIL/predictions_1h_HeLa_PANC_fold_4.pkl"
    
    result_path = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241022_LCMM_PANC01_KC8_TRAIL/" # Chemin vers les résultats
    config_plot_file = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241022_LCMM_PANC01_KC8_TRAIL/config_plot.ini" # Chemin vers le fichier de configuration de tracé
    metadata_excel_file = "/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241022_LCMM_PANC01_KC8_TRAIL/metadata_EndFrame31.xlsx"  # Chemin vers le fichier Excel

    result_path = "/mnt/nas/02_Analyzed_data/Image_analysis/2025/20250312_LCMM_HPAFII_KC1_TRAIL/"
    config_plot_file = os.path.join(result_path,"config_microdissection.ini")  # Chemin vers le fichier de configuration de tracé
    metadata_excel_file = os.path.join(result_path,"metadata_EndFrame39.xlsx" ) # Chemin vers le fichier Excel
    path_to_pkl_predictions = os.path.join(result_path,"predictions_1h_HeLa_PANC_fold_4.pkl")
    pkl_file = os.path.join(result_path,"20250312_LCMM_HPAFII_KC1_TRAILEndFrame39_CFP.pkl")

    folder_microdissection_debug = os.path.join(result_path, 'troubleshooting_post_microdissection')
    if not os.path.exists(folder_microdissection_debug):
        os.makedirs(folder_microdissection_debug)
    
    # Copy config_plot inside
    # Define source and destination paths
    folderA = result_path
    folderB = folder_microdissection_debug
    src_filename = 'config_plot.ini'
    dst_filename = 'config_plot_troubleshooting.ini'
    
    # Construct full paths
    src = os.path.join(folderA, src_filename)
    dst = os.path.join(folderB, dst_filename)

    # Copy the file and rename it in the process
    shutil.copy(src, dst)
    config_plot_file = os.path.join(folder_microdissection_debug,'config_plot_troubleshooting.ini')
    # Get configuration for processing trajectories
    config_features = configparser.ConfigParser()
    # print(config_file)
    config_features.read(config_plot_file)
    
    ranking_feature = config_features.get(
        'RankingParameters', 'ranking_feature')
    
    
    rescale_by_min = config_features.get(
        'Flags', 'rescale_by_min')
    # print(rescale_by_min)
    # microdissection_plot(metadata_excel_file,
    #                       os.path.join(folder_microdissection_debug,dst_filename),
    #                       troubleshooting_mode = True)
   
    #Run analyse trajectories to understand why
# =============================================================================
#     Compare trajectories obtained during LCMM with others type of signal processing
# =============================================================================
    
    # Load pkl et run analyzeTrajectories
    pkl = pd.read_pickle(pkl_file)
    time_limit_cutoff = int(config_features.get(
        'TimeInMinutes', 'time_limit_cutoff'))
    # Remove cells that died before the time limit cutoff
    pkl = pkl[pkl ['Death Time'] > time_limit_cutoff]
    df_fret = pkl.reset_index(drop=True) 
    raw_data_col = [col for col in pkl.columns if type(col) == int]
    
    # df, _ = process_traj_all_wells(df_fret, config_plot_file)
    # Set pandas option to display all columns
    pd.set_option('display.max_columns', None)
    # print(df)
    
    # Load pkl datasets
    # Read prediction file
    df_predictions = pd.read_pickle(path_to_pkl_predictions) 
    

    time_limit_minimum = int(config_features.get(
        'TimeInMinutes', 'time_limit_minimum'))
    label_rf = 'Label_'+ranking_feature
    
    # Set pandas option to display all columns
    pd.set_option('display.max_columns', None)
    df_sorted = df_predictions[[ranking_feature, label_rf , 'Original Cell ID','Position']].sort_values(by=ranking_feature)
    print(df_sorted)
    size = 13
    
    fig, ax = plt.subplots(1,1)
    for ind, row in df_predictions.iterrows():
        c = 'grey'
        traj = filt(row[raw_data_col].to_numpy(dtype=float), size=size, mode='nearest')
        traj = filt(traj, size=size, mode='nearest')
        traj = row[raw_data_col].to_numpy(dtype=float)
        ax.plot(raw_data_col, 
                  traj - np.min(traj[:1]), 
                  color = c,
                  label = str(row['Original Cell ID'])+'-'+row['Position'])
    
    for ind, row in df_predictions.iterrows():
        if row[label_rf] == 'Tolerant':
            c = 'blue'
            traj = filt(row[raw_data_col].to_numpy(dtype=float), size=size, mode='nearest')
            traj = filt(traj, size=size, mode='nearest')
            traj = row[raw_data_col].to_numpy(dtype=float)
            ax.plot(raw_data_col, 
                      traj  - np.min(traj [:1]), 
                      color = c,
                      label = str(row['Original Cell ID'])+'-'+row['Position'])
        elif row[label_rf] == 'Sensitive':
              c = 'red'
              traj = filt(row[raw_data_col].to_numpy(dtype=float), size=size, mode='nearest')
              traj = filt(traj, size=size, mode='nearest')
              traj = row[raw_data_col].to_numpy(dtype=float)
              ax.plot(raw_data_col, 
                      traj  - np.min(traj [:1]), 
                      color = c,
                      label = str(row['Original Cell ID'])+'-'+row['Position'])
        else:
            pass
             
    fig.show()      
    if ranking_feature == 'k':
        tt_columns_names = [
            col for col in df_predictions.columns if 'C8_model' in str(col)]
    else:
        tt_columns_names = [col for col in df_predictions.columns if 'slope_' in str(col) and 'deriv' not in str(col) and 'max' not in str(col) and 'mean' not in str(col) ]
    
    for ind_pkl,row_pkl in  df_fret.iterrows():
        c = 'grey'
        traj = filt(row[raw_data_col].to_numpy(dtype=float), size=size, mode='nearest')
        traj = filt(traj, size=size, mode='nearest')
        traj = row_pkl[raw_data_col].to_numpy(dtype=float)
        ax.plot(raw_data_col, 
                  traj - np.min(traj[:3]), 
                  color = c,
                  label = str(row['Original Cell ID'])+'-'+row['Position'])
    
    for ind, row in df_predictions.iterrows():
        if row[label_rf] == 'Tolerant':
            c = 'blue'
            traj = filt(row[raw_data_col].to_numpy(dtype=float), size=size, mode='nearest')
            traj = filt(traj, size=size, mode='nearest')
            traj = row_pkl[raw_data_col].to_numpy(dtype=float)
            ax.plot(raw_data_col, 
                      traj  - np.min(traj [:3]), 
                      color = c,
                      label = str(row['Original Cell ID'])+'-'+row['Position'])
        elif row[label_rf] == 'Sensitive':
              c = 'red'
              traj = filt(row[raw_data_col].to_numpy(dtype=float), size=size, mode='nearest')
              traj = filt(traj, size=size, mode='nearest')
              traj = row_pkl[raw_data_col].to_numpy(dtype=float)
              ax.plot(raw_data_col, 
                      traj  - np.min(traj [:3]), 
                      color = c,
                      label = str(row['Original Cell ID'])+'-'+row['Position'])
        else:
            pass
             
    # # slope_mean_test = []
    # # tt_deriv  = [col for col in df_predictions.columns if 'deriv_' in str(col) ]
    # # for ind, row in df_predictions.iterrows():
    # #     slope_mean_test.append(np.mean(np.gradient(row[tt_columns_names])[-4:]))
    # #     deriv = row[tt_deriv]
    # #     print('mean',np.mean(np.gradient(row[tt_columns_names])[-4:]), 
    # #           row['slope_mean_four_last_frames'],np.nanmean(deriv[-4:]),
    # #           df.loc[ind,'slope_mean_four_last_frames'])
    # #     print('max', np.max(np.gradient(row[tt_columns_names])), 
    #           # row['slope_max'], np.nanmax(deriv),
    # #           df.loc[ind,'slope_max'])
       
    
    # for ind, row in df_predictions.iterrows():
    #     print(ind, row['Position'], row['Original Cell ID'])
    #     c = 'grey'
    #     ax[1].plot(raw_data_col[:-1], 
    #               row[tt_columns_names], 
    #               color = c,
    #               label = str(row['Original Cell ID'])+'-'+row['Position'])
    
    # for (ind, row), (ind2,row_an) in zip(df_predictions.iterrows(),df.iterrows()):
    #     if row[label_rf] == 'Tolerant':
    #         c = 'blue'
    #         print('hahah',np.min(row_an[tt_columns_names][:1]),row_an[tt_columns_names][:1])
    #         ax[1].plot(raw_data_col[:-1], 
    #                   row[tt_columns_names],# - np.min(row_an[tt_columns_names][:1]),
    #                   color = c,
    #                   label = str(row['Original Cell ID'])+'-'+row['Position'])
    #     elif row[label_rf] == 'Sensitive':
    #           c = 'red'
    #           ax[1].plot(raw_data_col[:-1], 
    #                   row[tt_columns_names],#- np.min(row_an[tt_columns_names][:1]),
    #                   color = c,
    #                   label = str(row['Original Cell ID'])+'-'+row['Position'])
    #     else:
    #         pass
    #     ax[1].set_ylim([-0.05,0.1])
        
        
   
    # for (ind, row), (ind2,row_an) in zip(df_predictions.iterrows(),df.iterrows()):
    #     if row[label_rf] == 'Tolerant':
    #         c = 'blue'
    #         print('hahah',np.min(row_an[tt_columns_names][:1]),row_an[tt_columns_names][:1])
    #         ax[2].plot(raw_data_col[:-1], 
    #                   row_an[tt_columns_names],
    #                   color = c,
    #                   label = str(row['Original Cell ID'])+'-'+row['Position'])
    #     elif row[label_rf] == 'Sensitive':
    #           c = 'red'
    #           ax[2].plot(raw_data_col[:-1], 
    #                   row_an[tt_columns_names],
    #                   color = c,
    #                   label = str(row['Original Cell ID'])+'-'+row['Position'])
    #     else:
    #         pass
    #     ax[2].set_ylim([-0.05,0.1])
     
    plt.show()
   
# =============================================================================
# Check background
# =============================================================================
    # plt.close('all')
    # # Manip du 10 dec
    # result_path = '/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241210_LCMM_PANC01_KC8_TRAIL/'
    # name_exp = '20241210_LCMM_PANC01_KC8_TRAIL'
    # path_to_pkl_predictions = os.path.join(result_path,'predictions_1h_HeLa_PANC_fold_4.pkl')
    # df_predictions = pd.read_pickle(path_to_pkl_predictions) 
    
    
    # # # Manip du 10 oct
    # # result_path = '/mnt/nas/02_Analyzed_data/Image_analysis/2024/20241010_LCMM_PANC01_KC8_TRAIL/'
    # # name_exp = '20241010_LCMM_PANC01_KC8_TRAIL'
    # # path_to_pkl_predictions = os.path.join(result_path,'predictions_1h_HeLa_PANC_fold_4.pkl')
    # # df_predictions = pd.read_pickle(path_to_pkl_predictions) 
    
    # for ten in range(0,3):
    #     list_of_positions = [str(ten)+str(i) for i in range(1,10)] 
    #     fig, axs = plt.subplots(10,len(list_of_positions), figsize =(24,11),sharey='row', sharex = True)
        
        
    #     for ind_pos, position in enumerate(list_of_positions):
       
    #     # Read xlxs for position 23
    #         file_path = os.path.join(result_path,name_exp + f'_treat-01-Scene-{position}-P{int(position)}-A01EndFrame31/xlsx/features-cell.xlsx')
            
    #         # ['Edginess',"avg(CFP⊖bckgnd÷YFP⊖bckgnd)",
    #                    # 'centroid',
    #                    # "CFP⊖bckgnd", "POL", "POL entropy",
    #                    # "YFP⊖bckgnd", "area",
    #                    #  "area_convex", "axis_major_length", 
    #                    #  "axis_minor_length",
    #                    #  "feret_diameter_max", "inertia_tensor",
    #                    #  "perimeter_crofton"]
    #         list_of_feat = ["avg(CFP⊖bckgnd÷YFP⊖bckgnd)",'CFP',"CFP⊖bckgnd", "avg(CFP÷YFP)", "YFP", "YFP⊖bckgnd"]
            
    #         df_predictions_p23 = df_predictions[df_predictions.Position == 'P'+str(int(position))]
            
    #         dict_of_pd_feat = {}
    #         for feat, ax in zip(list_of_feat, axs[:,ind_pos].flatten()):
           
    #            # Sheet name to load (use the sheet name or index)
    #            sheet_name = feat  # Replace with the desired sheet name
               
    #            # Load the sheet into a DataFrame
    #            df = pd.read_excel(file_path, sheet_name=sheet_name, header = None)
    #            # Remove rows containing 'x'
    #            df = df[~df.apply(lambda row: row.astype(str).str.contains('x').any(), axis=1)]

    #            dict_of_pd_feat[feat] = df
               
           
    #         dict_of_pd_feat ['CFP bckgnd'] = -(dict_of_pd_feat['CFP⊖bckgnd'] - dict_of_pd_feat['CFP'])
    #         dict_of_pd_feat ['YFP bckgnd'] = -(dict_of_pd_feat['YFP⊖bckgnd'] - dict_of_pd_feat['YFP'])
    #         # Read file
    #         for feat, ax in zip(list(dict_of_pd_feat.keys()), axs[:,ind_pos].flatten()):
            
                
    #             df = dict_of_pd_feat[feat]
    #             # ax.set_title(feat)
    #             if ind_pos == 0:
    #                 ax.set_ylabel(feat, fontsize = 6)
    #             ax.set_xlabel('Frames')
                
    #             for ind, row in df.iterrows():
    #                 if ind +1 in df_predictions_p23['Original Cell ID'].to_numpy():
    #                     cor_row =  df_predictions_p23[df_predictions_p23['Original Cell ID'] == ind+1]
    #                     if cor_row['Label_slope_mean_four_last_frames'].iloc[0] == 'Ambiguous':
    #                         c = 'grey'
    #                     elif  cor_row['Label_slope_mean_four_last_frames'].iloc[0] == 'Sensitive':
    #                         c = 'r'
    #                     else:
    #                         c = 'b'
    #                     ax.plot(df.columns, row, color = c)
    #                     ax.text(df.columns[-1] + 1, row.iloc[-1],str(ind+1), fontsize = 5)
                
              
    #         for ind, row in df_predictions_p23.iterrows():
    #             c = 'grey'
    #             axs[8,ind_pos].plot(raw_data_col, 
    #                      row[raw_data_col],# - np.min(row[raw_data_col][:3]), 
    #                      color = c,
    #                      label = str(row['Original Cell ID'])+'-'+row['Position'])
    #             axs[9,ind_pos].plot(raw_data_col[1:], 
    #                      row[tt_columns_names],# - np.min(row[raw_data_col][:3]), 
    #                      color = c,
    #                      label = str(row['Original Cell ID'])+'-'+row['Position'])
    #             axs[8,ind_pos].text(raw_data_col[-1] + 1, row[raw_data_col[-1]],str(row['Original Cell ID']), fontsize = 5)
    #             axs[9,ind_pos].text(raw_data_col[-1] + 1, row[tt_columns_names[-1]],str(row['Original Cell ID']), fontsize = 5)
           
    #         for ind, row in df_predictions_p23.iterrows():
    #             if row[label_rf] == 'Tolerant':
    #                 c = 'blue'
    #                 axs[8,ind_pos].plot(raw_data_col, 
    #                          row[raw_data_col],# - np.min(row[raw_data_col][:3]), 
    #                          color = c,
    #                          label = str(row['Original Cell ID'])+'-'+row['Position'])
    #                 axs[9,ind_pos].plot(raw_data_col[1:], 
    #                          row[tt_columns_names],# - np.min(row[raw_data_col][:3]), 
    #                          color = c,
    #                          label = str(row['Original Cell ID'])+'-'+row['Position'])
    #                 axs[8,ind_pos].text(raw_data_col[-1] + 1, row[raw_data_col[-1]],str(row['Original Cell ID']), fontsize = 5)
    #                 axs[9,ind_pos].text(raw_data_col[-1] + 1, row[tt_columns_names[-1]],str(row['Original Cell ID']), fontsize = 5)
    #             elif row[label_rf] == 'Sensitive':
    #                  c = 'red'
    #                  axs[8,ind_pos].plot(raw_data_col, 
    #                           row[raw_data_col],# - np.min(row[raw_data_col][:3]), 
    #                           color = c,
    #                           label = str(row['Original Cell ID'])+'-'+row['Position'])
    #                  axs[9,ind_pos].plot(raw_data_col[1:], 
    #                           row[tt_columns_names],# - np.min(row[raw_data_col][:3]), 
    #                           color = c,
    #                           label = str(row['Original Cell ID'])+'-'+row['Position'])
    #                  axs[8,ind_pos].text(raw_data_col[-1] + 1, row[raw_data_col[-1]],str(row['Original Cell ID']), fontsize = 5)
    #                  axs[9,ind_pos].text(raw_data_col[-1] + 1, row[tt_columns_names[-1]],str(row['Original Cell ID']), fontsize = 5)
    #             else:
    #                 pass
                    
    #         axs[8,0].set_ylabel('Raw data during LCMM', fontsize = 6)
    #         axs[9,0].set_ylabel('Processed data during LCMM', fontsize = 6)
    #         axs[0,ind_pos].set_title('P'+position)
        
      
    #     plt.tight_layout()
    #     plt.show()
            
        
    