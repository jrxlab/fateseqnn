#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jul 30 11:53:36 2025

@author: mpere


This module defines a GUI for generating and html report comparing for multiple LCMs different phenotyping time and C8 activity features that the user can select. 
It uses Tkinter for the user interface. 
First the user must fill an excel file with LCM dates, save it and then it will generate the report in the same folder.
Before computing the features, this code will use config_uDIS_plot.ini to process FRET signal.




"""

import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox
import pandas as pd
import os
import subprocess
import numpy as np
from datetime import datetime
# Import the function
from ScPARK.post_raw_data_processing.report_generation.comparison_across_experiments.compare_LCM_conditions_plot import generate_comparative_html_report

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
    # repo_path = filedialog.askdirectory(title="Select Repository Folder")
    repo_path = ask_repository()
 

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
     

        now = datetime.now()
        current_date = now.strftime("%Y%m%d")
        current_time = now.strftime("%H%M")
        
        print("Date:", current_date)
        print("Time:", current_time)

        excel_path = os.path.join(repo_path, f"{current_date}_{current_time}_LCM_experiments.xlsx")
        df = pd.DataFrame([['Explainations',np.nan,np.nan,np.nan],['(year-mm-dd)','Ex. Wells format','Name in report (not madatory)','Other pkl to use for this exp. (not mandatory)'],['Examples',np.nan,np.nan,np.nan],['2024-11-19','B2,C2,D2,E2,F2','Exp3',np.nan],['2024-11-20','B2,C2,D2,E2',np.nan,'20241120_LCM_PANC1_KC7_TRAILEndFrame400_CFP_YFP_corrected.pkl'],['REPLACE','ROW','2 TO','7']],
                          columns=["Date", "Wells","Rename","Specific Pickle"])
        df.to_excel(excel_path, index=False)

        # Open Excel to let user fill data
        
        # subprocess.Popen(f'start "" "{excel_path}"', shell=True)
        subprocess.run(['xdg-open',f"{excel_path}"])
        messagebox.showinfo("Edit Excel", f"Please fill the Excel file:\n{excel_path}\n\nSave it!\n\nClick OK when you're done and Excel is closed.")

        # Read back to ensure it's not empty
        df_check = pd.read_excel(excel_path)
        if df_check.empty:
            messagebox.showwarning("No Data", "Excel file is empty. Please fill at least one row.")
            return

        # Ask for cutoff time list
        cutoff_str = simpledialog.askstring("Cutoff Times", "Enter cutoff times (comma-separated, without space e.g., 90,50):")
        if not cutoff_str:
            messagebox.showwarning("Missing Input", "No cutoff times provided.")
            return

        try:
            cutoff_time_list = [int(x.strip()) for x in cutoff_str.split(",")]
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid integers separated by commas.")
            return
        
        # Ask for feature list
        # features_str = simpledialog.askstring("Phenotyping features ('slope_max','slope_mean_four_last_frames','k')", "Enter feature (comma-separated, without space e.g., 'slope_max','slope_mean_four_last_frames'):")
        # if not features_str:
        #     messagebox.showwarning("Missing Input", "No features provided.")
        #     return
        
        default_features = "'slope_max','slope_mean_four_last_frames','k'"
        features_str = ask_features(default_features)
        print("Selected features:", features_str)
  
        if not all(elem in ['slope_max','slope_mean_four_last_frames','k'] for elem in features_str):
            messagebox.showerror("Invalid Input", "Please enter valid str separated by commas.")
            return

        # Define the config path
        config_path = 'ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_uDIS_plot.ini'
        
    
        # Run the report function
        generate_comparative_html_report(
            path_to_xl=excel_path,
            config_path=config_path,
            cutoff_time_list=cutoff_time_list,
            features_to_compare = features_str,
            additional_saving_name = f'_{current_date}_{current_time}'
        )

        messagebox.showinfo("Success", "Comparative HTML report generated successfully.")
        
        # Close the GUI window
        root.destroy()

    except Exception as e:
        messagebox.showerror("Error", f"An error occurred:\n{str(e)}")


# GUI Setup
root = tk.Tk()
root.title("compare_LCM_experiments")
root.geometry("420x200")

label = tk.Label(root, text="Compare LCM Experiments", font=("Arial", 14, "bold"))
label.pack(pady=10)

desc = tk.Label(root, text="1. Select a repository to save your comparative report\n2. Edit the Excel file\n3. Provide cutoff times and phenotyping features\n4. Report will be generated", font=("Arial", 10))
desc.pack(pady=5)

button = tk.Button(root, text="Start Process", command=create_excel_and_run, font=("Arial", 12), bg="#6EC1E4")
button.pack(pady=15)

root.mainloop()
