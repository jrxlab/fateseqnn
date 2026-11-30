import pandas as pd
import numpy as np
import os
import sys
from tqdm import tqdm
from json_any.task.storage import LoadFromJSON
import glob
import configparser
from ScPARK.phenotype_prediction.train_NN.filter_remove_duplicates import standardize_dates
#import analyzeTrajectories


def flatten_feature(feature):
    """
    Recursively flatten a feature that could be deeply nested with arrays within arrays.

    Args:
    - feature: The feature to flatten, which could be a scalar, a numpy array, or a nested array.

    Returns:
    - A list of flattened features.
    """
    if isinstance(feature, np.ndarray):
        # If the feature is an array, flatten it recursively
        return [item for element in feature for item in flatten_feature(element)]
    else:
        # Base case: the feature is a scalar
        return [feature]


def flatten_features(features):
    """
    Flatten the provided features, ensuring that all levels of nested arrays are flattened
    and combined with scalar values to form a single, flat feature vector.

    Args:
    - features: A list or array of features, where each feature may be a scalar,
      a numpy array, or a nested array (e.g., a number followed by a 2D array).

    Returns:
    - A single, flat numpy array containing all features for a track label.
    """
    flattened_features = []
    for feature in features:
        flattened_features.extend(flatten_feature(feature))
    return np.array(flattened_features)

def longest_string(lst):
    
    if not lst:
        return None  # Return None if the list is empty
    return max(lst, key=len)

def get_corrected_pkl_path(metadata_path):
    result_path = os.path.dirname(metadata_path)
    metadata_df = pd.read_excel(metadata_path)
    print('result_apth = ',result_path)
    name_result_folder = metadata_df.iloc[0]['result_folder']
    treat_index = name_result_folder .find('_treat')
    endframe_index = name_result_folder .find('EndFrame')
    print(treat_index,result_path)
    if treat_index == -1 or endframe_index == -1:
        raise ValueError("Invalid result_path format. '_treat' or '_EndFrame' not found.")

    # corrected_pkl_path = result_path[:treat_index] + result_path[endframe_index:] + '_corrected.pkl'

    # if os.path.exists(corrected_pkl_path):
    #     return corrected_pkl_path
 
    # print([os.path.join(result_path,f) for f in os.listdir(result_path)])
    list_corrected_pkl = [os.path.join(result_path,f) for f in os.listdir(result_path) if f.endswith('.pkl') and 'corrected' in f]
    print('list corrected pkl: ',list_corrected_pkl)
    
    if len(list_corrected_pkl)>0 :
       pkl_path =  longest_string(list_corrected_pkl)
       return pkl_path
    else:
        list_pkl =  [os.path.join(result_path,f) for f in os.listdir(result_path) if f.endswith('.pkl') and f.startswith ('20')]
        if len(list_pkl)>0:
            if len(list_pkl) == 1:
            
                return list_pkl[0]
            else:
                # print([f for f in sorted(os.listdir(result_path)) if f.startswith('20') and '.' not in f])
                list_end_frame = [int(f.split('EndFrame')[1]) for f in sorted(os.listdir(result_path)) if f.startswith('20') and '.' not in f and 'EndFrame' in f]
                end_frame = np.max(list_end_frame)
                if end_frame:
                    return [p for p in list_pkl if f'EndFrame{end_frame}' in os.path.basename(p)][0]
                else:
                    return None
        else:
            pkl_path = result_path[:treat_index] + result_path[endframe_index:] + '.pkl'
            if os.path.exists(pkl_path):
                return pkl_path
            else:
                return None



def find_metadata_file(folder_path):
    search_pattern = os.path.join(folder_path, 'metadata_EndFrame*.xlsx')
    
    metadata_files = glob.glob(search_pattern)
    print('Folder : ',folder_path)

    if len(metadata_files) == 0:
        raise FileNotFoundError("No metadata file matching 'metadata_EndFrameXXX.xlsx' found.")
    elif len(metadata_files) > 1:
        
        # raise FileExistsError("Multiple metadata files matching 'metadata_EndFrameXXX.xlsx' found.",metadata_files)
        import warnings
        import re
        print("Multiple metadata files matching 'metadata_EndFrameXXX.xlsx' found.",metadata_files)
        
        # get cell-events-pipelines position folder
        print(folder_path)
        print('list : ',[f.split('EndFrame')[1] for f in sorted(os.listdir(folder_path)) if f.startswith('20') and '.' not in f and 'EndFrame' in f])
        list_end_frame = [int(f.split('EndFrame')[1]) for f in sorted(os.listdir(folder_path)) if f.startswith('20') and '.' not in f and 'EndFrame' in f]
        print('list end frame',list_end_frame)
        end_frame = np.max(list_end_frame)
        if end_frame:
            
            corresponding_metadata =   [m for m in metadata_files if os.path.basename(m) == f'metadata_EndFrame{end_frame}.xlsx']
            print(f'{corresponding_metadata[0]} returned.')
            return  corresponding_metadata[0]
        else:
            print(f'{sorted(metadata_files)[-1]} returned.')
            return sorted(metadata_files)[-1]
    else:
        print(f'{metadata_files[0]} returned.')
        return metadata_files[0]


