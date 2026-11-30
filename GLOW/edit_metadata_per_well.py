from datetime import datetime
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import pandas as pd
import os
import re
import configparser

# TIFF files produced by organise_imagexpress.py, e.g.
#   20261126_LCM_CDDP-01-Scene-3-P3-E05.tif
# base = 20261126_LCM_CDDP, scene = 3, position = P3, well = E05
TIF_NAME_RE = re.compile(
    r'^(?P<base>.+?)-\d+-Scene-(?P<scene>\d+)-(?P<position>P\d+)-(?P<well>[A-Za-z]\d{1,2})\.tiff?$',
    re.IGNORECASE,
)


def detect_file_type(folder_path):
    """
    Look at the selected folder and decide which kind of data it holds.
    Returns (file_type, files) with file_type in 'czi', 'tif', 'subdir' or None.
    """
    entries = os.listdir(folder_path)

    czi_files = sorted(f for f in entries if f.lower().endswith('.czi'))
    if czi_files:
        return 'czi', czi_files

    all_tifs = [f for f in entries if f.lower().endswith(('.tif', '.tiff'))]
    tif_files = [f for f in all_tifs if TIF_NAME_RE.match(f)]
    if tif_files:
        # sort by scene number so positions appear as 1, 2, 3, ... 10 (not 1, 10, 2)
        tif_files.sort(key=lambda f: int(TIF_NAME_RE.match(f).group('scene')))
        ignored = sorted(set(all_tifs) - set(tif_files))
        if ignored:
            print(f'{len(ignored)} .tif ignored (name does not match '
                  f'{{name}}-01-Scene-N-PN-{{Well}}.tif): {ignored[:5]}')
        return 'tif', tif_files
    if all_tifs:
        messagebox.showerror(
            "Error",
            f"{len(all_tifs)} .tif files found but none is named like "
            "'{date}_{exp}_{drug}-01-Scene-N-PN-{Well}.tif'.\n"
            "Run organise_imagexpress.py on the raw folder first.")
        return None, []

    subdirectories = sorted(d for d in entries
                            if os.path.isdir(os.path.join(folder_path, d))
                            and '_treat' in d)
    if subdirectories:
        return 'subdir', subdirectories

    return None, []


def clear_all():
    # Clear the dataframes and UI widgets
    global df
    global well_df
    global tree, date_entry, assay_entry, scientist_combobox, drug_unit_entry, hypothesis_entry, time_of_treatment_entry, time_of_acquisition_entry

    # Clear the Treeview widget
    for row in tree.get_children():
        tree.delete(row)

    # Clear the Entry widgets
    date_entry.delete(0, 'end')
    assay_entry.delete(0, 'end')
    hypothesis_entry.delete(0, 'end')
    time_of_treatment_entry.delete(0, 'end')
    time_of_acquisition_entry.delete(0, 'end')

    # Clear the Combobox (assuming you want to clear its current value)
    scientist_combobox.set("")
    df = pd.DataFrame(
        columns=["Folder", "Filename", "Date", "Scientist", "Time of Treatment", "Time of Acquisition",
                 "Hypothesis", "Assay", "Well", "Position"])

    well_df = pd.DataFrame(
        columns=["Well", "Cell Line", "Clone", "Treatment", "Dose", "Unit", "Control Well", "Cell Event Filter",
                 "Treatment2", "Dose2", "Unit2"])

    # 2. Clear the Treeview widget
    for row in tree.get_children():
        tree.delete(row)
    save_entry.delete(0, 'end')
    disable_elements()

def enable_elements():
    """Enable UI elements."""
    date_entry.config(state=tk.NORMAL)
    assay_entry.config(state=tk.NORMAL)
    scientist_combobox.config(state=tk.NORMAL)
    time_of_acquisition_entry.config(state=tk.NORMAL)
    time_of_treatment_entry.config(state=tk.NORMAL)
    hypothesis_entry.config(state=tk.NORMAL)
    save_button.config(state=tk.NORMAL)
    save_entry.config(state=tk.NORMAL)

