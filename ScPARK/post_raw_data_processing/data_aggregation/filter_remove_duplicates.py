import os
import numpy as np
import pandas as pd
import argparse
import sys

import configparser
from pathlib import Path
from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells

#from sklearn.model_selection import train_test_split

def read_filter_criteria(file_path):
    """
    Reads filter criteria from an Excel file.

    Parameters:
        file_path (str): Path to the Excel file containing filter criteria.

    Returns:
        list of dict: The filter criteria as a list of dictionaries.
    """
    df = pd.read_excel(file_path)
    criteria = []
    for _, row in df.iterrows():
        wells = row['Wells'].split(',')  # Assuming wells are comma-separated in the Excel file
        control_wells = row.get('Control Wells', '').split(',')  # Read control wells, if exists
        criteria.append({'Date': row['Date'], 'Wells': wells, 'Control Wells': control_wells})
    return criteria


def standardize_dates(date_series):
    """
    Converts a series of dates into a standardized format (YYYY-MM-DD).

    Parameters:
        date_series (iterable): A series or list of date strings.

    Returns:
        list: A list of date objects in the standardized format.
    """
    standardized_dates = []
    for date in date_series:
        # Check if the date is already in the correct format (YYYY-MM-DD)
        if isinstance(date, str) and "-" in date:
            standardized_date = pd.to_datetime(date, format='%Y-%m-%d').date()
        else:
            # Assuming the date is in the 'YYYYMMDD' format
            standardized_date = pd.to_datetime(date, format='%Y%m%d', errors='coerce').date()
        standardized_dates.append(standardized_date)
    return standardized_dates


# Function to standardize cell line names based on their prefix
def standardize_cell_line_name(cell_line):
    # Convert the cell line name to lowercase to ensure case insensitivity
    cell_line_lower = cell_line.lower()
    if cell_line_lower.startswith('he'):
        return 'HeLa'
    elif cell_line_lower.startswith('pa'):
        return 'PANC'
    elif cell_line_lower.startswith('dl'):
        return 'DLD'
    elif cell_line_lower.startswith('sw837'):
        return 'SW837'
    elif cell_line_lower.startswith('hpaf'):
        return 'HPAFII'
    else:
        return cell_line  # Return the original

def write_cutoff_to_config_plot(config_path, last_frame):
    # NB: Here we are calculating FRET features at last_frame to add to features
    # This is different from when we used the k at time_phenotyping to find ambiguous class
    # Write a config_plot.ini for finding k, slope_max, slope_last_four_frames for this dataset
    script_path = Path(__file__).resolve()

    # Navigate two levels up to reach the 'post_processing' directory, find default config_plot.ini
    # fateseqnn_dir = script_path.parents[1]
    # report_generation_dir = fateseqnn_dir/'ScPARK'/'post_raw_data_processing' / 'report_generation'/'LCMM_reports'/'config_files_template'
    # config_plot_path = report_generation_dir / 'config_uDIS_plot.ini'
    
    config_plot_path = os.path.join('ScPARK','post_raw_data_processing','report_generation','LCMM_reports','config_files_template','config_uDIS_plot.ini')

    print('config_plot_path',config_plot_path)
    config = configparser.ConfigParser()
    config.read(config_plot_path)
    time_step = config['TimeInMinutes']['time_step']
    cutoff = int(time_step) * last_frame
    # set cutoff for calculating k, slope_max, slope_last_frames
    config['TimeInMinutes']['time_limit_cutoff'] = str(cutoff)
    # set time limit fate to avoid error when time_limit_fate is "null"
    config['TimeInMinutes']['time_limit_fate'] = config['TimeInMinutes']['time_limit_phenotype']

    # Step 3: Write the changes back to the config.ini file, will be read below in analyze_trajs
    with open(config_path, 'w') as configfile:
        config.write(configfile)

