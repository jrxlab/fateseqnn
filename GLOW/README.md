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

In the following document, you will find how to configurate all these GUI, how to [use each GUI][#usage-of-gui] alone, what their input/outputs are, how they are connected to ScPARK scripts.


## ⚙️ Configuration
> [!IMPORTANT]
> In our lab, we use two computers, one attached to our Zeiss microscope where **Zen** (Zeiss software for LCM) and **Palm** (Zeiss software for microdissection) are installed, and a second one more powerful that we call **cluster**, with multiple CPUs and a GPU using **Linux**  as operating system and **SLURM** for resource management. This entire pipeline is designed for Linux and SLURM, running on **Python 3.10**.

The entire FATESEQNN pipeline has a global configuration file named [GLOW/config_glow.ini](config_glow.ini) where we define default paths and other parameters to adapt FateseqNN pipeline to your lab set-up. 

To  adapt FateSeqNN to your storage oragnisation and define default parameters, you must fill [config_glow.ini](config_glow.ini)
* Open [config_glow.ini](config_glow.ini).
* Fill all the sections to match your computational but also lab set-up.
 
 ![config_glow_annotated](GLOW/doc/images/config_glow_annotated.png){width=600px}

 Other configuration .ini files are generated by our computational pipeline to parametrize both our image analysis pipeline [cell-events-pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) and our fluorescent signal processing script [analyze_trajectories](~/ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py). See more about our algortihms and their configuration in [ScPARK REAdME.md](ScPARK/README.md)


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