def disable_elements():
    """Disable UI elements."""
    date_entry.config(state=tk.DISABLED)
    assay_entry.config(state=tk.DISABLED)
    scientist_combobox.config(state=tk.DISABLED)
    time_of_acquisition_entry.config(state=tk.DISABLED)
    time_of_treatment_entry.config(state=tk.DISABLED)
    hypothesis_entry.config(state=tk.DISABLED)
    save_button.config(state=tk.DISABLED)
    save_entry.config(state=tk.DISABLED)


def add_position(filename, folder_path, well, position):
    """Add one image (one position) to df, and its well to well_df if new."""
    metadata = {
        "Filename": filename,
        "Folder": folder_path,
        "Well": well,
        "Position": position
    }
    df.loc[len(df)] = metadata

    if well not in well_df["Well"].values:
        well_df.loc[len(well_df)] = [well, "", "", "", "", "", "", "", "", "", ""]


def open_folder():
    clear_all()
    # Directory for default file selection
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
        
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    config_glow.read(os.path.join(current_folder, config_glow_file))
    print(os.path.join(current_folder, config_glow_file))
    default_folder = config_glow.get('Paths','default_raw_data_folder')  
    folder_path = filedialog.askdirectory(initialdir = default_folder)
    
    
    if folder_path:
        # 1. Find out whether the folder holds .czi, .tif or "_treat" subfolders
        file_type, files = detect_file_type(folder_path)
        if file_type is None:
            if not files:
                messagebox.showerror("Error", "No .czi, no .tif and no suitable subdirectories found in the selected folder!")
            return
        print(f'Detected file type: {file_type} ({len(files)} files)')

        # 2. Default save folder name
        if file_type == 'tif':
            # 20261126_LCM_CDDP-01-Scene-3-P3-E05.tif -> 20261126_LCM_CDDP
            save_folder_path = TIF_NAME_RE.match(files[0]).group('base')
        else:
            index = files[0].lower().find('_treat')
            save_folder_path = files[0][:index]
        save_entry.config(state=tk.NORMAL)
        save_entry.insert(0, save_folder_path)

        # 3. Read well and position of every file
        if file_type == 'tif':
            for tif_file in files:
                m = TIF_NAME_RE.match(tif_file)
                well = m.group('well').upper()
                position = m.group('position')  # e.g. "P3", same format as for .czi
                add_position(tif_file, folder_path, well, position)

        elif file_type == 'subdir':
            for subdir in files:
                # Extracting metadata from the subdirectory name
                parts = subdir.split('-')
                position = parts[4]  # Assuming position is the third part
                well = parts[5][:-4]  # Assuming well is the second part
                index2 = subdir.find('.czi')
                add_position(subdir[:index2+4], folder_path, well, position)

        else:  # czi
            # Imported only here so the GUI also works for .tif without aicsimageio
            from aicsimageio import AICSImage
            for czi_file in files:
                img = AICSImage(os.path.join(folder_path, czi_file))
                position, well = img.current_scene.split("-")
                add_position(czi_file, folder_path, well, position)

        # Check for metadata.txt
        metadata_path = os.path.join(folder_path, "metadata.txt")
        if os.path.exists(metadata_path):
            with open(metadata_path, "r") as f:
                lines = f.readlines()
                if len(lines) >= 6:
                    date, assay, scientist, hypothesis, time_of_treatment, time_of_acquisition = lines[:6]
                    date_entry.config(state=tk.NORMAL)
                    date_entry.delete(0, tk.END)
                    date_entry.insert(0, date.strip())

                    assay_entry.config(state=tk.NORMAL)
                    assay_entry.delete(0, tk.END)
                    assay_entry.insert(0, assay.strip())

                    scientist_combobox.config(state=tk.NORMAL)
                    scientist_combobox.set(scientist.strip())

                    hypothesis_entry.config(state=tk.NORMAL)
                    hypothesis_entry.delete(0, tk.END)
                    hypothesis_entry.insert(0, hypothesis.strip())

                    time_of_treatment_entry.config(state=tk.NORMAL)
                    time_of_treatment_entry.delete(0, tk.END)
                    time_of_treatment_entry.insert(0, time_of_treatment.strip())

                    time_of_acquisition_entry.config(state=tk.NORMAL)
                    time_of_acquisition_entry.delete(0, tk.END)
                    time_of_acquisition_entry.insert(0, time_of_acquisition.strip())

        # Insert unique wells into the Treeview
        for _, row in well_df.sort_values(by="Well").iterrows():
            tree.insert("", "end", values=row.tolist())

        enable_elements()

