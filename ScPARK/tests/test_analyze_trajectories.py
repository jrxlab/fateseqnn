import os
import pandas as pd
from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells

def test_analyze_trajectories():
    input_file = 'ScPARK/tests/input_files/test_data.pkl'
    expected_output = 'ScPARK/tests/expected_output/test_analysis.pkl'
    output_file = 'ScPARK/tests/output/test_data.pkl'
    config_file = 'ScPARK/tests/input_files/config_LCM_plot.ini'
    os.makedirs('ScPARK/tests/output', exist_ok=True)
    df = pd.read_pickle(input_file)
    df_out, _ = process_traj_all_wells(df, config_file)

    df_out.to_pickle(output_file)

    assert os.path.exists(output_file)
    expected_df = pd.read_pickle(expected_output)
    output_df = pd.read_pickle(output_file)

    pd.testing.assert_frame_equal(expected_df, output_df)