def _load_experiment(metadata_path, final_time_frame=20, indice_phenotyping=120):
    """
    Load experiment data based on metadata.

    This function loads experiment metadata from an Excel file, checks for missing feature files,
    and processes experiment data and metadata for further analysis.

    Parameters:
    - metadata_path: Path to the metadata Excel file.
    - final_time_frame (Optional): Use from time points (frames) 0-final_time_frame. Default 20 (1 hour;
                                    assumption is that there are 3 minutes between each frame)
    - indice_phenotyping (Optional): The time point (frame) at which to determine tolerant or sensitive;
                                    default 120 (6 hrs, assuming there are 3 minutes between each frame)

    Returns:
    Tuple of (experiment_data, experiment_metadata, classification_labels):
    - experiment_data: List of processed experiment data.
    - experiment_metadata: DataFrame containing metadata for each experiment.
    - classification_labels: List of classification labels for the experiment data.
    """
    metadata_df = pd.read_excel(metadata_path)
    # Get corrected pickle file with corrected death time
    # pkl_file_path = get_corrected_pkl_path(metadata_df.iloc[0]['result_folder'])
    pkl_file_path = get_corrected_pkl_path(metadata_path)
    if pkl_file_path is None:
        print("ERROR: Unable to find pkl")
        sys.exit(1)
    else:
        print("Loading pkl ", pkl_file_path)

    experiment_data = []
    experiment_metadata = pd.DataFrame(columns=['Date', 'Position', 'Well', 'Original Cell ID', 'Treatment', 'Dose'])
    classification_labels = []
    uids = []
    missing_files = []
    
    # Standardize dates for uid date string
    metadata_df['Date'] = standardize_dates(metadata_df['Date'])

    # First, check if all feature files exist
    for _, row in metadata_df.iterrows():
        individual_result_folder = row['result_folder']
        feature_file_path = os.path.join(individual_result_folder, "json", "feature-book.json.bz2")

        if not os.path.isfile(feature_file_path):
            missing_files.append(feature_file_path)

    # If there are missing files, fail the script
    if missing_files:
        print("Error: The following feature files are missing:")
        for file_path in missing_files:
            print(file_path)
        sys.exit(1)
    feature_names = ["CFP⊖bckgnd", "avg(CFP⊖bckgnd÷YFP⊖bckgnd)", "Edginess", "POL", "POL entropy", "YFP⊖bckgnd", "area",
                     "area_convex", "axis_major_length", "axis_minor_length", "feret_diameter_max", "inertia_tensor",
                     "perimeter_crofton"]
    # given the features above, after flattening there will be 23 features per time point
    # Edginess is 8 numbers and inertia tensor is 4 numbers
    # time point starts at 0, so we need to add 1 to final_time_frame.
    feature_vector_length = 23*(final_time_frame+1)

    pkl_df = pd.read_pickle(pkl_file_path)

    #pkl_df, _ = analyzeTrajectories.process_traj_all_wells(pkl_df,
    #                                           '/home/jrxlab/Workspace/01-Software/easidrug-nn/config_plot.ini')
    for _, row in tqdm(metadata_df.iterrows(), total=metadata_df.shape[0], desc="Processing"):
        # Construct the feature_file_path
        individual_result_folder = row['result_folder']
        feature_file_path = os.path.join(individual_result_folder, "json", "feature-book.json.bz2")
        features = LoadFromJSON(feature_file_path)
        selected_features = features[feature_names]

        # get rid of Invalid - pkl_df has all positions, features just has this position
        position_df = pkl_df[pkl_df['Position'] == row['Position']]
        # Find where position_df['Death Time'] is nan; these are Invalid and should be dropped
        # Take the Original Cell IDs of only the rows where death time is not nan i.e valid calls
        valid_cell_ids = position_df[pd.notna(position_df['Death Time'])]['Original Cell ID']
        # Track labels are Original Cell IDs
        #print(selected_features.index)  # this prints 0, 1, 2, ... to number of frames
        #print(selected_features.columns.get_level_values('Feature'))
        track_labels = selected_features.columns.get_level_values('Track Label').astype(str)
        mask = track_labels.isin(valid_cell_ids.astype(str))
        # Apply mask to filter selected_features to take only valid cells
        selected_features_filtered = selected_features.loc[:, mask]

        # slice(None) is a way to select all entries along a particular level.
        # When you have a MultiIndex, you can use tuples to specify selections for each level of the index.
        # (slice(None), slice(None)), specifies that we want to select all columns in both levels of the MultiIndex.
        # final_time_frame is the final frame we want
        selected_features_filtered = selected_features_filtered.loc[:final_time_frame, (slice(None), slice(None))]

        for cell_id in selected_features_filtered.columns.get_level_values('Track Label').unique():
            # Extracting data for the current track label
            data_for_cell = selected_features_filtered.xs(cell_id, level='Track Label', axis=1)
            # death time comes from pkl
            # there is also a death time in the json but we want the corrected one
            death_time = position_df.loc[position_df['Original Cell ID'] == cell_id, 'Death Time'].iloc[0]

            values = data_for_cell.values
            flattened_values = flatten_features(values)
            # Rarely, a cell track is lost or dies before the end, and we need to pad
            if flattened_values.shape[0] != feature_vector_length:
                pad_length = feature_vector_length - flattened_values.shape[0]
                flattened_values = np.pad(flattened_values, (0, pad_length), 'constant', constant_values=np.nan)

            #death_time_json = death_time_feature[track_label].iloc[0]

            #if death_time_json != death_time:
            #    print("Diff at ", row['Position'], track_label, death_time_json, death_time)

            #    print("Negative at ", row['Position'], track_label, death_time_json, death_time)
            ### HERE reading pkl corrected, we could do k?
            #k_lower_threshold = 5.466541062354666e-07
            #k_upper_threshold = 1.7762262773364297e-05
            #if abs(death_time) > indice_phenotyping or np.isinf(death_time): # Putatively tolerant
            #    if k < k_upper_threshold: # k at 6 hours not too high
            #        classification = 0 # Tolerant
            #    else:
            #        classification = 2 # Ambiguous
            #else: # Putatively sensitive
            #    if death_time < 0: # Lost track, lost before time of phenotyping
            #        classification = 2 # Ambiguous
            #    elif k > k_lower_threshold: # k at 6 hours not too low
            #        classification = 1 # Sensitive
            #    else:
            #        classification = 2 # Ambiguous

            if abs(death_time) > indice_phenotyping or np.isinf(death_time):
                classification = 0  # Tolerant
            else:
                classification = 1  # Sensitive
            date_str = pd.to_datetime(row['Date']).strftime('%Y%m%d')
            position_str = str(row['Position'])
            cell_id_str = str(cell_id)
            uid = f"{date_str}_{position_str}_{cell_id_str}"

            classification_labels.append(classification)
            experiment_data.append(flattened_values)
            uids.append(uid)
            new_row = position_df.loc[position_df['Original Cell ID'] == cell_id].copy()
            new_row.insert(loc=1, column='Classification', value=classification)
            experiment_metadata = pd.concat([experiment_metadata, new_row], ignore_index=True)
    # these will all have the same number of rows, corresponding to the valid cells of this experiment
    return experiment_data, experiment_metadata, classification_labels, uids

