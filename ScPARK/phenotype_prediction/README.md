# Phenotype Prediction

There are two modalities possible for prediction. The baseline methodology is 
published in Cell Systems 2020. The newer version is a neural net trained
on a larger set of extracted features.

## Cell Systems 2020 method
To predict cells based on the Cell Systems 2020 method, first a number
of experiments must be run with the exact same conditions. Based on these
experiments, the user selects the number of "top outliers" and number of
"bottom outliers" of the FRET trajectories. 
These are the number of putatively sensitive/putatively 
tolerant cells that can be reliably chosen, i.e. that lie outside the range
of possibilities for the other class.

The FRET trajectories are usually taken as the trajectory of the feature
`avg(CFP⊖bckgnd÷YFP⊖bckgnd)`. This is the feature that is read and saved to
a pickle data frame in the function [read_jsons.py](../post_processing/data_aggregation/read_jsons.py). 

This pickle file is then processed via [analyze_trajectories.py](../post_processing/analysis/analyze_trajectories.py). The
trajectories are smoothed and certain ranking features are calculated, 
such as the mean slope on the last four frames, the maximum slope achieved, or the k for the fit of the
C8 model. 

Having determined from the previous experiments what the number of "top outliers"
and "bottom outliers" ought to be, and which ranking feature to use, the
user can run [microdissection_plot](../post_processing/report_generation/interactive_plot.py) 
on the experiment meant for microdissection,
sending in the outlier parameters and the ranking feature. The software will
show the user which cells to microdissect based on their FRET trajectory (i.e.
which cells are the outliers in the current experiment). The parameters are set
via the `config_plot.ini` file, which is an input to script; the other input
is the metadata.xlsx file indicating where to find the results of the pipeline.

In practice, these values are added as columns in the data frame alongside the 
neural net confidence score, explained below, and the ranking feature can be any of these.
The code that adds these to the data frame is in [model_test](test/model_test.py); the 
pipeline will automatically call this method when asked to produce the microdissection report.

## Neural Net method
Training the neural net requires a number of steps:

1. Create the dataset you wish to train on. 
2. Using crossfold validation, choose the hyperparameters that are best for this dataset.
3. Train the model with the chosen parameters and store in `/Database/training_phenotype_prediction_NN`

Testing (in [model_test](test/model_test.py)) uses a saved model and writes the neural net confidence rankings to 
a pkl file that is read by [microdissection_plot](../post_processing/report_generation/interactive_plot.py).
As explained above, [model_test](test/model_test.py) will also write the other ranking features into
the pkl file.

There are a number of pretrained models in `/mnt/nas/02_Analyzed_data/Image_analysis/datasets`
See the README in that folder for details.

### Training a new model
To train a new model, first be sure that cell-events pipeline has been run on all the dates you want to include.
 1. Create your training folder, where you want your training datasets to be saved. In the following, we will call it **Training_PP_NN_folder** in the following document but you can name it as you wish.
 2. Define *final_time_frame* in section **PhenotypePrediction** in [config_glow.ini](../GLOW/config_glow.ini), *path_to_training_PP_folder* in **Paths** with the path of the folder you just have created and **TrainingNNFolds** section with the dates of the Long-term LCM you want to use as testing during cross-validation by leave-one-out. *final_time_frame* is the biggest
 phenotyping time you want to consider. For instance if you want to train your model for three phenotyping times  (ex: 50 min, 1h and 1h30)
 to compare them but your phenotype ground truth will be computed at 6 hours (120 frames), we recommend using 120.
 3. Create *filter_criteria_training_set.xlsx*, an excel file with all LCM dates you want to include in your training set and save it in Training_PP_NN_folder. It contains four columns: 'Date' (format: YYYY-MM-D), 'Wells' (separated with coma, without space), 'Control Wells' and 'Cell Line'.
 4. Use [create_npz_training_inputs.py](train_NN/create_npz_training_inputs.py) to 
