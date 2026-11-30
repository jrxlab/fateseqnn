"""
This module defines a GUI for configuring and running microdissection prediction after a short term LCM. It uses Tkinter for the user interface,
enabling users to set parameters for data visualization and to initiate the plotting process which generates an HTML
report.

The GUI supports loading and saving configurations to a .ini file and allows for the selection of data files through a
file dialog. Upon user request, it launches the data plotting process in a separate thread and displays progress
updates.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import configparser
import re
import threading
from pathlib import Path
import sys

from ScPARK.post_raw_data_processing.report_generation.LCMM_reports.interactive_LCM2uDIS_outputs import launch_lcmm_post_cell_event_pipeline





class ConfigGUI(tk.Tk):
    """
    A GUI class for configuring settings and launching interactive plots.

    This class creates a graphical user interface that allows users to modify settings specified in a configuration file
    and initiate the generation of interactive plots based on those settings. The GUI is built using Tkinter and
    supports loading, editing, and saving the configuration, as well as providing a way to select the input data file
    for plotting.

    Attributes:
        root (tk.Tk): The root Tkinter window object.
        vars (dict): A dictionary to store the values of configuration settings.
        config (configparser.ConfigParser): A parser for reading the configuration file.

     Methods:
        __init__: Class constructor which initializes the GUI, binds UI elements, and loads the default configuration.
        _on_frame_resize(event): Adjusts the scroll region of the canvas when the frame is resized.
        _add_color_dropdown(parent, variable, row): Creates a color selection dropdown within the given parent widget.
        _add_configuration_parameters(parent): Dynamically creates widgets for configuration parameters within the given
         parent widget.
        _update_progress: Callback for updating progress bar
        _run_long_task: Thread for running interactivePlot code so that progress bar shows
        _create_report: Handles the creation of an interactive report based on user inputs.

    The GUI is launched by creating an instance of this class and passing the root Tkinter window to it. The main window
    then displays various configuration options, each represented by a widget, and allows the user to save their
    settings and run the plotting process.

    Example:
        root = tk.Tk()
        app = ConfigGUI(root)
        root.mainloop()
    """
    def __init__(self, root):
        """
        Initialize the configuration GUI.

        This constructor sets up the UI elements, including frames, buttons, and entry widgets for each setting in the
        configuration file. It also handles the loading of the default configuration file.

        Parameters:
            root (tk.Tk): The root Tkinter window object where the GUI will be attached.
        """
        super().__init__()
        # Get the path of the current script (resolve the actual path if it's a symlink)
        script_path = Path(__file__).resolve()

        # Get the directory where the script is located
        script_dir = script_path.parents[1]

        # Path to the config_plot.ini file
        default_config_path = script_dir /'ScPARK'/ 'post_raw_data_processing' / 'report_generation'/'LCMM_reports' /'config_files_template'/ 'config_uDIS_plot.ini'
        # print(default_config_path)
        self.root = root
        self.vars = {}
        self.config = configparser.ConfigParser()
        self.config.read(default_config_path, encoding='utf-8')  # Read config file

        # Main frame to contain the canvas and scrollbar
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(side="top", fill="both", expand=True)

        # Create a scrollbar and a canvas within the main frame
        self.scrollbar = ttk.Scrollbar(self.main_frame, orient="vertical")
        self.canvas = tk.Canvas(self.main_frame, yscrollcommand=self.scrollbar.set)
        self.scrollbar.config(command=self.canvas.yview)

        # Layout the scrollbar and canvas within the main frame
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        # Create a frame inside the canvas
        self.inner_frame = ttk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")

        # Update the scroll region when the size of the frame changes
        self.inner_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.root.bind("<Configure>", self._on_frame_resize)

        # Add configuration parameters
        self._add_plot_configuration_parameters(self.inner_frame)

        # Create Report Button outside the main frame
        self.report_button_frame = ttk.Frame(self.root)  # Create a frame for the button
        self.report_button_frame.pack(side="bottom", fill="x", padx=10, pady=10)  # Pack the frame at the bottom

        self.report_button = ttk.Button(self.report_button_frame, text="Create LCM2uDIS .html report and Palm .txt",
                                        command=self._create_report)
        self.report_button.pack(pady=5)  # Pack the button inside the button frame

        self.root.update_idletasks()  # Update layout
        width = self.inner_frame.winfo_reqwidth() + self.scrollbar.winfo_width()
        height = 600  # Set a default height or calculate it dynamically
        self.root.geometry(f"{width}x{height}")  # Update the window size


        # Bind window close event to properly exit
        self.root.protocol("WM_DELETE_WINDOW", self._close_app)
        self._close_window()



    def _close_window(self):
        # pass
        try:
            self.destroy()
        except tk.TclError:
            pass  # window already destroyed

    def _close_app(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def _on_frame_resize(self, event):
        """
        Responds to the resizing of the inner frame within the canvas.

        When the inner frame is resized, this method updates the scrolling region of the canvas to match the new size
        of the frame, ensuring that the scrollbar accurately reflects the size of the content.

        Parameters:
            event: The event object containing details about the resize event.
        """
        # Set the canvas scrolling region to the size of the frame
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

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
        dropdown =  ttk.Combobox(parent, textvariable=variable, values=color_names)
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

        for section in self.config.sections():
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
            for key, value in self.config.items(section):
                ttk.Label(outer_frame, text=key).grid(row=row_num, column=0, padx=5, pady=5, sticky="w")

                if section == "Flags":
                    row_frame = ttk.Frame(outer_frame)
                    var = tk.StringVar(value=str(value))
                    radio_true = ttk.Radiobutton(row_frame, text="True", variable=var, value="true")
                    radio_true.pack(side="left", padx=5)
                    radio_false = ttk.Radiobutton(row_frame, text="False", variable=var, value="false")
                    radio_false.pack(side="left", padx=5)
                    row_frame.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.vars[f"{section}__{key}"] = var
                elif "preprocessing_method" in key:
                    row_frame = ttk.Frame(outer_frame)
                    var = tk.StringVar(value=str(value))
                    radio_filter = ttk.Radiobutton(row_frame, text="filter", variable=var, value="filter")
                    radio_filter.pack(side="left", padx=5)
                    radio_smooth = ttk.Radiobutton(row_frame, text="smooth", variable=var, value="smooth")
                    radio_smooth.pack(side="left", padx=5)
                    row_frame.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.vars[f"{section}__{key}"] = var
                elif key.startswith("palette"):
                    # Create a StringVar and set its value
                    color_var = tk.StringVar(value=value)
                    # Create a dropdown for color selection
                    ConfigGUI._add_color_dropdown(outer_frame, color_var, row_num)
                    # Store the StringVar for later use
                    self.vars[f"{section}__{key}"] = color_var
                elif key.startswith('nan_policy'):
                    combo = ttk.Combobox(outer_frame, values=["raise", "propagate", "omit"], state="readonly")
                    combo.set(value)  # Set the current value
                    combo.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.vars[f"{section}__{key}"] = combo
                elif key.startswith('method'):
                    method_values = ['leastsq', 'least_squares', 'differential_evolution', 'brute' 'basinhopping',
                                     'ampgo', 'nelder', 'lbfgsb', 'powell', 'cg', 'newton', 'cobyla', 'bfgs', 'tnc',
                                     'trust-ncg', 'trust-exact', 'trust-krylov', 'trust-constr', 'dogleg', 'slsqp',
                                     'emcee', 'shgo', 'dual_annealing']
                    combo = ttk.Combobox(outer_frame, values=method_values, state="readonly")
                    combo.set(value)  # Set the current value
                    combo.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.vars[f"{section}__{key}"] = combo
                elif key == 'mode':
                    combo = ttk.Combobox(outer_frame,
                                         values=['nearest', 'reflect', 'constant', 'mirror', 'wrap'],
                                         state="readonly")
                    combo.set(value)  # Set the current value
                    combo.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.vars[f"{section}__{key}"] = combo

                elif key.startswith('ranking_feature'):
                    combo = ttk.Combobox(outer_frame,
                                         values=['slope_max', 'k', 'slope_mean_four_last_frames', 'NN_confidence'],
                                         state="readonly")
                    combo.set(value)  # Set the current value
                    combo.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.vars[f"{section}__{key}"] = combo
                else:
                    # Create a regular entry for other parameters
                    entry = ttk.Entry(outer_frame)
                    entry.insert(0, value)
                    entry.grid(row=row_num, column=1, padx=5, pady=5, sticky="ew")
                    self.vars[f"{section}__{key}"] = entry
                    if section == "RankingParameters":
                        print(key)
                    else:
                        pass

                row_num += 1

            section_num += 1

    def _update_progress(self, progress, message=""):
        """
        Updates the progress bar and the accompanying text message.

        This method is intended to be used as a callback to reflect the progress of a long-running task.

        Parameters:
            progress (int): The progress percentage to be displayed on the progress bar.
            message (str): The text message to be displayed alongside the progress bar.
        """
        print(f"[{progress}%] {message}", flush=True)
        try:
            # Update the progress bar value
            self.progress_bar['value'] = progress
            # Update the label text
            self.progress_label.config(text=message)
            self.progress_window.update()
        except (tk.TclError, AttributeError):
            pass

    def _run_long_task(self, new_excel_file, config_path,progress_callback):
        """
        Executes a long-running task in a separate thread.

        This method is designed to run the task of generating an interactive plot using data from a specified file,
        reporting progress through a callback function.

        Parameters:
            pkl_file_path (str): Path to the pickle file containing the data.
            config_path (str): Path to the configuration file.
            group_by (str): The column name used to group data in the plot.
            progress_callback (function): The callback function to update progress.
        """

        # Call the long-running interactive plot function with the progress callback
        is_true = launch_lcmm_post_cell_event_pipeline(new_excel_file, config_path,
                                                         progress_callback )
        if progress_callback and is_true:
            progress_callback(100, 'Tous les scripts ont été exécutés avec succès.')
        return is_true

        # # After the task is complete, close the progress window and show the main GUI
        # self.root.after(30, self.progress_window.destroy)
        # self.root.after(30, self.root.destroy)




    def _create_report(self):
        """
        Handles the creation of an interactive report based on user inputs.

        This method updates the configuration settings based on user inputs, saves the config_plot.ini file to the
        same directory as the chosen pickle data frame file, and initiates the process of generating interactive plots
        and the html report. It also manages the display of the progress window during the report generation.
        """
        # Update config with new values
        print('Create report')
        for parameter, widget in self.vars.items():
            section, key = parameter.split("__")
            # Check the widget type and get the value accordingly
            if isinstance(widget, tk.StringVar):
                value = widget.get()
            elif isinstance(widget, ttk.Combobox):
                value = widget.get()
            else:
                value = widget.get()
            print(section, key, value)
            self.config.set(section, key, value)

        # Open a file chooser dialog to select a pkl file
        # Get the HOME environment variable; if not set, default to the current directory
        # Set the initial directory to the desired default location
        # Get config gui file
        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file), encoding='utf-8')
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        default_folder = config_glow.get('Paths','default_saving_folder')
        if not os.path.isdir(default_folder):
            messagebox.showwarning(
                "Folder not found",
                f"The default folder from config_glow.ini is not visible:\n{default_folder}\n\n"
                "If you are using Docker, check that it is mounted in docker-compose.yml.")
            default_folder = os.getcwd()
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        new_excel_file = filedialog.askopenfilename(initialdir=default_folder, filetypes=[('Metadata...EndFrame', '*.xlsx')])
        if not  new_excel_file:
            return  # User canceled the file selection

        # Determine the directory of the chosen pkl file
        pkl_dir = os.path.dirname( new_excel_file)

        # Path to the config_plot.ini file in the same directory as the pkl file
        config_path = os.path.join(pkl_dir, 'config_uDIS_plot.ini')


        # Check if config_plot.ini already exists in the directory
        if not os.path.exists(config_path):
            if not os.access(pkl_dir, os.W_OK):
                messagebox.showerror("Error", f"Cannot write to the folder:\n{pkl_dir}")
                return False

            # Save the updated config in that directory
            with open(config_path, 'w', encoding='utf-8') as configfile:
                self.config.write(configfile)

            # Get the value for 'Group by' variable from the GUI (assuming it's stored in self.vars)
            group_by = self.vars.get('PlottingParameters__group_by', None).get()
            # Hide the main GUI
            self.root.withdraw()

            # Create a new progress window
            self.progress_window = tk.Toplevel(self.root)
            self.progress_window.title("Progress")

            # Create a Frame for the progress bar and label
            self.progress_frame = ttk.Frame(self.progress_window)
            self.progress_frame.pack(fill=tk.X, expand=True, padx=10, pady=10)

            # Create and pack the progress bar
            self.progress_bar = ttk.Progressbar(self.progress_frame, orient="horizontal", mode="determinate")
            self.progress_bar.pack(fill=tk.X, expand=True)

            # Create and pack the label below the progress bar
            self.progress_label = ttk.Label(self.progress_frame, text="Starting...", width=30)
            self.progress_label.pack(fill=tk.X)
            self.progress_window.update()

            # # Start the long-running task in a separate thread
            # # threading.Thread(target=self._run_long_task, args=( new_excel_file,
            #                                                     config_path,
            #                                                     self._update_progress),daemon=True).start()
            try:
                launch_lcmm_post_cell_event_pipeline(new_excel_file,
                                                     config_path,
                                                     progress_callback =  self._update_progress)
            except Exception as error:
                messagebox.showerror("Error", f"The report generation failed:\n{error}")
                raise

            # print(new_excel_file,config_path,self._update_progress)
            self._close_window()
            # lcmm_post_cell_events_pipeline.launch_lcmm_post_cell_event_pipeline(new_excel_file, config_path,
            #                                                  progress_callback = None)
            # self._run_long_task(new_excel_file,
            #                     config_path,
            #                     self._update_progress)
            # Close the application after the report is generated
            # self.root.quit()  # Stop the Tkinter event loop
            self.root.destroy()  # Destroy the root window (this closes the window)

            # After the task is complete, close the progress window and show the main GUI
            # After the task, close the app
            # self.root.after(10, self.root.destroy())
            sys.exit(0)
            return True

        else:
            messagebox.showerror("Error", "Move or delete existing file " + config_path)
            return False

if __name__ == "__main__":
    # Main window
    root = tk.Tk()
    root.geometry("600x600")
    root.title("Generate LCM2uDIS Outputs (html report + palm coordinates)")  # Set the title of the window
    app = ConfigGUI(root)
    root.mainloop()
    if sys.stdin.isatty() and not os.path.exists("/.dockerenv"):
        input("Press Enter to close the terminal...")
    # root.quit()  # Stop the Tkinter event loop
    # root.destroy()  # Destroy the root window (this closes the window)