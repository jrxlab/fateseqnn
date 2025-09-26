from datetime import datetime
from ScPARK.post_raw_data_processing.traj_analysis import analyze_trajectories
import pandas as pd
import os
import configparser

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

def generate_html_report(html_strings, wells_df, time_phenotyping_in_min, 
                         time_step, cutoff_time, print_track_lost,
                         version):
    html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
            <style>
            /* Style the tab */
            .tab {{
              overflow: hidden;
              border: 1px solid #ccc;
              background-color: #f1f1f1;
            }}

            /* Style the buttons inside the tab */
            .tab button {{
              background-color: inherit;
              float: left;
              border: none;
              outline: none;
              cursor: pointer;
              padding: 14px 16px;
              transition: 0.3s;
              font-size: 17px;
            }}

            /* Change background color of buttons on hover */
            .tab button:hover {{
              background-color: #ddd;
            }}

            /* Create an active/current tablink class */
            .tab button.active {{
              background-color: #ccc;
            }}

            /* Style the tab content */
            .tabcontent {{
              display: none;
              padding: 6px 12px;
              border: 1px solid #ccc;
              border-top: none;
              width: 100%;  
            }}

            </style>
        </head>
        <body>

        <div class="tab">
          {0}
        </div>

        {1}

        <script>
        function openTab(evt, tabName) {{
          var i, tabcontent, tablinks;
          tabcontent = document.getElementsByClassName("tabcontent");
          for (i = 0; i < tabcontent.length; i++) {{
            tabcontent[i].style.display = "none";
          }}
          tablinks = document.getElementsByClassName("tablinks");
          for (i = 0; i < tablinks.length; i++) {{
            tablinks[i].className = tablinks[i].className.replace(" active", "");
          }}
          document.getElementById(tabName).style.display = "block";
          evt.currentTarget.className += " active";

          // Get all Plotly plots in the newly active tab and resize them
          var plotlyPlots = document.getElementById(tabName).getElementsByClassName('js-plotly-plot');
          Array.from(plotlyPlots).forEach(function(plot) {{
            Plotly.Plots.resize(plot);
          }});
        }}
        """
    # JavaScript for displayText function combo box
    html_template += """
        function displayText() {{
          var comboBox = document.getElementById("myComboBox");
          var selectedPosition = comboBox.options[comboBox.selectedIndex].value;
    """

    # Iterate over wells_df to create JavaScript logic for each position
    for index, row in wells_df.iterrows():
        position = row['Position']
        folder = row['Folder'] + "/"
        filename = row['Filename']
        tiff_filename = row['result_folder'] + '/tiff/sequence_annotations.tiff'

        # JavaScript to update display text based on the selected option
        html_template += f"""
             if (selectedPosition === "{position}") {{{{
                document.getElementById("displayText").innerHTML =
               "var raw_data_folder = &quot;{folder}&quot;<br>" +
               "var raw_data_filename = &quot;{filename}&quot;<br>" +
               "var tiff_filename = &quot;{tiff_filename}&quot;";
           }}}}
          """

    html_template += """
        }}

        // Update zoom function for the plots
        function updateZoom(zoomId) {{
            var xMin = document.getElementById('x-min-' + zoomId).value;
            var xMax = document.getElementById('x-max-' + zoomId).value;
            var yMin = document.getElementById('y-min-' + zoomId).value;
            var yMax = document.getElementById('y-max-' + zoomId).value;

            var plotlyPlots = document.getElementById('tab' + zoomId).getElementsByClassName('js-plotly-plot');
            if (plotlyPlots.length > 0) {{
                var plot = plotlyPlots[0]; // Get the first plot

                Object.keys(plot.layout).forEach(function(key) {{
                    var axisType = key.startsWith('xaxis') ? 'x' : 'y';
                    var axisNumber = key.slice(5); // Get the axis number

                    var hasData = plot.data.some(trace => {{
                        var traceAxisRef = trace[axisType + 'axis'];
                        return traceAxisRef === key || traceAxisRef === axisType + axisNumber || (!traceAxisRef && axisNumber === '');
                    }});
                    if (hasData) {{
                        var update = {{}};
                        if (key.startsWith('xaxis')) {{
                           update[key + '.range'] = [
                            xMin ? parseFloat(xMin) : plot.layout[key].range[0], // Use xMin if provided, else current min
                            xMax ? parseFloat(xMax) : plot.layout[key].range[1]  // Use xMax if provided, else current max
                           ];
                        }} else if (key.startsWith('yaxis')) {{
                           update[key + '.range'] = [
                            yMin ? parseFloat(yMin) : plot.layout[key].range[0], // Use yMin if provided, else current min
                            yMax ? parseFloat(yMax) : plot.layout[key].range[1]  // Use yMax if provided, else current max
                           ];
                        }}
                       if (update[key + '.range']) {{
                         Plotly.relayout(plot, update);
                       }}
                    }}
                }});
            }} else {{
                console.error('No plots found');
            }}
        }}

        // Initial tab opening
        document.addEventListener('DOMContentLoaded', (event) => {{
            document.getElementById("defaultOpen").click();
        }});
        </script>

        </body>
        </html>
        """

    bottom_dataframe_html = f"""<p><b>Generate macro variables for field:</b>  <select id="myComboBox" onchange="displayText()">"""

    # Create options based on wells_df positions
    for index, row in wells_df.iterrows():
        position = row['Position']
        bottom_dataframe_html += f"""<option value="{position}">{position}</option>"""

    bottom_dataframe_html += f"""</select>"""
    bottom_dataframe_html += f"""<div id="displayText"></div></div>"""

    wells_df = wells_df.drop_duplicates('Well').copy()
    formats = ["%Y-%m-%d", "%Y%m%d", "%Y/%m/%d"]
    date_object = None
    for fmt in formats:
        try:
            if type(wells_df['Date'].drop_duplicates()[0]) != str:
                dte = str(wells_df['Date'].drop_duplicates()[0])
            else:
                dte = wells_df['Date'].drop_duplicates()[0]
            date_object = datetime.strptime(dte, fmt)
            break  # If successful, exit the loop
        except ValueError:
            pass

    # Check if date_object is set
    if date_object:
        # Use strftime to format the date with full letters for day, month, and year
        formatted_date = date_object.strftime("%d %B %Y")
    else:
        # Handle case where date_object is not set
        formatted_date = "Unknown Date"
    hours_phenotyping = int(time_phenotyping_in_min / 60)
    mins_phenotyping = time_phenotyping_in_min - hours_phenotyping * 60
    phenotyping_time = str(hours_phenotyping) + "h "
    if mins_phenotyping > 0:
        phenotyping_time += str(mins_phenotyping) + "m"
    if "Feature" in wells_df.columns:
        feature = wells_df['Feature'].drop_duplicates()[0]
    else:
        feature = "avg(CFP⊖bckgnd÷YFP⊖bckgnd)"

    # Get Info
    dict_info = {
        'Date': formatted_date,
        'Folder': wells_df['Folder'].drop_duplicates()[0],
        'Scientist': wells_df['Scientist'].drop_duplicates()[0],
        'Hypothesis': wells_df['Hypothesis'].drop_duplicates()[0],
        'Time of treatment': wells_df['Time of Treatment'].drop_duplicates()[0],
        'Time of acquisition': wells_df['Time of Acquisition'].drop_duplicates()[0],
        'Assay': wells_df['Assay'].drop_duplicates()[0],
        "Time step": str(time_step) + "m",
        "Phenotyping time": phenotyping_time,
        "Cutoff time": str(cutoff_time) + "m",
        "Treat lost as sensitive": print_track_lost,
        "Feature for trajectories": feature,
        "Cell-events-pipeline version": "2024.6",
        "Trajectory analysis version": analyze_trajectories.__version__,
        "Interactive plot version": version}

    dataframe_html = f"""
        <div>
            <h3>Experiment Information</h3>
            <table>
            """
    for k, v in dict_info.items():
        dataframe_html += f"""<tr><td><b>{k}</b></td><td>{v}</td></tr>"""
    dataframe_html += f"""</table><br><br>"""
    # Draw the table rows
    if 'Cell Type' in wells_df.columns:
        cell_line_column_name = 'Cell Type'
    else:
        cell_line_column_name = 'Cell Line'

    # Draw the table headers
    if wells_df['Treatment2'].isna().all():
        headers = ["Well", "Ctrl", "Cell line", "Clone", "# of cells", "Drug 1", "Event filter"]
        colnames = ['Well', 'Control Well', cell_line_column_name, 'Clone', "# of cells", 'Treatment',
                    'Cell Event Filter']
    else:
        headers = ["Well", "Ctrl", "Cell line", "Clone", "# of cells", "Drug 1", "Drug 2", "Event filter"]
        colnames = ['Well', 'Control Well', cell_line_column_name, 'Clone', "# of cells", 'Treatment', 'Treatment2',
                    'Cell Event Filter']
    nb_cell_total = sum(wells_df["# of cells"])

    # Write per cell table
    dataframe_html += f"""<table><tr>"""
    for i, header in enumerate(headers):
        dataframe_html += f"""<th>{header}</th>"""
    dataframe_html += f"""</tr>"""
    for row, w in enumerate(wells_df.sort_values(by='Well').index):
        dataframe_html += f"""<tr>"""
        for col, value in enumerate(colnames):
            if value == "Treatment":
                drug1 = wells_df['Treatment'][w]
                drug1_dose = wells_df['Dose'][w]
                unit1 = wells_df['Unit'][w]
                info_to_plot = f"{drug1} {drug1_dose} {unit1}"
            elif value == 'Treatment2':
                drug2 = wells_df['Treatment2'][w]
                drug2_dose = wells_df['Dose2'][w]
                unit2 = wells_df['Unit2'][w]
                if pd.isna(drug2):
                    info_to_plot = " - "
                else:
                    info_to_plot = f"{drug2} {drug2_dose} {unit2}"
            elif value == "# of cells":
                nb_cell_well = wells_df[value][w]
                info_to_plot = f'{int(nb_cell_well)}/{int(nb_cell_total)}'
            else:
                info_to_plot = str(wells_df[value][w])
            dataframe_html += f"""<td>{info_to_plot}</td>"""
        dataframe_html += f"""</tr>"""

    current_date_time = datetime.now()

    # Get the day, month, and year
    day = current_date_time.strftime("%d")
    month = current_date_time.strftime("%B")
    year = current_date_time.strftime("%Y")
    
    signature_dict = get_report_signature()
    dataframe_html += """</table><br>""" 
    dataframe_html +=  signature_dict['report_signature_first_line']
    dataframe_html +=  """, """
    dataframe_html += signature_dict['report_signature_second_line']
    dataframe_html += f""", report generated the {day} {month} {year}"""
    
    # dataframe_html += f"""</table><br>J&eacute;r&eacute;mie Roux team, &eacute;quipe G&eacute;nome non-codant & Pathologies pulmonaires,"""
    # dataframe_html += f"""IPMC (CNRS), Sophia-Antipolis, report generated the {day} {month} {year}"""
    dataframe_html += bottom_dataframe_html

    # Note: {0} and {1} are placeholders for tab buttons and content respectively
    # Initialize tab_content and tab_buttons with the DataFrame tab
    tab_content = f'<div id="tabInfo" class="tabcontent">{dataframe_html}</div>'
    tab_buttons = '<button class="tablinks" onclick="openTab(event, \'tabInfo\')" id="defaultOpen"><b>Experiment Info</b></button>'

    for index, (name, html) in enumerate(html_strings.items()):
        if "Time trajectories" in name or "Violin" in name:
            if "phenotype" in name:
                zoom_id = "phenotype"
            elif "fate" in name:
                zoom_id = "fate"
            elif "k" in name:
                zoom_id = "k"
            elif "slope_max" in name:
                zoom_id = "slope_max"
            elif "slope_mean_four_last_frames" in name:
                zoom_id = "slope_mean_four_last_frames"
            else:
                zoom_id = ""

            # Add zoom controls with unique IDs
            zoom_controls = f"""
                <div>
                    <input id="x-min-{zoom_id}" type="number" placeholder="Min X">
                    <input id="x-max-{zoom_id}" type="number" placeholder="Max X">
                    <input id="y-min-{zoom_id}" type="number" placeholder="Min Y">
                    <input id="y-max-{zoom_id}" type="number" placeholder="Max Y">
                    <button onclick="updateZoom('{zoom_id}')">Zoom</button>
                </div>
                """
            html = zoom_controls + html
            tab_content += f'<div id="tab{zoom_id}" class="tabcontent">{html}</div>'
            tab_buttons += f'<button class="tablinks" onclick="openTab(event, \'tab{zoom_id}\')" id="{"defaultOpen" if index == 0 else ""}">{name}</button>'
        else:
            tab_content += f'<div id="tab{index}" class="tabcontent">{html}</div>'
            tab_buttons += f'<button class="tablinks" onclick="openTab(event, \'tab{index}\')" id="{"defaultOpen" if index == 0 else ""}">{name}</button>'

    return html_template.format(tab_buttons, tab_content)
