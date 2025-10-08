# GLOW: Graphical User Interface for Live-cell Observation Workflow
GLOW represents half of fateseqNN and contains all the scripts for our graphical user interfaces (GUIs). These GUIs are a user-friendly way to use [ScPARK](ScPARK/README.md), our set of Python scripts to generate interactive reports for LCM and LCMM experiments. 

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

In the following document, you will find how to configurate all these GUI, how to [use each GUI](#use-of-each-gui) alone, what their input/outputs are how they are connected to ScPARK scripts.


## ⚙️ Configuration
> [!IMPORTANT]
> In our lab, we use two computers, one attached to our Zeiss microscope where **Zen** (Zeiss software for LCM) and **Palm** (Zeiss software for microdissection) are installed, and a second one more powerful that we call **cluster**, with multiple CPUs and a GPU using **Linux**  as operating system and **SLURM** for resource management. This entire pipeline is designed for Linux and SLURM, running on **Python 3.10**.



The entire FATESEQNN pipeline has a global configuration file named [GLOW/config_glow.ini](config_glow.ini) where we define default paths and other parameters to adapt FateseqNN pipeline to your lab set-up. 

To  adapt FateSeqNN to your storage oragnisation and define default parameters, you must fill [config_glow.ini](config_glow.ini)
* Open [config_glow.ini](config_glow.ini).
* Fill all the sections to match your computational but also lab set-up.
 
 ![config_glow_annotated](GLOW/doc/images/config_glow_annotated.png){width=600px}


> [!IMPORTANT]
> These scripts allow the creation of a database  with a specific architecture, organized in three main folders:
1. **01_Raw_data**, organized per year and date of experiment that contains all .czi saved during LCM by Zeiss microscope (path defined by `default_raw_data_folder` in [GLOW/config_glow.ini](GLOW/config_glow.ini)).
2. 02_Analyzed_data, split into:
    * **Image_Analysis**, organized per year and date of experiment that contains all the output from FateSeqNN pipeline (path defined by `default_saving_folder` in [GLOW/config_glow.ini](GLOW/config_glow.ini)).
    * **Training_PP_NN** (path defined by `path_to_training_PP_folder` in [GLOW/config_glow.ini](GLOW/config_glow.ini)), contaning all necessary files to train our Convolutional Neural Network to predict cell phenotype between short-term LCM and microdissection (see corresponding [README](ScPARK/phenotype_prediction/README.md)).
3. **03_RNAseq_data**, organized per cell batch sent for RNA sequencing, usually one batch correspond to one clone of a specific Cell Line with 96 cells (one cell per cap in a 96-well plate), path defined by `path_to_rna_seq_data` in [GLOW/config_glow.ini](GLOW/config_glow.ini).

> [!IMPORTANT]
> All files generated by our pipeline are usually saved in  **Image_Analysis** and described in the following document. Four exceptions to this rule:
*  `metadata.txt` is always generated in **01_Raw_data** by **edit_global_metadata.py** with the `czi`. 
* **identify_best_phenotyping_time_and_feature.py** ask the user to create or use and existing folder that could be anywhere.
* The folder containing all the training datasets for the training and testing of our CNN for phenotype prediction should be **Training_PP_NN**.
* **prepare-cell_info_before_sequencing.py** ask the user to create or use and existing folder that could be anywhere. We recommend to create a folder per Cell Line clone in **03_RNAseq_data** where you will also save RNAseq data after profiling.

> [!IMPORTANT]
> By default `{Date}` refers to the date of the analyzed LCM experiment, `{Time}` to its "Time of Acquisition" (starting time of LCM) and `{XX}`to the last frame used during image analysis.

 Other configuration .ini files are generated by our computational pipeline to parametrize both our image analysis pipeline [cell-events-pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) and our fluorescent signal processing script [analyze_trajectories](~/ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py). See more about our algortihms and their configuration in [ScPARK REAdME.md](ScPARK/README.md)


## Use of each GUI
> [!IMPORTANT]
> Our Zeiss microscope have been specifically designed to carry both LCM and laser-capture microdissection. LCM images are saved in a .czi file per acquired position containing all the fluorescent and bright/polarized channels for all frames (there are stacked). Each microscope has it own way to save files and our pipeline is adapted to Zeiss´s. We created Python scripts to reformat raw data from Delta Vision, Cytation and Image Xpress for LCM (see [ScPARK/cell-events-piepline/helpers_others_microscopes/README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/tree/main/helpers_others_microscopes?ref_type=heads)) but these microscopes only enable LCM. 

> [!IMPORTANT]
> In our experiments, we mostly use three channels: CFP, YFP and POL and record around 30 positions, each position is photographed every three minutes.

> [!IMPORTANT]
> To carry microdissection after LCM, it is necessary to flip the frame slide (or ring) to catapult each cell in a cap after laser cut.

> [!IMPORTANT]
> Most of these script **read automatically** files according to their name and **overwrite** the existing ones. It is key to define properly all the folder paths in [GLOW/config_glow.ini](GLOW/config_glow.ini) and be careful to RENAME your files before re-running a GUI script. Only the existence of `config_{xx}.ini` in an analyzed folder will raise a warning. 




### edit_global_metadata.py and edit_metadata_per_well.py
---

**edit_global_metadata**  and **edit_metadata_per_well.py** have been programmed to record essential experimental details. This editable section allows the user to document the treatment time, experiment start time, the experimenter's name, and the objective of the experiment and saving it in a metadata.txt file in the same folder than the .czi raw data. Maintaining accurate metadata is critical for proper data interpretation and traceability across experiments.  

**Edit_global_metadata.py** should be installed on the computer connected to the microscope. This script allows the scientist to
enter in data while still fresh (especially Time of Treatment and Time of Acquisition) and save it into a metadata.txt that should be saved in the same folder where the "czi" files will be written to in Database/01_Raw_data. **edit_metadata_per_well.py**  should be run on the cluster to save metadata per experimental well such as drug used, cell line and corresponding clone, control well, etc. The output path structure is assumed to be `path/to/Database/02-Analyzed_data/Image_analysis/YEAR`.

#### Use of edit_global_metadata.py 

1. Run the following command on the microscope computer to launch **edit_global_metadata.py**:
```sh
source fateseq_venv/bin/activate
python GLOW/edit_global_metadata.py
```

2. Fill all the sections. Scientist names are pre-defined in GLOW/config_glow.ini.  

 ![glow_edit_metadata_global](GLOW/doc/images/edit_metadata_global.png){width=400px}

For Time of Treatment and Time of Acquisition, click on ‘Now’ to set the value to current time. Click on “Save” once all metadata are defined and select the folder you have created to save the .czi. If it is successful, the following message appears. Click on “ok” to close the GUI. A file metadata.txt will appear in the folder with the czi. 

 ![glow_edit_metadata_global_success](GLOW/doc/images/success_edit_global_metadata.png){width=400px}

**Note:** Time of Acquisition must be after Time of Treatment as the image acquisition should start after treating the cells, if it is not the case, this error message will appear. Click on “ok”, modify Time of Acquisition and save your metadata. 

![glow_edit_metadata_global_error](GLOW/doc/images/error_edit_global_metadata.png){width=400px}

**Note:** You can save your metadata at any time, but we recommend using it right after the start of the LCM to record Time of Treatment and Time of Acquisition right away. 

#### Use of edit_matadata_per_well.py

1. Go to cluster, open a terminal in FateseqNN folder and run:
```sh
source fateseq_venv/bin/activate
python GLOW/edit_metadata_per_well.py
```


2. After launching **edit_metadata_per_well.py**, click "Open Folder" and choose a folder containing the ".czi" files (Probably in `path/to/Database/01_Raw_data/CurrentYear/{Date}_{LCM/M}_{CellLine}_{Clone}_{Drug}/` if you follow our database organization). Unix will not normally show the files when you're trying
to open a folder, so be sure to click far enough down so that you're within the folder.

![Opening folder on Unix](GLOW/doc/images/open_folder_unix.png){width=400px}

After selecting the folder, it might take a few seconds for the interface to load. This is because it's reading the .czi files to obtain the metadata. The text entry fields are then enabled. 

![Edit metadata without metadata.txt](GLOW/doc/images/edit_metadata1.png){width=400px}

If the metadata.txt file exists in that folder
(created by **edit_global_metadata.py** script, or manually) the upper fields will be automatically filled with that information. 

![Edit metadata with metadata.txt](GLOW/doc/images/edit_metadata2.png){width=400px}

In either case, these can be edited and there is no restriction on the information that can be entered, e.g. Hypothesis can be as long as you like, with any characters.

3. Fill out all the information per well by double clicking on the row in the table. This will bring up a new window. 

![Edit well metadata window](GLOW/doc/images/edit_metadata_well.png){width=400px}


The "Control Well" should be the well containing the sample you wish to use for normalizing the treatment signal. If there are additional treatments or doses to add, you can do so via the "Add additional treatment..." button.
For now this will only be stored as metadata in the metadata.xlsx file and not used for plot generation.

![Edit metadata filled out](GLOW/doc/images/edit_metadata3.png){width=400px}


4. After all fields are properly filled in, click "Save". If everything is properly filled out, the software will automatically create a new folder under the directory `path_to_analyzed_LCM_folder` defined in [GLOW/config_glow.ini](GLOW/config_glow.ini) with the same name as the CZI folder name. Beneath that directory, the file metadata.xlsx will be created with the metadata. A "Success!" message will show the user where the data is saved.

![Save message with folder](GLOW/doc/images/save_message.png){width=400px}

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
1. Go to cluster, open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/launch_cell_events_pipeline.py
```
You will see this interface appears

![glow_lcep1tab](GLOW/doc/images/glow_LCEP_first_tab.png){width=400px}

2. Click on "Metadata.xlsx" to select the `metadata.xlsx` of the experiment you want to analyze (should be saved in `path_to_analyzed_LCM_folder`). Once loaded, the interface looks like this

![glow_lcep1tab_filled](GLOW/doc/images/glow_LCEP_first_tab_filled.png){width=400px}

3. Go to the second tab to define cell-events pipeline parameters. A definition of each parameters is provided in[cell-events pipeline README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/). They will be saved in `config.ini` in the same folder as `metadata.xlsx`.

![glow_lcep2tabd](GLOW/doc/images/glow_LCEP_second_tab.png){width=400px}

4. Click on Launch Cell Events Pipeline" to launch your analysis. The analysis can take some time. It is ready when the pickle is generated in the analyzed data folder.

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

        * `Features-cells.csv` : contains the value of features extracted by cell-events pipeline for each frame and each cell (CFP, CFP ⊖ bckgnd, Edginess, POL, POL Entropy, YFP, YFP ⊖ bckgnd1, Area, Area bbox, Area convex,Area filled, avg(CFP ÷ YFP), avg(CFP⊖bckgnd÷YFP⊖bckgnd), avgCFP÷avgYFP, avgCFP⊖bckgnd÷avgYFP⊖bckgnd, axis_major_length, axis_minor_length, bbox, centroid, centroid local, centroid_weighted, centroid_weighted_local,  coords, coords_scaled, eccentricity, equivalent_diameter_area, euler number, extent, feret_diameter_max, image (boolean), image_convex, image_filled, image intensity, inertia tensor, inertia_tensor_eigvals, intensity max, intensity mean, intensity min, label, moments,  moments central, moments_hu, moments_normalized, moments_weighted, moments_weighted_central, moments_weighted_hu, moments_weighted_normalized,  num_pixels, orientation, perimeter, perimeter_crofton, slice, solidity). 

        * `Tracks.csv`: Contains for each cell in the position: Siblings, Siblings(Topologic), Status 

        See [Asma Chalabi thesis](https://theses.hal.science/tel-05057819) for more precision. 

    * `/tiff`: contains `sequence_annotations.tiff` with the POL frames stacked together with the cell segmentation and original cell id superposed. 

    * `/json`: contains `feature-book.json.bz2`, a compressed version of a json file, containing the values of the 46 features extracted by cell-events pipeline with among them 13 used to train our CNN to predict cell phenype: "CFP⊖bckgnd", "avg(CFP⊖bckgnd÷YFP⊖bckgnd)", "Edginess", "POL", "POL entropy", "YFP⊖bckgnd", "area",  "area_convex", "axis_major_length", "axis_minor_length", "feret_diameter_max", "inertia_tensor", "perimeter_crofton"

    * `/xlsx`: contains the same information as csv but in .xlsx. For `feature_cells.xlsx`, we have one sheet per feature. Two consecutive rows colored in blue means a division (two sisters cells have the same FRET values before division). If more than two rows are in blue, relaunch the analysis, something went wrong. 

#### Connexion of launch_cell_events_pipeline.py with ScPARK scripts
After reading `metadata.xlsx`, **launch_cell_events_pipeline.py** will generate a .sh script per position saevd in `/script` to be run in parallel. Each of these scripts run [ScPARK/cell-events-pipeline/run_pipeline.py](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/run_pipeline.py?ref_type=heads) using the corresponding `czi` and `config.ini`.

When all the scripts have been run succesfully, **launch_cell_events_pipeline.py** generates and run `readJsons_slurm_script.sh` also saved in `/script` to combine FRET trajectories from all positions acquired during LCM from each `feature-book.json.bz2` into `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX.pkl`. To do so, this script uses [ScPARK/post_raw_data_processing/data_aggregation/read_Json.py](ScPARK/post_raw_data_processing/data_aggregation/read_Json.py).

### correct_death_time.py
---
This simple user interface loads the data frame stored in `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}.pkl` and allows the user to modify the death time of the cell.

> [!IMPORTANT]
> A death time of `inf` indicates no death; a death time of `nan` indicates an invalid cell ("discarded") that we no longer want to use. Otherwise the death time
is given as the **frame number where death occured**. If this number is negative, this indicates that death was determined due to losing the cell track
(and there are no features computed beyond that frame).

You may save frequently and reload; the software always saves to whatever file was opened + "_corrected.pkl". Once you are done with all the
corrections, be sure to delete intermediary files and rename the final version so that there's only one "_corrected" in the name.

This script does not call any script from ScPARK.

#### Use of correct_death_time.py
1. Go to cluster, open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/correct_death_time.py
```