def _load_data(root_directory,last_frame_during_dataset_construction , existing_metadata=None, augment_data=False):
    """
    Loads all npz files that exist beneath the root directory, extracting features, labels, uids, and metadata
    and concatenating. Additionally, loads the most recent pkl file in each directory to get the phenotype
    information and create labels based on it.

    If augment_data is true, also loads the augmented directory, which contains pipeline runs for all the control
    wells at time points of +1h, +2h, up to +9h

    Parameters:
        root_directory (str): The root directory path where the dataset files are stored.
        augment_data (bool): Whether to augment the data by adding in the controls at 1h, 2h, etc

    Returns:
        tuple: A tuple containing the features matrix, labels matrix, uids, and metadata DataFrame.
    """
    all_features = []
    all_labels = []
    all_uids = []
    all_metadata = []
    for subdir, dirs, files in os.walk(root_directory):
        if "_LCM_" in subdir:
            
            npz_path = None
            pkl_path = None
            for file in files:
                if file == f"dataset_{last_frame_during_dataset_construction}.npz":
                    npz_path = os.path.join(subdir, file)
                    print('NPZ path: ',npz_path )
                elif file == f'dataset_fret_{last_frame_during_dataset_construction}.pkl':
                    pkl_path = os.path.join(subdir, file)
                    print('PKL path: ',pkl_path )
            if augment_data:
                load_data = npz_path and pkl_path
            else:
                # ignore everything under augmented directory when augment_data is false
                load_data = npz_path and pkl_path and "augmented" not in subdir
    
            if load_data:
                pkl_df = pd.read_pickle(pkl_path)
                pkl_df['Date'] = standardize_dates(pkl_df['Date'])
                #print(pkl_df['Date'].unique(), pkl_df['Well'].unique())
                pkl_df.rename(columns={"Cell Type": "Cell Line"}, inplace=True)
    
                # Apply the standardization function to the 'Cell Line' column
                pkl_df['Cell Line'] = pkl_df['Cell Line'].apply(standardize_cell_line_name)
    
                pkl_df.insert(loc=1, column='Group', value=pkl_df['Date'].astype(str) + '_' +
                                                                              pkl_df['Treatment'].astype(str) + '_' +
                                                                              pkl_df['Dose'].astype(str) + '_' +
                                                                              pkl_df['Cell Line'].astype(str))
    
                # Filter out dates that are already in existing_metadata
                if existing_metadata is not None:
                    new_dates = set(pkl_df['Date']) - set(existing_metadata['Date'])
                    if new_dates:
                        pkl_df = pkl_df[pkl_df['Date'].isin(new_dates)]
                    else:
                        continue
                data = np.load(npz_path)
                all_features.append(data['features'])
                all_labels.append(data['labels'])
                all_uids.append(data['uids'])
                # NB: if we ever want to go back to ambiguous labels based on the k value at 6 hours, we would
                # need to run analyze trajs here
                all_metadata.append(pkl_df)

    if not all_metadata:
        print("No new data to load. All dates are already included in the existing dataset.")
        return None, None, None, None

    # Convert lists to numpy arrays and concatenate along the first axis
    features_matrix = np.concatenate(all_features, axis=0)
    labels_matrix = np.concatenate(all_labels, axis=0)
    uids_matrix = np.concatenate(all_uids, axis=0)

    # Concatenate all metadata DataFrames
    metadata_df = pd.concat(all_metadata, ignore_index=True)

    return features_matrix, labels_matrix, uids_matrix, metadata_df


def _filter_by_criteria(metadata_df, features_matrix, labels_matrix, uids_matrix, criteria, existing_metadata=None):
    """
    Filters the dataset based on specified criteria (defined above)

    Parameters:
        metadata_df (DataFrame): The DataFrame containing metadata for the dataset.
        features_matrix (ndarray): The numpy array containing the features.
        labels_matrix (ndarray): The numpy array containing the labels.
        criteria (list of dict): The criteria used for filtering, each as a dictionary with 'Date' and 'Wells'.

    Returns:
        tuple: Filtered features, labels, and metadata based on the criteria.
    """
    filtered_indices = []
    #metadata_df['Date'] = standardize_dates(metadata_df['Date'])

    matched_criteria = set()
    for criterion in criteria:
        date = pd.to_datetime(criterion['Date']).date()
        
        
        wells = criterion['Wells']
        # print('Date and well in criteria', date, wells)
        # print('Date and well in metadata_ddf, ',metadata_df['Date'].head(),metadata_df['Well'].head())
        for well in wells:
            # Find indices where both date and well match the criterion
            idx = metadata_df[(metadata_df['Date'] == date) & (metadata_df['Well'].isin([well]))].index
            print('Found match',idx)
            if not idx.empty:
                matched_criteria.add(f"{date}-{well}") # ensure that we get hits for all dates and wells we want
            filtered_indices.extend(idx.tolist())
            # check if we already have it in already loaded data, just to avoid the warning message
            if existing_metadata is not None:
                idx = existing_metadata[(existing_metadata['Date'] == date) & (existing_metadata['Well'].isin([well]))].index
                if not idx.empty:
                    matched_criteria.add(f"{date}-{well}")  # ensure that we get hits for all dates and wells we want

    # Filter the metadata, features, and labels
    filtered_metadata = metadata_df.loc[filtered_indices]
    filtered_labels = labels_matrix[filtered_indices]
    filtered_uids = uids_matrix[filtered_indices]
    filtered_features = features_matrix[filtered_indices, :]
    
        
    print('filtered_features',filtered_features)
    print('filtered_labels',filtered_labels)
    print('filtered_uids',filtered_uids)
    print('filtered_metadata',filtered_metadata)
    

    # Check if all criteria are matched
    all_criteria_matched = True
    for criterion in criteria:
        date = pd.to_datetime(criterion['Date']).date()
        wells = criterion['Wells']
        for well in wells:
            if f"{date}-{well}" not in matched_criteria:
                all_criteria_matched = False
                # Optionally, print a warning or raise an error
                print(f"Warning: No match found for criterion with date {date} and well {well}.")
    if not all_criteria_matched:
        print("Warning: not all criteria matched")

    if len(matched_criteria) == 0:
        print("ERROR: no matched criteria")
        print("Be sure you have activated the virtual environment (venv); different versions of pandas can cause the criteria not to be found")
        sys.exit(1)
    return filtered_features, filtered_labels, filtered_uids, filtered_metadata


