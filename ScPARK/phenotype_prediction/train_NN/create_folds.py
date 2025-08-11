import numpy as np
import pandas as pd
import os
import sys
import argparse
import configparser

def load_dataset(npz_file, pkl_file):
    """Load the dataset from .npz and metadata from .pkl file."""
    with np.load(npz_file) as data:
        features = data['features']
        labels = data['labels']
        uids = data['uids']

    metadata = pd.read_pickle(pkl_file)

    return features, labels, uids, metadata

def save_dataset(features, labels, uids, metadata, npz_filename, pkl_filename):
    """Save the dataset to a .npz and metadata to a .pkl file."""
    np.savez(npz_filename, features=features, labels=labels, uids=uids)
    metadata.to_pickle(pkl_filename)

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
  
    return final_time_frame, training_dataset_path, folds_list
def create_folds(metadata, features, labels, uids, root_dir, name, last_frame,folds_list):
    """Creates and saves 5 folds leaving one of the July 2024 datasets out."""

    july_2024_dates = folds_list
#     ['2024-07-09', '2024-07-11', '2024-07-17', '2024-07-19', '2024-07-24',# Panc
#                        '2025-01-15','2025-01-16','2025-01-21',# SW
#                        '2025-03-04','2025-03-05','2025-03-11','2025-02-06','2025-02-12',# HPAF
#                        '2023-11-20','2023-11-22','2023-11-29','2023-11-30','2023-12-01' # dld

                       
# ]
    
    for i, leave_out_date in enumerate(july_2024_dates):
        # Convert string date to datetime object
        leave_out_date = pd.to_datetime(leave_out_date).date()

        # Identify indices for training and testing
        test_indices = metadata[metadata['Date'] == leave_out_date].index.tolist()
        train_indices = metadata[metadata['Date'] != leave_out_date].index.tolist()

        # Split the data
        train_features = features[train_indices]
        train_labels = labels[train_indices]
        train_uids = uids[train_indices]
        train_metadata = metadata.iloc[train_indices]

        test_features = features[test_indices]
        test_labels = labels[test_indices]
        test_uids = uids[test_indices]
        test_metadata = metadata.iloc[test_indices]

        # Save each fold to disk
        train_npz_filename = os.path.join(root_dir, f'dataset_train_{name}_fold_{i+1}_{last_frame}.npz')
        train_pkl_filename = os.path.join(root_dir, f'dataset_train_{name}_fold_{i+1}_{last_frame}.pkl')
        
        save_dataset(train_features, train_labels, train_uids, train_metadata, train_npz_filename, train_pkl_filename)

if __name__ == "__main__":
    root_dir = '/mnt/nas/02_Analyzed_data/Image_analysis/datasets'
    root_dir = '/mnt/nas/02_Analyzed_data/Training_NN/easidrug_nn_model_datasets'
    final_time_frame, training_dataset_path, folds_list = get_final_time_frame_folds_and_training_dataset_path_for_PP()
    
    root_dir  = os.path.join(training_dataset_path,'PP_NN_original_dataset'
                             )
    parser = argparse.ArgumentParser(description='Create five folds with each July dataset held out.')
    parser.add_argument('name', type=str, help='Dataset name: dataset_train_{name}.npz')
    parser.add_argument('--last_frame', type=str, help='last frame used in training dataset', default = 17)
    args = parser.parse_args()
    name = args.name

    # Paths to the full dataset files
    npz_file = os.path.join(root_dir, f'dataset_train_{name}_{args.last_frame}.npz')

    pkl_file = os.path.join(root_dir, f'dataset_train_{name}_{args.last_frame}.pkl')

    # Load the dataset
    features, labels, uids, metadata = load_dataset(npz_file, pkl_file)

    # Create and save the folds
    create_folds(metadata, features, labels, uids, root_dir, name, last_frame = args.last_frame, folds_list = folds_list )