def get_final_time_frame_for_phenotype_prediction():
    home_dir = os.environ.get('HOME', "~")
    # Get config gui file
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    # print( config_glow_file)
    config_glow.read(os.path.join(current_folder, config_glow_file), encoding='utf-8')
    config_glow.read(config_glow_file, encoding='utf-8')
    final_time_frame = config_glow.getint('PhenotypePrediction','final_time_frame')
  
    return final_time_frame
# Main script execution
if __name__ == "__main__":
    folder_path = sys.argv[1]
    print(folder_path)
    # gets folder from first argument, looks for 23*30specific xlsx file (soft link as necessary)
    # loads the json, extracts relevant features, flattens, assigns labels,
    # and saves it in a smaller format
    try:
        metadata_path = find_metadata_file(folder_path)
        print(metadata_path)
        print(f"Loading metadata {metadata_path}")
    except (FileNotFoundError, FileExistsError, ValueError) as e:
        print(f"Error: {e}")
        sys.exit(1)
        
        
    final_time_frame = get_final_time_frame_for_phenotype_prediction()

    features, metadata, labels, uids = _load_experiment(metadata_path, final_time_frame=final_time_frame)
    np.savez_compressed(os.path.join(folder_path, f'dataset_{final_time_frame}.npz'),
                        features=np.vstack(features), labels=np.array(labels), uids=np.array(uids))
    metadata.to_pickle(os.path.join(folder_path, f'dataset_fret_{final_time_frame}.pkl'))