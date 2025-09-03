# FATE-SEQ NN Reports and files generated.
This README presents all reports you can generate with FateSeqNN and the steps to generate them. It includes:
* One report after Long-term LCM
* One report between LCM and microdissection to predict future cell drug response phenotype
* One report after microdissection
* Two reports to identify the best phenotyping time and phenotype prediction method (between CNN and non-overlapping method)
* One .xlsx to combine information on all microdissected cells to be sent for RNA sequencing
* One simple .txt to keep track on the number of cells in your database. 

## During Long-term LCM
### LCM Report

### Steps to generate the LCM report and Additional files generated

![glowforlcm](doc/images/GLOWforLCM.png)



## After several LCMs
After several LCMs you are ready to identify the best phenotyping time and feature to predict the future drug response of single-cells treated with TRAIL. The best time is the soonest as possible (to avoid TRAIL impacting the naive cell state before sequencing) but also a time when several sensitive cells and tolerant cells can be identified by the non-overlapping method presented in our first study.
### Cell Systems, 2020 method

### Training PP CNN
You can also decide to use a more brut force approach to predict the future cell phenotype between LCM and microdissection. Whether because there is no known biological threshold such as the FRET threshold for Caspase 8 activity we based our non-overlapping method presented above on, or whether you want to predict more cells, we also implemented a Convolutional Neural Network to predict cell pehenotype after short-term LCM. 
 
To train our neural network for a new cell line or a new phenotyping time, please refers to [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md).

You can also decide to retrain the U-Net of cell-events pipeline. To do so, please refers to the corresponding [README](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/training_segmentation_model/README.md?ref_type=heads).
## During and after LCMM

### Report Between Short-term LCM and microdissection

### Report After LCMM


### Steps of LCMM
![glowforlcmm](doc/images/GLOWforLCMM.png)





## After several LCMM and before RNAseq

## After RNA sequencing
Not implemented yet.


## Total Cell Counter


# Understanding configurations files

## config.ini

## config_LCM.ini and config_uDIS.ini