This window will open:

![glow_cdt_firsttab](GLOW/doc/images/glow_CDT_first_tab.png){width=400px}

2. Select the pickle file `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}.pkl` to correct. It will be loaded and you will see the three columns filled.

![glow_cdt_firsttab_filled](GLOW/doc/images/glow_CDT_first_tab_filled.png){width=400px}

3. To check the accuracy of the detection for one cell, you can manually open both `czi` and `tiff/sequence-annotation.tiff` corresponding to the cell position with Fiji/ImageJ. The `tiff` file will help you locate the cell in the `czi` using its "original cell ID". To speed up the process, you can use our imageJ script in [ScPARK/imageJ_helpers/open_verif_segmentation_mask_vs_channel.ijm](ScPARK/imageJ_helpers/open_verif_segmentation_mask_vs_channel.ijm) and drag it in imageJ.  You simply have to modify the first lines to enter path to raw and analyzed data folders and the position/well number you want to open.

If the death time in the interface do not match what you see on the czi (wrong time of death, lost cell, weird shape), double-click on the death time you want to correct and edit its death time, validate it by clicking "enter".


![glow_cdt_firsttab_edit](GLOW/doc/images/glow_CDT_first_tab_editing.png){width=400px}

4. Once you have finished, click on "Save Changes".

