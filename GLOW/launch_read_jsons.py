"""
This module defines a GUI to generate a new pkl with a different time feature extracted by cell-events pipeline. For each field, it reads the 
corresponding jsons, extracts selected feature and death time for all cells and creates a concatenated pkl with all cell traj for this LCM. Available features are defined in config_glow.ini.
Be careful to rename your previous pkl to avoid overwritting because all pkl generated will have the same name.
"""

import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import pandas as pd
import os
import sys
import shlex
import shutil
import configparser
import subprocess
import importlib.util

DOCKER_IMAGE = os.environ.get("FATESEQ_IMAGE", "fateseq:latest")
MEM_READ_JSONS_GB = 10
SLURM_PARTITION = "main"


def slurm_available():
    if shutil.which("sbatch") is None or shutil.which("sinfo") is None:
        return False
    try:
        result = subprocess.run(["sinfo", "-h"], capture_output=True, text=True, timeout=10)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def load_read_jsons_module(script_path):
    spec = importlib.util.spec_from_file_location("read_jsons", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_config_glow():
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    config_glow = configparser.ConfigParser()
    config_glow.read(os.path.join(current_folder, config_glow_file), encoding='utf-8')
    config_glow.read(config_glow_file, encoding='utf-8')
    return config_glow


class LaunchReadJsons(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Launch Read Jsons")
        self.geometry("600x250")
        self.filepath = None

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
        # Get configuration for processing trajectories
        config_glow = read_config_glow()


        # feature_values = ['avg(CFP⊖bckgnd÷YFP⊖bckgnd)', 'avg(CFP⊖bckgnd÷FRT⊖bckgnd)', 'avgCFP⊖bckgnd÷avgYFP⊖bckgnd',
        #                   'avgCFP⊖bckgnd÷avgFRT⊖bckgnd','avg(CFP÷YFP)', 'avg(CFP÷FRT)', 'avgCFP÷avgYFP', 'avgCFP÷avgFRT']
        feature_values = list(dict(config_glow.items('SignalFeatures')).values())
        # Feature dropdown components
        ttk.Label(feature_frame, text="Select Feature:").pack(side='left', padx=(0, 10))
        self.feature_combobox = ttk.Combobox(feature_frame, values=feature_values, state="readonly", width=50)
        self.feature_combobox.set('avg(CFP⊖bckgnd÷YFP⊖bckgnd)')
        self.feature_combobox.pack(fill='x', expand=True, side='right')

        # Launch button
        self.launch_button = ttk.Button(button_frame, text="Launch Read Jsons", command=self.launch_read_jsons)
        self.launch_button.pack()

        self.status_label = ttk.Label(button_frame, text="")
        self.status_label.pack(pady=(10, 0))



    def read_available_features(self):
        parent_dir = os.path.dirname(self.filepath)
        config_cell_events_pipeline = configparser.ConfigParser()
        # print(config_file)
        config_cell_events_pipeline.read(os.path.join(parent_dir,'config.ini'), encoding='utf-8')
        list_signals = config_cell_events_pipeline.get('Sequence','channels')
        ratio_channels = config_cell_events_pipeline.get('Channels','ratio_channels')
        background_suffix =  config_cell_events_pipeline.get('Channels','background_suffix')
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
        # Get configuration for processing trajectories
        config_glow = read_config_glow()
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        default_folder = config_glow.get('Paths','default_saving_folder')
        if not os.path.isdir(default_folder):
            default_folder = os.getcwd()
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
        # Get configuration for processing trajectories
        config_glow = read_config_glow()
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        fateseq_path = config_glow.get('Paths','path_to_fateseq_code')

        script_path1 = os.path.join(fateseq_path, "ScPARK","post_raw_data_processing",
                                    'data_aggregation', 'read_jsons.py')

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
        if feature != "avg(CFP⊖bckgnd÷YFP⊖bckgnd)":
            pickle_file =  os.path.join(dir_name, prefix+"_"+feature + '.pkl')
            html_file = os.path.join(dir_name, prefix +"_"+feature +  '.html')

        corrected_folder = os.path.dirname(prefix)
        death_pickle_path = None
        if os.path.isdir(corrected_folder):
            death_pickle_path = load_read_jsons_module(script_path1).find_most_corrected_pickle(
                corrected_folder, os.path.basename(prefix))
        death_from_pickle = death_pickle_path is not None
        if death_from_pickle:
            n_corrected = os.path.basename(death_pickle_path).count('corrected')
            pickle_file = prefix + '_' + feature + '_' + '_'.join(['corrected'] * n_corrected) + '.pkl'
        elif not messagebox.askyesno(
                "No corrected pkl",
                f"No pkl with 'corrected' in its name was found in:\n{corrected_folder}\n\n"
                "Continue with the death times from the json files?"):
            return

        if os.path.exists(pickle_file) :
            messagebox.showwarning("Warning", f"Pickle {pickle_file} already exists. Rename them to proceed.")
            return

        os.makedirs(log_path, exist_ok=True)

        if slurm_available():
            self.submit_with_slurm(fateseq_path, script_path1, feature, dir_name, log_path, death_from_pickle)
        else:
            self.run_locally(fateseq_path, script_path1, feature, log_path, pickle_file, death_from_pickle)
        self.close_window()

    def submit_with_slurm(self, fateseq_path, script_path1, feature, dir_name, log_path, death_from_pickle):
        mounts = sorted({os.path.abspath(p) for p in (fateseq_path, dir_name)})
        volumes = " ".join(f"-v {shlex.quote(p)}:{shlex.quote(p)}" for p in mounts)
        read_jsons_cmd = (f"docker run --rm --user $(id -u):$(id -g) --cpus=1 --memory={MEM_READ_JSONS_GB}g "
                          f"-e PYTHONPATH={shlex.quote(fateseq_path)} -e HOME=/tmp {volumes} "
                          f"-w {shlex.quote(fateseq_path)} {DOCKER_IMAGE} "
                          f"python {shlex.quote(script_path1)} {shlex.quote(self.filepath)} --feature {shlex.quote(feature)}")
        if death_from_pickle:
            read_jsons_cmd += " --death_from_pickle"

        read_jsons_script = f"""#!/bin/bash
#SBATCH --job-name=readJsons
#SBATCH --output={log_path}/readJsons-%j.out
#SBATCH --error={log_path}/readJsons-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem={MEM_READ_JSONS_GB}G
#SBATCH --partition={SLURM_PARTITION}
{read_jsons_cmd}
"""
        # Write the read_jsons script to a file
        read_jsons_script_path = os.path.join(dir_name, 'readJsons_slurm_script.sh')
        with open(read_jsons_script_path, 'w', encoding='utf-8') as f:
            f.write(read_jsons_script)

        # Submit the read_jsons SLURM script and capture the output
        result = subprocess.run(["sbatch", read_jsons_script_path], capture_output=True, text=True)

        if result.returncode == 0:  # If sbatch was successful
            # Display success message using a messagebox
            messagebox.showinfo("Success", "Successfully submitted the read_jsons job to SLURM.")
        else:
            messagebox.showerror("Error", f"Error when submitting read_jsons job:\n{result.stderr.strip()}")

    def run_locally(self, fateseq_path, script_path1, feature, log_path, pickle_file, death_from_pickle):
        self.launch_button.config(state="disabled")
        self.status_label.config(text="Running read_jsons... please wait, this can take several minutes.")
        self.update()

        env = dict(os.environ)
        env['PYTHONPATH'] = fateseq_path + os.pathsep + env.get('PYTHONPATH', '')
        out_file = os.path.join(log_path, 'readJsons.out')
        err_file = os.path.join(log_path, 'readJsons.err')
        command = [sys.executable, script_path1, self.filepath, '--feature', feature]
        if death_from_pickle:
            command.append('--death_from_pickle')
        print("Executing", " ".join(shlex.quote(c) for c in command), flush=True)

        with open(out_file, 'w') as out, open(err_file, 'w') as err:
            process = subprocess.Popen(command, stdout=out, stderr=err, env=env, cwd=fateseq_path)
            while process.poll() is None:
                self.update()
                self.after(500)

        if process.returncode == 0:
            messagebox.showinfo("Success", f"read_jsons finished successfully.\n\nResult:\n{pickle_file}")
        else:
            messagebox.showerror("Error", f"read_jsons failed (exit code {process.returncode}).\n\nSee:\n{err_file}")

    def close_window(self):
        self.destroy()  # This will close the tkinter main window and end the mainloop()


if __name__ == "__main__":
    app = LaunchReadJsons()
    app.mainloop()