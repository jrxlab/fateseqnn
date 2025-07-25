# Matlab Utilities

Matlab utilitie is a set of scripts to tranform several output from fateseqNN into files that matlab is able to read.
* [pkl2tsv](pkl2tsv.py) reads a given pickle file containing FRET trajectories and apply the same pre-processing than in Roux, MSB2015.
* [pkl2xlsx](pkl2xlsx.py) takes the folder of the expriment you want to extract information from along with the features you want to check and create a xlsx combining the features values and metadata_EndFrameXX.xlsx from all positions into a single xlsx with the same name than the pickle corrected.

To launch pkl2xlsx.py from terminal, run :

```
 python3.10 /home/jrxlab/Workspace/01-Software/fateseq/post_processing/matlab_utilities/pkl2xlsx.py --folder_path /mnt/nas/02_Analyzed_data/Image_analysis/2025/20250318_LCM_HeLaSG_RSL3 --features_to_extract "avg(YFP⊖bckgnd÷RFP⊖bckgnd)" 'area'
```

For pkl2tsv:

It takes as input two config files:
 * exp_to_analyse_config_path = 'path/to/config_pkl2tsv.ini' to define the saving folder and the pkl to transform into tsv.

 * config_path_process_traj = 'path/to//config_plot.ini'  to define  the preprocessing parameters.
 
 Modify it at line 185 of pkl2tsv.py.