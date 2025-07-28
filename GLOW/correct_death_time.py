import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pandas as pd
import numpy as np
import os
import configparser

###
# CODE EXAMPLE for cut and paste
# Update the 'Death Time' in the DataFrame where 'Position' and 'Original Cell ID' match the specified values
# position = "P1"
# cell_id = "4"
# death_time = 9
#
# df.loc[(df['Position'] == position) & (df['Original Cell ID'] == cell_id), 'Death Time'] = death_time


class EditableTable:
    """
    A class to create an editable table interface for editing Death Time by Position and Cell ID.
    It allows users to open a .pkl file, edit the 'Death Time' column, and save the changes.
    """
    def __init__(self, root):
        """
         Initialize the EditableTable class.

         :param root: The root window for the Tkinter application.
         """
        self.root = root
        self.df = None

        # Open file button
        self.open_button = tk.Button(root, text='Open File', command=self.open_file)
        self.open_button.pack()

        # Table
        self.table = ttk.Treeview(root, columns=('Position', 'Original Cell ID', 'Death Time'), show='headings')
        self.table.pack(expand=tk.YES, fill=tk.BOTH)
        for col in self.table['columns']:
            self.table.heading(col, text=col)
            self.table.column(col, anchor=tk.CENTER)
        self.table.bind('<Double-1>', self.on_double_click)

        self.entry_edit = None

        # Save and Cancel buttons
        self.save_button = tk.Button(root, text='Save Changes', command=self.save_changes)
        self.save_button.pack(side=tk.LEFT)
        self.cancel_button = tk.Button(root, text='Cancel', command=self.cancel)
        self.cancel_button.pack(side=tk.RIGHT)

    def open_file(self):
        """
        Open a .pkl file and load its data into the DataFrame and the table. Disable button
        after successful opening
        """
        home_dir = os.environ.get('HOME', "/home/jrxlab")
        # base_dir = os.path.join(home_dir, 'Workspace', '02-Analysed_data', 'Image_analysis')
        
        # base_dir = os.path.join('/mnt','nas', '02_Analyzed_data', 'Image_analysis','2025')
        # Directory for default file selection
        config_glow_file = "config_glow.ini"
        current_folder = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
            config_glow_file = "user_interfaces/config_glow.ini"
        # Get configuration for processing trajectories
        config_glow = configparser.ConfigParser()
        config_glow.read(os.path.join(current_folder, config_glow_file))
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
     
        # default_folder = os.path.join('/mnt', 'nas', '02_Analyzed_data', 'Image_analysis', '2025')
        base_dir = config_glow.get('Paths','default_saving_folder')   


        file_path = filedialog.askopenfilename(initialdir=base_dir, filetypes=[("Pickle files", "*.pkl")])
        if file_path:
            self.df = pd.read_pickle(file_path)
            self.opened_file_path = file_path
            self.populate_table()
            self.open_button["state"] = "disabled"

    def populate_table(self):
        """
        Populate the table with data from the DataFrame.
        """
        for _, row in self.df.iterrows():
            # Access columns by their exact names as strings
            values = (row['Position'], row['Original Cell ID'], row['Death Time'])
            self.table.insert('', tk.END, values=values)

    def on_double_click(self, event):
        """
        Handle double-click events on the table. Open the edit cell entry if 'Death Time' column is clicked.

        :param event: The event object containing details of the double-click.
        """
        item = self.table.selection()[0]
        col = self.table.identify_column(event.x)
        if self.table.heading(col)['text'] == 'Death Time':
            # Allow editing
            self.open_edit_cell(item, col)

    def save_changes(self):
        """
        Save changes made to the DataFrame. If a file with the updated name exists, ask for overwrite confirmation.
        """
        if self.df is not None:
            # Construct the new file name
            original_path, original_extension = os.path.splitext(self.opened_file_path)
            new_file_path = f"{original_path}_corrected{original_extension}"

            # Check if the new file already exists
            if os.path.exists(new_file_path):
                # Ask for user confirmation to overwrite
                overwrite = messagebox.askyesno("Overwrite File",
                                                "The file already exists. Do you want to overwrite it?")
                if not overwrite:
                    return  # Do not save if user chooses not to overwrite

            # Save the DataFrame
            try:
                self.df.to_pickle(new_file_path)
                messagebox.showinfo("Save Successful", f"File saved as '{new_file_path}'")
                self.root.destroy()
            except Exception as e:
                messagebox.showerror("Save Error", f"An error occurred: {e}")

        else:
            messagebox.showwarning("No Data", "There is no data to save.")

    def cancel(self):
        """
        Close the application without saving changes.
        """
        self.root.destroy()

    def open_edit_cell(self, item, column):
        """
        Open an entry widget to edit the selected cell.

        :param item: The selected item in the table.
        :param column: The column of the selected cell.
        """
        if self.entry_edit and self.entry_edit.winfo_exists():
            # Save and remove existing entry widget if it exists
            self.save_edit(self.edit_item, self.edit_column)

        x, y, width, height = self.table.bbox(item, column)
        pady = height // 2

        self.entry_edit = tk.Entry(self.root, width=width)
        self.entry_edit.place(x=x, y=y + pady, width=width, anchor='w')

        current_value = self.table.item(item, 'values')[int(column[1:]) - 1]
        self.entry_edit.insert(0, current_value)
        self.entry_edit.focus()

        self.entry_edit.bind('<Return>', lambda e: self.save_edit(item, column))
        self.entry_edit.bind('<FocusOut>', lambda e: self.check_focus(e, item, column))

        self.edit_item = item
        self.edit_column = column

    # def check_focus(self, event, item, column):
    #     """
    #     Check if the entry widget has lost focus and save the edit if so.

    #     :param event: The event object.
    #     :param item: The selected item in the table.
    #     :param column: The column of the selected cell.
    #     """
        # if not self.entry_edit.focus_get() == self.entry_edit:
        #     self.save_edit(item, column)
        
    def check_focus(self, event, item, column):
        try:
            if self.entry_edit.focus_get() != self.entry_edit:
                self.save_edit(item, column)
        except KeyError:
            # Likely caused by transient widgets (like messageboxes) being destroyed
            self.save_edit(item, column)

        

    def save_edit(self, item, column):
        """
        Save the edited value to the table and the DataFrame.

        :param item: The selected item in the table.
        :param column: The column of the selected cell.
        """
        new_value = self.entry_edit.get()

        # Check if the new value is a valid float or 'nan'
        try:
            new_value = float(new_value) if new_value.lower() != 'nan' else np.nan
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number or 'nan'")
            return

        self.table.set(item, column=column, value=new_value)
        # Updating data frame, assumption that the table entries are listed in the order from the data frame
        self.df.at[self.table.index(item), 'Death Time'] = new_value
        self.entry_edit.destroy()
        self.entry_edit = None


# Create and run the application
root = tk.Tk()
root.title("Edit Death Time")
app = EditableTable(root)
root.mainloop()
