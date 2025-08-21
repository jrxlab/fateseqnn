"""
This module defines a GUI for generating a final report once LCM and microdissection are over and microdissected cells are in a 96_well plate frozen. 
It uses Tkinter for the user interface, and read microdissection_cell_selection.xlsx and the LCM2uDIS pdf report to generate a final pdf.


The GUI supports loading and saving configurations to a .ini file and allows for the selection of data files through a
file dialog. Upon user request, it launches the data plotting process in a separate thread and displays progress
updates.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd
from pathlib import Path
import configparser
import ScPARK.post_raw_data_processing.report_generation.LCMM_reports.pdf_LCMM_final_report as microdissection_report

def create_microdissection_report_and_print(path_to_cell_selection_xl, additionnal_text):
    # Placeholder for the actual implementation of the function
    # Example path to the generated report folder
    print(f"Creating report with:")
    print(f"Path to xlsx: {path_to_cell_selection_xl}")
    print(f"Additional Text: {additionnal_text}")
    created_folder = microdissection_report.create_microdissection_report(path_to_cell_selection_xl, additionnal_text)
    return created_folder

class TinkerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Short-Term LCM & Microdissection Report Generator")

        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file))
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        default_folder = config_glow.get('Paths','default_saving_folder') 
       
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        default_folder = config_glow.get('Paths','default_saving_folder')   
        self.default_directory =  default_folder
        self.path_to_cell_selection_xl = None

        # File selection label and button
        self.label_file = tk.Label(root, text="Select uDIS_selection.xlsx:")
        self.label_file.pack(pady=5)

        self.button_file = tk.Button(root, text="Browse", command=self.browse_file)
        self.button_file.pack(pady=5)

        # Additional text entry
        self.label_text = tk.Label(root, text="Enter Additional Text:")
        self.label_text.pack(pady=5)

        self.entry_text = tk.Entry(root, width=50)
        self.entry_text.pack(pady=5)

        # Submit button
        self.button_submit = tk.Button(root, text="Generate LCMM Report", command=self.generate_report)
        self.button_submit.pack(pady=10)
        
      

    def browse_file(self):
        filetypes = (('Excel files', '*.xlsx'), ('All files', '*.*'))
        self.path_to_cell_selection_xl = filedialog.askopenfilename(initialdir=self.default_directory, filetypes=filetypes)
        if self.path_to_cell_selection_xl:
            messagebox.showinfo("File Selected", f"Selected File: {self.path_to_cell_selection_xl}")

    def generate_report(self):
        if not self.path_to_cell_selection_xl:
            messagebox.showerror("Error", "No file selected. Please select an XLSX file.")
            return

        additional_text = self.entry_text.get()
        if not additional_text:
            additional_text = None
            messagebox.showerror("Error", "Additional text is required.")
            return
        try:
            pd.read_excel(self.path_to_cell_selection_xl)
            self.can_open_xl = True
        except PermissionError:
            self.can_open_xl = False
            messagebox.showerror("Error", f"Close {self.path_to_cell_selection_xl} before resume.")
            return

           
        # Call the function with the selected file and additional text
        folder_created = create_microdissection_report_and_print(self.path_to_cell_selection_xl, additional_text)
       
        df_metadata = pd.read_excel(self.path_to_cell_selection_xl)
        # print(df_metadata.columns)
        path = Path(self.path_to_cell_selection_xl)
        output_path = path.parent
        
        if isinstance(df_metadata['Date'].iloc[0],str):
            date = df_metadata['Date'].iloc[0].replace('-','')
        else:
            date =str(int(df_metadata['Date'].iloc[0]))

        time_of_treatment = df_metadata['Time of Treatment'].iloc[0].replace(':','_')
        # output_path = df_metadata['result_folder'].iloc[0]
        
        print('The folder is created: ',folder_created)
       

        output_file = os.path.join(output_path , date+'_'+time_of_treatment+  '_microdissection_final_report.pdf')
        if os.path.exists(output_file):
            messagebox.showinfo("Success", f"Report generation completed! Created folder: {output_file}")
            
            # Close the application after the report is generated
        self.root.quit()  # This closes the tkinter app



if __name__ == "__main__":
    root = tk.Tk()
    root.title("Create Final LCMM Report")
    app = TinkerApp(root)
    root.mainloop()
    # Close the application after the report is generated
    root.quit()  # Stop the Tkinter event loop
    root.destroy()  # Destroy the root window (this closes the window)