def edit_metadata(event):
    global well_df
    item = tree.selection()[0]
    well = tree.item(item, "values")[0]

    # Get the current data from well_df for the selected well
    current_data = well_df[well_df["Well"] == well].iloc[0]

    edit_win = tk.Toplevel(root)
    edit_win.title(f"Edit Metadata for Well {well}")

    # Cell Line Entry
    tk.Label(edit_win, text="Cell Line").grid(row=0, column=0, padx=5, pady=5, sticky="w")
    cell_type_entry = tk.Entry(edit_win)
    cell_type_entry.grid(row=0, column=1, padx=5, pady=5, sticky='ew')
    cell_type_entry.insert(0, current_data["Cell Line"])

    # Clone Entry
    tk.Label(edit_win, text="Clone").grid(row=1, column=0, padx=5, pady=5, sticky="w")
    clone_entry = tk.Entry(edit_win)
    clone_entry.grid(row=1, column=1, padx=5, pady=5, sticky='ew')
    clone_entry.insert(0, current_data["Clone"])

    # Treatment Entry
    tk.Label(edit_win, text="Treatment").grid(row=2, column=0, padx=5, pady=5, sticky="w")
    treatment_entry = tk.Entry(edit_win)
    treatment_entry.grid(row=2, column=1, padx=5, pady=5, sticky='ew')
    treatment_entry.insert(0, current_data["Treatment"])

    # Dose Entry with Radio buttons
    tk.Label(edit_win, text="Dose").grid(row=3, column=0, padx=5, pady=5, sticky="w")

    dose_radio_frame = tk.Frame(edit_win)
    dose_radio_frame.grid(row=3, column=1, sticky="ew")
    dose_entry = tk.Entry(dose_radio_frame, width=10)
    dose_entry.grid(row=0, column=0, padx=5, pady=5, sticky='ew')
    dose_entry.insert(0, current_data["Dose"])

    # If "Drug Unit" is empty or None, default to "ng/mL"
    if current_data["Unit"] == "":
        drug_unit_var = tk.StringVar(value="ng/mL")
    else:
        drug_unit_var = tk.StringVar(value=current_data["Unit"])

    tk.Radiobutton(dose_radio_frame, text="ng/mL", variable=drug_unit_var, value="ng/mL").grid(row=0, column=1, padx=2)
    tk.Radiobutton(dose_radio_frame, text="nM", variable=drug_unit_var, value="nM").grid(row=0, column=2, padx=2)
    tk.Radiobutton(dose_radio_frame, text="NK/T", variable=drug_unit_var, value="NK/T").grid(row=0, column=3, padx=2)
    tk.Radiobutton(dose_radio_frame, text="μL", variable=drug_unit_var, value="μL").grid(row=0, column=4, padx=2)

    # Control Well ComboBox
    wells = sorted(well_df["Well"].to_list())
    tk.Label(edit_win, text="Control Well").grid(row=4, column=0, padx=5, pady=5, sticky='w')
    control_well_combobox = ttk.Combobox(edit_win, values=wells, state="readonly")
    control_well_combobox.grid(row=4, column=1, padx=5, pady=5, sticky='ew')

    if current_data["Control Well"] == "":
        control_well_value = well
    else:
        control_well_value = current_data["Control Well"]

    control_well_combobox.set(control_well_value)

    # Cell Event Filter with Radio buttons
    tk.Label(edit_win, text="Cell Event Filter").grid(row=5, column=0, padx=5, pady=5, sticky="w")

    if current_data["Cell Event Filter"] == "":
        cell_event_var = tk.StringVar(value="Division")
    else:
        cell_event_var = tk.StringVar(value=current_data["Cell Event Filter"])

    event_radio_frame = tk.Frame(edit_win)
    event_radio_frame.grid(row=5, column=1, sticky="ew")
    tk.Radiobutton(event_radio_frame, text="Division", variable=cell_event_var, value="Division").grid(row=0, column=0, padx=2)
    tk.Radiobutton(event_radio_frame, text="Death", variable=cell_event_var, value="Death").grid(row=0, column=1, padx=2)

    # This variable keeps track of whether additional treatment widgets are displayed
    additional_treatment_displayed = False
    treatment_label2 = None
    treatment_entry2 = None
    dose_label2 = None
    dose_radio_frame2 = None
    dose_entry2 = None
    drug_unit_var2 = None

    def add_additional_treatment():
        nonlocal additional_treatment_displayed, treatment_label2, treatment_entry2, dose_label2, dose_radio_frame2, \
            dose_entry2, drug_unit_var2, save_meta_button

        if additional_treatment_displayed:
            return

        # Treatment2 Entry
        treatment_label2 = tk.Label(edit_win, text="Treatment2")
        treatment_label2.grid(row=8, column=0, padx=5, pady=5, sticky="w")
        treatment_entry2 = tk.Entry(edit_win)
        treatment_entry2.grid(row=8, column=1, padx=5, pady=5, sticky='ew')
        treatment_entry2.insert(0, current_data["Treatment2"])

        # Dose2 Entry with Radio buttons
        dose_label2 = tk.Label(edit_win, text="Dose2")
        dose_label2.grid(row=9, column=0, padx=5, pady=5, sticky="w")

        dose_radio_frame2 = tk.Frame(edit_win)
        dose_radio_frame2.grid(row=9, column=1, sticky="ew")
        dose_entry2 = tk.Entry(dose_radio_frame2, width=10)
        dose_entry2.grid(row=0, column=0, padx=5, pady=5, sticky='ew')
        dose_entry2.insert(0, current_data["Dose2"])

        # If "Drug Unit" is empty or None, default to "ng/mL"
        if current_data["Unit2"] == "":
            drug_unit_var2 = tk.StringVar(value="ng/mL")
        else:
            drug_unit_var2 = tk.StringVar(value=current_data["Unit2"])

        tk.Radiobutton(dose_radio_frame2, text="ng/mL", variable=drug_unit_var2, value="ng/mL").grid(row=0, column=1,
                                                                                                   padx=2)
        tk.Radiobutton(dose_radio_frame2, text="nM", variable=drug_unit_var2, value="nM").grid(row=0, column=2, padx=2)
        tk.Radiobutton(dose_radio_frame2, text="NK/T", variable=drug_unit_var2, value="NK/T").grid(row=0, column=3,
                                                                                                 padx=2)
        tk.Radiobutton(dose_radio_frame2, text="μL", variable=drug_unit_var2, value="μL").grid(row=0, column=4,
                                                                                                   padx=2)

        # Change the button's command and text
        additional_treatment_button.config(text="Remove Additional Treatment", command=remove_additional_treatment)

        additional_treatment_displayed = True

        save_meta_button.grid(row=11, column=0, pady=10, columnspan=2)

    def remove_additional_treatment():
        nonlocal additional_treatment_displayed, treatment_label2, treatment_entry2, dose_label2, dose_radio_frame2, \
            dose_entry2, drug_unit_var2
        if not additional_treatment_displayed:
            return
        treatment_label2.grid_forget()
        treatment_entry2.grid_forget()
        dose_label2.grid_forget()
        dose_radio_frame2.grid_forget()

        # Reset values in well_df
        well_df.loc[well_df["Well"] == well, ["Treatment2", "Dose2", "Unit2"]] = ""

        # Change the button's command and text
        additional_treatment_button.config(text="Add Additional Treatment", command=add_additional_treatment)
        additional_treatment_displayed = False

        # Adjust button placements
        additional_treatment_button.grid(row=6, column=0, pady=10)
        save_meta_button.grid(row=7, column=0, pady=10, columnspan=2)

    # If additional treatment exists for this well, automatically display it
    treatment2 = current_data["Treatment2"]

    if treatment2 != "":
        button_text = "Remove Additional Treatment"
    else:
        button_text = "Add Additional Treatment"

    additional_treatment_button = ttk.Button(edit_win, text=button_text, width=25,
                                             command=remove_additional_treatment if button_text == "Remove Additional Treatment" else add_additional_treatment)
    additional_treatment_button.grid(row=6, column=0, pady=10)

    def save_changes():
        # Update the DataFrame
        well_df.loc[well_df["Well"] == well, "Cell Line"] = cell_type_entry.get()
        well_df.loc[well_df["Well"] == well, "Clone"] = clone_entry.get()
        well_df.loc[well_df["Well"] == well, "Treatment"] = treatment_entry.get()
        well_df.loc[well_df["Well"] == well, "Dose"] = dose_entry.get()
        well_df.loc[well_df["Well"] == well, "Unit"] = drug_unit_var.get()
        well_df.loc[well_df["Well"] == well, "Cell Event Filter"] = cell_event_var.get()
        well_df.loc[well_df["Well"] == well, "Control Well"] = control_well_combobox.get()

        if additional_treatment_displayed:
            treatment2_value = treatment_entry2.get()
            dose2_value = dose_entry2.get()

            if not treatment2_value or not dose2_value:
                tk.messagebox.showerror("Error", "Please fill out Treatment2 and Dose2 or use the 'Remove' option.")
                return
            else:
                well_df.loc[well_df["Well"] == well, "Treatment2"] = treatment2_value
                well_df.loc[well_df["Well"] == well, "Dose2"] = dose2_value
                well_df.loc[well_df["Well"] == well, "Unit2"] = drug_unit_var2.get()

        # Prepare the values to update in the tree
        tree_values = [
            well,  # Well
            cell_type_entry.get(),  # Cell Type
            clone_entry.get(),  # Clone
            treatment_entry.get(),  # Treatment
            dose_entry.get(),  # Dose
            drug_unit_var.get(),  # Unit
            control_well_combobox.get(),  # Control (takes the value of Control Well)
            cell_event_var.get()  # Cell Event Filter
        ]

        # Update the TreeView
        for i, row in well_df.iterrows():
            if row["Well"] == well:
                tree.item(item, values=tree_values)

        # Close the edit window
        edit_win.destroy()

    save_meta_button = ttk.Button(edit_win, text="Save Changes", command=save_changes)
    if treatment2 != "":
        add_additional_treatment()

    if not additional_treatment_displayed:
        save_meta_button.grid(row=7, column=0, pady=10, columnspan=2)

    edit_win.wait_visibility()  # wait until the window is actually on screen
    edit_win.grab_set()
    root.wait_window(edit_win)