def augment_training_data(features, labels, uids, metadata, last_frame):
    """
    Augments the training data by stepping 1, 2, 3, 4, 5 time points. This will be a repeat of data the neural net
    has already seen, just slightly shifted.

    Parameters:
        features (ndarray): The numpy array containing the features.
        labls (ndarray): The numpy array containing the labels.
        uids (ndarray): The numpy array containing the uids.
        metadata (DataFrame): The DataFrame containing metadata.
        last_frame (int): The last frame to use, e.g. 20 for an hour
    Returns:
        tuple: The updated features, labels, uids, and metadata augmented.
    """
    augmented_features_list = [features[:, :last_frame*23]]
    augmented_labels_list = [labels]
    augmented_metadata_list = [metadata]
    augmented_uid_list = [uids]

    for t in range(1, 5):
        start_index = t * 23
        end_index = (last_frame + t) * 23
        if end_index <= features.shape[1]:
            augmented_features = features[:, start_index:end_index]
            augmented_features_list.append(augmented_features)

            death_index = 120 + t
            augmented_labels = (metadata['Death Time'].abs() >= death_index).astype(int).values
            augmented_labels = 1 - augmented_labels
            augmented_labels_list.append(augmented_labels)

            augmented_uids = [f"{uid}_t{t}" for uid in uids]
            augmented_uid_list.append(augmented_uids)

            augmented_metadata = metadata.copy()
            augmented_metadata.insert(1, 'Augmented', t)
            augmented_metadata['Classification'] = augmented_labels
            augmented_metadata_list.append(augmented_metadata)

    augmented_features = np.concatenate(augmented_features_list, axis=0)
    augmented_labels = np.concatenate(augmented_labels_list, axis=0)
    augmented_metadata = pd.concat(augmented_metadata_list, axis=0)
    augmented_uids = np.concatenate(augmented_uid_list, axis=0)

    return augmented_features, augmented_labels, augmented_uids, augmented_metadata