generate *dataset_{final_time_frame}.npz* and *dataset_fret_{final_time_frame}.pkl* in each LCM folder you wish to include in your training set.
```
python ScPARK/phenotype_prediction/train_NN/create_npz_training_inputs.py --path_to_excel path/to/Training_PP_NN_folder/filter_criteria_training_set.xlsx

```
 5. (Optionnal) Use [prepare_data_augmentation.py](train_NN/prepare_data_augmentation.py) to generate an augmented dataset by using control well trajectories and taking samples of trajectories.
 6. Use [filter_remove_duplicates.py](../ScPARK/post_raw_data_processing/data_aggregation/filter_remove_duplicates.py) to create a unique .npz for all the training set (including augmented datasets too) with all trajectories cut at a defined phenotype prediction time that we call *last_frame*. In the following, last_frame = 17 (51 min). If you want to augment your dataset by using shifting trajectories and control trajectories, run
```
 python ScPARK/phenotype_prediction/train_NN/filter_remove_duplicates.py --filter_criteria_xlsx_file path/to/Training_PP_NN_folder/filter_criteria_training_set.xlsx --name Training_PP_NN_folder --last_frame 17 --augment_data 
```

else:
```
 python ScPARK/phenotype_prediction/train_NN/filter_remove_duplicates.py --filter_criteria_xlsx_file path/to/Training_PP_NN_folder/filter_criteria_training_set.xlsx --name Training_PP_NN_folder --last_frame 17
```

 7. First carry hyperparameter testing with [train_and_evaluate_model.py](train/train_and_evaluate_model.py) that will evaluate model accuracy and other metrics for each corresponding architecture during a stratified 5 fold validation. Repeat the process several times to check metrics consistency across architectures. This script will generate stratified_5_fold_train_{Training_PP_NN_folder}_{last_frame}.xlsx in your training folder. This .xlsx contains different metrics obtained for each fold, their mean and standard deviation. Choose one architecture.
```
 python ScPARK/phenotype_prediction/train_NN/train_and_evaluate_model.py --name Training_PP_NN_folder --last_frame 17
```

 There are two modes to training: hyperparameter testing and final model train.
Currently, hyperparameter testing only tests different layer configurations :
* (256,256),
* (512,256),
* (512, 512, 512, 512),
* (1024, 512, 256),
* (1024, 512, 256, 128, 64),
* (1024, 1024),
* (2048, 1024),
* (512, 1024, 512),
* (256, 512, 256, 128),
* (1024, 256, 128),
* (512, 256, 128, 64, 32, 16, 8).

Learning rate and dropout rate are set to specific values, which were found to outperform
other possibilities. However, in the future, one could test more hyperparameters; there is software,
such as Optuna, that automates this process. We also have not added Gaussian data augmentation back in,
and this can also be tested.

The hyperparameter testing is written out as text and via [Tensorboard](https://pytorch.org/tutorials/recipes/recipes/tensorboard_with_pytorch.html). You can display the different runs via `tensorboard --logdir=runs` and 
you can click the hparams tab to see different graphs. You can export to a csv (and then load into Excel or
Google sheets) by first clicking the hparams tab then scrolling down and clicking the Download button on the bottom left of the screen. 


 8. Create fold sets to carry x_fold cross validation with [create_folds.py](train_NN/create_folds.py) . We use 5 replicates of LCM for PANC from July 2024, 3 for SW from january 2025, 5 for HPAF from march 2025 and 5 for DLD from november 2023.
```
 python ScPARK/phenotype_prediction/train_NN/create_folds.py Training_PP_NN_folder --last_frame 17
```

This will generate a new npz and .pkl for each fold for the cross validation by removing all cells from each corresponding LCM in **TrainingNNFolds** section in config_glow.ini.

 9. Use [train_fold.py](train_NN/train_folds.py)  to train the NN model with the chosen layers (which defines the architecture of the NN model) for all the folds, then test each model on the LCM date that was left out during fold creation and plot the result in an .html for each fold.
 ```
 python ScPARK/phenotype_prediction/train_NN/train_folds.py Training_PP_NN_folder --last_frame 17 --layers 512,256
```
 In short, this script will create a folder *cross_validation_model_{Training_PP_NN_folder}_{last_frame}_{layers}* in Training_PP_NN_folder. Then for each fold, it will :
* i) use [train_and_evaluate_model.py](train/train_and_evaluate_model.py) to train the NN model with the layers you want using the corresponding training set and save it into a *model_{Training_PP_NN_folder}_ fold_{fold_number}_ {last_frame}.pth* in the new folder.
* ii) create a corresponding *config_UDIS_plot_fold_{fold_number}.ini* containing the name of your trained model.
* iii) test this model of the left-out LCM experiment by using [test_model.py](test_and_predict/model_test.py). 
* iv) evaluate the accuracy of the prediction using our method from [Cell Systems, 2020](#cell-systems-2020-method). All these predictions will be save in *predictions_{Training_PP_NN_folder}_ fold_{fold_number}_{last_frame}.pkl*.
* v)call [nn_results.py](../ScPARK/post_raw_data_processing/report_generation/comparison_across_experiments/nn_results.py) to generate *predictions_{Training_PP_NN_folder}_ fold_{fold_number}_{last_frame}.html*, an html report to compare the methods for each fold.

