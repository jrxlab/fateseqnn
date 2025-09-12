# GLOW: Graphical User Interface for Live-cell Observation Workflow
GLOW represents half of fateseqNN and contains all the scripts for our graphical user interfaces (GUIs). These GUIs are a user-friendly way to use [ScPARK](ScPARK/README.md), our set of Python scripts to generate interactive reports for LCM and LCMM experiments. The output generated with these GUIs follow the [organisation of our database](#database-organisation).

![GlowPurpose](GLOW/doc/images/GLOWPurposeScripts.png){width=800px}

## Description
This repository contains the GUI scripts for entering metadata and running the pipeline for both long-term Live-Cell Microscopy (LCM) experiments and Live-cell Microscopy and Microdissection (LCMM) set-ups along with a config file to set-up important paths to run our pipeline. 
- [edit_global_metadata.py](edit_global_metadata.py) is used during all experiments. This script is installed on the computer connected to the microscope and allows the scientist to
enter in data while still fresh (especially Time of Treatment and Time of Acquisition)
- [edit_metadata_per_well.py](edit_metadata_per_well.py) is used during all experiments. This script is installed on the cluster and obtains all the necessary metadata information from the user, including reading the text file created by Edit_global_Metadata if it's there, then saves it to an Excel file
- [launch_cell_events_pipeline.py](launch_cell_events_pipeline.py) is used during all experiments. This script is installed on the cluster and reads the Excel file created by edit_metadata_per_well.py to launch SLURM jobs on the cluster, running the Cell Events Pipeline for each sequence. Users can also optionally edit the configuration file in a separate tab.
- [correct_death_time.py](correct_death_time.py) is used during all experiments. This script reads the pkl file containing all single-cell FRET trajectories and death/division time and enables users to edit the death time and save to a new corrected pkl file.  
- [generate_LCM_interactive_plot.py](generate_LCM_interactive_report.py) is only used during Long-term LCM. This script allows
users to select options both for the signal processing of the FRET ratios and colors in the plots to generate an interactive HTML report summarizing an LCM experiments containing experiment set-up informations, cell trajectories, metrics quantifying cell apoptosis (number of sensitive and tolerant cells, time of death distribution, Caspase 8 activity).
- [generate_LCM2uDIS_output.py](generate_LCM2uDIS_output.py) is only used during LCMM mode. This script use cell-events-pipeline outputs to predict single-cell future drug response (predicted phenotype), generate a html report with those predictions and corresponding cell positions. It also prepare an xlsx file to fill post microdissection with selected and microdissected cells and a .txt to upload in PALM software (Zeiss microdissection software), containing for each position recorded during LCM their matching coordinates post-flip (between LCM and microdissection, the frame slide or membrane ring where cells are plated is flipped to allow microdissection).
- [generate_LCMM_report.py](generate_LCMM_report.py) is only used during LCMM mode. This script generates a final pdf report after LCMM with all cells predicted between LCM and microdissection, if they are been microdissected or not.
- [prepare_cell_info_before_sequencing.py](prepare_cell_info_before_sequencing.py) is only used during LCMM mode. When the 96-well plate with all microdissected cells is full, this script generates a xlsx file with each cell unique ID, their corresponding well and information such as their FRET trajectory and predicted phenotype.
- The [identify_best_phenotyping_time_and_feature.py](identify_best_phenotyping_time_and_feature.py) script is used to compare different Long-term LCMs to identify for each cell line, good experiment set-up (coating, phenotyping time, phenotyping features).
- The [launch_read_jsons.py](launch_read_jsons.py) script is used to generate the pkl combining all cell trajectories from each position with their death time and metadata for one experiment. By default, it combines FRET (CFP/YFP) trajectories but you can choose any available feature by adding them first in config_glow.ini and then selected then in the GUI.

In the following document, you will find how to configurate all these GUI, how to [use each GUI][#usage-of-gui] alone, what their input/outputs are, how they are connected to ScPARK scripts and how they are [used in combination during LCM and LCMM](#lcm-and-lcmm-modes).




## 📘 Table of Contents

- [GLOW: Graphical User Interface for Live-cell Observation Workflow](#glow-graphical-user-interface-for-live-cell-observation-workflow)
- [Description](#description)
- [Configuration](#configuration)
- [Database organisation](#database-organisation)
- [Usa of each GUI](#usa-of-each-gui)
  - [edit_global_metadata.py and edit_metadata_per_well.py](#edit_global_metadatapy-and-edit_metadata_per_wellpy)
    - [Use](#use-of-edit_global_metadatapy-and-edit_matadata_per_wellpy)
    - [Input](#input-of-edit_global_metadatapy)
    - [Output](#output-of-edit_global_metadatapy-and-edit_matadata_per_wellpy)
  - [launch_cell_events_pipeline.py](#launch_cell_events_pipelinepy)
    - [Inputy](#input-of-launch_cell_events_pipelinepy)
    - [Output](#output-of-launch_cell_events_pipelinepy)
    - [Connexion with ScPARK scripts](#connexion-of-launch_cell_events_pipelinepy-with-scpark-scripts)
  - [correct_death_time.py](#correct_death_timepy)
    - [Use](#use-of-correct_death_timepy)
    - [Input](#input-of-correct_death_timepy)
    - [Output](#output-of-correct_death_timepy)
  - [generate_LCM_interactive_report.py](#generate_lcm_interactive_reportpy)
    - [Use ](#use-of-generate_lcm_interactive_reportpy)
    - [Input](#input-of-generate_lcm_interactive_reportpy)
    - [Output](#output-of-generate_lcm_interactive_reportpy)
    - [Understand a long-term LCM report](#understand-a-long-term-lcm-report)
    - [Connexion with ScPARK scripts](#connexion-of-generate_lcm_interactive_reportpy-with-scpark-scripts)
  - [generate_LCM2uDIS_outputs.py](#generate_lcm2udis_outputspy)
    - [Use](#use-of-generate-lcm2udis-outputspy)
    - [Input](#input-of-generate-lcm2udis-outputspy)
    - [Output](#output-of-generate-lcm2udis-outputspy)
    - [Understanding a microdissection_plot html report](#understanding-a-microdissection_plot-html-report)
    - [Connexion with ScPARK scripts](#connexion-of-generate-lcm2udis-outputspy-with-scpark-scripts)
  - [generate_LCMM_report.py](#generate_lcmm_reportpy)
    - [Use](#use-of-generate-lcmm-reportpy)
    - [Inputy](#input-of-generate-lcmm-reportpy)
    - [Output](#output-of-generate-lcmm-reportpy)
    - [Understanding a LCMM report](#understanding-a-lcmm-report)
    - [Connexion with ScPARK scripts](#connexion-of-generate-lcmm-reportpy-with-scpark-scripts)
  - [launch_read_jsons.py](#launch_read_jsonspy)
    - [Use](#use-of-launch_read_jsonspy)
    - [Input](#input-of-launch_read_jsonspy)
    - [Output](#output-of-launch_read_jsonspy)
    - [Connexion with ScPARK scripts](#connexion-of-launch_read_jsonspy-with-scpark-scripts)
  - [identify_best_phenotyping_time_and_feature.py](#identify_best_phenotyping_time_and_featurepy)
    - [Use](#use-of-identify-best-phenotyping-time-and-featurepy)
    - [Input](#input-of-identify-best-phenotyping-time-and-featurepy)
    - [Output](#output-of-identify-best-phenotyping-time-and-featurepy)
    - [Connexion with ScPARK scripts](#connexion-of-identify-best-phenotyping-time-and-featurepy-with-scpark-scripts)
  - [prepare_cell_info_before_sequencing.py](#prepare_cell_info_before_sequencingpy)
    - [Use](#use-of-prepare-cell-info-before-sequencingpy)
    - [Input](#input-of-prepare-cell-info-before-sequencingpy)
    - [Output](#output-of-prepare-cell-info-before-sequencingpy)
    - [Connexion with ScPARK scripts](#connexion-of-prepare-cell-info-before-sequencingpyy-with-scpark-scripts)
- [Use GLOW during FateSeq](#use-glow-during-fateseq)
  - [For long-term LCM](#for-long-term-lcm)
  - [To identify phenotyping window, train our phenotype prediction mathods and select the prediction method you want to use](#to-identify-phenotyping-window-train-our-phenotype-prediction-mathods-and-select-the-prediction-method-you-want-to-use)
    - [Non-overlapping method, Meyer et al., Cell Systems (2020)](#non-overlapping-method-meyer-et-al-cell-systems-2020)
    - [Training Phenotyping Prediction CNN (PP NN)](#training-phenotyping-prediction-cnn-pp-nn)
  - [For short-term LCM and microdissection](#for-short-term-lcm-and-microdissection)
- [After several LCMM and before RNAseq](#after-several-lcmm-and-before-rnaseq)
  - [After RNA sequencing](#after-rna-sequencing)
- [Aditional tool: Total Cell Counter](#aditional-tool-total-cell-counter)



## ⚙️ Configuration
> [!IMPORTANT]
> In our lab, we use two computers, one attached to our Zeiss microscope where **Zen** (Zeiss software for LCM) and **Palm** (Zeiss software for microdissection) are installed, and a second one more powerful that we call **cluster**, with multiple CPUs and a GPU using **Linux**  as operating system and **SLURM** for resource management. This entire pipeline is designed for Linux and SLURM, running on **Python 3.10**.

The entire FATESEQNN pipeline has a global configuration file named [GLOW/config_glow.ini](config_glow.ini) where we define default paths and other parameters to adapt FateseqNN pipeline to your lab set-up. 

To  adapt FateSeqNN to your storage oragnisation and define default parameters, you must fill [config_glow.ini](config_glow.ini)
* Open [config_glow.ini](config_glow.ini).
* Fill all the sections to match your computational but also lab set-up.
 
 ![config_glow_annotated](GLOW/doc/images/config_glow_annotated.png){width=600px}

 Other configuration .ini files are generated by our computational pipeline to parametrize both our image analysis pipeline [cell-events-pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) and our fluorescent signal processing script [analyze_trajectories](~/ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py). See more about our algortihms and their configuration in [ScPARK REAdME.md](ScPARK/README.md)


 ## 💾 Database organisation
Our database is organized in three main folders.
1. **01_Raw_data**, organized per year and date of experiment that contains all .czi saved during LCM by Zeiss microscope.
2. 02_Analyzed_data, split into:
    * **Image_Analysis**, organized per year and date of experiment that contains all the output from FateSeqNN pipeline.
    * **Training_PP_NN**, contaning all necessary files to train our Convolutional Neural Network to predict cell phenotype between short-term LCM and microdissection (see corresponding [README](ScPARK/phenotype_prediction/README.md)).
3. **03_RNAseq_data**, organized per cell batch sent for RNA sequencing, usually one batch correspond to one clone of a specific Cell Line with 96 cells (one cell per cap in a 96-well plate).

All files are described in the following document.

![fateseqNN_DATABASE](GLOW/doc/images/FATESEQNNDatabase.png)

## Use of each GUI
> [!IMPORTANT]
> Our Zeiss microscope have been specifically designed to carry both LCM and laser-capture microdissection. LCM images are saved in a .czi file per acquired position containing all the fluorescent and bright/polarized channels for all frames (there are stacked). Each microscope has it own way to save files and our pipeline is adapted to Zeiss´s. We created Python scripts to reformat raw data from Delta Vision, Cytation and Image Xpress for LCM (see [ScPARK/cell-events-piepline/helpers_others_microscopes/README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/tree/main/helpers_others_microscopes?ref_type=heads)) but these microscopes only enable LCM. 

> [!IMPORTANT]
> In our experiments, we mostly use three channels: CFP, YFP and POL and record around 30 positions, each position is photographed every three minutes.

> [!IMPORTANT]
> To carry microdissection after LCM, it is necessary to flip the frame slide (or ring) to catapult each cell in a cap after laser cut.


### edit_global_metadata.py and edit_metadata_per_well.py
---
**Edit_global_metadata.py** should be installed on the computer connected to the microscope. This script allows the scientist to
enter in data while still fresh (especially Time of Treatment and Time of Acquisition) and save it into a metadata.txt that should be saved in the same folder where the "czi" files will be written to in Database/01_Raw_data. **edit_metadata_per_well.py**  should be run on the cluster to save metadata per experimental well such as drug used, cell line and corresponding clone, control well, etc. The output path structure is assumed to be `path/to/Database/02-Analyzed_data/Image_analysis/YEAR`.
#### Use of edit_global_metadata.py and edit_matadata_per_well.py
Run the following command on the microscope computer to launch **edit_global_metadata.py**:
´´´
python GLOW/edit_global_metadata.py
´´´

Go to cluster, open a terminal in FateseqNN folder and run:
´´´
source fateseq_venv/bin/activate
python GLOW/edit_metadata_per_well.py
´´´


After launching **edit_metadata_per_well.py**, click "Open Folder" and choose a folder containing the ".czi" files (Probably in `path/to/Database/01_Raw_data/CurrentYear/{Date}_{LCM/M}_{CellLine}_{Clone}_{Drug}/` if you follow our database organization). Unix will not normally show the files when you're trying
to open a folder, so be sure to click far enough down so that you're within the folder.

![Opening folder on Unix](GLOW/doc/images/open_folder_unix.png)

After selecting the folder, it might take a few seconds for the interface to load. This is because it's reading the .czi files to obtain the metadata. The text entry fields are then enabled. 

![Edit metadata without metadata.txt](GLOW/doc/images/edit_metadata1.png)

If the metadata.txt file exists in that folder
(created by **edit_global_metadata.py** script, or manually) the upper fields will be automatically filled with that information. 

![Edit metadata with metadata.txt](GLOW/doc/images/edit_metadata2.png)

In either case, these can be edited and there is no restriction on the information that can be entered, e.g. Hypothesis can be as long as you like, with any characters.

The user must then fill out all the information per well by double clicking on the row in the table. This will bring up a new window. 

![Edit well metadata window](GLOW/doc/images/edit_metadata_well.png)


The "Control Well" should be the well containing the sample you wish to use for normalizing the treatment signal. If there are additional treatments or doses to add, you can do so via the "Add additional treatment..." button.
For now this will only be stored as metadata in the metadata.xlsx file and not used for plot generation.

![Edit metadata filled out](GLOW/doc/images/edit_metadata3.png)


After all fields are properly filled in, click "Save". If everything is properly filled out, the software will automatically create a new folder under the directory `path_to_analyzed_LCM_folder` defined in [GLOW/config_glow.ini](GLOW/config_glow.ini) with the same name as the CZI folder name. Beneath that directory, the file metadata.xlsx will be created with the metadata. A "Success!" message will show the user where the data is saved.

![Save message with folder](GLOW/doc/images/save_message.png)

#### Input of edit_global_metadata.py and edit_matadata_per_well.py
**edit_global_metadata.py** does not ask for any input, only the saving directory that should have created when your set-up LCM on the Zen software.

**edit_metadata_per_well.py** takes as input the metadata.txt generated by **edit_global_metadata.py** that should be saved in `path/to/Database/01_Raw_data/CurrentYear/{Date}_{LCM/M}_{CellLine}_{Clone}_{Drug}/`.

#### Output of edit_global_metadata.py and edit_matadata_per_well.py
* `metadata.txt`: generated by **edit_global_metadata.py** and saved in `path/to/Database/01_Raw_data/CurrentYear/{Date}_{LCM/M}_{CellLine}_{Clone}_{Drug}/`. Contains in this order:
  * *Date*
  * *Type of Experiment* (LCM or LCMM)	
  * *Scientist Name* that carried out the experiment(These names are defined in section **ScientistNames** of [GLOW/config_glow.ini](GLOW/config_glow.ini) )
  * *Hypothesis* (why did you carry out this experiment)
  * *Time of Treatment* (Time at which you put the drug on cells, automatically set to current time if you click on the corresponding button)
  * Time of Acquisition	(Time of LCM start, should be after Time of Treatment, automatically set to current time if you click on the corresponding button)


![metadata.txt](GLOW/doc/images/metadata_txt_screenshot.png)

* `metadata.xlsx`: generated by **edit_metadata_per_well.py** and saved in `path_to_analyzed_LCM_folder/{Date}_{LCM/M}_{CellLine}_{Clone}_{Drug}/`. Contains a row per acquired position during LCM. Has 21 columns:
  * *Folder*: path to saving folder for raw data.
  * *Filename*: name of corresponding .czi in *Folder*.
  * *Date*: Date of Experiment.
  * *Scientist*: Name of sceintist that carried out the experiment.
  * *Time of Treatment*: Time of drug input.
  * *Time of Acquisition*: Time of LCM start.
  * *Hypothesis*: why the experiment was designed.
  * *Assay*: LCM or LCMM.
  * *Well*: Well in 96-well plate filmed by this position. If it is a frame slide or a ring (usually for LCMM), this value is set to A1.
  *	*Position*: Number of the position.
  *	*Cell Line*: Cell Line in the well.
  * *Clone*: Clone from this cell line. In our database, a clone is named with the initials of the scientist that created the clone and the clone number (ex: If it is the third clone created by Jane Doe, the name of the clone will be JD3).
  *	*Treatment*: Drug used.
  *	*Dose*: Drug Dose
  *	*Unit*: Unit of the drug dose.
  * *Control Well*: Corresponding control well (set also to A1 during LCMM, there is not a control well during LCMM).	
  * *Cell Event Filter*: Cell-events pipeline filter. Choose between death and division for the filter order to detect these cell events. For now, we only tested cytotoxic drugs, therefore if the drug dose is high or close to IC50, we choose death (the chosen event is better detected) while if the drug dose is small, we choose divisiion. See [Cell-events pipeline README]() and [ScPARK README](ScPARK/README.md) for more explaination regarding our image analysis pipeline and configuration parameters.
  * *Treatment2*: Second drug used if any, else left blank (NaN when open with Python).
  * *Dose2*: Second drug dose (if any).
  * *Unit2*: Second drug dose unit (if any).



### launch_cell_events_pipeline.py
---

The [launch_cell_events_pipeline.py](launch_cell_events_pipeline.py) script runs off the previously created `metadata.xlsx` file. You can also manually create it, or edit a
previously created one if, for example, you don't want to run on all the czi files.

Because **launch_cell_events_pipeline** creates another Excel file that's later used to read the json feature files, it's important to set up your folders the way
you want to before you run. For example, if you want to run everything with the Division filter and then with the Death filter, you should first
rename the top folder and then launch the pipeline, rather than launching the pipeline and then renaming the folder.

#### Use of launch_cell_events_pipeline.py
Go to cluster, open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/launch_cell_events_pipeline.py
´´´



#### Input of launch_cell_events_pipeline.py
**launch_cell_events_pipeline.py** will ask the user to select `metadata.xlsx` in `path_to_analyzed_LCM_folder/{Date}_{LCM/M}_{CellLine}_{Clone}_{Drug}/` and fill a second tab to configurate cell-events pipeline (see [ScPARK/README](ScPARK/README.md) for the details of these parameters). These parameters will be saved in a configuration file named `config.ini` similar to this [template](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/config/config.ini?ref_type=heads).

During the run, the script will use `metadata.xlsx` to access the `czi` files.


#### Output of launch_cell_events_pipeline.py
Several files are generated by **launch_cell_events_pipeline.py**, all saved in `path_to_analyzed_LCM_folder/{Date}_{LCM/M}_{CellLine}_{Clone}_{Drug}/`:

* `Config.ini`: Generated by **launch_cell_events_pipeline.py** GUI (copied from ScPARK/cell_events_pipeline/config/config.ini and then modified with the GUI). Contains the parameters of cell-events pipeline (see  LLCM quick start and troubleshooting and cell-events pipeline section). 

* `Metadata_EndFramesXX.xlsx`:  Generated by **launch_cell_events_pipeline.py** GUI. Contains for each position:  Same columns than `metadata.xlsx` +  Result_folder (path to result folder for each position). **XX** indicated here the last frame considered during image analysis (for instance, XX = 17 for a LCMM (51 min of short-term LCM, an image acquired every 3 minutes: 51/3 = 17)).

* `{Date}_LCM_{CellLine_Clone_Drug}_EndFrameXX.pkl`:  **Generated by launch_cell_events_pipeline.py** GUI. Contains for all cells tracked during experiments: FRET trajectory, fate, death time, experimental info (drug, well, position, etc). 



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

#### Connexion of launch_cell_events_pipeline.py with ScPARK scripts
After reading `metadata.xlsx`, **launch_cell_events_pipeline.py** will generate a .sh script per position saevd in `/script` to be run in parallel. Each of these scripts run [ScPARK/cell-events-pipeline/run_pipeline.py](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/run_pipeline.py?ref_type=heads) using the corresponding `czi` and `config.ini`.

When all the scripts are succesfully run, **launch_cell_events_pipeline.py** generates and run `readJsons_slurm_script.sh` also saved in `/script` to combine FRET trajectories from all positions acquired during LCM from each `feature-book.json.bz2` into `{Date}_LCM_{CellLine_Clone_Drug}_EndFrameXX.pkl`. To do so, thsi script uses [ScPARK/post_raw_data_processing/data_aggregation/read_Json.py](ScPARK/post_raw_data_processing/data_aggregation/read_Json.py).

### correct_death_time.py
---
This simple user interface loads the data frame stored in `{Date}_LCM_{CellLine_Clone_Drug}_EndFrameXX.pkl` and allows the user to modify the death time of the cell.

> [!IMPORTANT]
> A death time of `inf` indicates no death; a death time of `nan` indicates an invalid cell that we no longer want to use. Otherwise the death time
is given as the **frame number where death occured**. If this number is negative, this indicates that death was determined due to losing the cell track
(and there are no features computed beyond that frame).

You may save frequently and reload; the software always saves to whatever file was opened + "_corrected.pkl". Once you are done with all the
corrections, be sure to delete intermediary files and rename the final version so that there's only one "_corrected" in the name.

#### Use of correct_death_time.py
Go to cluster, open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/correct_death_time.py
´´´
#### Input of correct_death_time.py
#### Output of correct_death_time.py



###  generate_LCM_interactive_report.py
---
#### Use of generate_LCM_interactive_report.py
Go to cluster, open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/generate_LCM_interactive_report.py
´´´
#### Input of generate_LCM_interactive_report.py
#### Output of generate_LCM_interactive_report.py

#### Understand a long-term LCM report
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
#### Connexion of generate_LCM_interactive_report.py with ScPARK scripts


### generate_LCM2uDIS_outputs.py
---
#### Use of generate_LCM2uDIS_outputs.py
Go to cluster, open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/generate_LCM2uDIS_outputs.py
´´´
#### Input of generate_LCM2uDIS_outputs.py
#### Output of generate_LCM2uDIS_outputs.py
#### Understanding a microdissection_plot html report
Between Short-Term LCM and microdissection, FateseqNN calculates each position new coordinates after flipping the frame slide and generates a `{date_TimeOfTreatment}_Palm_output.txt` to save and load these coordinates into Palm software to carry out microdissection. FateseqNN also predicts cell future drug response using our CNN or the non-overlapping method and generate a report called `{Date_TimeOfTreatment}_microdissection_plot.html`

This report contains three type of tabs: 

    * Experiment info extracted from metadata.xlsx. 

    * Date-LCMM-Cell Line with each position in the frame slide before and after flip, FRET trajectories (red for predicted S, blue for predicted T, grey unpredicted) with and without unpredicted cells and barplots for each predictive method (3 for non-overlapping: k, slope max, slope mean four last frames and 1 for NN) .

    * Position tabs: one for each position containing predicted cells with the polarized channel last frame before and after flip with the original cell id of each cell colored according to its predicted phenotype, Segmentation mask last frame with the same labeling than the polarized channel, the FRET trajectories of the cells in this position. 

**Note:** Short-term LCM and microdissection are often carried out using a membrane ring instead of a FrameSlide. You can parametrize our software to choose the container of your choice.

#### Connexion of generate_LCM2uDIS_outputs.py with ScPARK scripts


### generate_LCMM_report.py
---
#### Use of generate_LCMM_report.py
Go to cluster, open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/generate_LCMM_report.py
´´´
#### Input of generate_LCMM_report.py
#### Output of generate_LCMM_report.py
#### Understanding a LCMM report
#### Connexion of generate_LCMM_report.py with ScPARK scripts




### identify_best_phenotyping_time_and_feature.py
---
#### Use of identify_best_phenotyping_time_and_feature.py

1. Open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/identify_best_phenotyping_time_and_feature.py
´´´

This is the first tab you´ll see:

![image_gui_id_best](GLOW/doc/images/glow_id_best_first_tab.png)

2. Choose or create the saving folder for the report.

![image_gui_id_repo](GLOW/doc/images/glow_id_best_create_repo.png).

Once create, you will see the following message appear along with and excel sheet:

![image_gui_id_repo_create](GLOW/doc/images/glow_id_best_msg_repo_created.png).

3. Fill the excel sheet with LCMs dates you want to compare. The algorithm will find the corrected pkl for each corresponding folder. `Date` column is the date the LCMM experiment you want to compare has been carried out, `Well` allows to define which well in this experiment to consider, `Rename` column is optional but is useful to define a shorter name to refer to this experiment in the report, if left empty the experiment will be named like the corresponding folder in `02_Analyzed_data` but this name can be quite long, `Specific Pickle` column is useful if you do not want to use the pickle with the highest number of "_corrected" (coded by default) but another one. Examples are written by default in the excel, delete them and replace them with your own experiment dates. **Don´t forget to save your excel file before clicking ok in the first tab!**

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_fill_excel.png)

4. Choose the cutoff times you want to compare.

![image_gui_id_best_excel](GLOW/doc/images/glow_best-id_cutoff.png)

5. Select the selection features you want to compare.

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_fourth_tab.png)

6. Launch the analysis. You will see the following message appear:

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_succes.png)

7. The report is saved in the saving folder defined in step 2.


#### Input of identify_best_phenotyping_time_and_feature.py
#### Output of identify_best_phenotyping_time_and_feature.py

#### Understanding a phenotype prediction time and feature comparative html report
#### Connexion of identify_best_phenotyping_time_and_feature.py with ScPARK scripts



### prepare_cell_info_before_sequencing.py
___
#### Use of prepare_cell_info_before_sequencing.py
Go to cluster, open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/prepare_cell_info_before_sequencing.py
´´´
#### Input of prepare_cell_info_before_sequencing.py
#### Output of prepare_cell_info_before_sequencing.py
#### Connexion of prepare_cell_info_before_sequencing.pyy with ScPARK scripts

### launch_read_jsons.py
---
#### Use of launch_read_jsons.py
Go to cluster, open a terminal **in FateseqNN folder** and run:
´´´
source fateseq_venv/bin/activate
python GLOW/launch_read_jsons.py
´´´
#### Input of launch_read_jsons.py
#### Output of launch_read_jsons.py
#### Connexion of launch_read_jsons.py with ScPARK scripts


## Use GLOW during FateSeq
As a reminder, FateSeq is an experimental platform to generate a same-cell multi-omic database.

![FateseqNN_GA](GLOW/doc/images/FateseqNN_GA.png)

### For long-term LCM
The goal of a long-term LCM (Step 1 and 2) is to select which cell clone will be used and their best corresponding experimental conditions. 

This validation will indicate if these cell lines are good candidates for Fate-seq NN analysis, and it relies on long term LCM to: (1) Check the C8 activity of the selected clone, (2) Check the existence of a biological threshold by computing the C8 activation rate, (3) Check if the maximum of C8 activation rate is a good predictor of the cell phenotype between 1 and 3 hours. The biological threshold allows, in long term LCM, to separate sensitive and tolerant cells depending on their C8 activation rate. 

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

In graphic summary:
![glowforlcm](GLOW/doc/images/GLOWforLCM.png)


### To identify phenotyping window, train our phenotype prediction mathods and select the prediction method you want to use
After several LCMs you are ready to identify the best phenotyping time and feature to predict the future drug response of single-cells treated with TRAIL (Step 3). The best time is the soonest as possible (to avoid TRAIL impacting the naive cell state before sequencing) but also a time when several sensitive cells and tolerant cells can be identified by the non-overlapping method presented in our first study.

Indeed, to select cells for isolation by laser-capture microdissection, we use the non-overlapping method presented in *Meyer et al, Cell Systems (2020)*: a cell ranking is performed on the mean value of CFP/YFP derivative calculated on the last four time points of the trajectory (called slope_mean_four_last_frames in the code) to select higher and lower responders corresponding the predicted sensitive and the predicted tolerant cells respectively. We have also implemented an additional method based on a deep-learning model (NN). The two methods require "training" using lots of long-term LCM to parametrize the models, it is why we need to carry out several long-term LCM experiments first. 

#### Non-overlapping method, Meyer et al., Cell Systems (2020)
As we explained above, sensitive cells to TRAIL tend to have a higher CFP/YFP slope than their tolerant cousins. Therefore to predict in advance single-cell response to TRAIL without continuing the LCM experiment after one hour we use the non-overlapping method (after two hours, TRAIL impacts the naive molecular state of cells, preventing us to access the naive cell state): We rank cells according to their slope value (obtained by computing the mean derivative value of the CFP/YFP ratio for the last four time points/frames recoded during short-term LCM), cells with highest slope values are predicted sensitive while cells with lowest values are predicted tolerant. The experimentalist can decide how many top cells can be selected as sensitive for isolation  and how many bottom cells as tolerant (see [Understanding Configuration files](#understanding-configurations-files)).  The second important parameter here is the cutoff time that defines how long must be the short-term LCM before making the phenotype prediction and cell selection for the microdissection. As said before, this cutoff time must be lower than two hours to avoid drug impact of cell naive state but must be large enough to enable an accurate prediction of the future cell phenotype using the  non-overlapping method for at least four sensitive and four tolerant cells. 

To identify this cutoff time and the number of sensitive and tolerant cells that are accurately predicted by our method, you can use **identify_best_phenotyping_time_and_feature.py** to compare for several LCMs different cutoff times and selection features (k, slope_max (max of CFP/YFP derivative) or slope_mean_four_last_frames).

#### Training Phenotyping Prediction CNN (PP NN)
You can also decide to use a more brut force approach to predict the future cell phenotype between LCM and microdissection. Whether because there is no known biological threshold such as the CFP/YFP threshold for Caspase 8 activity we based our non-overlapping method presented above on, or whether you want to predict more cells, we also implemented a Convolutional Neural Network to predict cell pehenotype after short-term LCM. Similarly to the non-overlapping method, the user can choose how many cells are predicted sensitive or tolerant.

To train our neural network for a new cell line or a new phenotyping time, please refers to [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md).


To compare the CNN accuracy with the non-overlapping method, at the end of the CNN training, the user can generate a comparative report between the four models (with CNN, with non-overlapping method using k, slope_max and slope_mean_four_last_frames) tested on data from a specific LCM experiment that was not included in the training dataset.

**Important**: As a CNN classify each cell as tolerant or sensitive (we did not implemented a Ambiguous/Unpredicted third class), the method is different from the non-overlapping method. Sensitive cells selected for isolation with this method are cells that have been classified sensitive by the CNN with the highest confidence score (confidence_NN feature), same for cells predicted tolerant. Therefore, cells selected for microdissection as sensitive get the highest confidence score, cells selected as tolerant get confidence_NN close to 0 and Ambiguous/Unpredicted cells have confidence_NN=-1 while sensitive cells selected by the non-overlapping method have the highest values of the feature, selected tolerant cells have the lowest and all cells in between are classified as Ambiguous/Unpredicted. 

Here is the kind of report you can expect. Each column is a selection method, top row represent the corresponding feature value while bottow row represent CFP/YFP cell trajectories according to the predicted phenotype: blue tolerant cells succesfully predicted tolerant (or true tolerant), red for true sensitive, purple for false tolerant (true sensitive cells predicted tolerant) and yellow for false sensitive, grey indicates ambiguous/non predicted cells.

![id_best_p_time](GLOW/doc/images/id_best_phenotyping_time_report.png)

The complete example report is available [here](doc\file_examples\training_phenotype_prediction_NN\predictions_Training_PP_NN_fold_13_17.html).
 


You can also decide to retrain the U-Net of cell-events pipeline. To do so, please refers to the corresponding [README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/training_segmentation_model/README.md?ref_type=heads).

### For short-term LCM and microdissection
A Short-term LCM (Step 4) and microdissection (Step 5) starts as Long-term LCM but is shorter: 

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

![glowforlcmm](GLOW/doc/images/GLOWforLCMM.png)

## After several LCMM and before RNAseq

Once you microdissected enough cells for a specific cell line/ clone, generate a .xlsx to prepare order sheet to send cell sample to sequencing and analyze RNAseq data once sequenced using **prepare_cell_info_before_sequencing.py**. 


Then fill `/path/to/database/10_scRNAseq/CellLine/Clone/Date_NGS_Order-Sheet.xlsx`, an excel sheet sent by GIGA-Genomics Core Facility, our RNA-seq platform that must contain for each each cell its Sample Name (Unique ID in `Date_TimeOfTreatment_microdissection_cell_selection.xlsx`), the type of sample and its WELL ID OF 96w-PLATE. 


### After RNA sequencing
Once the cells have been sequenced (Step 6), we receive the sequencing data. This step is required to analyze the single-cell RNA-seq data to identify genes corresponding to drug-tolerance and drug-sensitivity states in isogenic cancer cells (Step 7). To do so, we will match the profile of our naive isogenic single-cells with their predicted drug response after treatment by death ligands during ST-LCMM. 


Not implemented yet.

### Aditional tool: Total Cell Counter