def validate_initial_fields():
    """Validate the fields to ensure date and time are reasonable"""

    # HH:MM
    time_pattern = re.compile(r"^([0-1]?[0-9]|2[0-3]):([0-5][0-9])$")

    if not time_pattern.match(time_of_treatment_entry.get()):
        tk.messagebox.showerror("Error",
                            "Treatment time should be in the format HH:MM with valid hours and minutes.")
        return False

    if not time_pattern.match(time_of_acquisition_entry.get()):
        tk.messagebox.showerror("Error",
                            "Acquisition time should be in the format HH:MM with valid hours and minutes.")
        return False

    # Ensure that Treatment time is before Acquisition time
    # Convert the strings into datetime.time objects
    treatment_dt = datetime.strptime(time_of_treatment_entry.get(), "%H:%M").time()
    acquisition_dt = datetime.strptime(time_of_acquisition_entry.get(), "%H:%M").time()
    # If Treatment is later than Acquisition, raise error
    if treatment_dt > acquisition_dt:
        tk.messagebox.showerror("Error", "Treatment time should be before acquisition time.")
        return False

    if not date_entry.get().strip():
        messagebox.showerror("Error", "Date is empty!")
        return False

    if not scientist_combobox.get().strip():
        messagebox.showerror("Error", "Scientist is empty!")
        return False

    if not hypothesis_entry.get().strip():
        messagebox.showerror("Error", "Hypothesis is empty!")
        return False

    # Check that date makes sense
    # We've checked everything else already so this will return true if the date format is correct
    formats = ["%Y-%m-%d", "%Y%m%d", "%Y/%m/%d"]
    for fmt in formats:
        try:
            datetime.strptime(date_entry.get(), fmt)
            return True
        except ValueError:
            pass  # Try the next format
    messagebox.showerror("Error",
                         "Invalid date format! Please use a recognized format (e.g., YYYY-MM-DD, YYYYMMDD, YYYY/MM/DD).")
    return False  # If all formats fail, return False

