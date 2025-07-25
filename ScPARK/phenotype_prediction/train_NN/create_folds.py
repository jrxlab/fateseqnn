import numpy as np
import pandas as pd
import os
import sys
import argparse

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

def create_folds(metadata, features, labels, uids, root_dir, name):
    """Creates and saves 5 folds leaving one of the July 2024 datasets out."""
    july_2024_dates = ['2024-07-09', '2024-07-11', '2024-07-17', '2024-07-19', '2024-07-24']
    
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
        train_npz_filename = os.path.join(root_dir, f'dataset_train_{name}_fold_{i+1}.npz')
        train_pkl_filename = os.path.join(root_dir, f'dataset_train_{name}_fold_{i+1}.pkl')
        
        save_dataset(train_features, train_labels, train_uids, train_metadata, train_npz_filename, train_pkl_filename)

if __name__ == "__main__":
    root_dir = '/mnt/nas/02_Analyzed_data/Image_analysis/datasets'
    root_dir = '/mnt/nas/02_Analyzed_data/Training_NN/easidrug_nn_model_datasets'
    parser = argparse.ArgumentParser(description='Create five folds with each July dataset held out.')
    parser.add_argument('name', type=str, help='Dataset name: dataset_train_{name}.npz')
    args = parser.parse_args()
    name = args.name

    # Paths to the full dataset files
    npz_file = os.path.join(root_dir, f'dataset_train_{name}.npz')

    pkl_file = os.path.join(root_dir, f'dataset_train_{name}.pkl')

    # Load the dataset
    features, labels, uids, metadata = load_dataset(npz_file, pkl_file)

    # Create and save the folds
    create_folds(metadata, features, labels, uids, root_dir, name)

