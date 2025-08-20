#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Oct 11 14:50:18 2024

@author: Marielle Pere
"""

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler
from ScPARK.phenotype_prediction.train_NN.train_and_evaluate_model import BinaryClassificationNN
from ScPARK.phenotype_prediction.train_NN.train_and_evaluate_model import compute_metrics
from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells
import os
import argparse
import configparser

def model_test(test_data_path, df_fret_path, train_data_path, model_path, 
               predicted_sensitive, predicted_tolerant, config_path, use_NN):

   
    
    # print('Use of NN',NN,type(NN))
    if use_NN:
        configuration = configparser.ConfigParser()
        configuration.read(config_path)
        test_data = np.load(test_data_path)
        df_fret = pd.read_pickle(df_fret_path)

        time_limit_cutoff = configuration.getint('TimeInMinutes', 'time_limit_cutoff')
        time_step = configuration.getint('TimeInMinutes', 'time_step')
        print(time_limit_cutoff)
        train_data = np.load(train_data_path)

        # last_frame = int([col for col in df_fret.columns if type(col) ==int][-1])
        # print(last_frame,type(last_frame))
        last_frame = int( time_limit_cutoff/time_step)

        X_test, y_test = test_data['features'], test_data['labels']
        X_test = X_test[:, :last_frame * 23]


        # Write a config_plot.ini for finding k, slope_max, slope_last_four_frames for this dataset
        # write_cutoff_to_config_plot(config_path, last_frame)
        
        # time depends on time step in configuration file
        
        print(X_test.shape)
        # Remove cells that died before the time limit cutoff
        alive_mask = df_fret['Death Time'] > time_limit_cutoff
        X_test = X_test[alive_mask, :]
        y_test = y_test[alive_mask]
        df_fret = df_fret[alive_mask].reset_index(drop=True)
       # Keep df_fret consistent with features
        print(X_test.shape)
        # Remove entries with NaN in features (only within the cutoff frame)
        nan_mask = np.isnan(X_test).any(axis=1)
        X_test = X_test[~nan_mask, :]
        y_test = y_test[~nan_mask]
        df_fret = df_fret[~nan_mask].reset_index(drop=True)  # Keep df_fret consistent with features
        print(X_test.shape)
        print("Processing test trajectories up to ", last_frame, " frames")
        # print('\n\n\n\ndf_fret_path = ',df_fret_path, df_fret)
        df, _ = process_traj_all_wells(df_fret, config_path)
        # print('\n\n\n\ndf = ',config_path, df)
        pd.set_option('display.max_columns', None)
        # print(df[['slope_max', 'slope_mean_four_last_frames']])
        # print('df_fret1 = ',df_fret)
        # print(df[['slope_max', 'slope_mean_four_last_frames']])



        columns_to_extract = ['slope_max']
        columns_train = df[columns_to_extract].values
        # Add extracted columns to the features matrix
        X_test = np.hstack((X_test, columns_train))

        print("Test tolerant:", sum(y_test == 0))
        print("Test sensitive:", sum(y_test == 1))

        # Must scale testing data the same way as training data
        train_data = np.load(train_data_path)
        X_train = train_data['features']
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        X_test_tensor = torch.tensor(X_test_scaled).float()
        y_test_tensor = torch.tensor(y_test).view(-1, 1).float()

        # Load the model configuration
        model_state = torch.load(model_path)
        input_size = model_state['input_size']
        layers = model_state['layers']

        # Initialize the model with the loaded configuration
        model = BinaryClassificationNN(input_size, layers)
        model.load_state_dict(model_state['state_dict'])
        model.eval()
        with torch.no_grad():
            probabilities = torch.sigmoid(model(X_test_tensor)).numpy().flatten()
            sorted_indices = np.argsort(probabilities)
            confident_indices = np.concatenate([sorted_indices[:predicted_tolerant], sorted_indices[-predicted_sensitive:]])

            confident_probabilities = np.full(len(probabilities), -1.0)  # Initialize with -1
            confident_probabilities[confident_indices] = probabilities[confident_indices]

            confident_labels = y_test_tensor[confident_indices].numpy().flatten()
            predictions = np.where(confident_probabilities[confident_indices] >= 0.5, 1, 0)

            accuracy, precision, recall, f1, npv = compute_metrics(confident_labels, predictions)

        print(f'Finished training with layers={layers}: '
              f'Accuracy={accuracy:.2f}, Precision={precision:.2f}, Recall={recall:.2f}, F1={f1:.2f}, NPV={npv:.2f}')
        # Get time_limit_cutoff before rewriting it
        time_limit_cutoff = int(configuration.get('TimeInMinutes', 'time_limit_cutoff'))
        # Add to the original pkl
        # Here use time of phenotyping as the last frame, so we can visualize the results

        df_result = df
        # print(df_result[['slope_max', 'slope_mean_four_last_frames']])
        # print(list(df_result.columns))
        df_result['NN_confidence'] = confident_probabilities
        df_result['Label_NN_confidence'] = np.where(confident_probabilities == -1, 'Ambiguous',
                                      np.where(confident_probabilities >= 0.5, 'Sensitive', 'Tolerant'))
        # Add the extracted columns to the df_result DataFrame
        # These we get from the old (shorter) cutoff and should overwrite anything calculated for time of phenotyping
        df_result[columns_to_extract] = df[columns_to_extract]
        df_result['slope_mean_four_last_frames'] = df['slope_mean_four_last_frames']
        df_result['k'] = df['k']

        # Select top 20 and bottom 20 slope_max_values
        slope_max_values = df['slope_max']
        sorted_slope_indices = np.argsort(slope_max_values)
        confident_slope_indices = np.concatenate([sorted_slope_indices[:predicted_tolerant], sorted_slope_indices[-predicted_sensitive:]])

        df_result['Label_slope_max'] = 'Ambiguous'
        df_result.loc[df_result.index[confident_slope_indices[:predicted_tolerant]], 'Label_slope_max'] = 'Tolerant'
        df_result.loc[df_result.index[confident_slope_indices[-predicted_sensitive:]], 'Label_slope_max'] = 'Sensitive'

        # Select top 20 and bottom 20 slope_mean_four_last_frames
        slope_last_values = df['slope_mean_four_last_frames']
        sorted_slope_last_indices = np.argsort(slope_last_values)
        confident_slope_last_indices = np.concatenate([sorted_slope_last_indices[:predicted_tolerant], sorted_slope_last_indices[-predicted_sensitive:]])
        df_result['Label_slope_mean_four_last_frames'] = 'Ambiguous'
        df_result.loc[df_result.index[confident_slope_last_indices[:predicted_tolerant]], 'Label_slope_mean_four_last_frames'] = 'Tolerant'
        df_result.loc[df_result.index[confident_slope_last_indices[-predicted_sensitive:]], 'Label_slope_mean_four_last_frames'] = 'Sensitive'

        # Select top 20 and bottom 20 k_values
        k_values = df['k']
        sorted_k_indices = np.argsort(k_values)
        confident_k_indices = np.concatenate([sorted_k_indices[:predicted_tolerant], sorted_k_indices[-predicted_sensitive:]])

        df_result['Label_k'] = 'Ambiguous'
        df_result.loc[df_result.index[confident_k_indices[:predicted_tolerant]], 'Label_k'] = 'Tolerant'
        df_result.loc[df_result.index[confident_k_indices[-predicted_sensitive:]], 'Label_k'] = 'Sensitive'

        return df_result
    else:

        df_fret = pd.read_pickle(df_fret_path)
        # Remove cells that died before the time limit cutoff
        configuration = configparser.ConfigParser()
        configuration.read(config_path)
        time_limit_cutoff = int(configuration.get('TimeInMinutes', 'time_limit_cutoff'))
        alive_mask = df_fret['Death Time'] >= time_limit_cutoff
        df_fret = df_fret[alive_mask].reset_index(drop=True)
        # Identify columns named with integers
        integer_columns = [col for col in df_fret.columns if isinstance(col, int)]
        
        # Create a mask for rows without NaN in integer-named columns
        nan_mask = ~df_fret[integer_columns].isna().any(axis=1)
        
        
        df_fret = df_fret[nan_mask].reset_index(drop=True)
        
        print('df_fret',df_fret)
        # Keep df_fret consistent with features
        # Remove entries with NaN in features (only within the cutoff frame)
        # print('\n\n\n\ndf_fret_path = ',df_fret_path, df_fret)
        df, _ = process_traj_all_wells(df_fret, config_path)
        # print('\n\n\n\ndf = ',config_path, df)
        pd.set_option('display.max_columns', None)
        # print(df[['slope_max', 'slope_mean_four_last_frames']])
        # print('df_fret1 = ',df_fret)
        # print(df[['slope_max', 'slope_mean_four_last_frames']])

        time_limit_cutoff = int(configuration.get('TimeInMinutes', 'time_limit_cutoff'))
        # Add to the original pkl
        # Here use time of phenotyping as the last frame, so we can visualize the results

        df_result = df
        # print(df_result[['slope_max', 'slope_mean_four_last_frames']])
        # print(list(df_result.columns))
        df_result['NN_confidence'] = np.NaN
        df_result['Label_NN_confidence'] = 'Not used'
        # Add the extracted columns to the df_result DataFrame
        # These we get from the old (shorter) cutoff and should overwrite anything calculated for time of phenotyping


        # Select top 20 and bottom 20 slope_max_values
        slope_max_values = df['slope_max']
        sorted_slope_indices = np.argsort(slope_max_values)
        confident_slope_indices = np.concatenate(
            [sorted_slope_indices[:predicted_tolerant], sorted_slope_indices[-predicted_sensitive:]])

        df_result['Label_slope_max'] = 'Ambiguous'
        df_result.loc[df_result.index[confident_slope_indices[:predicted_tolerant]], 'Label_slope_max'] = 'Tolerant'
        df_result.loc[df_result.index[confident_slope_indices[-predicted_sensitive:]], 'Label_slope_max'] = 'Sensitive'

        # Select top 20 and bottom 20 slope_mean_four_last_frames
        slope_last_values = df['slope_mean_four_last_frames']
        sorted_slope_last_indices = np.argsort(slope_last_values)

        confident_slope_last_indices = np.concatenate(
            [sorted_slope_last_indices[:predicted_tolerant], sorted_slope_last_indices[-predicted_sensitive:]])
        df_result['Label_slope_mean_four_last_frames'] = 'Ambiguous'


        df_result.loc[df_result.index[
            confident_slope_last_indices[:predicted_tolerant]], 'Label_slope_mean_four_last_frames'] = 'Tolerant'
        df_result.loc[df_result.index[
            confident_slope_last_indices[-predicted_sensitive:]], 'Label_slope_mean_four_last_frames'] = 'Sensitive'

        # Select top 20 and bottom 20 k_values
        k_values = df['k']
        sorted_k_indices = np.argsort(k_values)
        confident_k_indices = np.concatenate(
            [sorted_k_indices[:predicted_tolerant], sorted_k_indices[-predicted_sensitive:]])

        df_result['Label_k'] = 'Ambiguous'
        df_result.loc[df_result.index[confident_k_indices[:predicted_tolerant]], 'Label_k'] = 'Tolerant'
        df_result.loc[df_result.index[confident_k_indices[-predicted_sensitive:]], 'Label_k'] = 'Sensitive'

        return df_result
    
    
def str_to_bool(value):
    if value.lower() in ('true', '1', 'yes', 'y'):
        return True
    elif value.lower() in ('false', '0', 'no', 'n'):
        return False
    else:
        raise argparse.ArgumentTypeError(f"Boolean value expected, got {value}")
        
        
def get_final_time_frame_and_training_dataset_path_for_PP():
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
  
    return final_time_frame, training_dataset_path

if __name__ == "__main__":
   



    parser = argparse.ArgumentParser(description='Test model on new data.')
    parser.add_argument('path', type=str, help='Path to test data npz and pkl')
    parser.add_argument('config_path', type=str,  help='Configuration file, with model_name and how many cells to select. '
                                                                      'Will use dataset_train_{name}.npz for training set scaling and model_{name}.pth')
    
    args = parser.parse_args()

    test_data_path = args.path
    config_features = configparser.ConfigParser()
    config_features.read(args.config_path)
    model_name = config_features.get('RankingParameters', 'model_name')

    predicted_sensitive = config_features.get('SelectionParameters', 'predicted_sensitive_cells_to_select')
    predicted_tolerant = config_features.get('SelectionParameters', 'predicted_tolerant_cells_to_select')
    use_NN = config_features.getboolean('RankingParameters','use_neuralnet_for_prediction')
    
    time_step = config_features.getint('TimeInMinutes', 'time_step')
    
    time_limit_cutoff = config_features.getint('TimeInMinutes', 'time_limit_cutoff')
    
    
    final_time_frame, training_dataset_path = get_final_time_frame_and_training_dataset_path_for_PP()
    
    phenotyping_frame = int(time_limit_cutoff/time_step)
    
    root_directory = os.path.join(training_dataset_path,'PP_NN_original_dataset')
    train_data_path = os.path.join(root_directory, f'dataset_train_{model_name}_{phenotyping_frame}.npz')
    model_path = os.path.join(root_directory, f'model_{model_name}_{phenotyping_frame}.pth')
    
    
    if os.path.exists(model_path) and use_NN:
        print('\n\nLaunching prediction using model ', model_path)
    else:
        use_NN = False
        print('\n\nLaunching prediction without model ', model_path)
        if not os.path.exists(model_path):
            print(f'\n\nModel {model_path} does not exist.')
    
 

    test_data = os.path.join(test_data_path, f"dataset_{final_time_frame}.npz")
    test_pkl = os.path.join(test_data_path, f"dataset_fret_{final_time_frame}.pkl")
   
  
    df_result = model_test(test_data_path=test_data,
                           df_fret_path=test_pkl,
                           train_data_path = train_data_path,
                           model_path = model_path,
                           predicted_sensitive=int(predicted_sensitive),
                           predicted_tolerant=int(predicted_tolerant),
                           config_path=args.config_path, use_NN = use_NN)
    df_result.to_pickle(os.path.join(test_data_path, f"predictions_{model_name}.pkl"))
    print(f"Finished testing. Results saved to {test_data_path}/predictions_{model_name}.pkl")
   