# Helper function to sanitize names
def clean_string(s):
    # Replace anything that's not alphanumeric or underscore with an underscore
    return re.sub('[^0-9a-zA-Z_]+', '_', s)


def save_to_excel():
    if validate_initial_fields():
        global df
        # Set constant values for all rows in df
        df["Date"] = date_entry.get()
        df["Assay"] = assay_entry.get()
        df["Scientist"] = scientist_combobox.get()
        df["Hypothesis"] = hypothesis_entry.get()
        df["Time of Treatment"] = time_of_treatment_entry.get()
        df["Time of Acquisition"] = time_of_acquisition_entry.get()

        # Validate that each well has values for all required columns
        required_cols = ["Well", "Cell Line", "Clone", "Treatment", "Dose", "Unit", "Control Well", "Cell Event Filter"]
        missing_values = well_df[required_cols].replace('', pd.NA).isna().sum().sum()
        if missing_values > 0:
            messagebox.showerror("Error", "Please ensure all wells have values for each required column!")
            return

        formats = ["%Y-%m-%d", "%Y%m%d", "%Y/%m/%d"]
        for fmt in formats:
            try:
                parsed_date = datetime.strptime(date_entry.get(), fmt)
	
            except ValueError:
                pass  # Try the next format
        # Parse the date and format it
        formatted_date = parsed_date.strftime('%Y%m%d')
        # Update the main df with all columns from well_df
        df = df.merge(well_df, on='Well', how='left')

        # Construct the save directory and file name
        # base_dir = os.path.join('/media', 'jrxlab', 'LCM_HD_1', '02_Image_Analyses_data')
        # base_dir = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_Analysis','2025')
        # Directory for default file selection
        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file))
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
     
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        base_dir = config_glow.get('Paths','default_saving_folder') 
        print("hahahaha",base_dir) 


        #folder_name = f"{formatted_date}_{assay_str}_{cell_line_str}_{clone_str}_{drug_str}_{time_str}"
        folder_name = clean_string(save_entry.get())
        save_directory = os.path.join(base_dir,  folder_name)

        # If directory does not exist, create it
        if not os.path.exists(save_directory):
            os.makedirs(save_directory)

        # Check if a file already exists and then incrementally add a number
        file_name = "metadata.xlsx"
        counter = 1
        while os.path.exists(os.path.join(save_directory, file_name)):
            file_name = f"metadata({counter}).xlsx"
            counter += 1

        # Construct full file path
        file_path = os.path.join(save_directory, file_name)

        # Save the DataFrame
        df.to_excel(file_path, index=False)
        messagebox.showinfo("Success", f"Data saved successfully to {file_path}")
        root.destroy()


