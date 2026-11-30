#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jul 30 15:24:09 2025

@author: mpere

This module defines a GUI to prepare a summary excel file containing all microdissected cells ID, trajectories and metadata.
It first asks the user to fill and save an excel file with LCMM dates and then automatically reads the corresponding microdissection_cell_selecttion.xlsx to 
retrieve microdissected cell information. The final excel file (date_time_cell_info.xlsx) is saved in the same folder than the input excel.
"""


import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox
import pandas as pd
import os
import subprocess
import shutil
import numpy as np
from datetime import datetime
import configparser
# Import the function
#from ScPARK.post_raw_data_processing.report_generation.comparison_across_experiments.compare_LCM_conditions_plot import generate_comparative_html_report

def get_analyzed_LCMM_folder():
    home_dir = os.environ.get('HOME', "~")
    # Get config gui file
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    
    config_glow.read(os.path.join(current_folder, config_glow_file), encoding='utf-8')
    config_glow.read(config_glow_file, encoding='utf-8')
    analyzed_LCMM_folder = config_glow.get('Paths','path_to_analyzed_LCM_folder')
    return analyzed_LCMM_folder

def find_folders_starting_with(starting_folder_name, search_root='.'):
    matching_folders = []
    if not os.path.isdir(search_root):
        print(f'Folder not found: {search_root}')
        return matching_folders
    for folder in os.listdir(search_root):
            if folder.startswith(starting_folder_name):
                full_path = os.path.join(search_root, folder)
                matching_folders.append(full_path)
    return matching_folders

def find_unique_microdissection_file(folder_path):
    matches = [
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.endswith('microdissection_cell_selection.xlsx')
    ]

    if len(matches) == 0:
        print("No matching .xlsx file found.")
        return []
        
    elif len(matches) > 1:
        print("Multiple matching .xlsx files found, first one returned.")
        return pd.read_excel(matches[0], header = 0)
    else:
        return pd.read_excel(matches[0], header = 0)

def read_lcmm_excel_and_generate_sending_sheet(excel_path):
    # Read LCMM experiments excel
    print('Path to excel: ',excel_path)
    lcmm_exp_list_date_pdf = pd.read_excel(excel_path)
    
    analyzed_LCMM_folder = get_analyzed_LCMM_folder()
    
    final_df = pd.DataFrame()
    # for each date, 
    for date in lcmm_exp_list_date_pdf.Date:
        parsed_date = pd.to_datetime(date, errors='coerce')
        if pd.isna(parsed_date):
            print(f'Skipped (not a date): {date}')
            continue
        date = parsed_date.strftime('%Y-%m-%d')
        year = date[:4]
        year_folder = os.path.join(analyzed_LCMM_folder,year)
        starting_folder_name = date.replace('-','')+'_LCMM'
        list_of_corresponding_folders = find_folders_starting_with(starting_folder_name,search_root=year_folder)
        if list_of_corresponding_folders:
            for exp_folder in list_of_corresponding_folders:
                print('Analyzed LCMM folder: ',os.path.join( year_folder ,exp_folder))
                # read microdissection_selection.xlsx
                udis_selection_df = find_unique_microdissection_file(os.path.join( year_folder ,exp_folder))
                if  type(udis_selection_df)!=list:
                    # print(udis_selection_df['Capsule Number'].fillna('').astype(str).str.strip())
                    if 'Capsule Number' in udis_selection_df.columns:
                        name_caps = 'Capsule Number'
                    else:
                        name_caps = 'WELL ID of Sequencing 96w-PLATE'
                    cells_selected_df = udis_selection_df[(udis_selection_df['Selected (True/False)']==1) |(udis_selection_df[name_caps].fillna('').astype(str).str.strip()!='')]
                    print(cells_selected_df)
                    # concat
                    final_df = pd.concat((final_df, cells_selected_df), axis = 0)
        else:
            print(f'No corresponding folder to {date} in {year_folder}.')               
    return final_df

def open_with_default_application(file_path):
    if shutil.which('xdg-open') is None:
        return False
    try:
        process = subprocess.Popen(['xdg-open', file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    try:
        return process.wait(timeout=5) == 0
    except subprocess.TimeoutExpired:
        return True

def ask_repository():
    """Ask user to select or create a repository."""
    def choose_existing():
        nonlocal repo_path
        repo_path = filedialog.askdirectory(title="Select Repository Folder")
        dialog.destroy()

    def create_new():
        nonlocal repo_path
        parent_dir = filedialog.askdirectory(title="Select Parent Directory for New Repository")
        if not parent_dir:
            return
        new_name = simpledialog.askstring("New Repository", "Enter name for new repository:")
        if new_name:
            repo_path = os.path.join(parent_dir, new_name)
            try:
                os.makedirs(repo_path, exist_ok=True)
                messagebox.showinfo("Repository Created", f"New repository created:\n{repo_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Could not create repository:\n{e}")
        dialog.destroy()

    repo_path = None
    dialog = tk.Toplevel()
    dialog.title("Repository Selection")
    dialog.geometry("350x150")

    tk.Label(dialog, text="Do you want to select or create a repository?").pack(pady=10)

    tk.Button(dialog, text="Select Existing Repository", command=choose_existing, width=30).pack(pady=5)
    tk.Button(dialog, text="Create New Repository", command=create_new, width=30).pack(pady=5)

    dialog.transient(root)
    dialog.wait_visibility()
    dialog.grab_set()
    root.wait_window(dialog)
    return repo_path
   

def create_excel_and_run():
    repo_path = ask_repository()
    if repo_path:  # user didn't cancel
        os.makedirs(repo_path, exist_ok=True)
        print(f"Selected or created: {repo_path}")
    else:
        print("No folder selected")

    def ask_features(default_text):
        def on_ok():
            nonlocal user_input
            user_input = entry.get()
            dialog.destroy()
    
        user_input = None
        dialog = tk.Toplevel()
        dialog.title("Phenotyping features")
        dialog.geometry("500x100")
    
        tk.Label(dialog, text="Enter features (comma-separated):").pack(pady=5)
        entry = tk.Entry(dialog, width=80)
        entry.insert(0, default_text)
        entry.pack(padx=10)
        entry.focus()
    
        tk.Button(dialog, text="OK", command=on_ok).pack(pady=5)
        dialog.transient(root)
        dialog.wait_visibility()
        dialog.grab_set()
        root.wait_window(dialog)
        
        # Convert to list of strings
        if user_input:
            return [f.strip().strip("'\"") for f in user_input.split(",") if f.strip()]
        else:
            return []
        # return user_input
    
    if not repo_path:
        return

    try:
        # Create Excel with empty template
     
        parent_folder_name = os.path.basename(repo_path)
        now = datetime.now()
        current_date = now.strftime("%Y%m%d")
        current_time = now.strftime("%H%M")
        
        # print("Date:", current_date)
        # print("Time:", current_time)

        excel_path = os.path.join(repo_path, f"{parent_folder_name}_{current_date}_{current_time}_LCMM_experiments.xlsx")
        df = pd.DataFrame([['Examples_to_delete (year-mm-dd)'],['2025-03-05'],['2024-12-19']],columns=["Date"])
        df.to_excel(excel_path, index=False)

        # Open Excel to let user fill data
        
        # subprocess.Popen(f'start "" "{excel_path}"', shell=True)
        if open_with_default_application(excel_path):
            how_to_open = ""
        else:
            how_to_open = "Open it on your computer (for example from the file manager), fill it in, then "
        messagebox.showinfo("Edit Excel", f"Please fill the Excel file:\n{excel_path}\n\n{how_to_open}Save it!\n\nClick OK when you're done and Excel is closed.")

        # Read back to ensure it's not empty
        df_check = pd.read_excel(excel_path)
        if df_check.empty:
            messagebox.showwarning("No Data", "Excel file is empty. Please fill at least one row.")
            return

        # Read excel
        cell_info_df = read_lcmm_excel_and_generate_sending_sheet(excel_path)
        # save excel
        parent_folder_path = os.path.dirname(excel_path)
        parent_folder_name = os.path.basename(parent_folder_path)
        output_path = os.path.join(parent_folder_path,parent_folder_name+f"{current_date}_{current_time}_cell_info.xlsx")
        cell_info_df.to_excel(output_path, index = False)
        

        messagebox.showinfo("Success", f"Order sheet generated successfully:\n{output_path}")
        
        # Close the GUI window
        root.destroy()

    except Exception as e:
        messagebox.showerror("Error", f"An error occurred:\n{str(e)}")


# GUI Setup
root = tk.Tk()
root.title("get_selected_cell_info")
root.geometry("420x200")

label = tk.Label(root, text="Get selected cells for uDIS data", font=("Arial", 14, "bold"))
label.pack(pady=10)

desc = tk.Label(root, text="1. Select a repository to save your .xlsx\n2. Edit the Excel file with LCMM dates\n3. Selected cells data will be saved in .._cell_info.xlsx", font=("Arial", 10))
desc.pack(pady=5)

button = tk.Button(root, text="Start Process", command=create_excel_and_run, font=("Arial", 12), bg="#6EC1E4")
button.pack(pady=15)

root.mainloop()

# if __name__ == "__main__":
   #  read_lcmm_excel_and_generate_sending_sheet(excel_path=\
   # '/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/Database/03_RNAseq_data/PANC_1_KC8/20250730_1620_LCMM_experiments.xlsx')