A "Success message" will appear.

![glow_cdt_firsttab_sucesst](GLOW/doc/images/glow_CDT_success.png){width=400px}

Click on "Accept" to close the window.


#### Input of correct_death_time.py
**correct_death_time.py** takes `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX.pkl` (the pickle file generated by **launch_cell_events_pipeline.py**)  as input.

#### Output of correct_death_time.py
**correct_death_time.py**  saves the modifications in the same folder as  `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX.pkl` into a new pickle named `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX_corrected.pkl`.


###  generate_LCM_interactive_report.py
---
This script is used to generate a report after long-term LCM using `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX_corrected.pkl`.

> [!IMPORTANT]
> This script overwrite files! If you have already carried microdissection and filled in 
`{date}_{time}_microdissection_cell_selection.xlsx`, the excel file containing informations on each microdissected cell, it will overwrite it! If you want to re-run the script, renamed `{date}_{time}_microdissection_cell_selection.xlsx` before. 

#### Use of generate_LCM_interactive_report.py
1. Go to cluster, open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/generate_LCM_interactive_report.py
```
The following window will appear.

![glow_glir_first_tab](GLOW/doc/images/glow_GLIR_first_tab.png){width=400px}

2. Modify the sections to parametrize signal processing and feature extraction parameters. For a detailed explanation of each parameters, please go to [ScPARK README](https://gitlab.inria.fr/jrxlab/fateseqnn/-/tree/main/ScPARK?ref_type=heads#%EF%B8%8F-configuration-of-signal-processing-and-report-generation). The GUI will save these parameters in `config_LCM_plot.ini`in the analyzed_data folder. Ensure that there is not a previous `config_LCM_plot.ini`in this folder or you will see the following error message:

![glow_glir_error_msg](GLOW/doc/images/glow_GLIR_msg_delete_config.png){width=400px}

Rename the existing file or delete it if you do not want to keep it. Once, you have check all parameters, click on "Choose your .pkl to create LCM report".

3. Select `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX_corrected.pkl` in the analyzed data folder of the experiment.

Several progress bar will appear one after the other following the algorithm. 

Step 1: signal proceesing for C8 phenomenological model calibration, slopes calculation and trajectories plot in the report as defined in the GUI. You can choose between smoothing and filtering for each feature.

![glow_glir_progresstab1](GLOW/doc/images/glow_GLIR_progress_bar1.png){width=300px}
![glow_glir_progresstab2](GLOW/doc/images/glow_GLIR_progress_bar2.png){width=300px}
![glow_glir_progresstab3](GLOW/doc/images/glow_GLIR_progress_bar3.png){width=300px}

 Step 2: feature extraction from processed CFP/YFP trajectories.

![glow_glir_progresstab4](GLOW/doc/images/glow_GLIR_progress_bar4.png){width=400px}

Step 3: report generation.

![glow_glir_progresstab5](GLOW/doc/images/glow_GLIR_progress_bar5.png){width=300px}
![glow_glir_progresstab6](GLOW/doc/images/glow_GLIR_progress_bar6.png){width=300px}

The program has succesfully run if `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX_corrected.html` appear in the result folder.
#### Input of generate_LCM_interactive_report.py
**generate_LCM_interactive_report.py** opens `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX_corrected.pkl` (you can use also the not corrected one).

#### Output of generate_LCM_interactive_report.py
**generate_LCM_interactive_report.py** saves the configuration parameters in `config_LCM_plot.ini` and generates  `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX_corrected.html/pdf` (same name as the pkl), all in the same folder than the pkl.

#### Connexion of generate_LCM_interactive_report.py with ScPARK scripts
To generate these reports, **generate_LCM_interactive_report.py** calls [ScPARK/post_raw_data_processing/report_generation/LCMM_reports/interactive_LCM_plot.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/interactive_LCM_plot.py) and [ScPARK/post_raw_data_processing/report_generation/LCMM_reports/LCM_pdf_plot.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/LCM_pdf_plot.py). A short presentation of the LCM report is given in [FateseqNN README](FateseqNN/README.md).

### generate_LCM2uDIS_outputs.py
---

**generate_LCM2uDIS_outputs.py** is used between short-term LCM and microdissection. After image analysis with **launch_cell_events_pipeline.py** and death time correction with **correct_death_time.py**,  **generate_LCM2uDIS_outputs.py** will predict cell phenotype using CFP/YFP trajectories and other time-resolved features depending of the prediction method your choose at launch. This GUI will generate an html report named `{date}_{time}_microdissection_plot.html` containing the cell phenotype predictions (predicted tolerant, predicted sensitive or Ambiguous/Unpredicted, also saved in  `predictions_{name_PP_CNN_model}.pkl`) along with the polarized channel of the last frame acquired during LCM  before and after the flip of the Frame Slide for each position containing selected cells for microdissection (those cells are whether predicted tolerant or sensitive). This script also generates an equivalent file named `{date}_{time}_microdissection_cell_selection.xlsx` to fill after cells have been microdissected with their corresponding well number. Finally, the position of each field post-flip will be saved in `{date}_{time}_Palm_output.txt` so they can be uploaded in Palm software to quickly find all positions for microdissection after flipping the Frame Slide to enables laser capture.

> [!IMPORTANT]
> This script overwrite files! If you have already carried microdissection and filled in 
`{date}_{time}_microdissection_cell_selection.xlsx`, the excel file containing informations on each microdissected cell, it will overwrite it! If you want to re-run the script, renamed `{date}_{time}_microdissection_cell_selection.xlsx`,  `predictions_{name_PP_CNN_model}.pkl` and  `{date}_{time}_microdissection_plot.html` before. 

### Use of generate_LCM2uDIS_outputs.py
1. Go to cluster, open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/generate_LCM2uDIS_outputs.py
```

