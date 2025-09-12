# ScPARK: Single-cell Phenotyping and Automated Report Kit

ScPARK is a software designed to automate live-cell microscopy image analysis and generate several types of post-experiment report to help experimentalists choose the best experimental set-up for their chosen cell line, identify cell single-cell drug response (phenotype) and more importantly build a consistent single-cell multi-omic database. 


![ScPARK-architecture](GLOW/doc/images/ScPARKArchitecture.png){width=600px}

ScPARK is organized in 6 components:

 * [Cell-events-pipeline](ScPARK/cell-events-pipeline/README.md) automatically tracks cell division and
cell death within the same live-cell experiment, operating on time-lapse movies
to perform cell segmentation, tracking, and feature extraction. **It has to be installed from a different Gitlab repository** 
(see [Installation Instructions](fateseqnn/README.md)). See [Cell-events-pipeline README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/README.md?ref_type=heads) for more details on the image analysis pipeline. **All the others scripts use cell-events-pipeline outputs as input so it is very important to understand the pipeline and ensure it works properly.**
 * [imageJ_helpers](https://gitlab.inria.fr/jrxlab/fateseqnn/-/blob/main/ScPARK/imageJ_helpers/open_verif_segmentation_mask_vs_channel.ijm) contains a java script to open at the same time both Zeiss .czi raw images (composed of several fluorescent channels and bright/polarized images stacked together) and corresponding .tiff annotated segmentation masks for a selected position with ImageJ.  It is usefull to correct death times after cell-events-pipeline (see [correct-death-time GUI](https://gitlab.inria.fr/jrxlab/fateseqnn/-/tree/main/GLOW#usage---correct-death-time)).
 * [Post Raw Data processing](post_raw_data_processing/README.md) includes:
     * trajectory analysis
     * data aggregation 
     * report generation 
     * data mining scripts.
     
In trajectory analysis, various filtering or smoothing techniques can be applied to a fluorescent time trajectory feature
of choice, usually the FRET (CFP/YFP) ratio. Smoothed trajectories are then modeled with a phenomenological model of Caspase 8 activation (Roux *et al.*, MSB (2015)) and model parameter k and the maximum slope are calculated; these are used for identifying outliers indicative of drug-sensitive and drug-tolerant cells.
Data aggregation involves reading the JSON files per film (per .czi) and aggregating into
one pkl file of FRET ratios per experiment, or aggregating into one npz file
per experiment with morphological features that are used for the neural network. 
LCM report generation operates on the pkl file of FRET ratios and produces an
interactive report in HTML via Plotly and a static PDF report (see [README Reports)](./README_reports.md). Other reports uses also the .pkl with additional inputs. A detailed explaination of each .py is given in the corresponding [README](ScPARK/post_raw_data_processing/README.md) along with a description of all signal processing parameters saved in config_LCM.ini.
 * [Phenotype Prediction](phenotype_prediction/README.md) consists of two separate modules. The
[neural net](phenotype_prediction/easidrug_nn_model_train.py) software operates on a bevy
of features extracted from the microscopy images, including FRET ratios,
fluorescence, and morphological characteristics. Earlier scripts predict cell
fate based on the model parameters on FRET ratio calculated during post
processing. Predictions are used as input to produce the microdissection report. This folder is divided into:
  * [training NN part](ScPARK/phenotype_prediction/train_NN/) to retrain our Neural Network (Training procedure is described in [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md)).
  * [testing and predicting](phenotype_prediction/test_and_predict/) to use the Neural Network and our previous method to predict cell fate before microdissection.
 * [RNAseq analysis](rna_seq_analysis/differential_expression.R) occurs after
cells are microdissected and sequenced. The input is a cells counts matrix from the platform and we use [edgeR](https://bioconductor.org/packages/release/bioc/html/edgeR.html)
to calculate differential gene expression; results are plotted as heatmaps,
volcano plots, and boxplots.
 * [tests](tests) to test [cell-event-pipeline](ScPARK/cell-cell_event_pipeline/run_pipeline.py), 
  [analyze_trajectories](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py) and
  [validation_uDIS_setup.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/validation_uDIS_setup.py) scripts during installation.


## ⚙️ Configuration of Signal Processing and Report Generation  

Our image analysis and cell events detection script ([Cell-events pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline)) along with our script for signal processing and extraction of features of cell death ([`analyze_trajectories.py`](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py)) both use configuration files to parameterize the algorithms.  

- Config files are automatically generated by GUIs:  
  - [`launch_cell_events_pipeline.py`](GLOW/launch_cell_events_pipeline.py) → based on [config.ini](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/config/config.ini?ref_type=heads)  
  - [`generate_LCM_interactive_report.py`](…) and [`generate_LCM2uDIS_outputs.py`](…) → based on [config_LCM_plot.ini](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_LCM_plot.ini) and [config_uDIS_plot.ini](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_uDIS_plot.ini)  

👉 Here we define all parameters relevant for `analyze_trajectories.py`.  
👉 Parameters for the Cell-events pipeline are documented in its [README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline).  

`config_{LCM/uDIS}_plot.ini` is a **key file** for report generation, containing all input parameters for:  
- trajectory analysis (LCM/uDIS)  
- prediction of cell phenotypes  
- microdissection post-selection  

---

### ⏱ Time Parameters
This section handles the configuration related to time parameters in the analysis during live-cell microscopy data acquisition.

```ini
time_step = 3
time_limit_phenotype = 360
time_limit_fate = null
time_limit_minimum = 15
time_limit_cutoff = 360
```

- **`time_step`**: Interval between two measurements/ two frames (in minutes).  
- **`time_limit_phenotype`**: Sets the time limit (in minutes) to determine the cell phenotype. Cells dead before this limit → *sensitive*; after → *tolerant*.  
- **`time_limit_fate`**: Fate data does not have a predefined time limit (`null`). Cells alive at the experiment end → *surviving*; A dead cell could have a tolerant phenotype if death happens after time_limit_phenotyping.  
- **`time_limit_minimum`**: Minimum time window (minutes) starting at the beginning of experiment used to compute the minimum of each cell FRET trajectory. This minimum will be removed from all frames in FRET signal during signal_processing in analyze_trajectories.py if rescale_by_min = true.  
- **`time_limit_cutoff`**: Last timepoint included in slope/k calculations.  


---

### 🚩 Flags

This section contains boolean flags that toggle various features of the analysis and plotting. See analyzeTrajectories below to see examples of the effect of the choices.

 
| Parameter                     | Default | Description |
|--------------------------------|---------|-------------|
| `print_track_lost`             | `true`  | Print info about lost tracks |
| `subtract_mean_CTRL`           | `false` | Subtract mean of control group if `true` |
| `rescale_by_min`               | `true`  | Rescale each FRET trajectory by its minimum between 0 and `time_limit_minimum`|

---

### 🎨 Color Palettes
This section defines the color palettes used for different phenotypes and fates in plots.

| Category   | Label      | Default | Parameter                  |
|            |            | color   |                            |
|------------|------------|---------|----------------------------|
| Phenotype  | Sensitive  | red     | palette_phenotype_sensitive|
|            | Tolerant   | blue    | palette_phenotype_tolerant |
|            | Lost       | grey    | palette_phenotype_lost     |
|            | Discarded  | grey    | palette_phenotype_discarded|
| Fate       | Dead       | magenta | palette_fate_dead          |
|            | Surviving  | black   | palette_fate_surviving     |
|            | Lost       | grey    | palette_fate_lost          |
|            | Discarded  | grey    | palette_fate_discarded     |

---

### 📈 C8 Model Parameters
This section includes parameters for modeling data using a C8 model (k(t-t0)^2) defined in Roux et al., MSB 2015. Playing with these values could have an important impact on the k value and therefore on the cell phenotype ranking/prediction.

```ini
preprocessing_method = filter
initial_guess_k = 1e-4
initial_guess_t0 = 20
nan_policy = omit
method = nelder
verbose = 2
```

- **`preprocessing_method`**:  The preprocessing method applied before fitting the model.
  - `filter` → Savitzky-Golay ([see Filter Parameters])  
  - `smooth` → Moving average ([see Smooth Parameters])  
- **`initial_guess_k` / `initial_guess_t0`**: Initial parameter guess values for fitting Caspase 8 activation model (Roux *et al.*, MSB 2015).  
- **`nan_policy`**: How to handle NaNs (`omit`).  
- **`method`**: Optimization method (`nelder`).  
- **`verbose`**: Higher = more detailed output.  

For more fitting options, see [Lmfit Library docs](https://lmfit.github.io/lmfit-py/).  

---

### 📉 Slope Model Parameters
This section includes parameters related to the calculation of the slope of the FRET trajectories.

```ini
preprocessing_method = smooth
```

- Specifies the smoothing method applied as preprocessing before slope calculation:  
  - `smooth` → Moving average ([see Smooth Parameters](#-smooth-parameters))  
  - `filter` → Savitzky-Golay ([see Filter Parameters](#-filter-parameters))  

More precision in [Scipy documentation](https://docs.scipy.org/doc/scipy/reference/signal.html)
---

### 🔄 Smooth Parameters

This section configures parameters related to the smoothing of data.

```ini
nb_repeat = 2
size = 13
mode = nearest
```

- **`nb_repeat`**: Number of smoothing iterations.  
- **`size`**: Window size (number of frames to consider).  
- **`mode`**: Edge handling (`nearest`, `reflect`, `constant`, `mirror`, `wrap`).  

---

### 🧹 Filter Parameters

This section includes parameters for filtering the data.

```ini
window_length = 7
polyorder = 3
```

- **`window_length`**: Window size, must be odd.  
- **`polyorder`**: Polynomial order for Savitzky-Golay filter.  


---

### 📊 Plotting Parameters
This section configures parameters for plotting FRET trajectories.

```ini
preprocessing_method = smooth
group_by = Well
```

- **`preprocessing_method`**: Signal preprocessing before plotting (`smooth` or `filter`).  
- **`group_by`**: How data are grouped in plots (by `Well`, `Position`, `Treatment_Dose`, `Date_Treatment_Dose`).  

---

### 🎯 Ring Center (Important for microdissection only)

This section is only useful in a microdissection setting. It specifies the center coordinates for the ring. It's important to be precise as these coordinates will be used to compute each position coordinate in Palm post-flip. 

```ini
x = -63795
y = -37568
```

- Defines ring center coordinates (always negative).  
- Used for Palm position correction post-flip.  

---

### 🏆 Ranking Parameters (Microdissection only)

This section is only useful in a microdissection setting. It includes parameters for ranking different features in the analysis.

    ranking_feature = k
    The feature used for ranking, here it's k, could be NN_confidence, slope_max or slope_mean_four_last_frames. Be carefull not to make any spelling mistake.
    
    use_neuralnet_for_prediction = False 
    Boolean feature, True to launch the predictive NN, False if you want only the results from the non-overlapping method to predict cell phenotype.
    
    model_name = 1h_PANC
    Name of the model used in ranking. You must choose a already trained model in analyzed_data folder.
```ini
ranking_feature = k
use_neuralnet_for_prediction = False
model_name = 1h_PANC
```

- **`ranking_feature`**: Feature for ranking cells by (`k`, `NN_confidence`, `slope_max`, `slope_mean_four_last_frames`).  
- **`use_neuralnet_for_prediction`**: If `True`, launch predictive NN in addition to non-overlapping method, mandatory if you choose `NN_confidence` as `ranking_feature`.  
- **`model_name`**: Pre-trained model name (must exist and be trained in `path_to_Training_PP_NN_folder` which is defined in [config_glow.ini](GLOW\config_glow.ini)).  


---

### ✅ Selection Parameters (Microdissection only)
This section is only useful in a microdissection setting. It configures the number of selected cells based on predictions.
Choose a number of cells higher than the number of cells you want to isolate in case cells are not found or the trajectory is weird.

```ini
predicted_sensitive_cells_to_select = 5
predicted_tolerant_cells_to_select = 4
```

- **`predicted_sensitive_cells_to_select`**: Max number of sensitive cells to select for isolation.  
- **`predicted_tolerant_cells_to_select`**: Max number of tolerant cells to select for isolation.  
- ⚠️ If numbers exceed available cells, an error is raised: "The number of cells to be selected is higher than the number of cells in experiment, modify SelectionParameters in config file.".  


