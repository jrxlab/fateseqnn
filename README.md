# FateSeqNN

FateSeqNN is an advanced suite of software tools designed to automate cell fate prediction and report generation for [Fate-Seq](https://www.cell.com/cell-systems/fulltext/S2405-4712(20)30330-6). Fate-Seq is a Live-Cell Microscopy (LCM) pipeline (with an associated [STAR Protocol](https://www.sciencedirect.com/science/article/pii/S2666166722004804)) designed to identify, isolate and sequence predicted sensitive and predicted tolerant isogenic cancer cells to TRAIL (tumor-necrosis-factor related apoptosis inducing ligand) and identify differentially expressed genes. **This README only contains  installation instructions and a short description of the code architecture**. A entire [README](README_reports.md) is dedicated to the presentation of all the reports you can generate with Fate-Seq NN using our graphical user interfaces (GUI) and in which context. [GLOW](GLOW/README.md) (that contains all Python script to launch our GUIs) and [ScPARK](ScPARK/README.md) (contains all backend scripts) have their own README in each corresponding folder. A summary of FATE-SEQ protocol is given in given in section [Fate-Seq steps](#fate-seq-steps).

**Table of Content:**
* [Fateseq Pipeline](#fateseq-pipeline)
* [Fateseq Modes](#fateseq-modes)
    * [LCM](#lcm)
    * [LCMM](#lcmm)
    * [RNAseq Analysis](#rnaseq_analysis)
    * [Training Phenotyping Prediction Neural Network](#training-phenotyping_prediction-neural-network)

* [Installation Instructions](#installation-instructions)


FateSeq NN consists of 2  major components ([doc](doc/) only contains images for documentation and report templates):
* [GLOW](GLOW/README.md): **GUI for Live-cell Observation Workflow** contains all the scripts corresponding to our graphical user interfaces (GUI). These GUIs enable biologists to record metadata and launch [Cell-events pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) in parallel on a SLURM cluster. Cell-events pipeline is a workflow to automatically track cells over time and identify their death and division time for a specific position recorded by our microscope during LCM.
 Additional tools allow users to manually correct cell death time, generate html interactive reports with custom options for long-term live-cell microscopy (LCM) and live-cell microscopy followed by microdissection (LCMM), but also find the best experimental set-up for your cell line by comparing multiple LCM. Overall, the **global objective is to build a homogeneous single-cell multi-omic database to discover differentially expressed genes** and potential therepeutic targets.
  **See [instructions](#use-a-glow-gui-from-a-terminal) on how to launch a GUI from a terminal.**  and **[GLOW README.md](GLOW/README.md) for the description of each GUI.**
* [ScPARK](ScPARK/README.md): **Single-cell Phenotyping and Automated Report Kit** contains all the Python scripts called by GLOW to generate the reports presented in the corresponding protocol, including reports for LCM and LCMM and comparative html. We also added all R scripts to analyze the final single-cell RNAseq data, ImageJ script (in Java-based Python 2 dialect) to speed-up image analysis and death time correction, and scripts to automatically count cells in the database. See [ScPARK README](ScPARK/README.md) for more details.  ScPARK is organized in 6 components:

     * [Cell-events-pipeline](ScPARK/cell-events-pipeline/README.md) automatically tracks cell division and
cell death within the same live-cell experiment, operating on time-lapse movies
to perform cell segmentation, tracking, and feature extraction. **It has to be installed from a different Gitlab repository** 
(see [Installation Instructions](#installation-instructions)).
     * [imageJ_helpers](imageJ_helpers/README.md) contains all the helpers for ImageJ.
     * [Post Raw Data processing](ScPARK/post_raw_data_processing/README.md) includes trajectory analysis,
data aggregation, and report generation. 
     * [Phenotype Prediction](ScPARK/phenotype_prediction/README.md) gathers all scripts to predict future cell phenotype (drug response) using time series features extracted from raw images by cell-events-pipeline whether with a neural network or with the previous method presented in Meyer *et al.*, Cell Systems (2020). Predictions are used as input to produce the microdissection report. The method to retrain the NN is presented in the corresonding [README](ScPARK/phenotype_prediction/README.md).
     * [RNAseq analysis](ScPARK/rna_seq_analysis/differential_expression.R) occurs after
cells are microdissected and sequenced. The input is a cells counts matrix from the platform and we use [edgeR](https://bioconductor.org/packages/release/bioc/html/edgeR.html) to calculate differential gene expression; results are plotted as heatmaps, volcano plots, and boxplots.
     * [tests](ScPARK/tests) to test [cell-event-pipeline](ScPARK/cell-cell_event_pipeline/run_pipeline.py), 
  [analyze_trajectories](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py) and
  [validation_uDIS_setup.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/validation_uDIS_setup.py) scripts during installation.

We recommend to download our example [database](Database/) that contains a small parts of the raw and analyzed data used to illustrate our protocol (in writing) using PANC cell line. **It has to be downloaded from a Zenodo repository** (not implemented yet, see [Installation Instructions](#installation-instructions)).

Most scripts will display their usage when run with the `-h` flag, e.g.:
```
source ~path/to/fateseqnn/fateseq_venv/bin/activate
python ~path/to/fateseqnn/ScPARK/phenotype_prediction/test_and_predict/model_test.py -h
```

# Fateseq Pipeline
![fateseq_pipeline](doc/images/readme_fateseqnn.png)

# Fateseq Modes
We describe here all the steps to carry out a long-term live-cell microscopy experiment, when to use GLOW and the input and output you will generate.
## LCM
![glowforlcm](doc/images/GLOWforLCM.png)

## LCMM
![glowforlcmm](doc/images/GLOWforLCMM.png)

## RNAseq Analysis

## Training Phenotyping Prediction Neural Network
To train our neural network for a new cell line or a new phenotyping time, please refers to [ScPARK/phenotype_prediction/README.md](ScPARK/phenotype_prediction/README.md).

# Installation Instructions

1. **Ensure Python 3.10 and Google Chrome are installed:**

   Make sure you have Python 3.10 installed on your system. You can check your Python version by running:
   ```sh
   python --version
   ```
   If Python 3.10 is not installed, download and install it from the official [Python website](https://www.python.org/downloads/release/python-3100/).

   **If you are on Windows, ensure Git Bash is installed.**

   We are using plotly to generate our interactive reports that relies on Kaleido and Google Chrome. **Make sure Google Chrome is up-to-date**.

2. **Clone the repository:**
   In a Terminal opened in the folder you want to install fateseqNN in, run 
   ```sh
   git clone https://gitlab.inria.fr/jrxlab/fateseqnn.git
   cd fateseqnn
   ```

   **If you are on Windows, always use a Git bash terminal.**

3. **Download database from Zenodo into fateseqnn/Database**

4. **Create a virtual environment and activate it:**

   Linux and MacOSX:
   ```sh
   python -m venv fateseqnn_venv
   source fateseqnn_venv/bin/activate
   ```

   Windows:
   ```sh
   python -m venv fateseqnn_venv
   source fateseqnn_venv/Scripts/activate
   ```

5. **Upgrade pip:**
   ```sh
   pip install --upgrade pip
   ```

6. **Install cell-event-pipeline in ScPARK folder:**
```sh
git clone https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline.git ScPARK/cell-events-pipeline
```

7. ** Install cell-events-pipeline requirements:**
   The cell-events-pipeline pipeline requires tensorrt, which is not supported on MacOSX or Windows.
   cell-events-pipeline has more specific requirements, so it should be installed first if using.
   ```sh
   pip install -r ScPARK/cell-events-pipeline/requirements.txt   
   ```
   Another option for cell-events-pipeline is to use the Docker, see the [README](cell-events-pipeline/README.md)  

8. **Install the requirements:**
   ```sh
   pip install -r ScPARK/requirements.txt
   ```


9. **Configurate our pipeline:**
 * Open GLOW/config_glow.ini.
 * Fill all the sections to match your computational but also lab set-up.
 
 ![config_glow_annotated](doc/annotated_config_files/config_glow_annotated.png){width=600px}
 

10. **Test the installation:**
   ```sh
   pytest ScPARK/tests -v --gpu
   # Uncomment the below to test cell-events-pipeline
   # You will need to specify the model file in tests/input_files/config.ini
   # pytest tests --gpu
   ```
   
   The tests evaluate our image analysis pipeline (please see the [README](ScPARK/cell-events-pipeline/README.md) for cell-events-pipeline 
   for more information on testing that portion of the pipeline), our script to process fluorescent CFP/YFP time 
   trajectories [analyze_trajectories](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py) and our script to validate microdissection set-up [validation_uDIS_setup.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/validation_uDIS_setup.py).

 

11. **Validate microdissection set-up:**

## Running FateSeqNN
Please see [GLOW](GLOW/README.md) for how to launch the pipeline.

The cell-events-pipeline pipeline runs on a [SLURM cluster](https://slurm.schedmd.com/overview.html).
if you run `launch_cell_event_pipeline.py` without a SLURM cluster, the necessary
`config.ini` and `config_LCM_plot.ini` files will still be created, as will the SLURM script files. You can later run these
via `sbatch <script>`.

When you want to rerun the pipeline, having already run it once, create the new folder with the `metadata.xlsx` inside
BEFORE launching the pipeline (instead of renaming the already run pipeline).



## Use a GLOW GUI from a terminal
 * Go to FateSeqNN repository.
 * Open a terminal
 * Run:
```sh
   source fateseq_venv/bin/activate
   python GLOW/NameOfGUI.py 
   ```


## Run a FateSeqNN ScPARK .py script on terminal
 * Go to FateSeqNN repository.
 * Open a terminal
 * Run:
```sh
   source fateseq_venv/bin/activate
   python path/to/.py --options if necessary
   ```


## Testing
Unit tests are set up for various tasks in [tests](ScPARK/tests) and continuous
integration tests (CI/CD) are set up in Gitlab. Currently we have unit tests
for analyzing trajectories and cell-events-pipeline; the latter is run via `pytest tests --gpu` on a GPU-enabled machine (i.e. not in CI).

To test scripts in `GLOW`, run them and verify behavior.

To test html outputs, use [Diffchecker](https://www.diffchecker.com/text-compare/)

## Fate-seq steps

### Fate-seq step-by-step

![fateseq_pipeline_PROTOCOL](doc/images/Fate-seq_PIPELINE.png)

### Zoom on Short-term LCM & microdissection (LCMM)

Graphical Abstract from Bian et all, 2022, STAR Protocol:

![FateseqNN_graphic_abstractBIanSTARProtocol](doc/images/LCMM_from_bian_star_protocol.jpg)


## Troubleshooting
* Remember to check that the virtual environment is activated; unusual problems crop up when this is not the case.
* When you run the pipeline, logs/ and scripts/ directories show you what was actually run; to re-run a script, simply
navigate to the scripts directory, find the script you want to run (e.g. `readJsons_slurm_script.sh`) and type `sbatch readJsons_slurm_script.sh`
* To check on jobs, type `squeue`. When something failed, you will see something like the below:
   ```
   JOBID PARTITION     NAME     USER ST       TIME  NODES NODELIST(REASON)
   9103   main     emailPlo   jrxlab PD       0:00      1 (DependencyNeverSatisfied)
   ```
   To further investigate, use the following command where the <jobid> is the first column of the above
   `scontrol show job <jobid>`.  For the above this would be `scontrol show job 9103`.
   That command gives output like the below (with other lines omitted):
   ```
   JobId=9103 JobName=emailPlotse=1G MinTmpDiskNode=0
   UserId=jrxlab(1002) GroupId=jrxlab(1002) MCS_label=N/A
   Priority=4294901674 Nice=0 Account=(null) QOS=normal
   JobState=PENDING Reason=DependencyNeverSatisfied Dependency=afterok:9102(failed),afterok:9101(unfulfilled)
   .
   .
   .
   WorkDir=/home/jrxlab/Workspace/02-Analysed_data/Image_analysis/20231130_LCM_DLD_BB6_TRAIL
   StdErr=/home/jrxlab/Workspace/02-Analysed_data/Image_analysis/20231130_LCM_DLD_BB6_TRAIL/log/emailPlots-9103.err
   .
   .
  ```
  Here we see that this job didn't launch due to another job, 9102, failing. We also see which directory
  we were running in. To see the error, navigate to the log directory for that experiments

  `cd /home/jrxlab/Workspace/02-Analysed_data/Image_analysis/20231130_LCM_DLD_BB6_TRAIL/log/`
  Then look at the output of the failed job (remember, the failed job is 9102)

  `cat *9102*`