This window appears:

![glow_lcm2udis_first_tab](GLOW/doc/images/glow_lcm2udis_first_tab.png){width=600px}

2. Fill all the sections (for a detailed explanation of each parameters, please go to [ScPARK README](https://gitlab.inria.fr/jrxlab/fateseqnn/-/tree/main/ScPARK?ref_type=heads#%EF%B8%8F-configuration-of-signal-processing-and-report-generation).) 

3. Click on "Create LCM2uDIS .html report and Palm .txt to select `metadata_EndFrame{XX}.xlsx` in the experiment folder you want to analyzed. The interface window will close automatically.

4. Check your terminal window. Ths run is over when "End of Predictions." appears.

#### Input of generate_LCM2uDIS_outputs.py
**generate_LCM2uDIS_outputs.py** takes as input `metadata_EndFrame{XX}.xlsx` and ask the user to define the parameters values for signal processing, feature extraction and plot (see [ScPARK/README.md](ScPARK/README.md) for the complete definition). It will then open:
* the `czi` files to get polarized channel and field center coordinates during LCM, before flipping the frame slide. Each czi path is saved in `metadata_EndFrame{XX}.xlsx` (*Folder* + *File* columns) so if you move your files, think about modifying `metadata_EndFrame{XX}.xlsx` accordingly. 
* `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrameXX_corrected.pkl` to get cell metadata, CFP/YFP trajectory and centroid coordinated in last frame.
* `tiff/sequence_annotation.tiff` for each position to have the segmentation mask (like `czi`, tiff paths are saved for each position in the *Result_folder* column of `metadata_EndFrame{XX}.xlsx` so if you move folders, do not forget to modify their path in `metadata_EndFrame{XX}.xlsx`).


#### Output of generate_LCM2uDIS_outputs.py
This script generates several outputs:
* `config_uDIS_plot.ini` where the parameters for signal processing, feature extraction and plotting are saved.
* `{date}_{time}_microdissection_plot.html/pdf`, the report with the prediction and the display of cell fluorescent dynamics and position at the end of LCM, before and after flip. An example of this report is available in [FateseqNN README](fateseqnn/README.md).

* `{date}_{time}_microdissection_cell_selection.xlsx`, the excel file to be completed at the end of the microdissection. It contains all cell metadata:
    * *Original Cell ID*: Cell ID in the position/field, each filed has a cell number 1, a cell number 2, etc.
    * *Position*: Position/field of the cell.
    * *Centroid Last Frame*: Cell coordinates **with respect to the Position**.
    * *Date*: Date of experiment.
    * *Time of Treatment*: Time of drug input.
    * *Time of Acquisition*: Starting time of LCM after drug input.
    * *Cutoff Time*: Time in minutes at which the quantitatives features have been calculated, usually end time of LCM for LCMM.
    * *Cell Line*.
    * *Unique ID*: a unique identifiant for each cell in the database (= `{date_of_experiment}_{TimeOfTreatment}_{Position}_{Original Cell ID}`)

    Along with the value of quantitative features for cell apoptosis initiation and the rank during phenotype prediction:

    * CFP/YFP raw signal.
    * *k* from C8 phenomelogical model defined in *Roux et al., MSB (2015)*.
    * *t0* from C8 phenomelogical model defined in *Roux et al., MSB (2015)*
    * *slope_max*: maximum of the CFP/YFP derivative  AFTER signal processing and cut at *cutoff* time.
    * *slope_mean_four_last_frames*: mean of the four last frames of the CFP/YFP derivative AFTER signal processing and cut at *cutoff* time.
    * *successfully_optimized* (from the fit of k and t0 with C8 phenomenological model, True if the algorithme found a minimum before running out of iteration)
    * *goodness_of_fit_r2*, (from the fit of k and t0 with C8 phenomenological model)
    * *phenotype*: phenotype identified during signal processing, all will be tolerant during LCMM since all cells selected are still alive at the end of the short-term LCM. 
    * *Ranking_feature*: feature used to predict cell phenotype using the ranking method or the CNN (must be *slope_max*, *slope_mean_four_last_frames*, *k* (from C8 phenomelogical model) or *NN_confidence*  (confidence obtained during cell classification by our CNN)). This feature must be defined in the first tab of the GUI. By default, it is *slope_mean_four_last_frames*.
    * *Rank*: cell rank during phenotype prediction using *ranking_feature*. Cells ranked first are predicted "Sensitive", cells ranked last are predicted "Tolerant", the rest is predicted "Ambiguous" but do not appear in this excel file since they have not been selected for microdissection.
    * *Predicted Phenotype*: "S" for "Sensitive" or "T" for "Tolerant"
    * *Cell response phenotype (hi, lo)*: *hi* if predicted "Sensitive", *lo* if predicted "Tolerant"

    and finally columns to be filled after microdissection:

    * *Selected (True/False)*, if cell have been microdissected, it should be **True**.
    * *Cell Specific Notes (LCMM)*, to add a comment on the shape of the cell, if a problem happened during microdissection, etc
    * *WELL ID of Sequencing 96w-PLATE*, well in 96-well plate that the cell cap was stocked in.
    * *Overall experiment quality (good, ok)*], the user can choose between "poor", "fair" and "perfect"
    * *Notes of the Overall Experiment*, to add a comment on the quality of the experiment.
    
* `{date}_{time}_Palm_output.txt`, a txt file with the coordinates of each acquired field´s center after flipping the Frame Slide.

![glow_lcm2udis_palm_txt](GLOW/doc/images/glow_lcm2udis_palm_txt.png){width=600px}

* all the files generated for phenotype prediction:
    *  `dataset_fret_{phenotyping_frame_during_training}.pkl` only with the metadata and CFP/YFP trajectory for each cell.
    * `dataset_{phenotyping_frame_during_training}.npz` : all the dynamics feature for each cell.
    *  `predictions_{name_PP_CNN_model}.pkl` that contains *Original cell ID*, along with each cell value for *slope_max*, *slope_mean_four_last_frames*, *k* from C8 phenomelogical model and the confidence obtained during cell classification by our CNN (*NN_confidence*). It has also the predicted phenotype (Sensitive, Tolerant or Ambiguous) obtained using the ranking method with each of the three apoptosis initiation quantitative features (*slope_max*, *slope_mean_four_last_frames*, *k*) and the CNN method.


#### Connexion of generate_LCM2uDIS_outputs.py with ScPARK scripts
**generate_LCM2uDIS_outputs.py** runs [ScPARK/post_raw_data_processing/report_generation/LCMM_reports/intercative_LCM2uDIS_outputs.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/intercative_LCM2uDIS_outputs.py). This script follow three steps:
1. Activate virtual environment *fateseqnn_venv*.
2. generates phenotype prediction with [ScPARK/phenotype_prediction/test_and_predict/model_predict.py](ScPARK/phenotype_prediction/test_and_predict/model_predict.py).
3. generates `{date}_{time}_microdissection_plot.html/pdf`,  `{date}_{time}_microdissection_cell_selection.xlsx` and  `{date}_{time}_Palm_output.txt` with [ScPARK/post_raw_data_processing/report_generation/LCMM_reports/LCM2uDIS_plot.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/LCM2uDIS_plot.py).

### generate_LCMM_report.py
---

This script is used to generate a pdf report of the LCM and microdissection expriment that contains a pdf copy of `{date}_{time}_microdissection_plot.html/pdf` and a pdf version of  `{date}_{time}_microdissection_cell_selection.xlsx` with information on all cells microdissected.

#### Use of generate_LCMM_report.py
1. Fill `{date}_{time}_microdissection_cell_selection.xlsx`.

2. Go to cluster, open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/generate_LCMM_report.py
```
3. The window on the left image below appears. Click on "Browse" to select `metadata_EndFrame{XX}.xlsx`. The message on the right appear. Click on "OK".

![glow_generate_lcmm_report](GLOW/doc/images/glow_generate_lcmm_report_first_tab.png){width=600px}

4. Enter additional text to introduce your report. This text will appear on the first page of the report. Click on "Generate LCMM Report". The following message should appear.

![glow_generate_lcmm_report_success](GLOW/doc/images/glow-generate_lcmm_report_succes.png){width=300px}

#### Input of generate_LCMM_report.py
The script ask the user to select `metadata_EndFrame{XX}.xlsx` and will automatically read `{date}_{time}_microdissection_plot.pdf` and `{date}_{time}_microdissection_cell_selection.xlsx` in the same folder.

#### Output of generate_LCMM_report.py
It will generate first `{date}_{time}_microdissection_cell_selection.pdf`, the pdf equivqlent of `{date}_{time}_microdissection_cell_selection.xlsx`and will concatenate it with `{date}_{time}_microdissection_plot.pdf` to generate `{date}_{time}_microdissection_final_report.pdf`.


#### Connexion of generate_LCMM_report.py with ScPARK scripts
**generate_LCMM_report.py** simply runs [ScPARK/post_raw_data_processing/report_generation/LCMM_reports/pdf_LCMM_final_report.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/pdf_LCMM_final_report.py).



### identify_best_phenotyping_time_and_feature.py
---
This script generates an html report to compare the number of outlayer cells using the ranking method developped in *Meyer et al., Cell Systems (2020)* for selected quantitative features (among  *slope_max*, *slope_mean_four_last_frames* and *k* from C8 phenomelogical model) computed for different long-term LCM experiments and different cutoff times selected by the user in the interface. The user can select which experiment he/she wishes to used by filling a `{DateOfComparison}_{TimeOfComparison}_LCM_experiments.xlsx` which is automatically generated and opened by the GUI in a folder defined by the user. The final report named `phenotype_prediction_time_and_feature_comparative_report_{DateOfComparison}_{TimeOfComparison}.html` will be saved in the same folder. An example of this report is given in [FateseqNN README](fateseqnn/README.md) in section [**To identify phenotyping window**](https://gitlab.inria.fr/jrxlab/fateseqnn/-/tree/main?ref_type=heads#to-identify-phenotyping-window).

#### Use of identify_best_phenotyping_time_and_feature.py

1. Open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/identify_best_phenotyping_time_and_feature.py
```

This is the first tab you´ll see:

![image_gui_id_best](GLOW/doc/images/glow_id_best_first_tab.png)

2. Choose or create the saving folder for the report.

![image_gui_id_repo](GLOW/doc/images/glow_id_best_create_repo.png).

Once create, you will see the following message appear along with and excel sheet:

![image_gui_id_repo_create](GLOW/doc/images/glow_id_best_msg_repo_created.png).

3. Fill the excel sheet with LCMs dates you want to compare. The algorithm will find the corrected pkl for each corresponding folder. `Date` column is the date the LCMM experiment you want to compare has been carried out, `Well` allows to define which well in this experiment to consider, `Rename` column is optional but is useful to define a shorter name to refer to this experiment in the report, if left empty the experiment will be named like the corresponding folder in `02_Analyzed_data` but this name can be quite long, `Specific Pickle` column is useful if you do not want to use the pickle with the highest number of "_corrected" (coded by default) but another one. Examples are written by default in the excel, delete them and replace them with your own experiment dates. **Don´t forget to save your excel file before clicking ok in the first tab!**

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_fill_excel.png){width=600px}