root = tk.Tk()
root.title("Metadata Editor")

frame = ttk.Frame(root, padding="10")
frame.grid(row=0, column=0, sticky='ew')

open_button = ttk.Button(frame, text="Open Folder", command=open_folder)
open_button.grid(row=0, column=0, columnspan=2, pady=5)

# Top fields
tk.Label(frame, text="Date").grid(row=1, column=0, sticky='w', padx=5, pady=5)
date_entry = tk.Entry(frame, width=10, state=tk.DISABLED)
date_entry.grid(row=1, column=1, padx=5, pady=5, sticky='ew')

tk.Label(frame, text="Assay").grid(row=2, column=0, sticky='w', padx=5, pady=5)
assay_entry = tk.Entry(frame, width=10, state=tk.DISABLED)
assay_entry.grid(row=2, column=1, padx=5, pady=5, sticky='ew')

# Scientist combobox
 # Get config gui file
config_glow_file = "config_glow.ini"
current_folder = os.getcwd()
if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
    config_glow_file = "GLOW/config_glow.ini"
# Get configuration for processing trajectories
config_glow = configparser.ConfigParser()
# print(config_file)
config_glow.read(config_glow_file)

 
scientists_list = list(dict(config_glow.items('ScientistNames')).values())
tk.Label(frame, text="Scientist").grid(row=3, column=0, sticky='w', padx=5, pady=5)
scientist_combobox = ttk.Combobox(frame, values=scientists_list, state=tk.DISABLED, width=10)
scientist_combobox.grid(row=3, column=1, padx=5, pady=5, sticky='ew')

