# -*- coding: utf-8 -*-
"""
Created on Fri Jun 21 15:31:58 2024

@author: mpere
"""

# =============================================================================
# IMPORT
# =============================================================================
import pandas as pd
# from plotly.subplots import make_subplots
import argparse
from reportlab.lib.pagesizes import A4
from datetime import datetime
from reportlab.pdfgen import canvas
import csv
import PyPDF2
from pathlib import Path
import os
import configparser
# =============================================================================
# FUNCTIONS
# =============================================================================
def get_report_signature():
    home_dir = os.environ.get('HOME', "~")
    # Get config gui file
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    # print( config_glow_file)
    config_glow.read(os.path.join(current_folder, config_glow_file))
    config_glow.read(config_glow_file)

    signature_dict = dict(config_glow.items('ReportSignature'))
  
    return signature_dict
def parse_arguments_microdissection_report():
    """
    Parses command line arguments for a script that creates interactive plots from czi, json and tiff and saves to an HTML file.

    This function sets up command line argument parsing and associates the expected arguments with their corresponding
    actions in the script. It uses Python's argparse library to define expected arguments, set defaults, and handle
    user input from the command line.

    The function assumes a default configuration file named 'config_plot.ini' located in the same directory as the script.
    Users can provide a custom configuration file if desired.

    Arguments:
    - path_to_pickle (str): Mandatory argument specifying the path to the pickle file containing DataFrame data.
    - --config_path (str): Optional argument specifying the path to the configuration file; defaults to 'config_plot.ini'
      in the script's directory.
    - --group_by (str): Optional argument to group data by a specific column for analysis; defaults to 'Well'.
    - --show (bool): Optional flag that, when specified, will suppress the display of figures.

    Returns:
    - Namespace: A Namespace object containing the arguments and their values as parsed from the command line.

    Example usage:
    python3.10 interactivePlot.py path_to_data.pkl --config_path custom_config.ini --group_by Position
    """

    parser = argparse.ArgumentParser(
        description='Create a pdf report after microdissection is over')
    parser.add_argument('path_to_metadata_xl', help='Path to metadata xl file')
    # parser.add_argument('--cutoff', help='Optional time to cut off trajectories for k or slope_max (default indice_phenotyping)', default='None')
    ## NOTE the cutoff should be added to the config.ini file
    return parser.parse_args()

def concatenate_pdfs(pdf1_file, pdf2_file, output_file):
    # Open the PDF files
    pdf1 = open(pdf1_file, 'rb')
    pdf2 = open(pdf2_file, 'rb')

    # Create a PDF reader object
    reader1 = PyPDF2.PdfReader(pdf1)
    reader2 = PyPDF2.PdfReader(pdf2)

    # Create a PDF writer object
    writer = PyPDF2.PdfWriter()

    # Append all pages from the first PDF
    for page_num in range(len(reader1.pages)):
        page = reader1.pages[page_num]
        writer.add_page(page)

    # Append all pages from the second PDF
    for page_num in range(len(reader2.pages)):
        page = reader2.pages[page_num]
        writer.add_page(page)

    # Write the combined PDF to a file
    with open(output_file, 'wb') as combined_pdf:
        writer.write(combined_pdf)

    # Close the PDF files
    pdf1.close()
    pdf2.close()

    print(f"PDFs concatenated successfully: {output_file}")


def create_microdissection_report(path_to_metadata_xl, additionnal_text = None):
    print(path_to_metadata_xl)
    df_metadata = pd.read_excel(path_to_metadata_xl)

    # print(df_metadata.columns)
    path = Path(path_to_metadata_xl)
    output_path = path.parent
    
    if isinstance(df_metadata['Date'].iloc[0],str):
        date = df_metadata['Date'].iloc[0].replace('-','')
    else:
        date =str(int(df_metadata['Date'].iloc[0]))
    
    

    time_of_treatment = df_metadata['Time of Treatment'].iloc[0].replace(':','_')
    # output_path = df_metadata['result_folder'].iloc[0]
    
    csv_path = os.path.join(output_path ,  date+'_'+time_of_treatment+'_'+ 'microdissection_cell_selection.xlsx')

    cell_selection_pdf = os.path.join(output_path , date+'_'+time_of_treatment+'_'+ 'microdissection_cell_selection.pdf')
    microdissection_plot_pdf = os.path.join(output_path ,  date+'_'+time_of_treatment+'_'+ 'microdissection_plot.pdf')

    # Generate pdf from csv
    create_pdf_from_xlsx(csv_path, cell_selection_pdf, additionnal_text)

    output_file = os.path.join(output_path , date+'_'+time_of_treatment+  '_microdissection_final_report.pdf')

    concatenate_pdfs(cell_selection_pdf, microdissection_plot_pdf, output_file)

    print(f"PDF created successfully: {output_file}")
    if os.path.exists( output_file):
        return True
    else:
        return False