4. Choose the cutoff times you want to compare.

![image_gui_id_best_excel](GLOW/doc/images/glow_best-id_cutoff.png)

5. Select the selection features you want to compare.

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_fourth_tab.png)

6. Launch the analysis. You will see the following message appear:

![image_gui_id_best_excel](GLOW/doc/images/glow_id_best_succes.png)

7. The report is saved in the saving folder defined in step 2.


#### Input of identify_best_phenotyping_time_and_feature.py
Ths script simply ask the user to fill and save `{DateOfComparison}_{TimeOfComparison}_LCM_experiments.xlsx`, an xlsx automatically generated by the GUI and save in a folder chosen by the user.

#### Output of identify_best_phenotyping_time_and_feature.py
If the saving folder does not exist, it will be created along with `{DateOfComparison}_{TimeOfComparison}_LCM_experiments.xlsx` and the html report `phenotype_prediction_time_and_feature_comparative_report_{DateOfComparison}_{TimeOfComparison}.html`.

#### Connexion of identify_best_phenotyping_time_and_feature.py with ScPARK scripts
In addition to generate the .xlsx, this script calls [ScPARK/post_raw_data_processing/report_generation/comparison_across_experiments/compare_LCM_conditions_plot.py](ScPARK/post_raw_data_processing/report_generation/comparison_across_experiments/compare_LCM_conditions_plot.py) to generate the html report.