def _remove_duplicates(feats, lbls, uids, md, last_frame):
    """
    Removes duplicate cells (divisions), NaN entries, and cell death before the time of training from the dataset.
    Assigns a label '2' to any entries with conflicting labels for the same features.

    Parameters:
        feats (ndarray): The numpy array containing the features.
        lbls (ndarray): The numpy array containing the labels.
        md (DataFrame): The DataFrame containing metadata.

    Returns:
        tuple: The updated features, labels, and metadata with duplicates and NaNs removed.
    """
    if last_frame is not None:
        # Keep rows from md where 'Death Time' >= last_frame
        death_time_condition = md['Death Time'] >= last_frame
        md = md[death_time_condition].reset_index(drop=True)
        feats = feats[death_time_condition.values, :]
        lbls = lbls[death_time_condition.values]
        uids = uids[death_time_condition.values]

    # Remove entries with NaN in features
    nan_mask = np.isnan(feats).any(axis=1)
    feats = feats[~nan_mask, :]
    lbls = lbls[~nan_mask]
    uids = uids[~nan_mask]
    md = md.loc[~nan_mask].reset_index(drop=True)

    unique_features = {}
    conflicts = set()
    feats_to_check = feats.copy()
    last_index = last_frame*23
    feats_to_check = feats_to_check[:, :last_index]
    # Here we are checking for the exact same values on every single feature for two different cells
    for i in range(len(feats_to_check)):
        feature_tuple = tuple(feats_to_check[i])
        if feature_tuple not in unique_features:
            # Store the index of the first occurrence
            unique_features[feature_tuple] = (i, lbls[i])
        else:
            # Check if the existing label matches the new label
            # i.e. tolerant or sensitive
            index, existing_label = unique_features[feature_tuple]
            ### Removing conflict, previously set to ambiguous
            if not np.array_equal(lbls[i], existing_label):
                #lbls[index] = 2  # Set the first occurrence label to '2' (Ambiguous)
                #lbls[i] = 2     # Set the current occurrence label to '2' (Ambiguous)
                conflicts.update([index, i]) # Add both indices to conflict set

    # Update metadata 'Classification' based on conflicts
    #for idx in conflicts:
    #    md.at[idx, 'Classification'] = 2

    # Collect indices of first occurrences, whether conflicted or not
    #unique_indices = [idx for idx, _ in unique_features.values()]

    # Assemble final outputs using the unique indices collected
    #updated_features = feats[unique_indices]
    #updated_labels = lbls[unique_indices]
    #updated_metadata = md.iloc[unique_indices].reset_index(drop=True)

    # Create a mask to exclude conflicted entries
    conflict_mask = np.array([i not in conflicts for i in range(len(feats_to_check))])
    # Apply the mask to the features, labels, and metadata
    updated_features = feats[conflict_mask]
    updated_labels = lbls[conflict_mask]
    updated_uids = uids[conflict_mask]
    updated_metadata = md[conflict_mask].reset_index(drop=True)

    return updated_features, updated_labels, updated_uids, updated_metadata


def load_and_preprocess_data(LCM_directory,root_directory, filter_criteria, name, last_frame, augment_data,last_frame_during_dataset_construction,
                             C8_activity_phenotyping_features = ['slope_mean_four_last_frames','slope_max']):
    """
    Loads, filters, and preprocesses data from npz files and metadata, then splits into training and test datasets.
    If a dataset with the specified name already exists, it will attempt to add any new data.

    Parameters:
        root_directory (str): The root directory path where the dataset files are stored.
        filter_criteria (list of dict): The criteria used for filtering, each as a dictionary.
        name (str): output name
        first_frame (int): Optional first frame, for data augmentation (should normally be None)
        last_frame (int): Optional last frame, for tweaking how many frames we train on

    Returns:
        None: This function saves the processed datasets and metadata to disk under dataset_train_{name}.npz and
        dataset_test_{name}.npz
    """
    existing_metadata = None
    existing_features = None
    existing_labels = None
    existing_uids = None

    dataset_npz_path = os.path.join(root_directory, 'PP_NN_original_dataset', f'dataset_train_{name}_{last_frame}.npz')
    dataset_pkl_path = os.path.join(root_directory, 'PP_NN_original_dataset', f'dataset_train_{name}_{last_frame}.pkl')
    if os.path.exists(dataset_npz_path) and os.path.exists(dataset_pkl_path):
        print(f"Existing dataset found with the name '{name}'. Loading data...")
        existing_data = np.load(dataset_npz_path)
        existing_features = existing_data['features']
        existing_labels = existing_data['labels']
        existing_uids = existing_data['uids']
        existing_metadata = pd.read_pickle(dataset_pkl_path)
    features, labels, uids, metadata = _load_data(LCM_directory, existing_metadata=existing_metadata,
                                                  augment_data=augment_data,
                                                  last_frame_during_dataset_construction  = last_frame_during_dataset_construction )
    
       
    # print('features',features)
    # print('labels',labels)
    # print('uids',uids)
    # print('metadata',metadata)
    if features is None:
        print("No new data to add. Exiting...")
        return

    # Apply the filtering function
    filtered_features, filtered_labels, filtered_uids, filtered_metadata = _filter_by_criteria(metadata, features,
                                                                               labels, uids, filter_criteria, existing_metadata)
    
    # print('filtered_features',filtered_features)
    # print('filtered_labels',filtered_labels)
    # print('filtered_uids',filtered_uids)
    # print('filtered_metadata',filtered_metadata)
    updated_features, updated_labels, updated_uids, updated_metadata = _remove_duplicates(filtered_features, filtered_labels,
                                                                           filtered_uids, filtered_metadata, last_frame)

    if augment_data:
        updated_features, updated_labels, updated_uids, updated_metadata = augment_training_data(updated_features, updated_labels,
                                                                                                updated_uids, updated_metadata,
                                                                                                last_frame)
    updated_features = updated_features[:, :last_frame * 23]
    updated_features = updated_features[:, :last_frame * 23]

    config_path = os.path.join(root_directory,  'config_uDIS_train.ini')
    # Write a config_plot.ini for finding k, slope_max, slope_last_four_frames for this dataset
    write_cutoff_to_config_plot(config_path, last_frame)

    metadata_short, _ = process_traj_all_wells(updated_metadata, config_path)

    columns_to_extract = C8_activity_phenotyping_features
    columns_train = metadata_short[columns_to_extract].values

    # Add extracted columns to the features matrix
    updated_features = np.hstack((updated_features, columns_train))

    if existing_metadata is not None:
        print(f"Adding new data to the existing dataset '{name}'...")
        updated_features = np.concatenate((existing_features, updated_features), axis=0)
        updated_labels = np.concatenate((existing_labels, updated_labels), axis=0)
        updated_uids = np.concatenate((existing_uids, updated_uids), axis=0)
        updated_metadata = pd.concat([existing_metadata, updated_metadata], ignore_index=True)
        name += "_updated"


    # Save all the training data
    np.savez_compressed(
        os.path.join(root_directory, 'PP_NN_original_dataset', 'dataset_train_' + name + f'_{last_frame}.npz'),
        features=updated_features, labels=updated_labels, uids=updated_uids)

    updated_metadata.to_pickle(
        os.path.join(root_directory, 'PP_NN_original_dataset', 'dataset_train_' + name + f'_{last_frame}.pkl'))

    print("Data preprocessing and split complete.")

