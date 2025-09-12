# Post Raw Data processing

Post Raw Data processing contains all script to generate our reports after running cell-events pipeline of each position. This module consists of four major components:

* **Data aggregation:** 
    * [read_jsons.py](data_aggregation/read_jsons.py) script for reading all the JSONs in an experiment and
    extracting the FRET ratio and saving as a pickle (pkl). [read_json.py](data_aggregation/read_json.py)
    opens .json created by cell-events-pipeline and only keeps the FRET trajectories and the centroid coordinates of the last frame of each cell. Save these info into a .pkl in the parent folder.
    * [json_features_to_npz.py](data_aggregation/json_features_to_npz.py) script for gathering
    the features of interest from the JSONs into an npz for the neural net 
    training/testing. This script is used to create the NN dataset training by flattening the 23 time features into a 2D matrix (f1[t0],f1[t1],f1[t2],...f2[t0],f2[t1], etc).

![Flatten_matrix](GLOW/doc/images/report_generation_data_flatten.png){width=600px}

* **Traj. Analysis:** the module [analyze_trajectories.py](traj_analysis/analyze_trajectories.py) is
used by multiple pieces of the software suite to process the FRET trajectories,
smoothing and then calculating the k of the C8 model and the maximum slope.
[analyze_trajectories.py](ScPARK/traj_analysis/analyze_trajectories.py)
Open the .pkl containing the raw FRET signal for each cell, process the FRET signal according to the parameters of config_plot.ini and compute different features such as C8 model parameters and the FRET slopes.
Be careful in config_plot.ini as a lot of parameters have an important effect on signal quality.

![Signal_processing_efects](GLOW/doc/images/jrxlab_signal_processing_comparison.png){width=600px}


* **Report generation:** is divising into two folders:
    * **LCMM reports:** focuses onf generating reports exclusively for LCM and LCMM. LCM report generation operates on the pkl file of FRET  ratios and produces an [interactive report](report_generation/LCMM_reports/interactive_LCM_plot.py) in [HTML](report_generation/LCMM_reports/generate_LCM_html.py) via Plotly and a static [PDF report](report_generation/LCMM_reports/LCM_pdf_plot.py). 
        The script [interactive_LCM2uDIS_outputs](report_generation/LCMM_reports/interactive_LCM2uDIS_outputs.py) generates a report for microdissection by first calling [model_predict](phenotype_prediction/test_and_predict/model_predict.py) to predict cell phenotypes and save them in a pkl and then [LCM2uDIS_plot.py](report_generation/LCMM_reports/LCM2uDIS_plot.py) that will generate the LCM2uDIS interactive html report using jsons, tiff annoated masks, and raw czi data for each position. This html report contains the experiment metadata (cell line, experimentalist, date, drug dose, etc), fret trajectories (raw and processed), cell predicted phenotypes and last frame polarized channel with its annotated segmentation mask, flipped after LCM. Each field/position coordinates post-flip is saved in `palm_output.txt` and can be uploaded in Palm (Zeiss microdissection software) to retrieve each position after flip, just before microdissection. This script also generates `cell_selection.xlsx` in the analyzed data folder for the biologist with each cell selected for microdissection. Once microdissection is over, the experimentalist must fill `cell_selection.xlsx` "Selected" and "96_Well Plate" columns. The script [pdf_LCMM_final_report](report_generation/LCMM_reports/pdf_LCMM_final_report.py) generates a final pdf report with the cells selected for RNAseq after microdissection using `cell_selection.xlsx`. 

        As all LCM and LCMM report generation scripts call [analyze_trajectories.py](traj_analysis/analyze_trajectories.py) to process FRET signal, they also require a configuration file with all parameters for both signal processing and report generation. Two templates of this configuration file are available in [config_files_template](report_generation/LCMM_reports/config_files_template/) folder, one corresponding to a Long-term LCM set-up ([config_LCM_plot.ini](report_generation/LCMM_reports/config_files_template/config_LCM_plot.ini)) and one for a LCMM ([config_uDIS_plot.ini](report_generation/LCMM_reports/config_files_template/config_uDIS_plot.ini)). Both contain the same parameters but with different values according to the type of experiment (LCM or LCMM). A description of these parameters is given in [ScPARK README](ScPARK/README.md).

        Four scripts are key:

        * [interactive_LCM_plot.py](report_generation/LCMM_reports/interactive_LCM_plot.py)
            Take a .pkl, a config_plot.ini and a group_by (default = Well) and create an .html and a .pdf report in the same parent folder containing the experiments data, the FRET trajectories colored according to the phenotype and the fate, the violin plot of the k value and the scatter plot of the two FRET slopes for each group. This report also contain a tab for each feature across the group_by (for instance a tab is dedicated to the k value across all Wells).
        * [LCM2uDIS_plot.py](report_generation/LCMM_reports/LCM2uDIS_plot.py)
            Take a metadata...EndFrame.xlsx & a config_uDIS_plot.ini to generate an html report in the analyzed_data folder containing all the experiment info, the predicted phenotype of each cell and their value for the 4 key features (k, NN_confidence, slope_max and slope_mean). For each position containing cells predicted tolerant or sensitive, a tab gives also the last frame before and after  ring flip and the corresponding sequence annotations. It also creates the palm_output.txt to be uploaded in Palm to find all the positions post-flip. Finally, it also create date_time_of_treatment_cell_selection....xlsx to be completed by the biologist during microdissection to have a track of all cells sent for RNAseq.
        * [pdf_LCMM_final_report.py](report_generation/LCMM_reports/pdf_LCMM_final_report.py)
            Takes the completed date_time_of_treatment_cell_selection....xlsx after the microdissection to create a pdf final_report to count the selected cells for rnaseq and their place on the 96-well plate.
        * [interactive_LCM2uDIS_outputs.py](report_generation/LCMM_reports/interactive_LCM2uDIS_outputs.py)
            Run read_json to create a pkl, run test_model to get the prediction, run microdissection_plot to get the html report

    * **comparison_across_experiments:** is used to generate reports that compare several LCM experiments together, wheter to identify optimal phenotyping time window or feature ([compare_LCM_conditions_plot.py](report_generation/comparison_across_experiments/compare_LCM_conditions_plot.py)) or during phenotyping neural network training ([nn_result_plot.py](report_generation/comparison_across_experiments/nn_result_plot.py) plots in html the comparative results between the NN and the non_overlapping method during training and testing using prediction.pkl created by [test_model.py](prediction/test/model_test.py)).



* **Data Mining:** contains script to count the number of cells in the database according to cell line but also scripts to compare feature of cell death initiation between sister cells during long-term LCM. [cell_count_in_database.py](ScPARK/data_mining/cell_count_in_database.py)  generates  `cell_count.txt` directly in database folder, a txt that contains the number of cells analyzed in your database per type of experiment (LCM or LCMM) and by cell lines. [analyze_sister_cell_correlation.py](ScPARK/data_mining/analyze_sister_cell_correlation.py)  reconstructs cell lineage and compare slope value of CFP/YFP ratio (quantitative feature of cell apoptosis initiation by TRAIL) between sister cells, random cells and same cell right after division and 3h afterwards.