### prepare_cell_info_before_sequencing.py
___

This script is used before sending our microdissected cell samples to sequencing. The user will fill in an excel file automatically generated by the script called `{folder_name}_{date of code run}_{time of code run}_LCMM_experiments.xlsx` within the folder of his choice named "folder_name" in the following. This excel file must contain the LCMM dates of each cell sample to be sent. Then, the script will read the corresponding `{date}_{time}_microdissection_cell_selection.xlsx`, keep only microdissected cells and generate an unique `{folder_name}_{date of code run}_{time of code run}_cell_info.xlsx` file with all columns from `{date}_{time}_microdissection_cell_selection.xlsx`. This file will be used later to process RNAseq data and identify differentially expressed genes.

#### Use of prepare_cell_info_before_sequencing.py
1. Ensure that `{date}_{time}_microdissection_cell_selection.xlsx` have been filled out.

2. Go to cluster, open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/prepare_cell_info_before_sequencing.py
```
This window will appear.

![GLOW/doc/images/glow_prep_cell_info_first_tab](GLOW/doc/images/glow_prep_cell_info_first_tab.png){width=400px}

3. Click on "Start Process". You will be asked to select an existing repository or create one. We recommend to create a new one in **03_RNAseq_data** folder named by the name of your clone and cell line you carried out LCMM on.

![GLOW/doc/images/glow_prep_cell_info_second_tab](GLOW/doc/images/glow_prep_cell_seq_CREATE_repo.png){width=400px}

If you created a new folder, you will see the following window appear. Click on "OK".

![GLOW/doc/images/glow_prep_cell_info_sucess_creation_tab](GLOW/doc/images/glow_prep_cell_seq_repo_success.png){width=400px}

4. Once the folder is selected/created, you see an excel file open with example rows. Delete the rows and fill them with the date of experiments of each sample you want to send to sequencing.

![GLOW/doc/images/glow_prep_cell_info_third_tab](GLOW/doc/images/glow_prep_cell_seq_excel_file.png){width=400px}

5. Save your excel file and Click on "OK".

On the terminal, a message for each file open will be printed. If the date you put in the excel does not match any experiment in the database, you wil read "No corresponding folder to + {date}". The algorithm will simply ignore this date and continue.

![GLOW/doc/images/glow_prep_cell_info_msg_if_no_corresponding_folder](GLOW/doc/images/glow_prep_cell_info_msg_if_no_corresponding_folder.png){width=400px}

Once the excel sheet has been generated, you will see a success message. Click on "OK" to close the GUI.

![GLOW/doc/images/glow_prep_cell_info_success](GLOW/doc/images/glow_prep_cell_info_success.png){width=400px}


#### Input of prepare_cell_info_before_sequencing.py

This script will open all `{date}_{time}_microdissection_cell_selection.xlsx` in `path_to_analyzed_LCM_folder` corresponding to experiments listed in `{folder_name}_{date of code run}_{time of code run}_LCMM_experiments.xlsx`.

#### Output of prepare_cell_info_before_sequencing.py
It will create two excel files:
* `{folder_name}_{date of code run}_{time of code run}_LCMM_experiments.xlsx` with the dates of all LCMM samples to be sent to sequencing.
* `{folder_name}_{date of code run}_{time of code run}_cell_info.xlsx`
a concatenation of all read `{date}_{time}_microdissection_cell_selection.xlsx`.

#### Connexion of prepare_cell_info_before_sequencing.py with ScPARK scripts
This script does not call any script from ScPARK.



### launch_read_jsons.py
---
This script is only useful for data mining. For a selected LCM, it reads all position´s `json`, extract a specific time-resolved feature along with cell metadata and deah time and create a new `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}.pkl`. 

If the selected feature is not `avg(CFP⊖bckgnd÷YFP⊖bckgnd)`, the pickle name will be `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}_{feature_name}.pkl` . 
> [!IMPORTANT]
> This script overwrite files! If you have already have a `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}.pkl`, rename it before launching **launch_read_jsons.py**. 

You can define all the features you can extract in section **SignalFeatures** in [GLOW/config_glow.ini](GLOW/config_glow.ini) among the one extracted by cell-events pipeline: `CFP`, `CFP ⊖ bckgnd`, `Edginess`, `POL`, `POL Entropy`, `YFP`, `YFP ⊖ bckgnd`, `Area`, `Area bbox`, `Area convex`, `Area filled`, `avg(CFP ÷ YFP)`, `avg(CFP⊖bckgnd÷YFP⊖bckgnd)`, `avgCFP÷avgYFP`, `avgCFP⊖bckgnd÷avgYFP⊖bckgnd`, `axis_major_length`, `axis_minor_length`, `bbox`, `centroid`, `centroid local`, `centroid_weighted`, `centroid_weighted_local`,  `coords`, `coords_scaled`, `eccentricity`, `equivalent_diameter_area`, `euler number`, `extent`, `feret_diameter_max`, `image (boolean)`, `image_convex`, `image_filled`, `image intensity`, `inertia tensor`, `inertia_tensor_eigvals`, `intensity max`, `intensity mean`, `intensity min`, `label`, `moments`,  `moments central`, `moments_hu`, `moments_normalized`, `moments_weighted`, `moments_weighted_central`, `moments_weighted_hu`, `moments_weighted_normalized`,  `num_pixels`, `orientation`, `perimeter`, `perimeter_crofton`, `slice`, `solidity`.

If the feature does not exist for the LCM to analyze, an error message will appear. See [cell-events pipeline README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) for more precision.


#### Use of launch_read_jsons.py
1. Go to cluster, open a terminal **in FateseqNN folder** and run:
```sh
source fateseq_venv/bin/activate
python GLOW/launch_read_jsons.py
```
This window will appear.

![GLOW/doc/images/glow_lrj1](GLOW/doc/images/glow_LRJ_first_tab.png){width=400px}

2. Click on "Choose" to open `metadataEndFrame{XX}.xlsx`. Then select the feature to extract.

![GLOW/doc/images/glow_lrj2](GLOW/doc/images/glow_LRJ_first_tab_hover.png){width=400px}

3. Click on "Launch Read Jsons". You should see this message: "Successfully submitted read_jsons job.". Click "OK" to close the interface.

If a pickle corresponding to this feature already exists, you will see the following message:

![readjson_existing_pkl](GLOW/doc/images/glow_read_jr_existing_pkl.png){width=400px}

Rename the existing pickle before clicking "OK".

To check the progress of **launch_read_jsons.py**, open `log/readJsons__.err`.  If the program is running properly, you should see something like this:

![readjson_bad](GLOW/doc/images/glow_read_jr_good_err.png){width=400px}


If you see this:

![readjson_bad](GLOW/doc/images/glow_read_jr_bad_err.png){width=400px}

It means the selected feature was not extracted by **launch_read_jsons.py**, check in the analyzed_data folder of your 
experiment the most recent file `log/readJsons__.out`. You should see this message:

![readjson_unaivailable_feat](GLOW/doc/images/glow_launch_rj_error_feature_unaivailable.png){width=400px}

Select an existing feature or rerun **launch_cell_event_pipeline.py** to extract the feature of interest.

The possible channels that appear in **laucnh_read_jsons.py** are defined in [config_glow.ini](GLOW/config_glow.ini).

4. (Optionnal)`{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}_{time resolved feature_name}.pkl` is not corrected (death time directly determined by cell-events pipeline). If a corrected pickle already exists 

(`{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}_corrected.pkl`), you can run the following code in the same terminal to copy/paste death time from corrected pickle to the new pickle. It will generate 

`{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}_{time resolved feature_name}_corrected.pkl`. 

 
```sh
python ScPARK/post_raw_data_processing/data_aggregation/attribute_death_time_from_other_pickle.py Absolute/path/to/DateOfExperiment_LCM_CellLine_CloneName_Drug_EndFrameXX_corrected.pkl) absolute/path/to DateOfExperiment_LCM_CellLine_CloneName_Drug_EndFrameXX_SelectedFeatureName.pkl. 
```

Ensure that the two pickles are from the same experiment or you will see the following ValueError 

![attributedeathtime](GLOW/doc/images/attribute_death_time_from_other_pickle_error.png)

#### Input of launch_read_jsons.py
This script takes as input `metadataEndFrame{XX}.xlsx` of the experiment you want to extract a specific feature from.

#### Output of launch_read_jsons.py
This script generates a new `{Date}_{LCM/M}_{CellLine_Clone_Drug}_EndFrame{XX}_{time resolved feature_name}.pkl` with the
specific time-resolved feature along with cell metadata and deah time. 
#### Connexion of launch_read_jsons.py with ScPARK scripts
This GUI calls [ScPARK/post_raw_data_processing/data_aggregation/read_jsons.py](ScPARK/post_raw_data_processing/data_aggregation/read_jsons.py).

