# GLOW: Graphical User Interface for Live-cell Observation Workflow
GLOW represents half of fateseqNN and contains all the scripts for our graphical user interfaces (GUIs). These GUIs are a user-friendly way to use [ScPARK](ScPARK/README.md), our set of Python scripts to generate interactive reports for LCM and LCMM experiments. The output generated with these GUIs follow the [organisation of our database](#database-organisation).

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

**Table of Content**



## Configuration
The entire FATESEQNN pipeline has a global configuration file named [GLOW/config_glow.ini](config_glow.ini) where we define default paths and other parameters to adapt FateseqNN pipeline to your lab set-up. 

To  adapt FateSeqNN to your storage oragnisation and define default parameters, you must fill [config_glow.ini](config_glow.ini)
* Open [config_glow.ini](config_glow.ini).
* Fill all the sections to match your computational but also lab set-up.
 
 ![config_glow_annotated](GLOW/doc/annotated_config_files/config_glow_annotated.png){width=600px}

 Other configuration .ini files are generated by our computational pipeline to parametrize both our image analysis pipeline [cell-events-pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) and our fluorescent signal processing script [analyze_trajectories](~/ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py). See more about our algortihms and their configuration in [ScPARK REAdME.md](ScPARK/README.md)


 ## Database organisation
Our database is organized in three main folders.
1. **01_Raw_data**, organized per year and date of experiment that contains all .czi saved during LCM by Zeiss microscope.
2. 02_Analyzed_data, split into:
    * **Image_Analysis**, organized per year and date of experiment that contains all the output from FateSeqNN pipeline.
    * **Training_PP_NN**, contaning all necessary files to train our Convolutional Neural Network to predict cell phenotype between short-term LCM and microdissection (see corresponding [README](ScPARK/phenotype_prediction/README.md)).
3. **03_RNAseq_data**, organized per cell batch sent for RNA sequencing, usually one batch correspond to one clone of a specific Cell Line with 96 cells (one cell per cap in a 96-well plate).

All files are described in the following document.

![fateseqNN_DATABASE](GLOW/doc/images/FATESEQNNDatabase.png)

## Usa of each GUI
### edit_global_metadata.py and edit_metadata_per_well.py
---

#### Use of edit_global_metadata.py and edit_matadata_per_well.py
The  edit global metadata script is installed on the computer connected to the microscope and allows the scientist to
enter in data while still fresh (especially Time of Treatment and Time of Acquisition). A file "metadata.txt" is
saved; this should be saved in the same folder where the "czi" files will be written to in Database/01_Raw_data. After acquisition, the metadata.txt file should be copied over along with the czi files (split by scene).

The script "edit_metadata_per_well" should be run on the cluster. The output path structure is assumed to be /Database/02-Analyzed_data/Image_analysis/2024.

After launching "edit_metadata_per_well", click "Open Folder" and choose a folder containing the ".czi" files (Probably in Database/01_Raw_data if you follow our database organization). Unix will not normally show the files when you're trying
to open a folder, so be sure to click far enough down so that you're within the folder. ![Opening folder on Unix](GLOW/doc/images/open_folder_unix.png)

After selecting the folder, it might take a few seconds for the interface to load. This is because it's reading the .czi
files to obtain the metadata. The text entry fields are then enabled. ![Edit metadata without metadata.txt](GLOW/doc/images/edit_metadata1.png)

If the metadata.txt file exists in that folder
(created by the above global metadata script, or manually) the upper fields will be automatically filled with that
information.  ![Edit metadata with metadata.txt](GLOW/doc/images/edit_metadata2.png) In either case, these can be edited and there's no
restriction on the information that can be entered, e.g. Hypothesis can be as long as you like, with any characters.

The user must then fill out all the information per well by double clicking on the row in the table. This will bring up
a new window. ![Edit well metadata window](GLOW/doc/images/edit_metadata_well.png)


The "Control Well" should be the well containing the sample you wish to use for normalizing the treatment signal. If there are additional treatments or doses to add, you can do so via the "Add additional treatment..." button.
For now this will only be stored as metadata in the metadata.xlsx file and not used for plot generation.
![Edit metadata filled out](GLOW/doc/images/edit_metadata3.png)


After all fields are properly filled in, click "Save". If everything is properly filled out, the software will automatically
create a new folder under the directory $Database/02_Analysed_data/Image_analysis/ with the same name as the CZI folder name. Beneath that directory, the file
metadata.xlsx will be created with the metadata. A "Success!" message will show the user where the data is saved.
![Save message with folder](GLOW/doc/images/save_message.png)





#### Input of edit_global_metadata.py
#### Output of edit_global_metadata.py and edit_matadata_per_well.py



### launch_cell_events_pipeline.py
---

The [launch_cell_events_pipeline.py](launch_cell_events_pipeline.py) script runs off the previously created metadata.xlsx file. You can also manually create it, or edit a
previously created one if, for example, you don't want to run on all the czi files.

Because `launch_cell_events_pipeline` creates another Excel file that's later used to read the json feature files, it's important to set up your folders the way
you want to before you run. For example, if you want to run everything with the Division filter and then with the Death filter, you should first
rename the top folder and then launch the pipeline, rather than launching the pipeline and then renaming the folder.

#### Input of launch_cell_events_pipeline.py
#### Output of launch_cell_events_pipeline.py
#### Connexion of launch_cell_events_pipeline.py with ScPARK scripts



### correct_death_time.py
---
This simple user interface loads the data frame stored in a pickle (pkl) file and allows the user to modify the death time of the cell.

A death time of `inf` indicates no death; a death time of `nan` indicates an invalid cell that we no longer want to use. Otherwise the death time
is given as the frame number where death occured. If this number is negative, this indicates that death was determined due to losing the cell track
(and there are no features computed beyond that frame).

You may save frequently and reload; the software always saves to whatever file was opened + "_corrected.pkl". Once you are done with all the
corrections, be sure to delete intermediary files and rename the final version so that there's only one "_corrected" in the name.

#### Use of correct_death_time.py
#### Input of correct_death_time.py
#### Output of correct_death_time.py



###  generate_LCM_interactive_report.py
---
#### Use of generate_LCM_interactive_report.py
#### Input of generate_LCM_interactive_report.py
#### Output of generate_LCM_interactive_report.py
#### Connexion of generate_LCM_interactive_report.py with ScPARK scripts


### generate_LCM2uDIS_outputs.py
---
#### Use of generate_LCM2uDIS_outputs.py
#### Input of generate_LCM2uDIS_outputs.py
#### Output of generate_LCM2uDIS_outputs.py
#### Connexion of generate_LCM2uDIS_outputs.py with ScPARK scripts


### generate_LCMM_report.py
---
#### Use of generate_LCMM_report.py
#### Input of generate_LCMM_report.py
#### Output of generate_LCMM_report.py
#### Connexion of generate_LCMM_report.py with ScPARK scripts


### launch_read_jsons.py
---
#### Use of launch_cell_events_pipeline.py
#### Input of launch_cell_events_pipeline.py
#### Output of launch_cell_events_pipeline.py
#### Connexion of launch_cell_events_pipeline.py with ScPARK scripts



### identify_best_phenotyping_time_and_feature.py
---
#### Use of identify_best_phenotyping_time_and_feature.py
#### Input of identify_best_phenotyping_time_and_feature.py
#### Output of identify_best_phenotyping_time_and_feature.py
#### Connexion of identify_best_phenotyping_time_and_feature.py



### prepare_cell_info_before_sequencing.py
___
#### Use of prepare_cell_info_before_sequencing.py
#### Input of prepare_cell_info_before_sequencing.py
#### Output of prepare_cell_info_before_sequencing.py
#### Connexion of prepare_cell_info_before_sequencing.pyy with ScPARK scripts


## Use GLOW during FateSeq
### For long-term LCM


### To identify phenotyping window, train our phenotype prediction mathods and select the prediction method you want to use

### For short-term LCM and microdissection


### After RNA sequencing
Not implemented yet.