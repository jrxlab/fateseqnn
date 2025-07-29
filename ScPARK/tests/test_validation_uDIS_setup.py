import os
import subprocess
import pandas as pd
import pandas.testing as pdt
import pytest
import shutil
from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells

def test_validation_uDIS_setup():
    input_file = 'ScPARK/tests/input_files/triangle_coordinates_export.czexp'
    output_file_in_bad_folder = 'ScPARK/tests/input_files/test_PALM_output.txt'
    expected_output = 'ScPARK/tests/expected_output/test_uDIS_PALM_output.txt'
    output_file = 'ScPARK/tests/output/test_PALM_output.txt'
    os.makedirs('ScPARK/tests/output', exist_ok=True)
    
    # Setup: Run the script validation_uDIS_SETUP
    subprocess.run([
        'python', 'ScPARK/post_raw_data_processing/report_generation/LCMM_reports/validation_uDIS_setup.py',
         input_file
    ], check=True)

    # Ensure the output directory exists
    os.makedirs('ScPARK/tests/output', exist_ok=True)

    # Move the desired file to the expected output location, validation udis setup save palm output in same directory as czexp
    if os.path.exists(output_file_in_bad_folder):
        shutil.move(output_file_in_bad_folder, output_file)
    else:
        raise FileNotFoundError(f'{output_file_in_bad_folder} not found in the expected location.')


    
    

    assert os.path.exists(output_file)
    
    # Read .txt and compare them
    df1 = pd.read_csv(expected_output, delimiter='\t', skiprows=3,header=None)  # or '\t' for TSV
    df2 = pd.read_csv(output_file, delimiter='\t', skiprows=3,header=None)

    
    pdt.assert_frame_equal(df1, df2)