10. Train your final model using all the training dataset with 
```
 python ScPARK/phenotype_prediction/train_NN/train_and_evaluate_model.py --name Training_PP_NN_folder --last_frame 17 --layers 256,512 --saving_model_directory final_model
```
and generate your final model in Training_PP_NN_folder/final_model/model_{Training_PP_NN_folder}_{last_frame}.pth

11. Save your model name in [config_uDIS_plot.ini](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_uDIS_plot.ini) and [config_LCM_plot.ini](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_LCM_plot.ini)  templates. 

**You are now ready to start LCM&M!!**


 If you wish to train and test a specific model outside the cross-validation: 
 
 After training each fold model with [train_and_evaluate_model.py](train_NN/train_and_evaluate_model.py) with the architecture you want, test your final model and compare it to our previous method with [model_test.py](test/model_test.py) code. 
 Be sure you have specified the model you want to use in the input `.ini` file.
 This will write out pkl files saved with the model name. To visualize the results, run
 [nn_results.py](../ScPARK/post_raw_data_processing/report_generation/comparison_across_experiments/nn_results.py).

If you wish to add controls augmented at 1h, 2h, etc, run the pipeline that way as well. First copy over the `metadata.xlsx` 
to an appropriately named folder in `/mnt/nas/02_Analyzed_data/Image_analysis/augmented`, e.g. `20240719_1h`.
Then edit the file to only include the control wells (delete the other rows). Then launch the pipeline, with
the start frame and end frame set appropriately (20 for 1h, stopping at 140, 40 for 2h stopping at 160 etc).

Whether a regular pipeline run or augmented run, once the pipeline is finished, run the script [json_features_to_npz](../post_processing/data_aggregation/json_features_to_npz.py)
within the date's folder (and any augmentation folders) so that the files `dataset.npz` and `dataset_fret.pkl` exist. 
Because this step takes some time, usually the last frame here is set to 40, so we can subset from it. 

The npz file consists of 3 keys: `features`, `labels`, and `uids`. 

**Features**

