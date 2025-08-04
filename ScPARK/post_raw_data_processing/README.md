# Post Raw Data processing

Post Raw Data processing contains all script to generate our reports after running cell-events pipeline of each position. This module consists of four major components:

* **Data aggregation:** 
     * [read_jsons.py](data_aggregation/read_jsons.py) script for reading all the JSONs in an experiment and
extracting the FRET ratio and saving as a pickle (pkl); 
     * [json_features_to_npz.py](data_aggregation/json_features_to_npz.py) script for gathering
the features of interest from the JSONs into an npz for the neural net 
training/testing;
     * [filter_remove_duplicates.py](data_aggregation/filter_remove_duplicates.py) script for filtering each experiment based on date, dealing
with cells that divide (*2 sisters cells will have the same FRET trajectories before division which can lead to over training for the NN*), and splitting into two matrices of train/test (training is later further divided into training and validation).


* **Traj. Analysis:** the module [analyze_trajectories.py](analysis/analyze_trajectories.py) is
used by multiple pieces of the software suite to process the FRET trajectories,
smoothing and then calculating the k of the C8 model and the maximum slope.


* **Report generation:** is divising into two folders:
    * **LCMM reports:** focuses onf generating reports exclusively for LCM and LCMM. LCM report generation operates on the pkl file of FRET ratios 
and produces an [interactive report](report_generation/interactive_LCM_plot.py) in [HTML](report_generation/generate_LCM_html.py) via Plotly and a static [PDF report](report_generation/LCM_pdf_plot.py). 
The script [interactive_LCM2uDIS_outputs](report_generation/interactive_LCM2uDIS_outputs.py) generates a report for microdissection by first calling[model_predict](phenotype_prediction/test_and_predict/model_predict.py) to predict cell phenotypes and save them in a pkl and then [LCM2uDIS_plot.py](report_generation/LCM2uDIS_plot.py) that will generate the LCM2uDIS interactive html report using jsons, tiff annoated masks, and raw czi data for each position.This html report contains the experiment metadata (cell line, experimentalist, date, drug dose, etc), fret trajectories (raw and processed), cell predicted phenotypes and last frame polarized channel with its annotated segmentation mask, flipped after LCM. Each field/position coordinates post-flip is saved in palm_output.txt and can be uploaded in Palm (Zeiss microdissection software) to retrieve each position after flip, just before microdissection. This script also generates  cell_selection.xlsx in the analyzed data folder for the biologist with each cell selected for microdissection. Once microdissection is over, the experimentalist must fill cell_selection.xlsx "Selected" and "96_Well Plate" columns. The script [pdf_LCMM_final_report](report_generation/pdf_LCMM_final_report.py) generates a final pdf report with the cells selected for RNAseq after microdissection using cell_selection.xlsx.

