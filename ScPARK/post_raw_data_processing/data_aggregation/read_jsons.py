import pandas as pd
import numpy as np
import os
import sys
from tqdm import tqdm
from json_any.task.storage import LoadFromJSON
import argparse
import configparser

def parse_arguments():
    
    parser = argparse.ArgumentParser(description='Read result JSON files, get FRET, and save to pickle')
    parser.add_argument('path_to_excel', help='Path to the Excel metadata file')
    parser.add_argument('--feature', help='Feature to use for trajectories', default="avg(CFP⊖bckgnd÷YFP⊖bckgnd)")
    parser.add_argument('--cell_events_from_file', help='Path to the cell events file')
    parser.add_argument('--death_from_pickle', action='store_true',
                        help="Take death times from the pkl with the most 'corrected' in its name")

    return parser.parse_args()


def find_most_corrected_pickle(folder, preferred_prefix):
    candidates = [f for f in os.listdir(folder) if f.endswith('.pkl') and 'corrected' in f]
    if not candidates:
        return None
    max_count = max(f.count('corrected') for f in candidates)
    best = [f for f in candidates if f.count('corrected') == max_count]
    if len(best) > 1:
        exact_name = preferred_prefix + '_' + '_'.join(['corrected'] * max_count) + '.pkl'
        if exact_name in best:
            return os.path.join(folder, exact_name)
        same_experiment = [f for f in best if f.startswith(preferred_prefix)]
        if same_experiment:
            best = same_experiment
        best.sort(key=lambda f: os.path.getmtime(os.path.join(folder, f)), reverse=True)
        print(f"Several pkl have {max_count} 'corrected' in their name: {best}. Using the most recent one.")
    return os.path.join(folder, best[0])


def load_death_times_from_pickle(pickle_path):
    pickle_df = pd.read_pickle(pickle_path)
    return {
        (str(position), str(cell_id)): death_time
        for position, cell_id, death_time in zip(pickle_df['Position'],
                                                 pickle_df['Original Cell ID'],
                                                 pickle_df['Death Time'])
    }


