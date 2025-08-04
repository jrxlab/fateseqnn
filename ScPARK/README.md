# ScPARK: Single-cell Phenotyping and Automated Report Kit

ScPARK is organized in 6 components:

     * [Cell-events-pipeline](ScPARK/cell-events-pipeline/README.md) automatically tracks cell division and
cell death within the same live-cell experiment, operating on time-lapse movies
to perform cell segmentation, tracking, and feature extraction. **It has to be installed from a different Gitlab repository** 
(see [Installation Instructions](#installation-instructions)). See [Cell-events-pipeline README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/README.md?ref_type=heads) for more details.
     * [imageJ_helpers](imageJ_helpers/README.md) contains a java script to open at the same time both .czi raw images and annotated segmentation mask for a selected position with ImageJ.
     * [Post Raw Data processing](ScPARK/post_raw_data_processing/README.md) includes trajectory analysis,
data aggregation, and report generation. In trajectory analysis, various
filtering or smoothing techniques can be applied to a fluorescent time trajectory feature
of choice, usually the FRET ratio. Smoothed trajectories are then modeled and
model parameter k and the maximum slope are calculated; these are used for
identify outliers indicative of drug-sensitive and drug-tolerant cells.
Data aggregation involves reading the JSON files per film and aggregating into
one pkl file of FRET ratios per experiment, or aggregating into one npz file
per experiment with morphological features that are used for the neural network. It also contains helpers to use our datasets with Matlab. 
Report generation operates on the pkl file of FRET ratios and produces an
interactive report in HTML via Plotly and a static PDF report. Additional
software generates a report for microdissection from the prediction (below) and
from the json, tiff, and raw czi data.  
     * [Phenotype Prediction](ScPARK/phenotype_prediction/README.md) consists of two separate modules. The
[neural net](ScPARK/phenotype_prediction/easidrug_nn_model_train.py) software operates on a bevy
of features extracted from the microscopy images, including FRET ratios,
flourescence, and morphological characterisits. Earlier scripts predict cell
fate based on the model parameters on FRET ratio calculated during post
processing. Predictions are used as input to produce the microdissection report. This folder is divided into a [training NN part](ScPARK/phenotype_prediction/train_NN/) and [testing and predicting](ScPARK/phenotype_prediction/test_and_predict/) cell fate.
     * [RNAseq analysis](ScPARK/rna_seq_analysis/differential_expression.R) occurs after
cells are microdissected and sequenced. The input is a cells counts matrix from the platform and we use [edgeR](https://bioconductor.org/packages/release/bioc/html/edgeR.html)
to calculate differential gene expression; results are plotted as heatmaps,
volcano plots, and boxplots.
     * [tests](ScPARK/tests) to test [cell-event-pipeline](ScPARK/cell-cell_event_pipeline/run_pipeline.py), 
  [analyze_trajectories](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py) and
  [validation_uDIS_setup.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/validation_uDIS_setup.py) scripts during installation.