The features we're currently using are:
"CFP⊖bckgnd", "avg(CFP⊖bckgnd÷YFP⊖bckgnd)", "Edginess", "POL", "POL entropy", "YFP⊖bckgnd", "area",
"area_convex", "axis_major_length", "axis_minor_length", "feret_diameter_max", "inertia_tensor",
"perimeter_crofton"
The vast majority of these are calculated by scikit-image. See 
[their documentation](https://scikit-image.org/docs/stable/api/skimage.measure.html) for a detailed explanation
of how they are calculated.

The features are flattened into a matrix. All the features at frame 0 are flattened (certain features such as
Edginess are actually matrices), followed by the flattened features for frame 1, frame 2, etc. There are 23 
flattened features per frame; so for instance, if the first column is CFP at frame 0, the 24th column is CFP at frame 1, and the 47th column is CFP at frame 2.

![Features as matrix](doc/images/features.png)

**Labels** 

The labels are the phenotype based on the time of death. Because the sensitive class (i.e., 
dead by time of phenotying) is rarer, we assign it
the positive label of 1. The tolerant class is assigned a label of 0.

We have briefly experimented with having an ambiguous class of 2 for when the time of death and the `k` 
at time of phenotyping disagree; for now, binary classes were deemed simpler but we may come back to this. 

**UIDs**

The uids are date_position_cellid, with augmented hours added as `1h` `2h` etc and augmented time sampling added as `t1` `t2` etc.
For example, the UID `20230427_P1_8` indicates the date of 2023-04-27, the position of `P1`, and the cell id of `8`. An example of augmented time UID looks like `20240724_P24_6_t4`, indicating a time step of +4 frames. An augmented hours UID is `20230503_P3_21_5h` indicating the cell taken from date `2023-05-03`, position `P3`,
and cell id `21`, where the pipeline was run starting 5 hours later than the normal time. Finally the 
hour augmented data can also be time augmented; an example is `20240228_P22_13_6h_t2`, indicating the cell
taken from date `2024-02-28`, position `P22`, cell id `13`, where the pipeline was run starting 6 hours later,
and then the time step artifically advanced by +2 frames.

### Preparing the data
Specify the data you want to use for training with an Excel file, listing the
date in the first column and the wells to use in the second column (example in [doc/file_examples/training_phenotype_prediction_NN/filter_criteria_HeLa_PANC_DLD_SW_HPAF.xlsx](doc/file_examples/training_phenotype_prediction_NN/filter_criteria_HeLa_PANC_DLD_SW_HPAF.xlsx))
The script [filter_remove_duplicates](ScPARK/phenotype_prediction/train_NN/filter_remove_duplicates.py)
takes this in as an argument, along with `name`, `last_frame`, and optionally `--augment_data`.

The parameter `name` is for output, but it is also used to add data. For example, if
you wish to add data to the dataset `1h_HeLa_PANC_DLD_SW_augment`, you would send this in 
as the name and the software will add to the already created `npz` and `pkl` files in the
Training_PP_NN_folder folder. 
This function saves the processed datasets and metadata to disk under 
dataset_train_{name}_{last_frame}.npz and dataset_fret_{name}_{last_frame}.pkl.

```shell
source ~/Workspace/01-Software/fateseq/venv/bin/activate
python ~/Workspace/01-Software/fateseq/post_processing/data_aggregation/filter_remove_duplicates.py filter_criteria_HeLa_PANC_DLD_SW.xlsx 1h_HeLa_PANC_DLD_SW_augment 20 --augment
```

If those files with that `name` don't already exist, all files will be read again in order to create the 
dataset. NB: this can take a long time depending on the number of dates you're including. 

The parameter `--augment_data` augments both via the `augmented` directory (control wells stepped at 1h, 2h, etc)
and via artificial augmentation taking time step 1,2,3,4,5. If the time steps aren't there (for instance if
last frame is already 40 from the individual npz and you are training this at last_frame 40) then this augmentation
won't happen.

### Choose hyperparameters
After creating the desired training dataset, the next step is to choose the hyperparameters
via [train_and_evaluate_model](train/train_and_evaluate_model.py)

There are two modes to training: hyperparameter testing and final model train.
Currently, hyperparameter testing only tests different layer configurations.
Learning rate and dropout rate are set to specific values, which were found to outperform
other possibilities. However, in the future, one could test more hyperparameters; there is software,
such as Optuna, that automates this process. We also have not added Gaussian data augmentation back in,
and this can also be tested.