As all LCM and LCMM report generation scripts call [analyze_trajectories.py](traj_analysis/analyze_trajectories.py) to process FRET signal, they also require a configuration file with all parameters for both signal processing and report generation. Two templates of this configuration file are available in [config_files_template](config_files_template/) folder, one corresponding to a Long-term LCM set-up ([config_LCM_plot.ini](config_files_template/config_LCM_plot.ini)) and one for a LCMM ([config_uDIS_plot.ini](config_files_template/config_uDIS_plot.ini)). Both contain the same parameters but with different values according to the type of experiment (LCM or LCMM). A description of these parameters is given below ([Config_plot](#config_plot)).

    * **comparison_across_experiments:** is used to generate reports that compare several LCM experiments together, wheter to identify optimal phenotyping time windoc or feature ([compare_LCM_conditions_plot.py](comparison_across_experiments/compare_LCM_conditions_plot.py)) or during phenotyping neural network training ([nn_result_plot.py](comparison_across_experiments/nn_result_plot.py)).



* **Data Mining:**


## Config_plot
### Configuration File: config_plot.ini
Config_plot is a key file for report_generation, containing all the input parameters for analyzeTrajectories (long & short LCM), prediction of the response phenotype of each cell and post-selection microdissection.

This file is used to configure the plotting and analysis of cellular phenotype and fate data. The sections below provide detailed explanations of each parameter.

#### TimeInMinutes

This section handles the configuration related to time parameters in the analysis during live-cell microscopy data acquisition.

    time_step = 3
    Specifies the time step between measurements, in minutes.

    time_limit_phenotype = 360
    Sets the time limit (in minutes) to determine the cell phenotype: if the cell is dead before time_limit_phenotyping (expressed in minutes), cell is considered sensitive, else tolerant.

    time_limit_fate = null
    Fate data does not have a predefined time limit (null value). Cells alive at the end of the experiments are considered Resistant/Surviving, else Dead. A dead cell could have a tolerant phenotype if death happens after time_limit_phenotyping.

    time_limit_minimum = 15
    The minimum time (in minutes) required to compute the minimum of each cell FRET trajectory. This minimum will be removed from all frames in FRET signal during signal_processing in analyze_trajectories.py if rescale_by_min = true.

    time_limit_cutoff = 360
    This is the cutoff time to compute k, slope_max and slope_mean. Any data after this time will not be considered.

#### Flags

This section contains boolean flags that toggle various features of the analysis and plotting. See analyzeTrajectories below to see examples of the effect of the choices.

    print_track_lost = true
    Enables printing of information regarding lost tracks in the analysis.

    subtract_mean_CTRL = false
    If set to true, the mean of the control group is subtracted from the data.

    rescale_by_min = true
    Rescales each FRET trajectory by its minimum minimum value before time_limit_minimum, if set to true.

    produce_microdissection_plot = true
    Enables the production of microdissection plots after the html report generation from the LCM. Only used for LCMM.

#### ColorPalettes

This section defines the color palettes used for different phenotypes and fates in plots.

    palette_phenotype_sensitive = red
    Color assigned to the "sensitive" phenotype.

    palette_phenotype_tolerant = blue
    Color assigned to the "tolerant" phenotype.

    palette_phenotype_lost = grey
    Color used for trajectories that are lost.

    palette_phenotype_discarded = grey
    Color used for discarded phenotype data.

    palette_fate_dead = magenta
    Color assigned to the "dead" fate.

    palette_fate_surviving = black
    Color assigned to the "surviving" fate.

    palette_fate_lost = grey
    Color used for lost fate data.

    palette_fate_discarded = grey
    Color used for discarded fate data.

#### C8ModelParameters

This section includes parameters for modeling data using a C8 model (k(t-t0)^2) defined in Roux et al., MSB 2015. Playing with these values could have an important impact on the k value and therefore on the cell phenotype ranking/prediction.

    preprocessing_method = filter
    The preprocessing method applied before fitting the model. Could be 'filter' to apply an savitsky-golay filter (parameters set in [FilterParameters]) or 'smooth' (applying a MovingAverage smoothing technique with parameters set in [SmoothParameters]).

    initial_guess_k = 1e-4
    Initial guess for the parameter k used in the C8 Phenomelogical model.

    initial_guess_t0 = 20
    Initial guess for the parameter t0 (the initial time).

    For the rest of the parameters, see [Lmfit Librairy documentation](https://lmfit.github.io/lmfit-py/) 
    nan_policy = omit
    Specifies how NaN values are handled: omit means they are excluded from the analysis.

    method = nelder
    The optimization method used for fitting, here the Nelder-Mead method.

    verbose = 2
    Sets the verbosity level of the output during model fitting. A higher number indicates more detailed output.

#### SlopeModelParameters

This section includes parameters related to compute the slope of the FRET trajectories.

    preprocessing_method = smooth
    Specifies the smoothing method applied as preprocessing for slope calculation, could also be 'filter'.  See analyzeTrajectories below to see examples of the effect of the choices.

#### SmoothParameters

This section configures parameters related to the smoothing of data.

    nb_repeat = 2
    Number of times the smoothing operation is repeated. 

    size = 13
    Size of the window used in smoothing.

    mode = nearest
    Boundary mode used in smoothing to deal with edges. Options include 'nearest', 'reflect', 'constant', 'mirror', 'wrap'.

#### FilterParameters

This section includes parameters for filtering the data.

    window_length = 7
    Length of the filter window (must be an odd integer).

    polyorder = 3
    Order of the polynomial used to fit the samples in the filter.

#### PlottingParameters

This section configures parameters for plotting FRET trajectories.

    preprocessing_method = smooth
    Method used for preprocessing data before plotting, here it's smoothing.

    group_by = Well
    Determines how the data is grouped in plots, here it's grouped by "Well", could also be Position, Treatment_Dose, Date_Treatment_Dose.

#### RingCenter

This section is only useful in a microdissection setting. It specifies the center coordinates for the ring. It's important to be precise as these coordinates will be used to compute each position coordinate in Palm post-flip. 

    x = -63795
    X-coordinate for the center of the ring plot.

    y = -37568
    Y-coordinate for the center of the ring plot.
These coordinates are always negative.

#### RankingParameters

This section is only useful in a microdissection setting. It includes parameters for ranking different features in the analysis.

    ranking_feature = k
    The feature used for ranking, here it's k, could be NN_confidence, slope_max or slope_mean_four_last_frames. Be carefull not to make any spelling mistake.
    
    use_neuralnet_for_prediction = False 
    Boolean feature, True to launch the predictive NN, False if you want only the results from the non-overlapping method to predict cell phenotype.
    
    model_name = 1h_PANC
    Name of the model used in ranking. You must choose a already trained model in analyzed_data folder.

#### SelectionParameters

This section is only useful in a microdissection setting. It configures parameters for selecting cells based on predictions.

    predicted_sensitive_cells_to_select = 5
    Number of predicted sensitive cells to select. If this number is higher than the number of cells not discarded, a error message will appear "The number of cells to be selected is higher than the number of cells in experiment, modify SelectionParameters in config file."
    Choose a number of cells higher than the number of cells you want to isolate in case cells are not found or the trajectory is weird.

    predicted_tolerant_cells_to_select = 4
    Number of predicted tolerant cells to select.

## analysis
### [analyze_trajectories.py](analysis/analyze_trajectories.py)
Open the .pkl containing the raw FRET signal for each cell, process the FRET signal according to the parameters of config_plot.ini and compute different features such as C8 model parameters and the FRET slopes.
Be careful in config_plot.ini as a lot of parameters have an important effect on signal quality.
![Signal_processing_efects](doc/images/jrxlab_signal_processing_comparison.png)


## data_aggregation
### [read_json.py](data_aggregation/read_json.py)
Open .json created by cell-events-pipeline and only keeps the FRET trajectories and the centroid coordinates of the last frame of each cell. Save these info into a .pkl in the parent folder.

### [json_features_to_npz.py](data_aggregation/json_features_to_npz.py)
Use to create the NN dataset training by flattening the 23 time features into a 2D matrix (f1[t0],f1[t1],f1[t2],...f2[t0],f2[t1], etc).
![Flatten_matrix](doc/images/report_generation_data_flatten.png)

### [filter_remove_duplicates.py](data_aggregation/json_features_to_npz.py)
Use to create a big training dataset for prediction training by concatenating different datasets matching a certain criteria (date, drug_dose, etc)


## report_generation
### [interactive_plot.py](interactive_plot.py)
Take a .pkl, a config_plot.ini and a group_by (default = Well) and create an .html and a .pdf report in the same parent folder containing the experiments data, the FRET trajectories colored according to the phenotype and the fate, the violin plot of the k value and the scatter plot of the two FRET slopes for each group. This report also contain a tab for each feature across the group_by (for instance a tab is dedicated to the k value across all Wells).
### [microdissection_plot.py](microdissection_plot.py)
Take a metadata...EndFrame.xlsx & a config_plot.ini to generate an html report in the analyzed_data folder containing all the experiment info, the predicted phenotype of each cell and their value for the 4 key features (k, NN_confidence, slope_max and slope_mean). For each position containing cells predicted tolerant or sensitive, a tab gives also the last frame before and after  ring flip and the corresponding sequence annotations. It also creates the palm_output.txt to be uploaded in Palm to find all the positions post-flip. Finally, it also create date_time_of_treatment_cell_selection....xlsx to be completed by the biologist during microdissection to have a track of all cells sent for RNAseq.


### [microdissection_report.py](microdissection_report.py)
Takes the completed date_time_of_treatment_cell_selection....xlsx after the microdissection to create a pdf final_report to count the selected cells for rnaseq and their place on the 96-well plate.

### [lcmm_post_cell-events-pipeline.py](lcmm_post_cell-events-pipeline.py)
Run read_json to create a pkl, run test_model to get the prediction, run microdissection_plot to get the html report

### [nn_results_plot.py](nn_results_plot.py)
Plot in html the comparative results between the NN and the non_overlapping method during training and testing using prediction.pkl created by [test_model.py](prediction/test/model_test.py).