tk.Label(frame, text="Hypothesis").grid(row=4, column=0, sticky='w', padx=5, pady=5, rowspan=2)
hypothesis_entry = tk.Entry(frame, width=10, state=tk.DISABLED)
hypothesis_entry.grid(row=4, column=1, padx=5, pady=5, sticky='ew')

tk.Label(frame, text="Time of Treatment (HH:MM)").grid(row=6, column=0, sticky='w', padx=5, pady=5)
time_of_treatment_entry = tk.Entry(frame, width=10, state=tk.DISABLED)
time_of_treatment_entry.grid(row=6, column=1, padx=5, pady=5, sticky='ew')

tk.Label(frame, text="Time of Acquisition (HH:MM)").grid(row=7, column=0, sticky='w', padx=5, pady=5)
time_of_acquisition_entry = tk.Entry(frame, width=10, state=tk.DISABLED)
time_of_acquisition_entry.grid(row=7, column=1, padx=5, pady=5, sticky='ew')

tk.Label(frame, text="Save Folder (under Image_analysis)").grid(row=8, column=0, sticky='w', padx=5, pady=5)
save_entry = tk.Entry(frame, width=10, state=tk.DISABLED)
save_entry.grid(row=8, column=1, padx=5, pady=5, sticky='ew')

columns = ["Well", "Cell Line", "Clone", "Treatment", "Dose", "Unit", "Control", "Cell Event Filter"]
tree = ttk.Treeview(frame, columns=columns, show="headings")
for col in columns:
    tree.heading(col, text=col, anchor="center")

# Adjust widths here
tree.column("Well", width=50)
tree.column("Cell Line", width=100)
tree.column("Clone", width=50)
tree.column("Treatment", width=200)
tree.column("Dose", width=50)
tree.column("Unit", width=50)
tree.column("Control", width=50)
tree.column("Cell Event Filter", width=100)
tree.grid(row=9, column=0, columnspan=2, padx=5, pady=5, sticky='ew')
tree.bind("<Double-1>", edit_metadata)

save_button = ttk.Button(frame, text="Save to Excel", command=save_to_excel)
save_button.grid(row=10, column=0, pady=10, columnspan = 2)

# Disable save button initially
save_button.config(state=tk.DISABLED)

root.mainloop()