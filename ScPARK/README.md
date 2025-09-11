# ScPARK: Single-cell Phenotyping and Automated Report Kit

ScPARK is a software designed to automate live-cell microscopy image analysis and generate several types of post-experiment report to help experimentalists choose the best experimental set-up for their chosen cell line, identify cell single-cell drug response (phenotype) and more importantly build a consistent single-cell multi-omic database. 


xx add graphic of spark architecture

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
     * [training NN part](ScPARK/phenotype_prediction/train_NN/) to retrain our Neural Network.
     * [testing and predicting](phenotype_prediction/test_and_predict/) to use the Neural Network and our previous method to predict cell fate before microdissection.
 * [RNAseq analysis](rna_seq_analysis/differential_expression.R) occurs after
cells are microdissected and sequenced. The input is a cells counts matrix from the platform and we use [edgeR](https://bioconductor.org/packages/release/bioc/html/edgeR.html)
to calculate differential gene expression; results are plotted as heatmaps,
volcano plots, and boxplots.
 * [tests](tests) to test [cell-event-pipeline](ScPARK/cell-cell_event_pipeline/run_pipeline.py), 
  [analyze_trajectories](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py) and
  [validation_uDIS_setup.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/validation_uDIS_setup.py) scripts during installation.


## Algorithms
### U-Net and signal processing for cell tracking and cell-events detection
### Signal processing for CFP/YFP trajectory analysis
### CNN for phenotype prediction
1. Data concatenation
2. Rescale
3. CNN
4. Outlayers identification

Training procedure is described in [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md).

### Produce an LCM report
### Produce outputs between short-term LCM and microdissection
### Produce an LCMM report


## Data Mining



## ⚙️ Configuration files
### Configuration of cell-events-pipeline

### Configuration of fluorescent signal processing during report generation