def create_pdf_from_xlsx(xlsx_path, pdf_file,additionnal_text):
    import pandas as pd
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from datetime import datetime
    
    additionnal_text = 'Comment: '+ additionnal_text
    
    # Create a ReportLab PDF document
    c = canvas.Canvas(pdf_file, pagesize=A4)
    
    # Set font and font size
    c.setFont("Helvetica", 9)
    
    # Open the Excel file and read its content
    df = pd.read_excel(xlsx_path)
    
    nb_pages_needed = 1 + df.shape[0]//30
    
    # Specify the desired columns
    # print(df.columns)
    desired_columns = ['Unique ID', 'Predicted Phenotype', 'WELL ID of Sequencing 96w-PLATE', \
                       'Cell Specific Notes (LCMM)', 'Selected (True/False)', 'Rank']
    
    # Filter the dataframe to include only the desired columns
    df = df[desired_columns]
    
    df.rename({'Unique ID':'Unique Cell ID','Predicted Phenotype':'Pred. Phen.','WELL ID of Sequencing 96w-PLATE':'WELL ID seq',
                   'Selected (True/False)':'Selected', 'Cell Specific Notes (LCMM)':'Cell Note'},inplace=True,   axis =1)
    # print(df.columns)
    
    # desired_columns = ['Unique ID', 'Pred. Phen.', 'Caps. Num.', \
    #                    'Comment', 'Selected', 'Rank']
    # Calculate the number of rows and columns in the dataframe
    
    
    num_rows, num_cols = 30,df.shape[1]
    
    # Define table settings
    table_padding = 20
    col_width = (A4[0] - 2 * table_padding) / num_cols
    row_height = 20
    
    # Get the current date and time
    current_date_time = datetime.now()
    
    # Get the day, month, and year
    day = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")
    
    # Function to split the header text into multiple lines
    def split_header_text(text, max_width):
            words = text.split(' ')
            lines = []
            current_line = words[0]
            for word in words[1:]:
                if c.stringWidth(current_line + ' ' + word, "Helvetica", 9) < max_width:
                    current_line += ' ' + word
                else:
                    lines.append(current_line)
                    current_line = word
            lines.append(current_line)
            return lines
        
        
    for i in range(nb_pages_needed):
        # Draw headers with multi-line support
        # Set font and font size
        c.setFont("Helvetica", 9)
        if i == 0:
           c.setFont('Helvetica-Bold', 12)
           c.drawString(table_padding, A4[1] - table_padding, 'Cell Selection during Microdissection')
           c.setFont("Helvetica", 9)
           c.drawString(table_padding, A4[1] - table_padding-20, additionnal_text)
           header_y_offset = 30  # Additional space for comment on the first page
        else:
           header_y_offset = 0  # No offset on other pages
        c.setFont('Helvetica-Bold', 9)
        header_y_offset  = 0
        for col in range(num_cols):
            if col ==0:
                header_lines = split_header_text(df.columns[col], col_width)
                for line_num, line in enumerate(header_lines):
                    
                    c.drawString(table_padding + col * col_width, A4[1] - table_padding - row_height - (line_num * row_height / 2)-25, line)
            else:
                
                header_lines = split_header_text(df.columns[col], col_width)
                for line_num, line in enumerate(header_lines):
                    c.drawString(table_padding + col * col_width+10+col_width/2, A4[1] - table_padding - row_height - (line_num * row_height / 2)-25, line)
        
        # Draw data rows
        c.setFont("Helvetica", 9)
        for row in range(num_rows):
            # print(row + i*30)
            if row + i*30< df.shape[0]:
                for col in range(num_cols):
                    
                    if col == 0:
                        c.drawString(table_padding + col * col_width, A4[1] - table_padding -25 - ((row + 1) * row_height) - row_height, str(df.iloc[row + i*30, col]))
                    else:
                        c.drawString(table_padding + col * col_width+10+col_width/2, A4[1] -25 - table_padding - ((row + 1) * row_height) - row_height, str(df.iloc[row+i*30, col]))
                
        c.setFont("Helvetica", 8)
        signature_dict = get_report_signature()
        c.drawString(10, A4[1] - A4[1]*0.99, signature_dict['report_signature_first_line'] + ", " +  signature_dict['report_signature_second_line'] + f', report generated the {day} {month} {year}')
        c.showPage()  # Finalize the second page
    # Save the PDF document
    c.save()



if __name__ == "__main__":
   
    # Path to microdissection_cell_selection.xlsx
    path_to_cell_selection_xl="//mnt/nas/02_Analyzed_data/Image_analysis/2024/20241217_LCMM_PANC01_KC8_TRAIL/20241217_09_36_microdissection_cell_selection.xlsx"
    create_microdissection_report(path_to_cell_selection_xl,additionnal_text = 'test')