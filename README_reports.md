# FATE-SEQ NN Reports and files generated.
This README presents all reports you can generate with FateSeqNN and the steps to generate them. It includes:
* One report [after Long-term LCM](#after-long-term-lcm).
* One report between LCM and microdissection to predict future cell drug response phenotype.
* One report after microdissection.
* Two reports to identify the best phenotyping time and phenotype prediction method (between CNN and non-overlapping method).
* One .xlsx to combine information on all microdissected cells to be sent for RNA sequencing.
* One simple .txt to keep track on the number of cells in your database. 

## After Long-term LCM

The goal of a long-term LCM is to select which cell clone will be used and their best corresponding experimental conditions. 

This validation will indicate if these cell lines are good candidates for Fate-seq NN analysis, and it relies on long term LCM to: (1) Check the C8 activity of the selected clone, (2) Check the existence of a biological threshold by computing the C8 activation rate, (3) Check if the maximum of C8 activation rate is a good predictor of the cell phenotype between 1 and 3 hours. The biological threshold allows, in long term LCM, to separate sensitive and tolerant cells depending on their C8 activation rate. 

### LCM Report
An LCM report has three different types of tabs:
* A first tab with Experiment metadata and information on the pipeline parametrization.
* A tab per important feature characterizing cells ability to undergo apoptosis. Usually, cells dying from apoptosis die between one and 6 hours after treatment, showing a higher slope in CFP/YFP trajectory than their tolerant counterparts (see *Roux J. et al, MSB (2015)*). The hogher the dose, the faster sensitive cells are dying and the steeper their slope become. Therefore, we validate a dose-effect and a positive response to TRAIL, we check:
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

![glowforlcm](doc/images/GLOWforLCM.png)

In details, 
1. Prepare experiment set-up (see experimental Protocol). Long-term LCMs are usually carried out using 96-well plates. 

2. After a pre-treat period (usually half an hour, to avoid noisy trajectories), launch LCM for 10h (or more). Each position is captured every 3 min and the three channels (POL, CFP, YFP) are saved into a .czi (See Input and Output below). 

3. Use edit_global_metadata.py GUI on Zeiss computer to store experimental information such as Drug used, time of treatment, etc and create metadata.txt.  

When the LCM is over: 

4. Go to cluster and use Use edit_metadata_per_well.py GUI to create metadata.xlsx and selected cell event filters for cell-events-pipeline, completing each well information. 

5. Use launch_cell_events_pipeline.py GUI to run cell-events-pipeline, our image analysis pipeline for automatic cell segmentation and cell event detection. Cell-events-pipeline must be trained before (see corresponding [README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/training_segmentation_model/README.md?ref_type=heads)). The parameters for cell-events pipeline must be defined in the second tab of the GUI and will be saved in config.ini.  launch_cell_events_pipeline.py script creates several outputs described below but the most important ones are date_LCM_CellLine_Clone_DrugEndFramexx.pkl- that contains the death time, experimental information and FRET trajectory for each cell tracked during the analysis of LCM images - and the sequence_annotation.tiff for each position. Sequence annotation is the segmentation mask superposed with the original id of each cell generated by cell-events-pipeline. Each position has its sequence_annotation.tiff that contains all the frames recorded during the experiment. XX indicates the last frame analyzed by cell-events-pipeline, saved in config.ini.

6. Correct cell death time in .pkl using correct_death_time.py GUI. The goal is to correct any tracking mistakes (wrong death time, wrong fate, etc) done by cell-events-pipeline comparing .pkl information with czi and sequence_annotations.tiff. Use our ImageJ script [open_verif_segmentation_mask_vs_channel.ijm](ScPARK\imageJ_helpers\open_verif_segmentation_mask_vs_channel.ijm) to open both czi and .tiff simultaniously for each position. The corrected pkl will be named date_LCM_CellLine_Clone_DrugEndFramexx_corrected.pkl

7. Create the final html report date_LCM_CellLine_Clone_DrugEndFramexx_corrected.html by using generate_LCM_interactive_report.py GUI. Do not forget to fill the second tab to set the parameters of the report (colors, signal processing methods, cutoff time to calculate important features), see [Understanding Configuration files](#understanding-configurations-files) for more precision. 

8. (Optional) Once, you carried out several LCMs, use identify_best_phenotyping_time_and_feature.py GUI  to compare different cutoff times, signal processing methods and experimental set-up across several experiments to find best set-up for prediction. You can also decide to train our CNN for phenotyping prediction (see [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md)). Go to SLCMM Mode when experimental conditions for short-term LCM and microdissection are calibrated. 

**Input & Output**

The pipeline takes as input the .czi generated by the Zeiss microscope and stored in path/to/database/01_Raw_data/YEAR/date_LCM_CellLine_Clones_Drug/ during LCM along with path/to/database/02_Analyzed_data/Image_Analysis/YEAR/date_LCM_CellLine_Clones_Drug/metadata.xlsx, an excel sheet containing all experimental set-up information and filled along with its equivalent metadata.txt saved in path/to/database/01_Raw_data/YEAR/date_LCM_CellLine_Clones_Drug/  when the LCM is launched using the GUI edit_global_metadata.py installed on the Zeiss computer. 

path/to/database/01_Raw_data/YEAR/date_LCM_CellLine_Clones_Drug/metadata.txt is generated by edit_global_metadata.py GUI on Zeiss and contains only the experiment date, type (LCM or LCMM), the scientist, CellLine_Clone_Drug, Time of Treatment and Time of Acquisition.  

Several outputs will be generated in  path/to/database/02_Analyzed_data/Image_Analysis/YEAR/date_LCM_CellLine_Clones_Drug/. 

* Two folders saving cell-events-pipeline runs: 

    * /script: contains for each position the sbatch script to launch SLURM jobs on the cluster, running the cell-events pipeline for each sequence along with the four scripts to combine all positions FRET trajectories from jsons into one pkl (readJsons_slurm_script.sh). 

    * /log: for each position, we have a .err and .out describing cell-events pipeline runs in parallel launched with slurms 

* One folder per each position during LCM (Date_LCM_CellLine_Clone_Drug-treat-PositionEndFramexx/), generated by cell-events pipeline and are organized into 4 subfolders: 

    * csv: 

        * Cell_event.csv: Summary of all Division Times & Death Times for each cell in the position, Event Counts, Division and Death responses for each cell in the position 

        * Features-cells.csv : contains the value of features extracted by phenotrack for each frame and each cell (CFP, CFP ⊖ bckgnd, Edginess, POL, POL Entropy, YFP, YFP ⊖ bckgnd1, Area, Area bbox, Area convex,Area filled, avg(CFP ÷ YFP), avg(CFP⊖bckgnd÷YFP⊖bckgnd), avgCFP÷avgYFP, avgCFP⊖bckgnd÷avgYFP⊖bckgnd, axis_major_length, axis_minor_length, bbox, centroid, centroid local, centroid_weighted, centroid_weighted_local,  coords, coords_scaled, eccentricity, equivalent_diameter_area, euler number, extent, feret_diameter_max, image (boolean), image_convex, image_filled, image intensity, inertia tensor, inertia_tensor_eigvals, intensity max, intensity mean, intensity min, label, moments,  moments central, moments_hu, moments_normalized, moments_weighted, moments_weighted_central, moments_weighted_hu, moments_weighted_normalized,  num_pixels, orientation, perimeter, perimeter_crofton, slice, solidity. 

        * Tracks.csv: Contains for each cell in the position: Siblings, Siblings(Topologic), Status 

        See Asma Chalabi thesis for more precision. 

    * tiff: contains sequence_annotations.tiff with the POL frames stacked together with the cell segmentation and original cell id superposed. 

    * json: contains feature-book.json.bz2, a compressed version of a json file, containing the values of the 23 features extracted by phenotrack: "CFP⊖bckgnd", "avg(CFP⊖bckgnd÷YFP⊖bckgnd)", "Edginess", "POL", "POL entropy", "YFP⊖bckgnd", "area",  "area_convex", "axis_major_length", "axis_minor_length", "feret_diameter_max", "inertia_tensor", "perimeter_crofton"2 

    * xlsx: contains the same information as csv but in .xlsx. For feature_cells.xlsx, we have one sheet per feature. Two consecutive rows colored in blue means a division (two sisters cells have the same FRET values before division). If more than two rows are in blue, relaunch the analysis, something went wrong. 

And several additional files: 

* metadata.xlsx: Generated by edit_Metadata_per_well.py GUI. Contains for each position:  Folder (czi directory path), Filename, Time of Treatment, Time of Acquisition, Hypothesis, Assay (LCM or LCMM),Well, Position, Cell Line, Clone, Treatment (Drug), Dose, Unit, Control Well, Cell Event Filter (Division for CT, Death for Treated cells), Treatment2 (if a second drug is used), Dose2, Unit2, 

* Metadata_EndFramesxx.xlsx :  Generated by launch_cell_events_pipeline.py GUI. Contains for each position:  Same columns than Metadata.xlsx +  Result_folder (path to result folder)							 

* Config.ini: Generated by launch_cell_events_pipeline.py GUI (copied from ScPARK/cell_events_pipeline/config/config.ini and then modified with the GUI). Contains the parameters of phenotrack (see  LLCM quick start and troubleshooting and phenotrack section) 

* Config_LCM_plot.ini: Generated by generate_LCM_interactive_report.py GUI (copied from ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_LCM_plot.ini then modified in the second tab of the GUI). Contains the parameters of signal processing and report generation algorithms. See [Understanding Configuration files](#understanding-configurations-files).

* Date_LCM_CellLine_Clone_Drug_EndFrameXX.pkl:  Generated by launch_cell_events_pipeline.py GUI (using ScPARK/post_raw_data_processing/data_aggregation/read_Json.py). Contains for all cells tracked during experiments: FRET trajectory, fate, death time, experimental info (drug, well, position, etc). 

* Date_LCM_CellLine_Clone_Drug_EndFrameXX_corrected.pkl: Generated by correct_death_time.py GUI. Contains the same information as Date_LCM_CellLine_Clone_Drug_EndFrameXX.pkl but with death time and fate corrected by the biologist is necessary 

* Date_LCM_CellLine_Clone_Drug_corrected.html/.pdf: Generated by generate_LCM_interactive_report.py (calling fateseq/post_raw_data_processing/report_generation/LCMM_reports/interactive_LCM_plot.py and fateseq/post_raw_data_processing/report_generation/LCMM_reports/LCM_pdf_plot.py). HTML report containing experimental info, FRET trajectories and quantitative features extracted from FRET signal using analyzeTrajectories algorithm sorted by well and by feature to facilitate comparison. 


## After several LCMs
After several LCMs you are ready to identify the best phenotyping time and feature to predict the future drug response of single-cells treated with TRAIL. The best time is the soonest as possible (to avoid TRAIL impacting the naive cell state before sequencing) but also a time when several sensitive cells and tolerant cells can be identified by the non-overlapping method presented in our first study.
### Cell Systems, 2020 method

### Training PP CNN
You can also decide to use a more brut force approach to predict the future cell phenotype between LCM and microdissection. Whether because there is no known biological threshold such as the FRET threshold for Caspase 8 activity we based our non-overlapping method presented above on, or whether you want to predict more cells, we also implemented a Convolutional Neural Network to predict cell pehenotype after short-term LCM. 
 
To train our neural network for a new cell line or a new phenotyping time, please refers to [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md).

You can also decide to retrain the U-Net of cell-events pipeline. To do so, please refers to the corresponding [README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/training_segmentation_model/README.md?ref_type=heads).
## During and after LCMM

### Report Between Short-term LCM and microdissection

### Report After LCMM


### Steps of LCMM
![glowforlcmm](doc/images/GLOWforLCMM.png)





## After several LCMM and before RNAseq

## After RNA sequencing
Not implemented yet.


## Total Cell Counter


# Understanding configurations files

## config.ini

## config_LCM.ini and config_uDIS.ini