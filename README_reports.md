# FATE-SEQ NN Reports and files generated.
This README presents all reports you can generate with FateSeqNN and the steps to generate them. It includes:
* One report [Long-term LCM](#long-term-lcm).
* Two reports to identify the best phenotyping time and phenotype prediction method (between CNN and non-overlapping method) generated [after several LCMs](#after-several-lcms).
* One report [between LCM and microdissection](#) to predict future cell drug response phenotype.
* One report [after LCM and microdissection (LCMM)](#report-after-lcmm).
* One [`{CellLine_CellClone}_{date}_{time}_cell_info.xlsx`](#after-several-lcmm-and-before-rnaseq) to combine information on all microdissected cells to be sent for RNA sequencing.
* One simple [`cell_count.txt`](#total-cell-counter) to keep track on the number of cells in your database. 

**Table of contents**
* Long-term LCM
    * LCM Report
    * Steps to generate the LCM report and Additional files generated
* After several LCMs
    * Non-overlapping method, Meyer et al., Cell Systems (2020)
    * Training Phenotyping Prediction CNN (PP NN)
* Short-term LCM and Microdissection (LCMM)
    * Report between Short-term LCM and microdissection
    * Report After LCMM
    * Steps of LCMM
* After several LCMM and before RNAseq
* After RNA sequencing
* Total Cell Counter
* Understanding configurations files
    * config_glow.ini

    * config.ini

    * config_LCM.ini and config_uDIS.ini


## Long-term LCM

The goal of a long-term LCM is to select which cell clone will be used and their best corresponding experimental conditions. 

This validation will indicate if these cell lines are good candidates for Fate-seq NN analysis, and it relies on long term LCM to: (1) Check the C8 activity of the selected clone, (2) Check the existence of a biological threshold by computing the C8 activation rate, (3) Check if the maximum of C8 activation rate is a good predictor of the cell phenotype between 1 and 3 hours. The biological threshold allows, in long term LCM, to separate sensitive and tolerant cells depending on their C8 activation rate. 

### LCM Report
An LCM report has three different types of tabs:
* A first tab with Experiment metadata and information on the pipeline parametrization.
* A tab per important feature characterizing cells ability to undergo apoptosis. Usually, cells dying from apoptosis die between one and 6 hours after treatment, showing a higher slope in CFP/YFP trajectory than their tolerant counterparts (see *Roux J. et al, MSB (2015)*). The higher the dose, the faster sensitive cells are dying and the steeper their slope become. Therefore, to validate a dose-effect and a positive response to TRAIL, we check:
    * Cell count according to fate. **Cell fate** can be **Surviving** if cell is still alive at the end of the LCM experiment or **Dead** if cell is dead, whether the experiment is 2 hours or 12 hours long.
    * Cell count according to phenotype.  **Cell phenotype** can be
        * **Tolerant** if cell is still alive after phenotyping_time (defined in generate_LCM_interactive_plot.py GUI second tab, see [Understanding Configuration files](#understanding-configurations-files)), 
        * **Sensitive** if cell is dead by phenotyping_time, 
        * **Discarded** if cells are lost during cell-events-pipeline tracking or if the experimentalist discarded the cell during death-time correction (see Step 6)
        * **Dividing** if cells have split during experiments. Sister cells have the same trajectories before split. 
    Each phenotype corresponds to specific death times (Tolerant: Inf, Sensitive: Positive Int indicating frame of death, Discarded: NaN, Dividing: Negative Number indicating dividing frame) attributed to each cell by cell-events pipeline that can be corrected during step 6 using correct_death_time.py GUI.
    * Cell trajectories colored according to fate and phenotype.
    * Quantitative features characterizing cell ability to undergo apoptosis in response to TRAIL:
        * k parameters from Roux C8 phenomenological model (*Roux J. et al, MSB (2015)*).
        * slope max: maximum of CFP/YFP trajectory derivative.
        * slope mean: mean derivative of CFP/YFP trajectory computed on the last four frames before time cutoff (defined in generate_LCM_interactive_plot.py GUI second tab, see [Understanding Configuration files](#understanding-configurations-files)).
        * Death time distribution. 
* A tab per well (or position or drug/cell line according to the layout you chose) summarizing cell counting according to phenotype and fate, cell CFP/YFP trajectories, C8 activation rates (k from C8 phenomenological model and slopes) and death time distribution.


### Steps to generate the LCM report and Additional files generated
The following graphic summarizes all the steps of an LCM experiment.

![glowforlcm](GLOW/doc/images/GLOWforLCM.png)

In details:
1. Prepare experiment set-up (see experimental Protocol). Long-term LCMs are usually carried out using 96-well plates. 

2. After a pre-treat period (usually half an hour, to avoid noisy fluorescent trajectories), launch LCM for 10h (or more). Each position is captured every 3 min and the three channels (POL, CFP, YFP) are saved into a .czi (See Input and Output below). 

3. Use **edit_global_metadata.py** GUI on Zeiss computer to store experimental information such as Drug used, time of treatment, etc and create metadata.txt.  

When the LCM is over: 

4. Go to cluster and use **edit_metadata_per_well.py** GUI to create metadata.xlsx, completing each well information. 

5. Use **launch_cell_events_pipeline.py** GUI to run cell-events-pipeline, our image analysis pipeline for automatic cell segmentation and cell events detection. Cell-events-pipeline must be trained before (see corresponding [README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/training_segmentation_model/README.md?ref_type=heads)). The parameters for cell-events pipeline must be defined in the second tab of the GUI and will be saved in config.ini.  launch_cell_events_pipeline.py script creates several outputs described below but the most important ones are `{date}_LCM_{CellLine_Clone_Drug}EndFramexx.pkl` - that contains the death time, experimental information and FRET trajectory for each cell tracked during the analysis of LCM images - and the `sequence_annotation.tiff` for each position. Sequence annotation is the segmentation mask superposed with the original id of each cell generated by cell-events-pipeline. Each position has its sequence_annotation.tiff that contains all the frames recorded during the experiment. XX indicates the last frame analyzed by cell-events-pipeline, saved in config.ini.

6. Correct cell death time in .pkl using **correct_death_time.py** GUI. The goal is to correct any tracking mistakes (wrong death time, wrong fate, etc) done by cell-events-pipeline comparing .pkl information with czi and sequence_annotations.tiff. Use our ImageJ script [open_verif_segmentation_mask_vs_channel.ijm](ScPARK\imageJ_helpers\open_verif_segmentation_mask_vs_channel.ijm) to open both czi and .tiff simultaniously for each position. The corrected pkl will be named `{date}_LCM_{CellLine_Clone_Drug}EndFramexx_corrected.pkl`.

7. Create the final html report `{date}_LCM_{CellLine_Clone_DrugEndFrame}xx_corrected.html` by using **generate_LCM_interactive_report.py** GUI. Do not forget to fill the second tab to set the parameters of the report (colors, signal processing methods, cutoff time to calculate important features), see [Understanding Configuration files](#understanding-configurations-files) for more precision. 

8. (Optional) Once, you carried out several LCMs, use **identify_best_phenotyping_time_and_feature.py** GUI  to compare different cutoff times, signal processing methods and experimental set-up across several experiments to find best set-up for prediction. You can also decide to train our CNN for phenotyping prediction (see [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md)). Go to [After several LCMs](#after-several-lcms) when experimental conditions for short-term LCM and microdissection are determined. 

**Input & Output**

The pipeline takes as input the .czi generated by the Zeiss microscope and stored in `path/to/database/01_Raw_data/YEAR/date_LCM_CellLine_Clones_Drug/` during LCM along with `path/to/database/02_Analyzed_data/Image_Analysis/YEAR/date_LCM_CellLine_Clones_Drug/metadata.xlsx`, an excel sheet containing all experimental set-up information and filled along with its equivalent `metadata.txt` saved in `path/to/database/01_Raw_data/YEAR/date_LCM_CellLine_Clones_Drug/` when the LCM is launched using the GUI **edit_global_metadata.py** installed on the Zeiss computer. 

`path/to/database/01_Raw_data/YEAR/date_LCM_CellLine_Clones_Drug/metadata.txt` is generated by **edit_global_metadata.p**y GUI on Zeiss and contains only the experiment date, type (LCM or LCMM), the scientist, CellLine_Clone_Drug, Time of Treatment and Time of Acquisition.  

Several outputs will be generated in  `path/to/database/02_Analyzed_data/Image_Analysis/YEAR/date_LCM_CellLine_Clones_Drug/`. 

* Two folders saving cell-events-pipeline runs: 

    * `/script`: contains for each position the sbatch script to launch SLURM jobs on the cluster, running the cell-events pipeline for each sequence along with the four scripts to combine all positions FRET trajectories from jsons into one pkl (readJsons_slurm_script.sh). 

    * `/log`: for each position, we have a .err and .out describing cell-events pipeline runs in parallel launched with slurms 

* One folder per each position during LCM (`Date_LCM_CellLine_Clone_Drug-treat-PositionEndFramexx/`), generated by cell-events pipeline and are organized into 4 subfolders: 

    * `/csv`: 

        * `Cell_event.csv`: Summary of all Division Times & Death Times for each cell in the position, Event Counts, Division and Death responses for each cell in the position 

        * `Features-cells.csv` : contains the value of features extracted by cell-events pipeline for each frame and each cell (CFP, CFP ⊖ bckgnd, Edginess, POL, POL Entropy, YFP, YFP ⊖ bckgnd1, Area, Area bbox, Area convex,Area filled, avg(CFP ÷ YFP), avg(CFP⊖bckgnd÷YFP⊖bckgnd), avgCFP÷avgYFP, avgCFP⊖bckgnd÷avgYFP⊖bckgnd, axis_major_length, axis_minor_length, bbox, centroid, centroid local, centroid_weighted, centroid_weighted_local,  coords, coords_scaled, eccentricity, equivalent_diameter_area, euler number, extent, feret_diameter_max, image (boolean), image_convex, image_filled, image intensity, inertia tensor, inertia_tensor_eigvals, intensity max, intensity mean, intensity min, label, moments,  moments central, moments_hu, moments_normalized, moments_weighted, moments_weighted_central, moments_weighted_hu, moments_weighted_normalized,  num_pixels, orientation, perimeter, perimeter_crofton, slice, solidity. 

        * `Tracks.csv`: Contains for each cell in the position: Siblings, Siblings(Topologic), Status 

        See [Asma Chalabi thesis](https://theses.hal.science/tel-05057819) for more precision. 

    * `/tiff`: contains `sequence_annotations.tiff` with the POL frames stacked together with the cell segmentation and original cell id superposed. 

    * `/json`: contains `feature-book.json.bz2`, a compressed version of a json file, containing the values of the 23 features extracted by cell-events pipeline: "CFP⊖bckgnd", "avg(CFP⊖bckgnd÷YFP⊖bckgnd)", "Edginess", "POL", "POL entropy", "YFP⊖bckgnd", "area",  "area_convex", "axis_major_length", "axis_minor_length", "feret_diameter_max", "inertia_tensor", "perimeter_crofton"2 

    * `/xlsx`: contains the same information as csv but in .xlsx. For `feature_cells.xlsx`, we have one sheet per feature. Two consecutive rows colored in blue means a division (two sisters cells have the same FRET values before division). If more than two rows are in blue, relaunch the analysis, something went wrong. 

And several additional files: 

* `metadata.xlsx`: Generated by **edit_metadata_per_well.py** GUI. Contains for each position:  Folder (czi directory path), Filename, Time of Treatment, Time of Acquisition, Hypothesis, Assay (LCM or LCMM),Well, Position, Cell Line, Clone, Treatment (Drug), Dose, Unit, Control Well, Cell Event Filter (Division for CT, Death for Treated cells), Treatment2 (if a second drug is used), Dose2, Unit2, 

* `Metadata_EndFramesxx.xlsx`:  Generated by **launch_cell_events_pipeline.py** GUI. Contains for each position:  Same columns than `metadata.xlsx` +  Result_folder (path to result folder)							 

* `Config.ini`: Generated by **launch_cell_events_pipeline.py** GUI (copied from ScPARK/cell_events_pipeline/config/config.ini and then modified with the GUI). Contains the parameters of cell-events pipeline (see  LLCM quick start and troubleshooting and cell-events pipeline section) 

* `Config_LCM_plot.ini`: Generated by generate_LCM_interactive_report.py GUI (copied from ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_LCM_plot.ini then modified in the second tab of the GUI). Contains the parameters of signal processing and report generation algorithms. See [Understanding Configuration files](#understanding-configurations-files).

* `{Date}_LCM_{CellLine_Clone_Drug}_EndFrameXX.pkl`:  Generated by launch_cell_events_pipeline.py GUI (using ScPARK/post_raw_data_processing/data_aggregation/read_Json.py). Contains for all cells tracked during experiments: FRET trajectory, fate, death time, experimental info (drug, well, position, etc). 

* `{Date}_LCM_{CellLine_Clone_Drug}_EndFrameXX_corrected.pkl`: Generated by **correct_death_time.py** GUI. Contains the same information as `{Date}_LCM_{CellLine_Clone_Drug}_EndFrameXX.pkl` but with death time and fate corrected by the biologist is necessary 

* `{Date}_LCM_{CellLine_Clone_Drug}_corrected.html/.pdf`: Generated by **generate_LCM_interactive_report.py** (calling ScPARK/post_raw_data_processing/report_generation/LCMM_reports/interactive_LCM_plot.py and ScPARK/post_raw_data_processing/report_generation/LCMM_reports/LCM_pdf_plot.py). HTML report containing experimental info, FRET trajectories and quantitative features extracted from FRET signal using analyzeTrajectories algorithm sorted by well and by feature to facilitate comparison. 


## After several LCMs
After several LCMs you are ready to identify the best phenotyping time and feature to predict the future drug response of single-cells treated with TRAIL. The best time is the soonest as possible (to avoid TRAIL impacting the naive cell state before sequencing) but also a time when several sensitive cells and tolerant cells can be identified by the non-overlapping method presented in our first study.

Indeed, to select cells for isolation by laser-capture microdissection, we use the non-overlapping method presented in *Meyer et al, Cell Systems (2020)*: a cell ranking is performed on the mean value of CFP/YFP derivative calculated on the last four time points of the trajectory (called slope_mean_four_last_frames in the code) to select higher and lower responders corresponding the predicted sensitive and the predicted tolerant cells respectively. We have also implemented an additional method based on a deep-learning model (NN). The two methods require "training" using lots of long-term LCM to parametrize the models, it is why we need to carry out several long-term LCM experiments first. 

### Non-overlapping method, Meyer et al., Cell Systems (2020)
As we explained above, sensitive cells to TRAIL tend to have a higher CFP/YFP slope than their tolerant cousins. Therefore to predict in advance single-cell response to TRAIL without continuing the LCM experiment after one hour we use the non-overlapping method (after two hours, TRAIL impacts the naive molecular state of cells, preventing us to access the naive cell state): We rank cells according to their slope value (obtained by computing the mean derivative value of the CFP/YFP ratio for the last four time points/frames recoded during short-term LCM), cells with highest slope values are predicted sensitive while cells with lowest values are predicted tolerant. The experimentalist can decide how many top cells can be selected as sensitive for isolation  and how many bottom cells as tolerant (see [Understanding Configuration files](#understanding-configurations-files)).  The second important parameter here is the cutoff time that defines how long must be the short-term LCM before making the phenotype prediction and cell selection for the microdissection. As said before, this cutoff time must be lower than two hours to avoid drug impact of cell naive state but must be large enough to enable an accurate prediction of the future cell phenotype using the  non-overlapping method for at least four sensitive and four tolerant cells. 

To identify this cutoff time and the number of sensitive and tolerant cells that are accurately predicted by our method, you can use identify_best_phenotyping_time_and_feature.py to compare for several LCMs different cutoff times and selection features (k, slope_max (max of CFP/YFP derivative) or slope_mean_four_last_frames).

The report generated looks like this:
xx

To generate it, run:
´´´
source fateseq_venv/bin/activate
python GLOW/identify_best_phenotyping_time_and_feature.py
´´´

This is the first tab you´ll see:

![image_gui_id_best](GLOW/doc/images/glow_id_best_first_tab.png)

1. Choose or create the saving folder for the report.

![image_gui_id_repo](GLOW/doc/images/glow_id_best_create_repo.png).

Once create, you will see the following message appear along with and excel sheet:

![image_gui_id_repo_create](GLOW/doc/images/glow_id_best_msg_repo_created.png).

2. Fill the excel sheet with LCMs dates you want to compare. The algorithm will find the corrected pkl for each corresponding folder. `Date` column is the date the LCMM experiment you want to compare has been carried out, `Well` allows to define which well in this experiment to consider, `Rename` column is optional but is useful to define a shorter name to refer to this experiment in the report, if left empty the experiment will be named like the corresponding folder in `02_Analyzed_data` but this name can be quite long, `Specific Pickle` column is useful if you do not want to use the pickle with the highest number of "_corrected" (coded by default) but another one. Examples are written by default in the excel, delete them and replace them with your own experiment dates. **Don´t forget to save your excel file before clicking ok in the first tab!**

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_fill_excel.png)

2. Choose the cutoff times you want to compare.

![image_gui_id_best_excel](GLOW/doc/images/glow_best-id_cutoff.png)

3. Select the selection features you want to compare.

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_fourth_tab.png)

4. Launch the analysis. You will see the following message appear:

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_succes.png)

5. Open the report. 

### Training Phenotyping Prediction CNN (PP NN)
You can also decide to use a more brut force approach to predict the future cell phenotype between LCM and microdissection. Whether because there is no known biological threshold such as the CFP/YFP threshold for Caspase 8 activity we based our non-overlapping method presented above on, or whether you want to predict more cells, we also implemented a Convolutional Neural Network to predict cell pehenotype after short-term LCM. Similarly to the non-overlapping method, the user can choose how many cells are predicted sensitive or tolerant.

To train our neural network for a new cell line or a new phenotyping time, please refers to [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md).


To compare the CNN accuracy with the non-overlapping method, at the end of the CNN training, the user can generate a comparative report between the four models (with CNN, with non-overlapping method using k, slope_max and slope_mean_four_last_frames) tested on data from a specific LCM experiment that was not included in the training dataset.

**Important**: As a CNN classify each cell as tolerant or sensitive (we did not implemented a Ambiguous/Unpredicted third class), the method is different from the non-overlapping method. Sensitive cells selected for isolation with this method are cells that have been classified sensitive by the CNN with the highest confidence score (confidence_NN feature), same for cells predicted tolerant. Therefore, cells selected for microdissection as sensitive get the highest confidence score, cells selected as tolerant get confidence_NN close to 0 and Ambiguous/Unpredicted cells have confidence_NN=-1 while sensitive cells selected by the non-overlapping method have the highest values of the feature, selected tolerant cells have the lowest and all cells in between are classified as Ambiguous/Unpredicted. 

Here is the kind of report you can expect. Each column is a selection method, top row represent the corresponding feature value while bottow row represent CFP/YFP cell trajectories according to the predicted phenotype: blue tolerant cells succesfully predicted tolerant (or true tolerant), red for true sensitive, purple for false tolerant (true sensitive cells predicted tolerant) and yellow for false sensitive, grey indicates ambiguous/non predicted cells.

![id_best_p_time](GLOW/doc/images/id_best_phenotyping_time_report.png)

The complete example report is available [here](doc\file_examples\training_phenotype_prediction_NN\predictions_Training_PP_NN_fold_13_17.html).
 


You can also decide to retrain the U-Net of cell-events pipeline. To do so, please refers to the corresponding [README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/training_segmentation_model/README.md?ref_type=heads).


## Short-term LCM and Microdissection (LCMM)
Once the cell lines are validated and our models are trained, the next step is to perform short term LCM experiments (< 2h), predict the cell fate of each single-cell in the experiment, and stop the reaction to isolate predicted cells before they commit to cell death or induce a survival response. In contrast to long term LCMs, cells on short term LCMs are seeded on Frame Slides to enable laser capture.  


### Report between Short-term LCM and microdissection
Between Short-Term LCM and microdissection, FateseqNN calculates each position new coordinates after flipping the frame slide and generates a `{date_TimeOfTreatment}_Palm_output.txt` to save and load these coordinates into Palm software to carry out microdissection. FateseqNN also predicts cell future drug response using our CNN or the non-overlapping method and generate a report called `{Date_TimeOfTreatment}_microdissection_plot.html`

This report contains three type of tabs: 

    * Experiment info extracted from metadata.xlsx. 

    * Date-LCMM-Cell Line with each position in the frame slide before and after flip, FRET trajectories (red for predicted S, blue for predicted T, grey unpredicted) with and without unpredicted cells and barplots for each predictive method (3 for non-overlapping: k, slope max, slope mean four last frames and 1 for NN) .

    * Position tabs: one for each position containing predicted cells with the polarized channel last frame before and after flip with the original cell id of each cell colored according to its predicted phenotype, Segmentation mask last frame with the same labeling than the polarized channel, the FRET trajectories of the cells in this position. 

**Note:** Short-term LCM and microdissection are often carried out using a membrane ring instead of a FrameSlide. You can parametrize our software 

### Report After LCMM


### Steps of LCMM
![glowforlcmm](GLOW/doc/images/GLOWforLCMM.png)
The Short-term LCM and microdissection mode starts as LCCM but shorter: 

1. Prep experimental set-up (see Protocol). 

2. Live-cell Microscopy for 90 min.  

3. Save experiment set-up with **edit_global_metadata.py** and **edit_metadata_per_well.py** GUIs.

4. Analyse czi images with cell-events-pipeline and set-up parameters in `config.ini` for data analysis with **launch_cell_events_pipeline.py** GUI to create `{date}_LCMM_{CellLine_Clone_Drug}EndFramexx.pkl` and all the folders per positions with the features extracted by cell-events pipeline `sequence_annotation.tiff`. 

5. Correct death_time in pkl with **correct_death_time.py** GUI to create `{date}_LCMM_{CellLine_Clone_Drug}EndFramexx_corrected.pkl`. 

6. Use **generate_LCM2uDIS_outputs.py** GUI that runs ScPARK/post_raw_data_processing/report_generation/LCMM_reports/interactive_LCM2uDIS_outputs.py to:

    * Create `config_uDIS_plot.ini` (copied from ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_uDIS_plot.ini) and define how many cells you want to predict and which predictive model to use (non_overlapping method or NN), see [Understanding Configuration files](#understanding-configurations-files). 

    * Combine all cells FRET trajectories into `dataset_fret_{last_phenotyping_frame}.pkl` (ScPARK/post_raw_data_processing/data_aggregation/read_jsons.py) and `dataset_{last_phenotyping_frame}.npz` (ScPARK/post_raw_data_processing/data_aggregation/json_features_to_npz.py – only useful when using NN predictions) 

    * Predict cell phenotype (with ScPARK/phenotype_prediction/test_and_predict/model_predict.py) saved in `prediction_{name_predictiveNNModel}_{last_frame}.pkl `

    * Use ScPARK/post_raw_data_processing/report_generation/LCMM_reports/LCM2uDIS_plot.py to: 

        * Save palm coordinates for each position in `{date_TimeOfTreatment}_Palm_output.txt` to find acquired position during LCM after flipping the frame to carry out microdissection: The frame slide filmed during short-LCM is flipped before microdissection to allow laser capture, changing each position coordinates between LCM and microdissection.

        * Generate `{date_TimeOfTreatment}_microdissection_plot.html`, the report necessary to sort selected cells and decide which one should be microdissected.

        * Create `{date_TimeOfTreatment}_microdissection_cell_selection.xlsx` (and its .pdf version) an excel file with only cells selected (predicted tolerant or sensitive o nly) for microdissection to fill after microdissection to save cell information before sequencing.

7. Carry laser microdissection.  

8. Fill in `{date_TimeOfTreatment}_microdissection_cell_selection.xlsx` with capsule numbers, selected cells during microdissection and comments. 

9. Generate `{date_TimeOfTreatment}_microdissection _final_report.pdf` final report of the experiment using **generate_LCMM_report.py** GUI. 

10. Freeze cells in a 96-well plate. 

11. (Optional) Prepare summary excel sheet with information of each cell sent for sequencing with **prepare_cell_info_before_sequencing.py** GUI, see [After several LCMM and before RNAseq](#after-several-lcmm-and-before-rnaseq). 

**Input & Output**

Similarly to LCM Mode, the pipeline takes as input the czi generated by the Zeiss microscope and stored in `path/to/database/01_Raw_data/YEAR/{date}_LCMM_{CellLine_Clones_Drug}/` during LCM along with `path/to/database/01_Raw_data/YEAR/{date}_LCMM_{CellLine_Clones_Drug}/metadata.txt`, an text file containing all experimental set-up information  and filled when the LCM is launched using the GUI **edit_global_metadata.py** installed on the Zeiss computer. 

Several outputs will be generated in `path/to/database/02_Analyzed_data/Image_Analysis/YEAR/{date}_LCMM_{CellLine_Clones_Drug}/`: 

* Two folders describing cell-events pipeline runs (`/script`  & `/log` folder) 

* One folder per each position during LCM (`{Date}_LCMM_{CellLine_Clone_Drug}-treat-PositionEndFramexx/`), generated by cell-events pipeline and are organized into the same 4 subfolders (`/csv`, `/tiff`, `/xlsx`, `/json`) 

* Same files than during LCM mode: See [After Long-term LCM](#after-long-term-lcm) for details on `metadata.xlsx`, `metadata_EndFramexx.xlsx`, `Config.ini`, `{Date}_LCM/M_{CellLine_Clone_Drug}_corrected.pkl` and `{Date}_LCM/M_{CellLine_Clone_Drug}.pkl`. 

* `Config_uDIS_plot.ini`: generated by **generate_LCM2uDIS_outputs.py** GUI. This configuration file is identical to `config_LCM_plot.ini` but first two sections [TimeInMinutes] and [Flags] are adapted to short-term LCM along with [SelectionParameters] that are modified by the experimentalist and should be determined before (see *Training prediction methods* in [After several LCMs section](#after-several-lcms)).

* `dataset_fret_{last_phenotyping_frame}.pkl` and `dataset_{last_phenotyping_frame}.npz` (see Training Phenotyping prediction CNN [README.md](ScPARK\phenotype_prediction\README.md)). These data files are generated by **generate_LCM2uDIS_outputs.py** GUI. They contains the CFP/YFP trajectories and experimental info for all cells in the experiments (pkl) but also all other time features extracted by cell-events pipeline and used by the CNN as input to make its prediction. 

* `Predictions_{namePredictiveModel}_{last_frame}.pkl` generated by **generate_LCM2uDIS_outputs.py** GUI. It contains CFP/YFP trajectories, quantitative features extracted by ScPARK/post_processing/analysis/analyze_trajectories.py especially k, slope_max, slope_mean values and predictions made by the CNN and the non-overlapping method for each cell. It also contains the associated predicted phenotype labels for each each cell for the four types of predictions (Label_NN_confidence if the NN is used, Label_k/Label_slope_max and Label_slope_mean_four_last_frames for the non-overlapping method). 

* `{Date_TimeOfTreatment}_Palm_output.txt`: generated by **generate_LCM2uDIS_outputs.py** GUI. This file contains for each position its center post frame/ring flip between LCM and microdissection. Palm software is able to read it and retrieve each position on the microscope. 

* `{Date_TimeOfTreatment}_microdissection_cell_selection.xlsx`: generated by **generate_LCM2uDIS_outputs.py** GUI. For each cell predicted Sensitive or Tolerant, it contains its unique ID ( = {date}_{TimeOfTreatment}_{Position}_{OriginalCellID}), Predicted phenotype (S or T), Predicted response (hi/lo), Well ID of sequencing 96-well plate post microdissection, slope max and slope mean four last frame values, comments post microdissection, global comment on the experiment and CFP/YFP trajectory 

* `{Date_TimeOfTreatment}_microdissection_plot.html` and `{Date_TimeOfTreatment}_microdissection_plot.pdf`: generated by **generate_LCM2uDIS_outputs.py** GUI. See [Report between short-term LCM and microdissection section](#report-between-short-term-lcm-and-microdissection) for details.

This report is interactive and the position, original cell id and predicted phenotype appears when hovering the trajectory or point. 

* `{Date_TimeOfTreatment}_microdissection_final_report.pdf` (and `{Date_TimeOfTreatment}_microdissection_cell_selection.pdf`): generated by **generate_LCMM_report.py** GUI (calling ScPARK/post_raw_data_processing/report_generation/LCMM_reports/pdf_LCMM_final_report.py). This Pdf report contains a copy of `{Date_TimeOfTreatment}_microdissection_plot.pdf` with experimental info from LCM but also a summary of the info contained in `{Date_TimeOfTreatment}_microdissection_cell_selection.xlsx` (also contained in `Date_TimeOfTreatment_microdissection_cell_selection.pdf`).



## After several LCMM and before RNAseq

Once you microdissected enough cells for a specific cell line/ clone, generate a .xlsx to prepare order sheet to send cell sample to sequencing and analyze RNAseq data once sequenced using **prepare_cell_info_before_sequencing.py**. 


Then fill `/path/to/database/10_scRNAseq/CellLine/Clone/Date_NGS_Order-Sheet.xlsx`, an excel sheet sent by GIGA-Genomics Core Facility, our RNA-seq platform that must contain for each each cell its Sample Name (Unique ID in `Date_TimeOfTreatment_microdissection_cell_selection.xlsx`), the type of sample and its WELL ID OF 96w-PLATE. 


## After RNA sequencing
Once the cells have been sequenced, we receive the sequencing data. This step is required to analyze the single-cell RNA-seq data to identify genes corresponding to drug-tolerance and drug-sensitivity states in isogenic cancer cells. To do so, we will match the profile of our naive isogenic single-cells with their predicted drug response after treatment by death ligands during ST-LCMM. 

Not implemented yet.


## Total Cell Counter


# Understanding configurations files
## config_glow.ini

## config.ini

## config_LCM.ini and config_uDIS.ini