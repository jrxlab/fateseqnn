import os
import tkinter as tk
from tkinter import messagebox, filedialog, ttk
import datetime
import configparser

def save_to_file(folder, data):
    """
    Save the provided data to a metadata.txt file in the specified folder.
    
    Parameters:
    folder (str): The path to the folder where the file will be saved.
    data (dict): A dictionary containing the metadata to be saved.
    
    Returns:
    bool: True if the file was saved successfully, False otherwise.
    """
    file_path = os.path.join(folder, "metadata.txt")
    
    # Check if file already exists and ask for confirmation to overwrite
    if os.path.exists(file_path):
        result = messagebox.askquestion("File Exists", "metadata.txt already exists. Do you want to overwrite it?", icon='warning')
        if result != 'yes':
            return False

    # Write the data to the file
    with open(file_path, "w") as file:
        file.write(f"{data['date']}\n")
        file.write(f"{data['assay']}\n")
        file.write(f"{data['scientist']}\n")
        file.write(f"{data['hypothesis']}\n")
        file.write(f"{data['treatment_time']}\n")
        file.write(f"{data['acquisition_time']}\n")
    
    return True

def validate_date(date_str):
    """
    Validate the format of a date string.
    
    Parameters:
    date_str (str): The date string to validate.
    
    Returns:
    bool: True if the date format is valid (YYYY-MM-DD), False otherwise.
    """
    try:
        datetime.datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def validate_time(time_str):
    """
    Validate the format of a time string.
    
    Parameters:
    time_str (str): The time string to validate.
    
    Returns:
    bool: True if the time format is valid (HH:MM), False otherwise.
    """
    try:
        datetime.datetime.strptime(time_str, "%H:%M")
        return True
    except ValueError:
        return False

class DataApp:
    """
    A Tkinter application for entering and saving metadata.
    """
    
    def __init__(self, root):
        """
        Initialize the DataApp with the given root window.
        
        Parameters:
        root (Tk): The root window of the Tkinter application.
        """
        self.app = root
        self.app.title("Enter Data")
        
        self.data = {}
        
        # Labels for the input fields
        labels = ["Date (YYYY-MM-DD)", "Assay", "Scientist",  
                  "Hypothesis", "Time of Treatment (HH:MM)", "Time of Acquisition (HH:MM)"]
        self.entries = {}
        
       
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
     
        
        # Create and place labels and entry widgets
        for i, label in enumerate(labels):
            tk.Label(self.app, text=label).grid(row=i, column=0, padx=10, pady=5)
            
            # Add "Now" button for time fields
            if "HH:MM" in label:
                tk.Button(self.app, text="Now", command=lambda l=label: self.set_current_time(l)).grid(row=i, column=1)
            
            # Create a Combobox for Scientist selection
            if label == "Scientist":
                self.entries[label] = ttk.Combobox(self.app, values=scientists_list)
            else:
                self.entries[label] = tk.Entry(self.app)
            
            self.entries[label].grid(row=i, column=2, padx=10, pady=5)  # adjusted column value
            
            # Set the current date for the Date entry
            if label == "Date (YYYY-MM-DD)":
                today = datetime.date.today()
                self.entries[label].insert(0, today.strftime("%Y-%m-%d"))
        
        # Save button
        btn_save = tk.Button(self.app, text="Save", command=self.save_data)
        btn_save.grid(row=len(labels), column=0, columnspan=3, pady=20)

    def set_current_time(self, label):
        """
        Update the entry of the given label with the current time.
        
        Parameters:
        label (str): The label of the entry widget to update.
        """
        now = datetime.datetime.now().time()
        self.entries[label].delete(0, tk.END)
        self.entries[label].insert(0, now.strftime("%H:%M"))

    def save_data(self):
        """
        Validate and save the data entered in the application.
        """
        key_mapping = {
            "Date (YYYY-MM-DD)": "date",
            "Assay": "assay",
            "Scientist": "scientist",
            "Hypothesis": "hypothesis",
            "Time of Treatment (HH:MM)": "treatment_time",
            "Time of Acquisition (HH:MM)": "acquisition_time"
        }

        # Validate and collect data from entry widgets
        for label, widget in self.entries.items():
            field = widget.get().strip()
            if not field:
                messagebox.showerror("Error", f"{label} must not be empty!")
                return

            # Validate date and time formats
            if label == "Date (YYYY-MM-DD)" and not validate_date(field):
                messagebox.showerror("Error", "Invalid date format. Please use YYYY-MM-DD.")
                return
            elif "HH:MM" in label and not validate_time(field):
                messagebox.showerror("Error", f"Invalid time format in {label}. Please use HH:MM.")
                return

            key = key_mapping[label]
            self.data[key] = field

        # Check if treatment time is before acquisition time
        treatment_time = datetime.datetime.strptime(self.data["treatment_time"], "%H:%M")
        acquisition_time = datetime.datetime.strptime(self.data["acquisition_time"], "%H:%M")

        if treatment_time >= acquisition_time:
            messagebox.showerror("Error", "Time of Treatment should be before the Time of Acquisition.")
            return

        # Ask user to select folder and save the data
        # Get config gui file
        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "GLOW/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file))
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
     
     
        raw_data_folder = config_glow.get('Paths','default_raw_data_folder')
       
        folder = filedialog.askdirectory(title="Select Folder to Save metadata.txt",
                                         initialdir = raw_data_folder)
        if folder:
            if save_to_file(folder, self.data):
                messagebox.showinfo("Info", "Saved successfully!")
                self.app.destroy()

# Run the Tkinter application
root = tk.Tk()
app = DataApp(root)
root.mainloop()