if __name__ == "__main__":
    args = parse_arguments()

    if args.death_from_pickle and args.cell_events_from_file:
        print("Error: --death_from_pickle and --cell_events_from_file cannot be used together.")
        sys.exit(1)

    # Load metadata from Excel passed as the first argument
    metadata_path = args.path_to_excel

    metadata_df = pd.read_excel(metadata_path)

    # Determine the parent directory (result_path) of the provided metadata Excel file
    result_path = os.path.dirname(metadata_path)

    all_data = []
    missing_files = []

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

    # Get prefix for pickle file
    result_path = metadata_df.iloc[0]['result_folder']
    # Extract up to "_treat"
    treat_index = result_path.find('_treat')
    # Extract from "EndFrame" to the end
    endframe_index = result_path.find('EndFrame')
    

    config_glow_file = "config_glow.ini"
    current_folder = os.getcwd()
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    # print(config_file)
    config_glow.read( config_glow_file)
    fluorescent_ratio_to_use = config_glow.get('LCMM_reports','fluorescent_ratio_to_use')

    if args.feature != fluorescent_ratio_to_use:
        output_file_path = result_path[:treat_index] + result_path[endframe_index:] +'_' + args.feature +'.pkl'
    else:
        output_file_path = result_path[:treat_index] + result_path[endframe_index:] +'.pkl'

    pickle_death_times = None
    if args.death_from_pickle:
        pkl_prefix = result_path[:treat_index] + result_path[endframe_index:]
        pickle_folder = os.path.dirname(pkl_prefix)
        death_pickle_path = find_most_corrected_pickle(pickle_folder, os.path.basename(pkl_prefix))
        if death_pickle_path is None:
            print(f"Error: --death_from_pickle was given but no pkl with 'corrected' in its name was found in {pickle_folder}")
            sys.exit(1)
        n_corrected = os.path.basename(death_pickle_path).count('corrected')
        output_file_path = pkl_prefix + '_' + args.feature + '_' + '_'.join(['corrected'] * n_corrected) + '.pkl'
        if os.path.abspath(death_pickle_path) == os.path.abspath(output_file_path):
            print(f"Error: the pkl used for death times would be overwritten by the output: {output_file_path}")
            sys.exit(1)
        print(f"Death times are taken from: {death_pickle_path}")
        pickle_death_times = load_death_times_from_pickle(death_pickle_path)

    for _, row in tqdm(metadata_df.iterrows(), total=metadata_df.shape[0], desc="Processing"):
        # Construct the feature_file_path
        individual_result_folder = row['result_folder']
        feature_file_path = os.path.join(individual_result_folder, "json", "feature-book.json.bz2")

        # Load features for the current row = current sequence
        features = LoadFromJSON(feature_file_path)
        try:
            # Extract the input feature
            avg_CFP_by_YFP = features.loc[:, args.feature]
            centroid = features.loc[:, "centroid"]
        except KeyError:
            feature_names = features.columns.get_level_values(0).unique()
            print(
                f"Error: The feature '{args.feature}' is not available. Available features are: {', '.join(feature_names)}")
            exit(1)

        # Transpose (stored initially frames by cells, want cells by frames)
        avg_CFP_by_YFP = avg_CFP_by_YFP.T
        centroid = centroid.T
        

        # Add the Original Cell ID based on the index; in the JSON these are the index and called 'Track Label'
        avg_CFP_by_YFP.insert(0, 'Original Cell ID', avg_CFP_by_YFP.index)
        centroid.columns = ['centroid_' + str(col) for col in centroid.columns]

        # Add the Original Cell ID based on the index; in the JSON these are the
        # index and called 'Track Label'
        centroid.insert(0, 'Original Cell ID', centroid.index)

        # Check if the cell events file path is provided
        if args.cell_events_from_file:
            # Reading death time from cell_events.xlsx
            cell_events_file_path = os.path.join(individual_result_folder, "xlsx", args.cell_events_from_file)

            # Read the appropriate file
            death_time_df = pd.read_excel(cell_events_file_path, sheet_name='death time', usecols=[0], header=None)
            # Mapping 'No Death' to 0 and 'Invalid or Pruned' to NaN
            death_time_column = death_time_df.iloc[:, 0]  # First column of the DataFrame
            death_time_column = death_time_column.replace('No Death', np.inf)
            death_time_column = death_time_column.replace('Invalid or Pruned', np.nan)

            # Reset the index of death_time_column to start from 1
            death_time_column.index = range(1, len(death_time_column) + 1)
        else:
            death_time_column = features['death time'].iloc[0]

        # Create a dictionary from death_time_column for mapping
        # Map the death times to avg_CFP_by_YFP and insert it at position 1 in the DataFrame
        death_time_mapped = avg_CFP_by_YFP.index.map(death_time_column.to_dict())

        if pickle_death_times is not None:
            keys = [(str(row['Position']), str(cell_id)) for cell_id in avg_CFP_by_YFP.index]
            n_found = sum(key in pickle_death_times for key in keys)
            death_time_mapped = [pickle_death_times.get(key, json_death_time)
                                 for key, json_death_time in zip(keys, death_time_mapped)]
            print(f"Position {row['Position']}: {n_found}/{len(keys)} death times from the pkl, "
                  f"{len(keys) - n_found} from the json")

        avg_CFP_by_YFP.insert(1, 'Death Time', death_time_mapped)
        
        avg_CFP_by_YFP.insert(1,'Centroid Last Frame', centroid.iloc[:, -1])

        # Repeat the metadata row for each row in desired_feature
        repeated_metadata = pd.DataFrame([row] * avg_CFP_by_YFP.shape[0])
        # Save feature type in pkl
        repeated_metadata['Feature'] = args.feature
        # Combine the metadata with the features for the current set of cells
        combined_data = pd.concat([repeated_metadata.reset_index(drop=True), avg_CFP_by_YFP.reset_index(drop=True)], axis=1)

        all_data.append(combined_data)

    # Determine the maximum number of columns
    max_columns = max(df.shape[1] for df in all_data)

    # Standardize each DataFrame in all_data
    # These should all be the same size but if some had problems there might be fewer frames
    for i in range(len(all_data)):
        missing_cols = max_columns - all_data[i].shape[1]
        if missing_cols > 0:
            # Add the missing columns with NaN values
            for _ in range(missing_cols):
                all_data[i][f'NaN_col{_}'] = np.nan

    # Concatenate all the DataFrames
    df_all_exp = pd.concat(all_data, ignore_index=True)
    # Save the DataFrame as a pickle file in the same directory as the metadata Excel file
    df_all_exp.to_pickle(output_file_path)

    print(f"Output written to {output_file_path}")