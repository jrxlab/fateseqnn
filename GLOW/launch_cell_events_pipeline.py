"""
This module defines a GUI for configuring and running cell-events-pipeline in parallel for all positions during a recorded LCM. It uses Tkinter for the user interface,
enabling users to set parameters for image processing (segmentation, tracking and death/division detection) and to  generate a final .pkl with all cell FRET trajectories and their respective death time and global metadata.
The GUI supports loading and saving configurations to a config.ini file and allows for the selection of data files through a
file dialog (select metadata.xlsx).
"""

import tkinter as tk
from tkinter import ttk, filedialog, font, messagebox
import os
import configparser
import pandas as pd
import re
import subprocess
import shlex
import shutil
import time
from pathlib import Path

DOCKER_IMAGE = os.environ.get("FATESEQ_IMAGE", "fateseq:latest")
DOCKER_SOCKET = "/var/run/docker.sock"
CPUS_PER_JOB = 1
MEM_PER_JOB_GB = 25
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


def local_parallel_jobs():
    try:
        total_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024 ** 3
    except (ValueError, OSError):
        total_gb = 32
    by_cpu = (os.cpu_count() or 1) // CPUS_PER_JOB
    by_ram = int(total_gb * 0.9 // MEM_PER_JOB_GB)
    return max(1, min(by_cpu, by_ram))


class LaunchCellEventsPipeline(tk.Tk):
    def __init__(self):
        super().__init__()

        self.run_mode = ""
        self.queue_name = ""

        home_dir = os.environ.get('HOME', "~")
        # Get config gui file
        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file), encoding='utf-8')
        model_path = config_glow.get('Paths','path_to_cell_events_pipeline_model')
        self.model_path = model_path
        default_saving_folder = config_glow.get('Paths','default_saving_folder')

        self.default_saving_folder = default_saving_folder

        parameters = [
            ("sequence__channels", "list[str]", "['CFP', 'YFP', 'POL']"),
            ("sequence__default_plot_channel", "string", "YFP"),
            ("sequence__first_frame", "int", 0),
            ("sequence__last_frame", "int", 400),
            ("sequence__show_statistics", "bool", False),
            ("sequence__show", "bool", False),
            ("sequence__loading_module", "string", "czitools"),  # aicsimageio
            ("registration__reference_channel", "string", "YFP"),
            ("registration__target_channel", "string", "CFP"),
            ("registration__register_channels", "bool", True),
            ("registration__show_registered_channels", "bool", False),
            ("channels__channels_for_background", "list[str]", "['CFP', 'YFP']"),
            ("channels__background_suffix", "string", "\u2296bckgnd"),
            ("channels__ratio_channels", "list[tuple]", "[('CFP', 'YFP'), ('CFP⊖bckgnd', 'YFP⊖bckgnd')]"),
            ("channels__ratio_symbol", "string", "\u00F7"),
            ("channels__show_computed_channels", "bool", False),
            ("segmentation__channels", "list[tuple]", "[('cells','YFP')]"),
            ("segmentation__networks", "list[path]", f"[\"{self.model_path}\"]"),
            ("segmentation__network_thresholds", "list[float]", "[0.9]"),
            ("segmentation__min_compartment_area", "list[int]", "[100]"),
            ("segmentation__max_compartment_hole_area", "list[int]", "[10]"),
            ("segmentation__temporal_gap_filling", "int", 1),
            ("segmentation__min_jaccard_for_fused_cell_splitting", "float", 0.3),
            ("segmentation__max_area_discrepancy_for_fused_cell_splitting", "float", 0.5),
            ("segmentation__show_prediction", "bool", False),
            ("segmentation__show", "bool", False),
            ("features__entropy_channel", "string", "POL optimized"),
            ("features__entropy_feature", "string", "POL entropy"),
            ("features__n_bins_for_entropy_computation", "int", 20),
            ("features__cell_map_margin", "float", -50.0),
            ("features__entropy_cell_map_margin", "float", 10.0),
            ("tracking__track_cells", "bool", True),
            ("tracking__min_jaccard_for_tracking", "float", 0.02),
            ("tracking__min_jaccard_for_cell_division", "float", 0.2),
            ("tracking__root_time_point_interval", "tuple", "(0, 0)"),
            ("tracking__min_track_length", "int", 10),
            ("tracking__min_cell_area_along_track", "int", 200),
            ("tracking__max_frames_under_min_area", "int", 3),
            ("tracking__show", "bool", False),
            ("analysis__division_threshold_for_entropy", "float_or_none", None),
            ("analysis__death_threshold_for_entropy", "float_or_none", 0.25),
            ("analysis__event_detection_method", "string", "global max"),
            ("analysis__show_division_and_death_responses", "bool", False),
            ("final_display__show_all_results_at_end", "bool", False),
            # ("pipeline__structure_result_folder", "bool", False), # False is jrxlab default
            # ("pipeline__result_folder", "string", "")
        ]
        self.parameters = parameters

        self.title("Launch Cell Events Pipeline")
        self.geometry("600x600")  # Setting the initial size of the app window

        self.notebook = ttk.Notebook(self)
        self.tab1 = ttk.Frame(self.notebook)
        self.tab2 = ttk.Frame(self.notebook)
        self.tab3 = ttk.Frame(self.notebook)

        self.notebook.add(self.tab1, text="MetaData")
        self.notebook.add(self.tab2, text="Pipeline Configuration")
        # self.notebook.add(self.tab3, text="Analysis and Plot")

        self._setup_tab1()
        self._setup_tab2()
        #self._setup_tab3()

        self.launch_btn = ttk.Button(self, text="Launch Cell Events Pipeline", command=self.launch_pipeline)
        # Using grid for layout
        self.notebook.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.launch_btn.grid(row=1, column=0, pady=20)

        # Making sure the notebook expands with the window resizing
        self.grid_rowconfigure(0, weight=1)  # Makes row 0 (notebook) expand
        self.grid_columnconfigure(0, weight=1)  # Makes column 0 (also notebook) expand



    def _setup_tab1(self):
        self.tab1.grid_columnconfigure(0, weight=0)
        self.tab1.grid_columnconfigure(1, weight=1)

        self.choose_btn = ttk.Button(self.tab1, text="Choose MetaData.xlsx", command=self.choose_file)
        self.choose_btn.grid(row=0, column=0, columnspan=2, pady=20)

        # Metadata filename label and value
        ttk.Label(self.tab1, text="Filename:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.filepath_label = ttk.Label(self.tab1, text="")
        self.filepath_label.grid(row=1, column=1, padx=10, pady=10, sticky="w")

        # Result folder label and value
        ttk.Label(self.tab1, text="Result folder:").grid(row=2, column=0, padx=10, pady=10, sticky="e")
        self.resultpath_label = ttk.Label(self.tab1, text="")
        self.resultpath_label.grid(row=2, column=1, padx=10, pady=10, sticky="w")

    def _setup_tab2(self):
        # Create the canvas with a white background and no highlight thickness
        self.canvas2 = tk.Canvas(self.tab2, highlightthickness=0)

        # Create the scrollbar and associate it with the canvas
        self.scrollbar2 = ttk.Scrollbar(self.tab2, orient="vertical", command=self.canvas2.yview)
        self.canvas2.configure(yscrollcommand=self.scrollbar2.set)

        # Create the scrollable frame within the canvas
        self.scrollable_frame2 = ttk.Frame(self.canvas2)
        self.canvas2.create_window((0, 0), window=self.scrollable_frame2, anchor="nw", tags="self.scrollable_frame2")

        # Make sure the scroll region and width of the scrollable frame is updated
        # when the scrollable frame or the canvas changes size
        self.canvas2.bind("<Configure>", self._on_canvas_configure)
        self.scrollable_frame2.bind("<Configure>", lambda e: self._on_frame_configure(self.canvas2))

        # Pack the canvas and the scrollbar
        self.canvas2.pack(side="left", fill="both", expand=True)
        self.scrollbar2.pack(side="right", fill="y")

        # Add configuration parameters
        self._add_configuration_parameters(self.scrollable_frame2)

    def _setup_tab3(self):
        # Get the path of the current script (resolve the actual path if it's a symlink)
        script_path = Path(__file__).resolve()

        # Get the directory where the script is located
        script_dir = script_path.parents[1]

        # Path to the config_LCM_plot.ini file
        default_config_path = script_dir /"ScPARK"/ 'post_raw_data_processing' / 'report_generation' /'LCMM_reports'/'config_files_template'/ 'config_LCM_plot.ini'

        self.plot_vars = {}
        self.config_plot = configparser.ConfigParser()
        self.config_plot.read(default_config_path)  # Read config file

        # Create the canvas with a white background and no highlight thickness
        self.canvas3 = tk.Canvas(self.tab3, highlightthickness=0)

        # Create the scrollbar and associate it with the canvas
        self.scrollbar3 = ttk.Scrollbar(self.tab3, orient="vertical", command=self.canvas3.yview)
        self.canvas3.configure(yscrollcommand=self.scrollbar3.set)

        # Create the scrollable frame within the canvas
        self.scrollable_frame3 = ttk.Frame(self.canvas3)
        self.canvas3.create_window((0, 0), window=self.scrollable_frame3, anchor="nw", tags="self.scrollable_frame3")

        # Make sure the scroll region and width of the scrollable frame is updated
        # when the scrollable frame or the canvas changes size

        self.canvas3.bind("<Configure>", self._on_canvas_configure)
        self.scrollable_frame3.bind("<Configure>", lambda e: self._on_frame_configure(self.canvas3))

        # Pack the canvas and the scrollbar
        self.canvas3.pack(side="left", fill="both", expand=True)
        self.scrollbar3.pack(side="right", fill="y")

        # Add configuration parameters
        self._add_plot_configuration_parameters(self.scrollable_frame3)

    def _on_canvas_configure(self, event):
        """Make the canvas expand as the window is resized"""
        canvas = event.widget
        canvas.itemconfig("self.scrollable_frame", width=event.width)

    def _on_frame_configure(self, canvas):
        """Reset the scroll region to encompass the inner frame"""
        canvas.configure(scrollregion=canvas.bbox("all"))

        # Only show the scrollbar when needed
        if self._need_scrollbar(canvas):
            if canvas == self.canvas2:
                self.scrollbar2.pack(side="right", fill="y")
            elif canvas == self.canvas3:
                self.scrollbar3.pack(side="right", fill="y")
        else:
            if canvas == self.canvas2:
                self.scrollbar2.pack_forget()
            elif canvas == self.canvas3:
                self.scrollbar3.pack_forget()

    def _need_scrollbar(self, canvas):
        return canvas.winfo_height() < canvas.bbox("all")[3]


    def choose_file(self):
        # Set the initial directory to the nas
        default_folder = os.path.join(self.default_saving_folder)
        filepath = filedialog.askopenfilename(initialdir=default_folder, filetypes=[('Excel Files', '*.xlsx')])
        if filepath:
            self.filepath_label['text'] = filepath
            self.resultpath_label['text'] = os.path.dirname(filepath)


    def _add_configuration_parameters(self, parent):
        prev_section = ""
        self.vars = {}
        # Get the default tkinter font settings
        default_font = font.nametofont("TkDefaultFont")

        section_num = 0  # Track the current section number
        for parameter, param_type, default in self.parameters:
            section, name = parameter.split("__")
            if section != prev_section:
                # Create the outer frame with an internal padding
                outer_frame = ttk.Frame(parent, relief="groove", borderwidth=2, padding=(10, 20, 10, 10))
                outer_frame.grid(row=section_num, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")
                outer_frame.columnconfigure(1, weight=1)  # Make the second column expandable

                # Create a small frame for the section title
                title_frame = ttk.Frame(outer_frame)
                title_frame.place(relx=0.5, y=-25, anchor="n")

                label = ttk.Label(title_frame, text=section.capitalize())
                label.pack(pady=(0, 5))

                section_num += 1
                prev_section = section
                row_num = 2  # Reset row number for new section

            label_text = name
            if label_text == 'channels' and section == 'sequence':
                label_text = label_text + " (CFP YFP FRT POL)"
            ttk.Label(outer_frame, text=label_text).grid(row=row_num, column=0, padx=5, pady=5, sticky="w")

            if param_type.startswith("list") or param_type in ["int", "float", "string", "tuple", "float_or_none"]:
                if "\u2296" in str(default):
                    entry = ttk.Entry(outer_frame, width=32, font=("DejaVu Sans", default_font.actual()['size']))
                else:
                    entry = ttk.Entry(outer_frame, width=32)
                entry.insert(0, str(default))
                entry.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                self.vars[parameter] = entry
            elif param_type == "bool":
                row_frame = ttk.Frame(outer_frame)
                var = tk.StringVar(value=str(default))
                radio_true = ttk.Radiobutton(row_frame, text="True", variable=var, value="True")
                radio_true.pack(side="left", padx=5)
                radio_false = ttk.Radiobutton(row_frame, text="False", variable=var, value="False")
                radio_false.pack(side="left", padx=5)
                row_frame.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                self.vars[parameter] = var

            row_num += 1

            if outer_frame:  # Grid the last outer_frame if there is one
                outer_frame.grid(row=section_num, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")

    @staticmethod
    def _add_color_dropdown(parent, variable, row):
        """
         Adds a dropdown widget for color selection to the specified parent widget.

         This method populates the dropdown with a list of web color names and binds it to a Tkinter variable, allowing
         the user to select a color from the dropdown.

         Parameters:
             parent (tk.Widget): The parent widget to which the dropdown will be added.
             variable (tk.StringVar): The Tkinter variable that is tied to the dropdown, which will hold the selected
             color value.
             row (int): The row number in the grid where the dropdown will be placed.
         """
        color_names = [
            'aliceblue', 'antiquewhite', 'aqua', 'aquamarine', 'azure',
            'beige', 'bisque', 'black', 'blanchedalmond', 'blue',
            'blueviolet', 'brown', 'burlywood', 'cadetblue', 'chartreuse',
            'chocolate', 'coral', 'cornflowerblue', 'cornsilk', 'crimson',
            'cyan', 'darkblue', 'darkcyan', 'darkgoldenrod', 'darkgray',
            'darkgrey', 'darkgreen', 'darkkhaki', 'darkmagenta', 'darkolivegreen',
            'darkorange', 'darkorchid', 'darkred', 'darksalmon', 'darkseagreen',
            'darkslateblue', 'darkslategray', 'darkslategrey', 'darkturquoise', 'darkviolet',
            'deeppink', 'deepskyblue', 'dimgray', 'dimgrey', 'dodgerblue',
            'firebrick', 'floralwhite', 'forestgreen', 'fuchsia', 'gainsboro',
            'ghostwhite', 'gold', 'goldenrod', 'gray', 'grey',
            'green', 'greenyellow', 'honeydew', 'hotpink', 'indianred',
            'indigo', 'ivory', 'khaki', 'lavender', 'lavenderblush',
            'lawngreen', 'lemonchiffon', 'lightblue', 'lightcoral', 'lightcyan',
            'lightgoldenrodyellow', 'lightgray', 'lightgrey', 'lightgreen', 'lightpink',
            'lightsalmon', 'lightseagreen', 'lightskyblue', 'lightslategray', 'lightslategrey',
            'lightsteelblue', 'lightyellow', 'lime', 'limegreen', 'linen',
            'magenta', 'maroon', 'mediumaquamarine', 'mediumblue', 'mediumorchid',
            'mediumpurple', 'mediumseagreen', 'mediumslateblue', 'mediumspringgreen', 'mediumturquoise',
            'mediumvioletred', 'midnightblue', 'mintcream', 'mistyrose', 'moccasin',
            'navajowhite', 'navy', 'oldlace', 'olive', 'olivedrab',
            'orange', 'orangered', 'orchid', 'palegoldenrod', 'palegreen',
            'paleturquoise', 'palevioletred', 'papayawhip', 'peachpuff', 'peru',
            'pink', 'plum', 'powderblue', 'purple', 'rebeccapurple',
            'red', 'rosybrown', 'royalblue', 'saddlebrown', 'salmon',
            'sandybrown', 'seagreen', 'seashell', 'sienna', 'silver',
            'skyblue', 'slateblue', 'slategray', 'slategrey', 'snow',
            'springgreen', 'steelblue', 'tan', 'teal', 'thistle',
            'tomato', 'turquoise', 'violet', 'wheat', 'white',
            'whitesmoke', 'yellow', 'yellowgreen'
        ]
        dropdown = ttk.Combobox(parent, textvariable=variable, values=color_names)
        dropdown.grid(row=row, column=1, sticky="ew")

    def _add_plot_configuration_parameters(self, parent):
        """
        Adds widgets dynamically to the parent frame based on the sections and keys in the configuration file.

        For each section in the configuration file, this method creates a frame with a title and entry widgets or other
        appropriate controls for each key in the section. The layout is organized in a grid where each row corresponds
        to a different configuration setting.

        Parameters:
            parent (tk.Widget): The parent widget where the configuration parameter widgets will be placed.
        """
        section_num = 0

        for section in self.config_plot.sections():
            # Add spaces before capital letters
            formatted_section = re.sub(r"(\w)([A-Z])", r"\1 \2", section)

            outer_frame = ttk.Frame(parent, relief="groove", borderwidth=2, padding=(10, 20, 10, 10))
            outer_frame.grid(row=section_num, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")
            outer_frame.columnconfigure(1, weight=1)

            title_frame = ttk.Frame(outer_frame)
            title_frame.place(relx=0.5, y=-25, anchor="n")

            label = ttk.Label(title_frame, text=formatted_section)
            label.pack(pady=(0, 5))
            row_num = 2
            for key, value in self.config_plot.items(section):
                label_text = key
                if label_text == "group_by":
                    label_text = label_text + "(Well, Position, Date, ...)"
                ttk.Label(outer_frame, text=label_text).grid(row=row_num, column=0, padx=5, pady=5, sticky="w")
                if section == "Flags":
                    row_frame = ttk.Frame(outer_frame)
                    var = tk.StringVar(value=str(value))
                    radio_true = ttk.Radiobutton(row_frame, text="True", variable=var, value="true")
                    radio_true.pack(side="left", padx=5)
                    radio_false = ttk.Radiobutton(row_frame, text="False", variable=var, value="false")
                    radio_false.pack(side="left", padx=5)
                    row_frame.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.plot_vars[f"{section}__{key}"] = var
                elif "preprocessing_method" in key:
                    row_frame = ttk.Frame(outer_frame)
                    var = tk.StringVar(value=str(value))
                    radio_filter = ttk.Radiobutton(row_frame, text="filter", variable=var, value="filter")
                    radio_filter.pack(side="left", padx=5)
                    radio_smooth = ttk.Radiobutton(row_frame, text="smooth", variable=var, value="smooth")
                    radio_smooth.pack(side="left", padx=5)
                    row_frame.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.plot_vars[f"{section}__{key}"] = var
                elif key.startswith("palette"):
                    # Create a StringVar and set its value
                    color_var = tk.StringVar(value=value)
                    # Create a dropdown for color selection
                    LaunchCellEventsPipeline._add_color_dropdown(outer_frame, color_var, row_num)
                    # Store the StringVar for later use
                    self.plot_vars[f"{section}__{key}"] = color_var
                elif key.startswith('nan_policy'):
                    row_frame = ttk.Frame(outer_frame)
                    var = tk.StringVar(value=str(value))
                    radio_raise = ttk.Radiobutton(row_frame, text="raise", variable=var, value="raise")
                    radio_raise.pack(side="left", padx=5)
                    radio_propagate = ttk.Radiobutton(row_frame, text="propagate", variable=var, value="propagate")
                    radio_propagate.pack(side="left", padx=5)
                    row_frame.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    radio_omit = ttk.Radiobutton(row_frame, text="omit", variable=var, value="omit")
                    radio_omit.pack(side="left", padx=5)
                    row_frame.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.plot_vars[f"{section}__{key}"] = var
                elif key.startswith('method'):
                    method_values = ['leastsq', 'least_squares', 'differential_evolution', 'brute' 'basinhopping',
                                     'ampgo', 'nelder', 'lbfgsb', 'powell', 'cg', 'newton', 'cobyla', 'bfgs', 'tnc',
                                     'trust-ncg', 'trust-exact', 'trust-krylov', 'trust-constr', 'dogleg', 'slsqp',
                                     'emcee', 'shgo', 'dual_annealing']
                    combo = ttk.Combobox(outer_frame, values=method_values, state="readonly")
                    combo.set(value)  # Set the current value
                    combo.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.plot_vars[f"{section}__{key}"] = combo
                elif key == 'mode':
                    combo = ttk.Combobox(outer_frame,
                                         values=['nearest', 'reflect', 'constant', 'mirror', 'wrap'],
                                         state="readonly")
                    combo.set(value)  # Set the current value
                    combo.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.plot_vars[f"{section}__{key}"] = combo
                elif key.startswith('ranking_feature'):
                    combo = ttk.Combobox(outer_frame,
                                         values=['slope_max', 'k', 'slope_mean_four_last_frames', 'NN_confidence'],
                                         state="readonly")
                    combo.set(value)  # Set the current value
                    combo.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.plot_vars[f"{section}__{key}"] = combo
                else:
                    # Create a regular entry for other parameters
                    entry = ttk.Entry(outer_frame)
                    entry.insert(0, value)
                    entry.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.plot_vars[f"{section}__{key}"] = entry

                row_num += 1

            section_num += 1

    def launch_pipeline(self):
        validation_result = self.validate_and_save()
        if validation_result != "Config saved successfully!":
            # Display the error message using a messagebox
            messagebox.showerror("Error", validation_result)
        else:
            job_count = self.submit_jobs_from_xlsx()

            if job_count > 0:
                if self.run_mode == "slurm":
                    message = f"Successfully submitted {job_count} jobs to SLURM."
                else:
                    log_file = os.path.join(self.resultpath_label['text'], 'log', 'run_all.log')
                    message = (f"Started {job_count} jobs on this machine "
                               f"({local_parallel_jobs()} at a time).\n\n"
                               f"They keep running after this window closes.\n"
                               f"Follow progress in:\n{log_file}\n\n"
                               f"Stop everything with:\n"
                               f"docker stop {self.queue_name} $(docker ps -q --filter name=fateseq-)")
                messagebox.showinfo("Success", message)
            else:
                # Display error message using a messagebox
                messagebox.showerror("Error", "Error! No jobs were submitted.")

            self.close_window()

    def close_window(self):
        self.destroy()  # This will close the tkinter main window and end the mainloop()

    def check_log_file_existence(self, row):
        job_name = os.path.splitext(row['Filename'])[0]  # Extract job name from filename
        end_frame = self.vars['sequence__last_frame'].get()
        individual_result_folder = os.path.join(self.resultpath_label['text'], job_name + "EndFrame" + end_frame)

        log_file = os.path.join(individual_result_folder, "info-warning-error-log.txt")
        if os.path.exists(log_file):
            return f"Folder '{individual_result_folder}' already exists with a log file. Please delete it or change the end frame."
        return None

    def validate_and_save(self):
        # Verify metadata file is chosen and can be read
        metadata_file = self.filepath_label["text"]
        if not metadata_file:
            return "Please choose a metadata file."

        try:
            with open(metadata_file, 'r') as f:
                pass  # just try reading
        except:
            return f"Cannot read metadata file: {metadata_file}"

        # Check if result folder is writable
        result_folder = os.path.dirname(metadata_file)
        if not os.access(result_folder, os.W_OK):
            return f"Cannot write to the result folder: {result_folder}"

        df = pd.read_excel(metadata_file)

        for _, row in df.iterrows():
            error_message = self.check_log_file_existence(row)
            if error_message:
                return error_message

        # Check all fields are filled
        for param, widget in self.vars.items():
            value = widget.get()
            if not value:
                return f"Please fill out the field: {param.split('__')[1]}"

        # Validation
        for param, widget in self.vars.items():
            value = widget.get()
            _, param_type, _ = next((item for item in self.parameters if item[0] == param), (None, None, None))

            if param_type == "tuple":
                if not (value.startswith("(") and value.endswith(")")):
                    return f"Field {param.split('__')[1]} should be in the format (value, value)."
                try:
                    parsed = eval(value)
                    if not (isinstance(parsed, tuple) and len(parsed) == 2 and all(
                            isinstance(i, (int, float)) for i in parsed)):
                        return f"Field {param.split('__')[1]} should be a tuple with two numbers."
                except:
                    return f"Field {param.split('__')[1]} should be a tuple with two numbers."

            elif param_type.startswith("list"):
                if not (value.startswith("[") and value.endswith("]")):
                    return f"Field {param.split('__')[1]} should be in the format [value, value, ...]."
                try:
                    parsed = eval(value)
                    if not isinstance(parsed, list):
                        return f"Field {param.split('__')[1]} should be a list."
                except:
                    return f"Field {param.split('__')[1]} should be a list."

            elif param_type == "int":
                if not value.isdigit():
                    return f"Field {param.split('__')[1]} should be an integer."

            elif param_type == "float":
                if value.startswith("-"):
                    value = value[1:]

                if "." not in value or not all(part.isdigit() for part in value.split(".")):
                    return f"Field {param.split('__')[1]} should be a floating-point number with a decimal point."
            elif param_type == "float_or_none":
                if value != "None":
                    # Allow for a possible negative sign at the beginning
                    if value.startswith("-"):
                        value = value[1:]

                    if "." not in value or not all(part.isdigit() for part in value.split(".")):
                        return f"Field {param.split('__')[1]} should be a floating-point number with a decimal point or 'None'."

        config_pipeline = configparser.ConfigParser()

        for param, widget in self.vars.items():
            section, name = param.split('__')
            if section.capitalize() not in config_pipeline:
                config_pipeline[section.capitalize()] = {}
            config_pipeline[section.capitalize()][name] = widget.get()

        # Add the additional entries
        if 'Pipeline' not in config_pipeline:
            config_pipeline['Pipeline'] = {}

        config_pipeline['Pipeline']['result_folder'] = result_folder
        config_pipeline['Pipeline']['structure_result_folder'] = 'False'

        with open(os.path.join(result_folder, "config.ini"), 'w', encoding='utf-8') as f:
            config_pipeline.write(f)

        return "Config saved successfully!"

    def docker_prefix(self, fateseq_path, *folders, name=None, cpus=CPUS_PER_JOB, mem_gb=MEM_PER_JOB_GB):
        mounts = sorted({os.path.abspath(p) for p in (fateseq_path, *folders) if p})
        volumes = " ".join(f"-v {shlex.quote(p)}:{shlex.quote(p)}" for p in mounts)
        name_opt = ""
        if name:
            name_opt = "--name fateseq-" + re.sub(r"[^a-zA-Z0-9_.-]", "_", name)
        return (f"docker run --rm {name_opt} --user $(id -u):$(id -g) --cpus={cpus} --memory={mem_gb}g "
                f"-e PYTHONPATH={shlex.quote(fateseq_path)} -e CUDA_VISIBLE_DEVICES= -e HOME=/tmp "
                f"{volumes} -w {shlex.quote(fateseq_path)} {DOCKER_IMAGE}")

    @staticmethod
    def job_script(name, log_path, cpus, mem_gb, command):
        out = shlex.quote(os.path.join(log_path, name + ".out"))
        err = shlex.quote(os.path.join(log_path, name + ".err"))
        return f"""#!/bin/bash
#SBATCH --job-name={name}
#SBATCH --output={log_path}/{name}-%j.out
#SBATCH --error={log_path}/{name}-%j.err
#SBATCH --ntasks=1
#SBATCH --cpus-per-task={cpus}
#SBATCH --mem={mem_gb}G
#SBATCH --partition={SLURM_PARTITION}

if [ -z "$SLURM_JOB_ID" ]; then
    exec > {out} 2> {err}
fi

echo "Started: $(date) on $(hostname)"
{command}
status=$?
echo "Finished: $(date) (exit code $status)"
exit $status
"""

    @staticmethod
    def read_config_glow():
        config_glow_file = "config_glow.ini"
        if not os.path.isfile(os.path.join(os.getcwd(), config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        config_glow = configparser.ConfigParser()
        config_glow.read(config_glow_file, encoding='utf-8')
        return config_glow

    def generate_slurm_script(self, row):
        # Extract relevant data
        folder = row['Folder']
        filename = row['Filename']
        trust = row['Cell Event Filter'].lower()
        sequence = os.path.join(folder, filename)

        # Define job_name from sequence
        job_name = os.path.splitext(filename)[0]  # remove .czi extension

        result_path = self.resultpath_label['text']
        config_file = os.path.join(result_path, "config.ini")
        log_path = os.path.join(result_path, 'log')
        scripts_path = os.path.join(result_path, 'scripts')

        fateseq_path = self.read_config_glow().get('Paths', 'path_to_fateseq_code')
        pipeline_path = os.path.join(fateseq_path, 'ScPARK', 'cell-events-pipeline', 'run_pipeline.py')

        end_frame = self.vars['sequence__last_frame'].get()
        individual_result_folder = os.path.join(result_path, job_name + "EndFrame" + end_frame)

        command = (f"python {shlex.quote(pipeline_path)} "
                   f"--config {shlex.quote(config_file)} --sequence {shlex.quote(sequence)} --trust {trust} "
                   f"--result_folder {shlex.quote(individual_result_folder)}")

        docker_cmd = self.docker_prefix(fateseq_path, folder, result_path, self.model_path, name=job_name)
        script = self.job_script(job_name, log_path, CPUS_PER_JOB, MEM_PER_JOB_GB, f"{docker_cmd} {command}")

        temp_slurm_script = os.path.join(scripts_path, job_name + ".sh")
        with open(temp_slurm_script, 'w', encoding='utf-8') as f:
            f.write(script)

        return temp_slurm_script, individual_result_folder

    def submit_jobs_from_xlsx(self):
        use_slurm = slurm_available()
        self.run_mode = "slurm" if use_slurm else "local"
        print("Mode:", "SLURM" if use_slurm else f"local, {local_parallel_jobs()} jobs at a time")

        if not use_slurm and (shutil.which("docker") is None or not os.path.exists(DOCKER_SOCKET)):
            messagebox.showerror(
                "Error", "Docker is not reachable. Start the launcher with:\n"
                         "docker compose run --rm app python GLOW/launch_cell_events_pipeline.py\n"
                         "and check that the Docker socket is mounted in docker-compose.yml.")
            return 0

        excel_file = self.filepath_label['text']
        result_path = self.resultpath_label['text']
        log_path = os.path.join(result_path, 'log')
        scripts_path = os.path.join(result_path, 'scripts')
        os.makedirs(log_path, exist_ok=True)
        os.makedirs(scripts_path, exist_ok=True)

        df = pd.read_excel(excel_file)
        df['result_folder'] = ''  # Initialize the new column with empty strings

        job_scripts = []
        for index, row in df.iterrows():
            script_path, result_folder = self.generate_slurm_script(row)
            df.loc[df.index == index, 'result_folder'] = result_folder
            job_scripts.append(script_path)

        base_name, extension = os.path.splitext(excel_file)
        end_frame = self.vars['sequence__last_frame'].get()
        new_excel_file = f"{base_name}_EndFrame{end_frame}{extension}"
        df.to_excel(new_excel_file, index=False)

        config_glow = self.read_config_glow()
        fateseq_path = config_glow.get('Paths', 'path_to_fateseq_code')
        fluorescent_ratio_to_use = config_glow.get('LCMM_reports', 'fluorescent_ratio_to_use')
        script_path_base = os.path.join(fateseq_path, "ScPARK", 'post_raw_data_processing')

        read_jsons_cmd = (
            f"{self.docker_prefix(fateseq_path, result_path, os.path.dirname(new_excel_file), name='readJsons', mem_gb=MEM_READ_JSONS_GB)} "
            f"python {shlex.quote(os.path.join(script_path_base, 'data_aggregation', 'read_jsons.py'))} "
            f"{shlex.quote(new_excel_file)} --feature {shlex.quote(fluorescent_ratio_to_use)}")
        read_jsons_script_path = os.path.join(scripts_path, 'readJsons_script.sh')
        with open(read_jsons_script_path, 'w', encoding='utf-8') as f:
            f.write(self.job_script("readJsons", log_path, CPUS_PER_JOB, MEM_READ_JSONS_GB, read_jsons_cmd))

        if use_slurm:
            success_count = 0
            job_ids = []
            for script_path in job_scripts:
                result = subprocess.run(["sbatch", script_path], capture_output=True, text=True)
                if result.returncode == 0:
                    success_count += 1
                    job_ids.append(result.stdout.strip().split()[-1])
                else:
                    print(f"sbatch failed for {script_path}: {result.stderr.strip()}")

            if job_ids:
                dependency = "--dependency=afterok:" + ":".join(job_ids)
                result = subprocess.run(["sbatch", dependency, read_jsons_script_path],
                                        capture_output=True, text=True)
                if result.returncode == 0:
                    success_count += 1
                else:
                    print(f"sbatch failed for read_jsons: {result.stderr.strip()}")
            return success_count

        n_parallel = local_parallel_jobs()
        run_all_path = os.path.join(scripts_path, 'run_all.sh')
        quoted_scripts = " ".join(shlex.quote(s) for s in job_scripts)
        with open(run_all_path, 'w', encoding='utf-8') as f:
            f.write(f"""#!/bin/bash
echo "Started: $(date) - {len(job_scripts)} jobs, {n_parallel} at a time ({CPUS_PER_JOB} CPU and {MEM_PER_JOB_GB} GB each)"
printf '%s\\0' {quoted_scripts} | xargs -0 -n 1 -P {n_parallel} bash
status=$?
if [ $status -eq 0 ]; then
    echo "$(date) - All jobs succeeded, running read_jsons"
    bash {shlex.quote(read_jsons_script_path)} && echo "$(date) - read_jsons done" \\
        || echo "$(date) - read_jsons FAILED, see readJsons.err"
else
    echo "$(date) - Some jobs FAILED: read_jsons was not run. Check the .err files in {log_path}"
fi
echo "Finished: $(date)"
""")

        run_all_log = os.path.join(log_path, 'run_all.log')
        queue_name = "fateseq-queue-" + time.strftime("%Y%m%d-%H%M%S")
        queue_cmd = [
            "docker", "run", "-d", "--rm", "--name", queue_name,
            "--user", f"{os.getuid()}:{os.getgid()}",
            "--group-add", str(os.stat(DOCKER_SOCKET).st_gid),
            "-e", "HOME=/tmp",
            "-v", f"{DOCKER_SOCKET}:{DOCKER_SOCKET}",
            "-v", f"{result_path}:{result_path}",
            DOCKER_IMAGE,
            "bash", "-c", f"bash {shlex.quote(run_all_path)} > {shlex.quote(run_all_log)} 2>&1",
        ]
        result = subprocess.run(queue_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            messagebox.showerror("Error", f"Could not start the job queue:\n{result.stderr.strip()}")
            return 0
        self.queue_name = queue_name
        return len(job_scripts)


if __name__ == "__main__":
    app = LaunchCellEventsPipeline()
    app.mainloop()