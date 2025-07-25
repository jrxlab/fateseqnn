import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import pandas as pd
import os
import configparser
import subprocess

class LaunchReadJsons(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Launch Read Jsons")
        self.geometry("600x250")

        # Create frames for better organization
        file_frame = ttk.Frame(self, padding=(20, 10))
        file_frame.pack(fill='x', expand=True)

        feature_frame = ttk.Frame(self, padding=(20, 10))
        feature_frame.pack(fill='x', expand=True)

        button_frame = ttk.Frame(self, padding=(20, 10))
        button_frame.pack(fill='x', expand=True)

        # File selection components
        ttk.Label(file_frame, text="Metadata...EndFrame.xlsx:").pack(side='left', padx=(0, 10))
        self.filepath_label = ttk.Label(file_frame, text="No file selected", relief="sunken", background="white",
                                        anchor="w")
        self.filepath_label.pack(side='left', fill='x', expand=True)
        self.filepath_label.config(width=40)
        select_button = ttk.Button(file_frame, text="Choose...", command=self.choose_file)
        select_button.pack(side='right')

        # Get config gui file
        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file))


        # feature_values = ['avg(CFP⊖bckgnd÷YFP⊖bckgnd)', 'avg(CFP⊖bckgnd÷FRT⊖bckgnd)', 'avgCFP⊖bckgnd÷avgYFP⊖bckgnd',
        #                   'avgCFP⊖bckgnd÷avgFRT⊖bckgnd','avg(CFP÷YFP)', 'avg(CFP÷FRT)', 'avgCFP÷avgYFP', 'avgCFP÷avgFRT']
        feature_values = list(dict(config_glow.items('SignalFeatures')).values())
        # Feature dropdown components
        ttk.Label(feature_frame, text="Select Feature:").pack(side='left', padx=(0, 10))
        self.feature_combobox = ttk.Combobox(feature_frame, values=feature_values, state="readonly", width=50)
        self.feature_combobox.set('avg(CFP⊖bckgnd÷YFP⊖bckgnd)')
        self.feature_combobox.pack(fill='x', expand=True, side='right')

        # Launch button
        launch_button = ttk.Button(button_frame, text="Launch Read Jsons", command=self.launch_read_jsons)
        launch_button.pack()



    def read_available_features(self):
        parent_dir = os.path.dirname(self.filepath)
        config_phenotrack = configparser.ConfigParser()
        # print(config_file)
        config_phenotrack.read(os.path.join(parent_dir,'config.ini'))
        list_signals = config_phenotrack.get('Sequence','channels')
        ratio_channels = config_phenotrack.get('Channels','ratio_channels')
        background_suffix =  config_phenotrack.get('Channels','background_suffix')
        feature_values = list_signals
        for i,ratio in enumerate(ratio_channels):
            fluo1 = ratio[0]
            fluo2 = ratio[1]
            feature_values.append(f'avg({fluo1}{background_suffix}{fluo2})')
            feature_values.append(f'avg({fluo1}){background_suffix}avg({fluo2})')
            if i ==0:
                default_feat = f'avg({fluo1}{background_suffix}{fluo2})'
        self.available_features =  feature_values
        self.default_feature = default_feat

    def choose_file(self):
        # home_dir = os.environ.get('HOME', "~")
        # default_folder = os.path.join('/mnt','nas', '02_Analyzed_data', 'Image_analysis', '2025')

        # Get config gui file
        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file))
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        default_folder = config_glow.get('Paths','default_saving_folder')
        fateseq_path = config_glow.get('Paths','path_to_fateseq_code')

        script_path1 = os.path.join(fateseq_path, "ScPARK","post_raw_data_processing",
                                    'data_aggregation', 'read_jsons.py')
        script_path2 = os.path.join(fateseq_path, "ScPARK","post_raw_data_processing",
                                    'report_generation', 'interactive_LCM_plot.py')
        fateseq_venv_path = os.path.join(fateseq_path, 'fateseq_venv', 'bin', 'activate')
        filepath = filedialog.askopenfilename(initialdir=default_folder, filetypes=[('Excel Files', '*.xlsx')])
        if filepath:
            self.filepath_label['text'] = self.ellipsis_left(filepath)
            self.filepath = filepath
            df = pd.read_excel(self.filepath)
            #path_to_json = os.path.join(df.iloc[0]['result_folder'], "json", "feature-book.json.bz2")
            #features = LoadFromJSON(path_to_json)

            # Get unique feature names from the first level of the columns
            #feature_names = features.columns.get_level_values(0).unique()
            #print(feature_names)

        else:
            self.filepath_label['text'] = "No file selected"
            self.filepath = None

    def ellipsis_left(self, text, max_length=50):
        if len(text) > max_length:
            return '...' + text[-max_length + 3:]
        return text

    def launch_read_jsons(self):
        if not self.filepath:
            messagebox.showwarning("Warning", "No metadata file selected.")
            return
        feature = self.feature_combobox.get()
        df = pd.read_excel(self.filepath)
        # Define paths
        # home_dir = os.environ['HOME']
        config_glow_file = "config_glow.ini"
        current_folder = os.getcwd()
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        # print(config_file)
        config_glow.read(config_file)
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        fateseq_path = config_glow.get('Paths','path_to_fateseq_code')

        script_path1 = os.path.join(fateseq_path, "ScPARK","post_raw_data_processing",
                                    'data_aggregation', 'read_jsons.py')
        script_path2 = os.path.join(fateseq_path, "ScPARK","post_raw_data_processing",
                                    'report_generation', 'interactive_LCM_plot.py')
        fateseq_venv_path = os.path.join(fateseq_path, 'fateseq_venv', 'bin', 'activate')

        # File check and preparation
        result = df.iloc[0]['result_folder']
        treat_index = result.find('_treat')
        endframe_index = result.find('EndFrame')
        prefix = result[:treat_index] + result[endframe_index:]
        dir_name = os.path.dirname(self.filepath)
        pickle_file = os.path.join(dir_name, prefix + '.pkl')
        html_file = os.path.join(dir_name, prefix + '.html')
        log_path = os.path.join(dir_name, 'log')
        config_plot_file = os.path.join(dir_name, "config_plot.ini")


        if os.path.exists(pickle_file) or os.path.exists(html_file):
            messagebox.showwarning("Warning", f"Pickle {pickle_file} or HTML file {html_file} already exists. Rename them to proceed.")
            return

        # Prepare and launch SLURM jobs
        read_jsons_cmd = f"source {fateseq_venv_path} && python3.10 {script_path1} {self.filepath} --feature '{feature}'"
        interactive_LCM_plot_cmd = f"source {fateseq_venv_path} && python3.10 {script_path2} {pickle_file} {config_plot_file}"

        read_jsons_script = f"""#!/bin/bash
#SBATCH --job-name=readJsons
#SBATCH --output={log_path}/readJsons-%j.out
#SBATCH --error={log_path}/readJsons-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=10G
#SBATCH --partition=main
{read_jsons_cmd}
"""
        # Write the read_jsons script to a file
        read_jsons_script_path = os.path.join(dir_name, 'readJsons_slurm_script.sh')
        with open(read_jsons_script_path, 'w') as f:
            f.write(read_jsons_script)

        # Submit the read_jsons SLURM script and capture the output
        result = subprocess.run(f"sbatch {read_jsons_script_path}", shell=True, capture_output=True,
                                text=True)
        if result.returncode == 0:  # If sbatch was successful
            # Extract job ID from the sbatch output
            read_jsons_jid = result.stdout.strip().split()[-1]
            # Submit the plotting job that depend on read_jsons
            # Define the interactive_LCM_plot.py execution script
            interactive_LCM_plot_script = f"""#!/bin/bash
#SBATCH --job-name=interactiveLCMPlot
#SBATCH --output={log_path}/interactiveLCMPlot-%j.out
#SBATCH --error={log_path}/interactiveLCMPlot-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --partition=main
{interactive_LCM_plot_cmd}
"""
            # Write the interactive_LCM_plot slurm script to a file
            interactive_script_path = os.path.join(dir_name, 'interactive_LCM_plot_slurm_script.sh')
            with open(interactive_script_path, 'w') as f:
                f.write(interactive_LCM_plot_script)

            # Submit the interactive_LCM_plot SLURM script and capture the output
            result = subprocess.run(f"sbatch --dependency=afterok:{read_jsons_jid} {interactive_script_path}",
                                    shell=True, capture_output=True,
                                    text=True)
            if result.returncode == 0:  # If sbatch was successful
                # Display success message using a messagebox
                tk.messagebox.showinfo("Success", f"Successfully submitted read_jsons and interactive_LCM_plot jobs")
                self.close_window()
            else:
                # Display error message using a messagebox
                tk.messagebox.showerror("Error", "Error when submitting interactive_LCM_plot job.")
                self.close_window()
        else:
            tk.messagebox.showerror("Error", "Error when submitting read_jsons job.")
        self.close_window()

    def close_window(self):
        self.destroy()  # This will close the tkinter main window and end the mainloop()


if __name__ == "__main__":
    app = LaunchReadJsons()
    app.mainloop()
