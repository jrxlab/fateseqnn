import argparse
import os
import pandas as pd
from post_processing.analysis.analyze_trajectories import process_traj_all_wells

def parse_arguments():
    """
    Parse command-line arguments.

    Returns:
        argparse.Namespace: Parsed command-line arguments.
    """
    parser = argparse.ArgumentParser(description="Process trajectory data for training and testing.")
    parser.add_argument('--read_fret_pkl', action='store_true', help="Read data from pickle files already containing processed trajectories.")
    parser.add_argument('--parameter', type=str, default='slope_max', help="Parameter to use for analysis (slope_max, slope_last, or k).")
    parser.add_argument('--train_data_path', type=str, required=True, help="Path to the training data pkl file.")
    parser.add_argument('--test_data_path', type=str, required=True, help="Path to the testing data pkl file.")
    parser.add_argument('--config_path', type=str, required=True, help="Path to the config_plot.ini file, only used if not --read_fret_pkl.")
    return parser.parse_args()


def main():
    """
    Main function to process the trajectory data.
    """
    args = parse_arguments()
    read_fret_pkl = args.read_fret_pkl
    parameter = args.parameter
    train_data_path = args.train_data_path
    test_data_path = args.test_data_path
    config_path = args.config_path

    # Load data
    if read_fret_pkl:
        df_train = pd.read_pickle(train_data_path)
        df_test = pd.read_pickle(test_data_path)
    else:
        training_data = pd.read_pickle(train_data_path)
        testing_data = pd.read_pickle(test_data_path)
        print(training_data.shape, testing_data.shape)

        # Process trajectory data
        df_train, _ = process_traj_all_wells(training_data, config_path)
        df_test, _ = process_traj_all_wells(testing_data, config_path)

        # Save processed data
        df_train.to_pickle(train_data_path.replace(".pkl", "_fret.pkl"))
        df_test.to_pickle(test_data_path.replace(".pkl", "_fret.pkl"))

    # Group data by 'Group'
    ordered_groups = [group for group, _ in df_train.groupby('Group')]

    selected_outliers_df = pd.DataFrame()

    # Iterate over each group
    for i, group in enumerate(ordered_groups):
        group_df = df_train[df_train['Group'] == group]
        test_group_df = df_test[df_test['Group'] == group]

        if test_group_df.shape[0] == 0:
            print(f"{group} has no test points")
            continue

        min_max = {}
        selected_outliers = []

        # Iterate over each phenotype within the group
        for phenotype, phenotype_df in group_df.groupby('phenotype'):
            if phenotype == 'Discarded':
                continue
            phenotype_df = phenotype_df[phenotype_df[parameter].notna()]
            min_max[phenotype] = phenotype_df[parameter].agg(['min', 'max'])

        outlier_counts = {"train_" + phenotype: 0 for phenotype in min_max}
        test_group_df = test_group_df.sort_values(by=parameter)

        total = 0

        for phenotype, bounds in min_max.items():
            for other_phenotype, other_df in group_df.groupby('phenotype'):
                if other_phenotype == phenotype or other_phenotype == 'Discarded':
                    continue

                count = other_df[(other_df[parameter] < bounds['min']) | (other_df[parameter] > bounds['max'])].shape[0]
                outlier_counts["train_" + other_phenotype] += count
                total += other_df.shape[0]

        if total > 0:
            top_percentage = outlier_counts.get('train_Sensitive', 0) / total
            bottom_percentage = outlier_counts.get('train_Tolerant', 0) / total
            top_count = round(top_percentage * test_group_df.shape[0])
            bottom_count = round(bottom_percentage * test_group_df.shape[0])
        else:
            top_count = 0
            bottom_count = 0

        top_outliers = test_group_df.tail(top_count).copy()
        bottom_outliers = test_group_df.head(bottom_count).copy()

        if not top_outliers.empty:
            top_outliers.insert(loc=1, column='Label', value='Sensitive')
            top_outliers.insert(loc=1, column='train_Sensitive', value=top_count)
            top_outliers.insert(loc=1, column='train_Tolerant', value=bottom_count)
            top_outliers.insert(loc=1, column='unlabeled', value=test_group_df.shape[0] - top_count - bottom_count)
            selected_outliers.append(top_outliers)

        if not bottom_outliers.empty:
            bottom_outliers.insert(loc=1, column='Label', value='Tolerant')
            bottom_outliers.insert(loc=1, column='train_Sensitive', value=top_count)
            bottom_outliers.insert(loc=1, column='train_Tolerant', value=bottom_count)
            bottom_outliers.insert(loc=1, column='unlabeled', value=test_group_df.shape[0] - top_count - bottom_count)
            selected_outliers.append(bottom_outliers)

        if selected_outliers:
            selected_outliers_concat = pd.concat(selected_outliers, ignore_index=True)
            selected_outliers_df = pd.concat([selected_outliers_df, selected_outliers_concat], ignore_index=True)

            filtered_outliers = selected_outliers_concat[selected_outliers_concat['Classification'] != 2]
            matching_label_count = (filtered_outliers['Label'] == filtered_outliers['phenotype']).sum()
            ambiguous_count = (selected_outliers_concat['Classification'] == 2).sum()

            print(group, matching_label_count, ambiguous_count, selected_outliers_concat.shape[0],
                  selected_outliers_concat['unlabeled'].iloc[0])
        else:
            print(group, 0, 0, 0, test_group_df.shape[0])

    output_dir = os.path.dirname(train_data_path)
    selected_outliers_df.to_pickle(os.path.join(output_dir, "results_C8_no_controls_1h30.pkl"))
    df_train.to_pickle(os.path.join(output_dir, "train_C8_no_controls_1h30.pkl"))


if __name__ == "__main__":
    main()
