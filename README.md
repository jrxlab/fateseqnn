# FateSeqNN
<!--
https://www-nature-com.insb.bib.cnrs.fr/articles/s41596-025-01231-y
-->
tests
lJKSFAHOQUEFPOIujf

 **FateSeqNN** is an advanced suite of software tools designed to automate cell fate prediction and report generation for [Fate-Seq](https://www.cell.com/cell-systems/fulltext/S2405-4712(20)30330-6), in order to increase the throughput of the platform and for better reproducibility. The main goal is to produce a **consistent database consisting in time-resolved single-cell dynamics from long-term live-cell microscopy and multi-omics data coupling short fluorescent dynamics, cell drug response and rna profiles for multi-cancer human cell lines**.
 
 FateseqNN is organized in two folders: **GLOW** (Graphical user interfaces for Live-cell Observation Workflow) that provides a user-friendly way to use our computational pipeline and organize our database, and **ScPARK** (Single-cell Phenotyping and Automated Report Kit) that contains all the scripts to analyze raw data from live-cell microscopy, predict cell future drug response and automatically generate experiment reports.

**Fate-Seq** is a Live-Cell Microscopy (LCM) pipeline (with an associated [STAR Protocol](https://www.sciencedirect.com/science/article/pii/S2666166722004804)) designed to identify, isolate and sequence predicted sensitive and predicted tolerant isogenic cancer cells to TRAIL (tumor-necrosis-factor related apoptosis inducing ligand), building an unique single-cell multi-omic database. Using this data, we are able to identify differentially expressed genes and potential therapeutic co-targets to rationally design drug combinations with TRAIL, improving its efficacy.
 
> [!IMPORTANT]
> **[GLOW/README.md](GLOW/README.md) contains all the procedures to use FateSeqNN.**  [ScPARK/README.md](ScPARK/README.md) contains the descriptions of the main algorithms behind FateseqNN and the corresponding configurations files generated before calling the algorithm.

> [!IMPORTANT]
> In our lab, we use two computers, one attached to our Zeiss microscope where **Zen** (Zeiss software for LCM) and **Palm** (Zeiss software for microdissection) are installed, and a second one more powerful that we call **cluster**, with multiple CPUs and a GPU using **Linux**  as operating system and **SLURM** for resource management. This entire pipeline is designed for Linux and SLURM, running on **Python 3.10**. This pipeline is installed on our cluster, only  [GLOW/edit_global_metadata.py]( GLOW/edit_global_metadata.py) is installed on the microscope computer.


![fateseqnn_ga](GLOW/doc/images/FateseqNN_GA.png)


FATE-SEQNN allows: 

* The **automatic detection of cellular events from live cell microscopy videos** using a U-Net and signal filters (using [cell-events-pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) algorithm).  

* The **signal processing of the fluorescent time-trajectories** extracted for each single-cell (see [ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py)). 

* The **automated reporting of experiments with live-cell imaging**  during step 1, 2, 3, 4 and 5. 

* The **early prediction of cellular drug response from single-cell fluorescence trajectories** by a convolutional neural network and cell ranking (prediction) in step 4. 

* The **identification of differentially expressed genes between predicted tolerant & sensitive cells** and potential therapeutic targets after genes priorization (see [rna-seq-analysis](ScPARK/rna_seq_analysis/README.md)) in step 7. 	 

* The **access to our database with more than 20 000 cell trajectories analyzed from pancreatic, colorectal & cervical cancers** but also the possibility to build your own database using our Python pipeline. 



In details, FateSeq NN consists in 2 major components ([doc](GLOW/doc/) only contains images for documentation and report templates):
* [GLOW](GLOW/README.md): **GUI for Live-cell Observation Workflow** contains all the scripts corresponding to our graphical user interfaces (GUI). These GUIs enable biologists to
   * record metadata (**edit_global_metadata.py** and **edit_metadata_per_well.py**).
   * launch [Cell-events pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline) in parallel on a SLURM cluster using **launch_cell_events_pipeline.py**. Cell-events pipeline is a workflow to automatically track cells over time and identify their death and division time for a specific position recorded by our microscope during LCM.
   * manually correct cell death time identified by cell-events pipeline (**correct_death_time.py**).
   * generate html interactive reports with custom options for long-term live-cell microscopy (**generate_LCM_interactive_report.py**) and live-cell microscopy followed by microdissection (**generate_LCM2uDIS_outputs.py** and **generate_LCMM_report.py**).
   * find the best experimental set-up for your cell line by comparing multiple LCMs (**identify_best_phenotyping_time_and_feature.py**). 
   * combine multiple LCMM data into a unique excel sheet to prepare cell samples for RNA sequencing (**prepare_cell_infp_before_sequencing.py**).
   * generate a pkl containing metadata and a specific time-series feature extracted by cell-events pipeline and saved in a .json (such as the area or cell entropy) for all cells from an experiments (**launch_read_jsons.py**).

* [ScPARK](ScPARK/README.md): **Single-cell Phenotyping and Automated Report Kit** contains all the Python scripts called by GLOW to generate the reports presented in the corresponding protocol, including reports for LCM and LCMM. We also added all R scripts to analyze the final single-cell RNAseq data, ImageJ script (in Java-based Python 2 dialect) to speed-up image analysis and death time correction, and scripts to automatically count cells in the database. See [ScPARK README](ScPARK/README.md) for more details.  ScPARK is organized in 6 components:

     * [Cell-events-pipeline](ScPARK/cell-events-pipeline/README.md) automatically tracks cell division and cell death within the same live-cell experiment, operating on time-lapse movies
to perform cell segmentation, tracking, and feature extraction. **It has to be installed from a different Gitlab repository** 
(see [Installation Instructions](#installation-instructions)).
     * [imageJ_helpers](imageJ_helpers/README.md) contains all the helpers for ImageJ.
     * [Post Raw Data processing](ScPARK/post_raw_data_processing/README.md) includes trajectory analysis,
data aggregation, and report generation. 
     * [Phenotype Prediction](ScPARK/phenotype_prediction/README.md) gathers all scripts to predict future cell phenotype (drug response) using time series features extracted from raw images by cell-events-pipeline whether with a neural network or with the previous method presented in Meyer *et al.*, Cell Systems (2020). Predictions are used as input to produce the microdissection report. The method to retrain the NN is presented in the corresponding [README](ScPARK/phenotype_prediction/README.md).
     * [RNAseq analysis](ScPARK/rna_seq_analysis/differential_expression.R) occurs after
cells are microdissected and sequenced. The input is a cells counts matrix from the platform and we use [edgeR](https://bioconductor.org/packages/release/bioc/html/edgeR.html) to calculate differential gene expression; results are plotted as heatmaps, volcano plots, and boxplots.
     * [tests](ScPARK/tests) to test [cell-event-pipeline](ScPARK/cell-cell_event_pipeline/run_pipeline.py), 
  [analyze_trajectories](ScPARK/post_raw_data_processing/traj_analysis/analyze_trajectories.py) and
  [validation_uDIS_setup.py](ScPARK/post_raw_data_processing/report_generation/LCMM_reports/validation_uDIS_setup.py) scripts during installation.

Overall, the **global objective is to build a homogeneous single-cell multi-omic database to discover differentially expressed genes** and potential therepeutic targets. **See [instructions](#use-a-glow-gui-from-a-terminal) on how to launch a GUI from a terminal**  and **[GLOW README.md](GLOW/README.md) for the description of each GUI.**

![FateseqNNArchitecture.png](GLOW/doc/images/FateseqNNArchitecture.png)

 **This README contains an introduction to FateSeq, its connexions with FateSeqNN and installation instructions**. [GLOW](GLOW/README.md) and [ScPARK](ScPARK/README.md) have their own README in each corresponding folder.


**Table of Content:**
* [Fateseq Pipeline and link with FateseqNN](#fateseq-pipeline-and-link-with-fateseqnn)
* [Installation Instructions](#installation-instructions)

> [!TIP]
> Most scripts will display their usage when run with the `-h` flag, e.g.:
```
source ~path/to/fateseqnn/fateseq_venv/bin/activate
python ~path/to/fateseqnn/ScPARK/phenotype_prediction/test_and_predict/model_test.py -h
```

# Fateseq Pipeline and link with FateseqNN
The lack of efficacy of targeted therapies in oncology is often due to molecular mechanisms of non-genetic resistance. Tumor cells initially survive through this adaptive non-genetic resistance, which leads to mutational resistance over time. Despite its significance, this special type of resistance is invisible to the innovative technologies used in drug discovery.  

To better understand these mechanisms, we developed FATE-SEQ, a cutting-edge single-cell platform that, for the first time, enables the detection, isolation, and profiling of cancer cells whose immune response mechanisms are clearly identified and predicted in advance - specifically, before the death of sensitive cells. This prediction allows treatment-sensitive cells, which typically evade other molecular profiling methods, to be preserved, while tolerant cells can be sequenced before they acquire mutations. By standardizing this process, it becomes possible to make unbiased comparisons between the naive transcriptomic profiles of predicted sensitive and tolerant cells before any drug-induced changes occur, thus identifying the key transition genes between resistant and sensitive states. These transition genes, known as drug-response modifiers (DRM), offer potential to re-sensitize drug-resistant cells. Their therapeutic value is then validated through genetic (knock-out and overexpression) and pharmacological tests using inhibitors. If successful, these genes may represent new therapeutic targets.  

Overall, Fate-seq aimed at: 

* A **better assessment of therapeutic efficacy** thanks to single-cell observation of cell populations, considering all the heterogeneity of response (division, quiescence, type of cell death, etc.) to the drug observed, which is not possible with the pharmacological indicators currently used. 

* A **unique molecular profiling of each cell's innate state of sensitivity to the drug**, to characterize the non-genetic tolerance of cells, and not a drug-induced state or a new genetic mutation obtained after thousands of divisions, by comparing treated and untreated populations as practiced by the pharmaceutical industry today. 

* The **rational identification of molecular targets for therapeutic combination strategies** at the earliest stages of pre-clinical drug development, rather than at the clinical stage, to propose more effective treatments and reduce the attrition rate of molecules in oncology by avoiding the time-consuming, ineffective, and costly empirical tests still employed by the pharmaceutical industry. 

* The construction of a **consistent multi-omic database** organized as follow (see [GLOW/README.md](GLOW/README.md) for the description of the database architecture).

FATE-SEQNN can be used in four modes: 

* **Long-term LCM (LCM)**: to generate a report after long-term LCM (Step 2).

* **Short-term LCM and microdissection (LCMM)**: to predict single-cell response after a short-term LCM (Step 4) and generates a summary report after the microdissection (Step 5).

* **Training** ([Cell-events-pipeline](https://gitlab.inria.fr/neva.cherniavsky/cell-events-pipeline/-/blob/main/training_segmentation_model/README.md?ref_type=heads) & [Phenotype prediction neural network](#training-phenotyping-prediction-neural-network)) (Step 3).

* **RNA-seq Analysis and Bioinformatics**. identify differentially expressed genes (Step 7) (Not impremented yet). 


The details of these modes are presented in [GLOW/README.md](GLOW/README.md) along with their associated reports.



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
 
 ![config_glow_annotated](GLOW/doc/images/config_glow_annotated.png){width=600px}
 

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

 

11. (Optionnal) **Validate microdissection set-up:**

You can also test your microdissection set-up following our protocol (not implemented yet).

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
   python ScPARK/path/to/script.py --options if necessary
   ```


## Testing
Unit tests are set up for various tasks in [tests](ScPARK/tests) and continuous
integration tests (CI/CD) are set up in Gitlab. Currently we have unit tests
for analyzing trajectories and cell-events-pipeline; the latter is run via `pytest tests --gpu` on a GPU-enabled machine (i.e. not in CI).

To test scripts in `GLOW`, run them and verify behavior.

To test html outputs, use [Diffchecker](https://www.diffchecker.com/text-compare/)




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