The hyperparameter testing is written out as text and via [Tensorboard](https://pytorch.org/tutorials/recipes/recipes/tensorboard_with_pytorch.html). You can display the different runs via `tensorboard --logdir=runs` and 
you can click the hparams tab to see different graphs. You can export to a csv (and then load into Excel or
Google sheets) by first clicking the hparams tab then scrolling down and clicking the Download button on the bottom left of the screen. 

### Train and test final models
Once the best layer configuration is selected, it's time to train the final models. In order to accurately
test, we do leave-one-out five fold validation on the July datasets. The code [create_folds.py](train/create_folds.py) takes in the full dataset and creates the five folds, excluding the July 9, 2024 dataset from the
first fold, the July 11, 2024 dataset from the second fold, the July 17, 2024 dataset from the third fold,
the July 19, 2024 dataset from the fourth fold, and the July 24, 2024 dataset from the fifth fold. DO NOT
TEST A DATASET WITH A MODEL TRAINED ON THAT SAME DATA. So "fold_1" always excludes July 9 and July 9 should only
be tested on fold_1; "fold_2: always excludes July 11 and July 11 should only be tested on fold_2; etc. 
It should be obvious if you mess this up, because you should have nearly 100% accuracy. 

After training each five fold model, test using the [model_test.py](test/model_test.py) code. 
Be sure you have specified the model you want to use in the input `.ini` file.
This will write out pkl files saved with the model name. To visualize the results, run
[nn_results.py](../post_processing/report_generation/nn_results.py). You can also get a text display
of average accuracy and precision using [calc_score.py](../utilities/calc_score.py). 

### Example
Here is an example of all the steps. Here we're creating an augmented dataset of all the PANC experiments, at one hour:
```shell
source ~/Workspace/01-Software/fateseq/venv/bin/activate

python ~/Workspace/01-Software/fateseq/post_processing/data_aggregation/filter_remove_duplicates.py /mnt/nas/02_Analyzed_data/Image_analysis/datasets/filter_criteria_PANC.xlsx 1h_PANC_augment 20 --augment_data

# Once completed, two new files have been created in /mnt/nas/02_Analyzed_data/Image_analysis/datasets: 
# dataset_train_1h_PANC_augment.pkl and dataset_train_1h_PANC_augment.npz

python ~/Workspace/01-Software/fateseq/prediction/train/train_and_evaluate_model.py --name 1h_PANC_augment

# This randomly scrambles the data to evaluate different layer configurations. It reports Fold results;
# these are NOT the same folds as for the final testing!
# Write down the best layer configuration and split for final testing

python ~/Workspace/01-Software/fateseq/prediction/train/create_folds.py 1h_PANC_augment

# This creates the _fold_1, _fold_2 etc npz files in the datasets folder

python ~/Workspace/01-Software/fateseq/prediction/train/train_and_evaluate_model.py --name 1h_PANC_augment_fold_1 --layers "1024,1024" 
python ~/Workspace/01-Software/fateseq/prediction/train/train_and_evaluate_model.py --name 1h_PANC_augment_fold_2 --layers "1024,1024"
python ~/Workspace/01-Software/fateseq/prediction/train/train_and_evaluate_model.py --name 1h_PANC_augment_fold_3 --layers "1024,1024"
python ~/Workspace/01-Software/fateseq/prediction/train/train_and_evaluate_model.py --name 1h_PANC_augment_fold_4 --layers "1024,1024"
python ~/Workspace/01-Software/fateseq/prediction/train/train_and_evaluate_model.py --name 1h_PANC_augment_fold_5 --layers "1024,1024"

# In this case 1024,1024 was the best layer configuration. We need to train all the five folds (remember 
# these are DIFFERENT from the other folds - these are the leave one July experiment out folds.

# To test, we need to modify the input config ini file so that the model name is correct. In this case
# we go into each folder and modify the line `model_name` to be 1h_PANC_augment_fold_1 for the Jul 9, 
# 1h_PANC_augment_fold_2 for July 11, 1h_PANC_augment_fold_3 for July 17, 1h_PANC_augment_fold_4 for July 19, 
# and 1h_PANC_augment_fold_5 for July 24. This needs to be done in a text editor and saved to a file.
# Here I've called in config_plot_train.ini 

python ~/Workspace/01-Software/fateseq/prediction/test/model_test.py /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240709_LCM_PANC_KC8_TRAIL /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240709_LCM_PANC_KC8_TRAIL/config_plot_train.ini

python ~/Workspace/01-Software/fateseq/prediction/test/model_test.py /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240711_LCM_PANC_KC8_TRAIL /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240711_LCM_PANC_KC8_TRAIL/config_plot_train.ini 

python ~/Workspace/01-Software/fateseq/prediction/test/model_test.py /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240717_LCM_PANC_KC8_TRAIL /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240717_LCM_PANC_KC8_TRAIL/config_plot_train.ini 

python ~/Workspace/01-Software/fateseq/prediction/test/model_test.py /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240719_LCM_PANC_KC8_TRAIL /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240719_LCM_PANC_KC8_TRAIL/config_plot_train.ini

python ~/Workspace/01-Software/fateseq/prediction/test/model_test.py /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240724_LCM_PANC_KC8_TRAIL /mnt/nas/02_Analyzed_data/Image_analysis/2024/20240724_LCM_PANC_KC8_TRAIL/config_plot_train.ini 

# This writes pkl files to the test directory. You can visualize these with nn_results_plot or get average
# results with the below:

python ~/Workspace/01-Software/fateseq/utilities/calc_score.py 1h_PANC_augment

```
