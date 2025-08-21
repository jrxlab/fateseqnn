# GLOW: Graphical User Interface for Live-cell Observation Workflow
GLOW represents half of fateseqNN and contains all the scripts for our graphical user interfaces (GUIs). These GUIs are a user-friendly way to use [ScPARK](ScPARK/README.md), our set of Python scripts to generate interactive reports for LCM and LCMM experiments. The output generated with these GUIs follow the [organisation of our database](#database-organisation).

## Description
This repository contains the GUI scripts for entering metadata and running the pipeline for both long-term Live-Cell Microscopy (LCM) experiments and Live-cell Microscopy and Microdissection (LCMM) set-ups along with a config file to set-up important paths to run our pipeline. 
- [edit_global_metadata.py](edit_global_metadata.py) is used during all experiments. This script is installed on the computer connected to the microscope and allows the scientist to
enter in data while still fresh (especially Time of Treatment and Time of Acquisition)
- [edit_metadata_per_well.py](edit_metadata_per_well.py) is used during all experiments. This script is installed on the cluster and obtains all the necessary metadata information from the user, including reading the text file created by Edit_global_Metadata if it's there, then saves it to an Excel file
- [launch_cell_events_pipeline.py](launch_cell_events_pipeline.py) is used during all experiments. This script is installed on the cluster and reads the Excel file created by edit_metadata_per_well.py to launch SLURM jobs on the cluster, running the Cell Events Pipeline for each sequence. Users can also optionally edit the configuration file in a separate tab.
- [correct_death_time.py](correct_death_time.py) is used during all experiments. This script reads in the pkl file with cells FRET trajectories and death/division time and enables users to edit the death time and save to a new corrected pkl file.  
- [generate_LCM_interactive_plot.py](generate_LCM_interactive_report.py) is only used during Long-term LCM. This script allows
users to select options both for the signal processing of the FRET ratios and colors in the plots to generate an interactive HTML report summarizing an LCM experiments containing experiment set-up informations, cell trajectories, metrics quantifying cell apoptosis (number of sensitive and tolerant cells, time of death distribution, Caspase 8 activity).
- [generate_LCM2uDIS_output.py](generate_LCM2uDIS_output.py) is only used during LCMM mode. This script use cell-events-pipeline outputs to predict single-cell future drug response (predicted phenotype), generate a html report with those predictions and corresponding cell positions. It also prepare an xlsx file to fill post microdissection with selected and microdissected cells and a .txt to upload in PALM software (Zeiss microdissection software), containing for each position recorded during LCM their matching coordinates post-flip (between LCM and microdissection, the frame slide or membrane ring where cells are plated is flipped to allow microdissection).
- [generate_LCMM_report.py](generate_LCMM_report.py) is only used during LCMM mode. This script generates a final pdf report after LCMM with all cells predicted between LCM and microdissection, if they are been microdissected or not.
- [prepare_cell_info_before_sequencing.py](prepare_cell_info_before_sequencing.py) is only used during LCMM mode. When the 96-well plate with all microdissected cells is full, this script generates a xlsx file with each cell unique ID, their corresponding well and information such as their FRET trajectory and predicted phenotype.
- The [identify_best_phenotyping_time_and_feature.py](identify_best_phenotyping_time_and_feature.py) script is used to compare different Long-term LCMs to identify for each cell line, good experiment set-up (coating, phenotyping time, phenotyping features).
- The [launch_read_jsons.py](launch_read_jsons.py) script is used to generate the pkl combining all cell trajectories from each position with their death time and metadata for one experiment. By default, it combines FRET (CFP/YFP) trajectories but you can choose any available feature by adding them first in config_glow.ini and then selected then in the GUI.

In the following document, you will find how to configurate all these GUI, how to [use each GUI][#usage-of-gui] alone, what their input/outputs are, how they are connected to ScPARK scripts and how they are [used in combination during LCM and LCMM](#lcm-and-lcmm-modes).


## Database organisation




## LCM and LCMM Modes
We describe here all the steps to carry out a long-term live-cell microscopy experiment, when to use GLOW and the input and output you will generate.
### LCM
![glowforlcm](doc/images/GLOWforLCM.png)

### LCMM
![glowforlcmm](doc/images/GLOWforLCMM.png)


## Configuration
The entire FATESEQNN pipeline has a global configuration file named [config_glow.ini](config_glow.ini) where we define default paths and other parameters to adapt the piepline to your lab set-up. But both our image analysis pipeline [cell-events-pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) and our fluorescent signal processing script [analyze_trajectories](~/ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py) use specific configurations files, too where all the parameters of each pipeline are saved. Here we present the three configurations files and each of their sections.

### Global configuration
To  adapt FateSeqNN to your storage oragnisation and define default parameters, you must fill [config_glow.ini](config_glow.ini)
* Open [config_glow.ini](config_glow.ini).
* Fill all the sections to match your computational but also lab set-up.
 
 ![config_glow_annotated](doc/annotated_config_files/config_glow_annotated.png){width=600px}

### Configuration of cell-events-pipeline

### Configuration of fluorescent signal processing during report generation


## Usage of GUI
### Usage - edit metadata
The  edit global metadata script is installed on the computer connected to the microscope and allows the scientist to
enter in data while still fresh (especially Time of Treatment and Time of Acquisition). A file "metadata.txt" is
saved; this should be saved in the same folder where the "czi" files will be written to in Database/01_Raw_data. After acquisition, the metadata.txt file should be copied over along with the czi files (split by scene).

The script "edit_metadata_per_well" should be run on the cluster. The output path structure is assumed to be /Database/02-Analyzed_data/Image_analysis/2024.

After launching "edit_metadata_per_well", click "Open Folder" and choose a folder containing the ".czi" files (Probably in Database/01_Raw_data if you follow our database organization). Unix will not normally show the files when you're trying
to open a folder, so be sure to click far enough down so that you're within the folder. ![Opening folder on Unix](doc/images/open_folder_unix.png)

After selecting the folder, it might take a few seconds for the interface to load. This is because it's reading the .czi
files to obtain the metadata. The text entry fields are then enabled. ![Edit metadata without metadata.txt](doc/images/edit_metadata1.png)

If the metadata.txt file exists in that folder
(created by the above global metadata script, or manually) the upper fields will be automatically filled with that
information.  ![Edit metadata with metadata.txt](doc/images/edit_metadata2.png) In either case, these can be edited and there's no
restriction on the information that can be entered, e.g. Hypothesis can be as long as you like, with any characters.

The user must then fill out all the information per well by double clicking on the row in the table. This will bring up
a new window. ![Edit well metadata window](doc/images/edit_metadata_well.png)


The "Control Well" should be the well containing the sample you wish to use for normalizing the treatment signal. If there are additional treatments or doses to add, you can do so via the "Add additional treatment..." button.
For now this will only be stored as metadata in the metadata.xlsx file and not used for plot generation.
![Edit metadata filled out](doc/images/edit_metadata3.png)


After all fields are properly filled in, click "Save". If everything is properly filled out, the software will automatically
create a new folder under the directory $Database/02_Analysed_data/Image_analysis/ with the same name as the CZI folder name. Beneath that directory, the file
metadata.xlsx will be created with the metadata. A "Success!" message will show the user where the data is saved.
![Save message with folder](doc/images/save_message.png)

**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**


### Usage - launch cell events pipeline
The [launch_cell_events_pipeline.py](launch_cell_events_pipeline.py) script runs off the previously created metadata.xlsx file. You can also manually create it, or edit a
previously created one if, for example, you don't want to run on all the czi files.

Because `launch_cell_events_pipeline` creates another Excel file that's later used to read the json feature files, it's important to set up your folders the way
you want to before you run. For example, if you want to run everything with the Division filter and then with the Death filter, you should first
rename the top folder and then launch the pipeline, rather than launching the pipeline and then renaming the folder.

**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**


### Usage - correct death time
This simple user interface loads the data frame stored in a pickle (pkl) file and allows the user to modify the death time of the cell.

A death time of `inf` indicates no death; a death time of `nan` indicates an invalid cell that we no longer want to use. Otherwise the death time
is given as the frame number where death occured. If this number is negative, this indicates that death was determined due to losing the cell track
(and there are no features computed beyond that frame).

You may save frequently and reload; the software always saves to whatever file was opened + "_corrected.pkl". Once you are done with all the
corrections, be sure to delete intermediary files and rename the final version so that there's only one "_corrected" in the name.

**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**


### Usage - generate LCM interactive report
**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**

### Usage - generate LCM2uDIS outputs
**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**

### Usage - generate LCMM report
**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**

### Usage - launch read jsons
**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**

### Usage - identify best phenotyping time and feature
**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**

### Usage - prepare cell info before sequencing
**Inputs:**
**Outputs:**
**Connexion with ScPARK scripts:**


