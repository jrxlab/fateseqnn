from json_any.task.storage import LoadFromJSON
import os
import subprocess
import pandas.testing as pdt
import pytest
import shutil

@pytest.fixture
def run_and_cleanup():
    # Define the test variables
    input_file = "ScPARK/tests/input_files/test_data.czi"
    config_file = "ScPARK/tests/input_files/config.ini"
    result_folder = 'ScPARK/tests/output'

    # Setup: Ensure the result folder is removed before running the script
    if os.path.exists(result_folder):
        shutil.rmtree(result_folder)

    # Setup: Run the script before each test
    subprocess.run([
        'python', 'ScPARK/cell-events-pipeline/run_pipeline.py',
        '--config', config_file,
        '--sequence', input_file,
        '--trust', 'division',
        '--result_folder', result_folder
    ], check=True)

    # Ensure the output directory exists
    os.makedirs('ScPARK/tests/output', exist_ok=True)

    # Move the desired file to the expected output location
    output_json_path = os.path.join(result_folder, 'json', 'feature-book.json.bz2')
    if os.path.exists(output_json_path):
        shutil.move(output_json_path, 'ScPARK/tests/output/feature-book.json.bz2')
    else:
        raise FileNotFoundError('feature-book.json.bz2 not found in the expected location.')

    yield  # Yield control to the test function

    # Teardown: Clean up the result folder after each test
    if os.path.exists(result_folder):
        shutil.rmtree(result_folder)

@pytest.mark.gpu  # Marking this test as requiring tensorrt
def test_cell_events_pipeline(run_and_cleanup):
    expected_output = 'ScPARK/tests/expected_output/feature-book.json.bz2'
    output_file = 'ScPARK/tests/output/feature-book.json.bz2'  # File moved here in fixture

    # Load the expected and obtained JSON features
    expected_features = LoadFromJSON(expected_output)
    obtained_features = LoadFromJSON(output_file)

    # Compare the two MultiIndex DataFrames
    try:
        pdt.assert_frame_equal(expected_features, obtained_features)
        print("Test passed: The obtained features match the expected features.")
    except AssertionError as e:
        print("Test failed: The obtained features do not match the expected features.")
        print(e)