def get_paths_and_last_phenotyping_frame():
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
    path_to_analyzed_LCM_folder = config_glow.get('Paths','path_to_analyzed_LCM_folder')
    path_to_training_PP_folder = config_glow.get('Paths','path_to_training_PP_folder')
    
    last_frame_phenotyping = config_glow.getint('PhenotypePrediction','final_time_frame')
  
    return path_to_analyzed_LCM_folder,path_to_training_PP_folder, last_frame_phenotyping
# Main execution
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Filter dataset based on criteria and split into training and test.')
    parser.add_argument('--filter_criteria_xlsx_file', type=str, help='Path to the Excel file containing filter criteria',
                        default = '/mnt/nas/02_Analyzed_data/Training_NN/Training_NN_MP_082025/filter_criteria_HeLa_PANC_DLD_SW_HPAF.xlsx')
    parser.add_argument('--name', type=str, help='Name suffix for the output files. This function saves the processed datasets '
                                               'and metadata to disk under dataset_train_{name}.npz and dataset_train_{name}.pkl',
                                               default = '20250807_test_MP')
    parser.add_argument('--last_frame', type=int, help='The time cutoff in frames (e.g. 20 for 1 hr); this is where slope_max will be calculated'
                                                     'and the features used will be up to 23*{last_frame}',
                                                     default = 17)
    parser.add_argument('--augment_data', action='store_true', help='Optional data augmentation (includes '
                                                                    'both control wells stepped at 1h and artificial '
                                                                    'augmented time samplings',
                                                                    default = False)
    
    parser.add_argument('--C8_activity_phenotyping_features',  help='List of C8 activity features to run old phenotyping method with',
                                                                    default = ['slope_mean_four_last_frames','slope_max'])

    args = parser.parse_args()
    path_to_analyzed_LCM_folder,path_to_training_PP_folder, last_frame_dataset  = get_paths_and_last_phenotyping_frame()
    root_directory = path_to_training_PP_folder
    print('filter sheet: ',args.filter_criteria_xlsx_file)
    filter_criteria = read_filter_criteria(args.filter_criteria_xlsx_file)
    load_and_preprocess_data(path_to_analyzed_LCM_folder,root_directory, filter_criteria, args.name, last_frame=args.last_frame,
                             augment_data=args.augment_data, last_frame_during_dataset_construction = last_frame_dataset,
                             C8_activity_phenotyping_features = args.C8_activity_phenotyping_features)

