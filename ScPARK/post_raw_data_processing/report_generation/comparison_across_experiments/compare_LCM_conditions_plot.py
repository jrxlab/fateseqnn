# -*- coding: utf-8 -*-
"""
Created on Mon Jul 15 16:37:51 2024

@author: mpere
"""

# =============================================================================
# IMPORT
# =============================================================================
import pandas as pd
import os
import re
import shutil
import numpy as np
import matplotlib.pyplot as plt
import copy
from ScPARK.post_raw_data_processing.traj_analysis.analyze_trajectories import process_traj_all_wells
import seaborn as sns
import random
import warnings
from plotly.subplots import make_subplots
import plotly.graph_objects as go
import configparser
from pathlib import Path
import webbrowser
import plotly.express as px
# =============================================================================
# FUNCTIONS
# =============================================================================
def get_analyzed_LCM_folder():
    home_dir = os.environ.get('HOME', "~")
    # Get config gui file
    config_glow_file = "config_glow.ini"
    current_folder = os.path.dirname(os.path.abspath(__file__))
    if not os.path.isfile(os.path.join(current_folder, config_glow_file)):
        config_glow_file = "GLOW/config_glow.ini"
    # Get configuration for processing trajectories
    config_glow = configparser.ConfigParser()
    print( config_glow_file)
    config_glow.read(os.path.join(current_folder, config_glow_file), encoding='utf-8')
    config_glow.read(config_glow_file, encoding='utf-8')
    analyzed_LCM_folder = config_glow.get('Paths','path_to_analyzed_LCM_folder')
    return analyzed_LCM_folder
    
def longest_string(lst):
    
    if not lst:
        return None  # Return None if the list is empty
    return max(lst, key=len)
def get_corrected_pkl_path(result_path):
    '''
    Get the .pkl with the biggest number of '_corrected" in it inside result_path."

    Parameters
    ----------
    result_path : TYPE
        DESCRIPTION.

    Raises
    ------
    ValueError
        DESCRIPTION.

    Returns
    -------
    pkl_path : TYPE
        DESCRIPTION.

    '''

    list_pkl = [f for f in os.listdir(result_path) if f.endswith('.pkl') and f.startswith('20')]
    list_corrected_pkl = [f for f in list_pkl if 'corrected' in f]

    if len(list_corrected_pkl)>0 :
        max_count = max(f.count('corrected') for f in list_corrected_pkl)
        best = [f for f in list_corrected_pkl if f.count('corrected') == max_count]
        without_feature = [f for f in best if re.search(r'EndFrame\d+(_corrected)+\.pkl$', f)]
        candidates = without_feature if without_feature else best
        pkl_name = min(candidates, key=len)
    else:
        without_feature = [f for f in list_pkl if re.search(r'EndFrame\d+\.pkl$', f)]
        pkl_name = longest_string(without_feature) if without_feature else longest_string(list_pkl)

    if pkl_name is None:
        raise ValueError(f'No pkl in {result_path}')
    pkl_path = os.path.join(result_path, pkl_name)
    print(f'Pkl used: {pkl_path}')
    return pkl_path

def save_fig_as_html_and_open_it(fig, pathway_html_file):
    '''
    Save html plotly figure and open it in web browser.

    Parameters
    ----------
    fig : TYPE
        DESCRIPTION.
    pathway_html_file : TYPE
        DESCRIPTION.

    Returns
    -------
    None.

    '''
    fig.write_html(pathway_html_file)
    webbrowser.open(pathway_html_file)

def normalize_date(date):
    parsed_date = pd.to_datetime(date, errors='coerce')
    if pd.isna(parsed_date):
        return None
    return parsed_date.strftime('%Y-%m-%d')

def get_parent_folder_pkl(date, analyzed_LCM_folder):
    year = date[:4]
    parent_folder = os.path.join(analyzed_LCM_folder,year)
    # if '2024' in date :
    #     parent_folder = os.path.join(analyzed_LCM_folder,'2024')
    # elif '2023' in date:
    #     parent_folder = os.path.join(analyzed_LCM_folder,'2023')
    # else:
    #     raise ValueError ('Exp. not in Database')
        
    all_folders = os.listdir(parent_folder)
    date_pkl_standard = date.replace('-','')
    date_folder = [os.path.join(parent_folder,fold) for fold in all_folders if date_pkl_standard in fold]
    if len(date_folder) ==1 :
        return date_folder[0]
    elif len(date_folder) >1:
        date_folder_LCM = [f for f in date_folder if 'LCM_' in f]
        if len(date_folder_LCM)>1:
            print(f'Multiple folders corresponding to {date}, first one selected ({date_folder_LCM[0]})')
        else:
            pass
        return date_folder_LCM[0]
    else:
        raise ValueError(f'No corresponding folder available for {date}')
    
def get_pkl_from_date(date, analyzed_LCM_folder):
    parent_folder = get_parent_folder_pkl(date, analyzed_LCM_folder)
    pkl_path = get_corrected_pkl_path(parent_folder)
    return pd.read_pickle(pkl_path)
    

    
    
def get_pkls(path_to_xl,analyzed_LCM_folder):
    df_paths = pd.read_excel(path_to_xl,header = 0)
    dict_pkl = {}
    nb_total_wells = 0
    for i,row in df_paths.iterrows():
        # print(row)
        date = normalize_date(row['Date'])
        if date is None:
            print(f"Row {i + 2} skipped: '{row['Date']}' is not a date.")
            continue
        
       
    
        if not type(row['Rename']) == str:
            name_exp = date
        else:
            name_exp = row['Rename']
            
        if  not type(row['Specific Pickle'])==str:
            df =  get_pkl_from_date(date,analyzed_LCM_folder)
        else:
            parent_folder = get_parent_folder_pkl(date,analyzed_LCM_folder)
            pkl_path = os.path.join(parent_folder,row['Specific Pickle'])
            print(parent_folder)
            if os.path.isfile(pkl_path):
                df =  pd.read_pickle(pkl_path)
            else:
                print(f'{pkl_path} does not exist, modify Specific Pickle row in .xlsx. Date {date} removed from analysis.')
                continue
            
        if not type(row['Wells'])== str:
            wells_to_keep = df['Well'].drop_duplicates().to_list()
            nb_total_wells +=len(wells_to_keep)
        else:
            wells_to_keep = row['Wells'].replace(' ','').split(',')
            nb_total_wells +=len(wells_to_keep)
        dict_pkl[name_exp] = {'df':df, 'wells_to_keep':wells_to_keep}
        
    if not dict_pkl:
        raise ValueError(f'No valid experiment found in {path_to_xl}. Check the Date column and remove the example rows.')
    
    return dict_pkl, nb_total_wells
def generate_first_page(dict_pkl):
    return {}


def generate_comparative_html_report(path_to_xl, cutoff_time_list,
                         config_path,
                         features_to_compare,
                         additional_saving_name =''):
    # get lcm folder
    analyzed_LCM_folder = get_analyzed_LCM_folder()
    # Open xl to pkl files pathways + Wells
    dict_pkl, nb_wells = get_pkls(path_to_xl,analyzed_LCM_folder)
    
    # Generate first page of the report
    dict_fig = generate_first_page(dict_pkl)

    output_path = Path(path_to_xl).parent
    working_config_path = os.path.join(output_path, 'config_uDIS_plot' + additional_saving_name + '.ini')
    shutil.copyfile(config_path, working_config_path)
    config_path = working_config_path
    
    # Get original cutoff time
    # Create a ConfigParser object
    config = configparser.ConfigParser()
    # Read the config file
    config.read(config_path, encoding='utf-8')
    
    time_limit_cutoff_original = config.getint('TimeInMinutes', 'time_limit_cutoff')
    time_step = config.getint('TimeInMinutes', 'time_step')
   
    df_outliers_total = pd.DataFrame()
    # for each time cutoff
    for cutoff_time in cutoff_time_list:
        # Modify cutoff time in config.ini
        if 'TimeInMinutes' in config:
            config['TimeInMinutes']['time_limit_cutoff'] = str(cutoff_time)  # Replace 'new_value' with the desired value

            # Write the changes back to the config file
            with open(config_path, 'w', encoding='utf-8') as configfile:
                config.write(configfile)

            print("Configuration updated successfully.")
        else:
            print("Section 'TimeInMinutes' not found in the config file.")
        # generate fig
        print(f'Cut off Time = {cutoff_time}')
        fig, df_outliers = generate_page_one_cutoff_time(dict_pkl = dict_pkl,
                                            nb_wells = nb_wells,
                                      config_path=config_path,
                                      features_to_compare = features_to_compare,
                                      cutoff_time = cutoff_time, time_step = time_step)
        df_outliers.index = [ind+'-'+str(cutoff_time) for ind in df_outliers.index]
        df_outliers['Date + Well + cutoff_time'] = [dw+'-'+str(cutoff_time) for dw in df_outliers['Date + Well']]
        df_outliers_total = pd.concat((df_outliers_total, df_outliers),axis= 0) 
        dict_fig[str(cutoff_time)] = fig.to_html(
            full_html=False,
            include_plotlyjs='cdn', config={'responsive': True} )
        
        
    fig_barplot = generate_comparative_barplot_html(df_outliers_total)   
    dict_fig['Comparative_Outliers Number_Barplots'] = fig_barplot.to_html(
        full_html=False,
        include_plotlyjs='cdn')
        
    # rewrite original value for config time_cutoff
    if 'TimeInMinutes' in config:
        config['TimeInMinutes']['time_limit_cutoff'] = str(time_limit_cutoff_original)  # Replace 'new_value' with the desired value

        # Write the changes back to the config file
        with open(config_path, 'w', encoding='utf-8') as configfile:
            config.write(configfile)

        print("Configuration updated successfully.")
    else:
        print("Section 'TimeInMinutes' not found in the config file.")
        
        
    # Create output html path
    path_to_html_report = os.path.join(
        output_path, 'phenotype_prediction_time_and_feature_comparative_report'+additional_saving_name+'.html')
    
    generate_html_from_fig_stack(dict_fig, path_to_html_report, 'Identifying best phenotyping time and feature report')



def generate_html_from_fig_stack(fig_dict, output_file, title_html):
    # HTML template with tabs
    html_template = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>""" + title_html + """</title>
        <style>
            .tab {{
                overflow: hidden;
                border: 1px solid #ccc;
                background-color: #f1f1f1;
            }}
            .tab button {{
                background-color: inherit;
                float: left;
                border: none;
                outline: none;
                cursor: pointer;
                padding: 14px 16px;
                transition: 0.3s;
            }}
            .tab button:hover {{
                background-color: #ddd;
            }}
            .tab button.active {{
                background-color: #ccc;
            }}
            .tabcontent {{
                display: none;
                padding: 6px 12px;
                border-top: none;
            }}
        </style>
    </head>
    <body>

    <div class="tab">
        {tabs}
    </div>

    {tab_contents}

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
        }}

        document.getElementById("defaultOpen").click();
    </script>

    </body>
    </html>
    """

    # Generate HTML for tabs and tab contents
    tabs_html = ""
    tab_contents_html = ""

    for i, (tab_name, fig) in enumerate(fig_dict.items()):
        # Convert Plotly figure to HTML div
        # fig_html = pio.to_html(fig, include_plotlyjs=False, full_html=False)

        # # Create the tab button
        if i == 0:
            tabs_html += f'<button class="tablinks" onclick="openTab(event, \'{tab_name}\')" id="defaultOpen"><strong>{tab_name}</strong></button>\n'
        else:
            # tabs_html += f'<button class="tablinks" onclick="openTab(event, \'{tab_name}\')">{tab_name}</button>\n'
            tabs_html += f'<button class="tablinks" onclick="openTab(event, \'{tab_name}\')"><strong>{tab_name}</strong></button>\n'


        # Create the tab content
        tab_contents_html += f'<div id="{tab_name}" class="tabcontent">\n{fig}\n</div>\n'
        # Create the tab button



    # Combine the template with the generated HTML
    html_output = html_template.format(
        tabs=tabs_html, tab_contents=tab_contents_html)
    # save_fig_as_html_and_open_it(fig=html_output,
    #                               pathway_html_file=output_file)


    # Save to an HTML file
    # output_file = 'plotly_tabs.html'
    with open(output_file, 'w', encoding="utf-8") as file:
        file.write(html_output)

    print(f"HTML file '{output_file}' has been created.")


def generate_comparative_barplot_html(df_outliers_total):
    features = list(df_outliers_total['feature'].drop_duplicates())
    
    print('\n\n\nfeatures = ',features)
    fig =  make_subplots(
        rows=len(features), cols= 1, shared_yaxes=True)
    
    for i,feature in enumerate(features):
        df_per_feat  = df_outliers_total[df_outliers_total['feature'] == feature]
        df_per_feat.loc[:,'Index']=df_per_feat.index
        fig_per_feat = px.bar(df_per_feat, x='Date + Well + cutoff_time', y="Outliers", 
                              color="phenotype", title=feature)
        
        
        fig_per_feat_total = px.bar(df_per_feat, x='Date + Well + cutoff_time', y="Total", 
                              color="phenotype", title=feature)
        
        # Make fig_per_feat_total traces 50% transparent
        # Iterate through traces of fig_per_feat_total and adjust transparency
        for trace in fig_per_feat_total.data:
            # If the color is set as an 'rgb()' value, replace it with 'rgba()' and set alpha to 0.5 (50% transparency)
            if '636efa' in trace.marker.color:
                trace.update(marker=dict(color=trace.marker.color.replace('#636efa', 'rgba(0,0, 128, 0.5)')))
            if 'EF553B' in trace.marker.color:
                trace.update(marker=dict(color=trace.marker.color.replace('#EF553B', 'rgba(128,0, 0, 0.5)')))
            fig.add_trace(trace, row=i+1, col=1)

        
        for trace in fig_per_feat.data:
            fig.add_trace(trace,  row = i+1, col = 1)
        # Add labels above bars showing outliers/total
        # Get x positions and heights for the outliers bars
        # Get the positions of each bar for both outliers and total


        # Add labels above bars showing outliers/total
        for j in range(len(df_per_feat)):
            outliers = df_per_feat.iloc[j]["Outliers"]
            total = df_per_feat.iloc[j]["Total"]
            phenotype = df_per_feat.iloc[j]["phenotype"]
            label = f"{int(outliers)}/{int(total)}"
            
            # Calculate the y position for the annotation based on phenotype
            y_position = total+2  # Adjust y position based on the outliers
            if phenotype == 'Sensitive':
                ax_fig = 50
                color = 'red'
            else:
                ax_fig = -50
                color = 'blue'
            
            fig.add_annotation(
                x=df_per_feat.iloc[j]["Date + Well + cutoff_time"],
                y=y_position,  # Set y to adjusted position
                text=label,
                showarrow=True,
                arrowhead=2,
                visible=True,
                font=dict(color=color),
                ax=ax_fig,
                ay=-15,  # Vertical offset for the label
                row=i + 1,
                col=1
            )

                    
         # Update x-axis for each subplot
        fig.update_xaxes(
             title=feature,
                 row= i + 1,
                 col=  1
         )

         # Update y-axis for each subplot
        fig.update_yaxes(
             title='Outliers',
             row= i + 1,
             col=  1
         )
        
            
         # Update x-axis for each subplot
        fig.update_xaxes(
             title=feature,
                 row= i + 1,
                 col=  2
         )

       
        # fig.update_layout(showlegend=True, row = i +1, col = 1) # height = 400 * len(features), width = 2*793.92 
    fig.update_layout(
    showlegend=False,
    autosize=True,  # Allow figure to resize
    height=400 * len(features),  # Remove any fixed height
    width=None,     # Remove any fixed width \
    )
            
               
    return fig

def generate_page_one_cutoff_time(dict_pkl, nb_wells, config_path,features_to_compare,cutoff_time, time_step):
    
    print('Nb Wells', nb_wells)
    # Create subplots
    fig =  make_subplots(
        rows=len(dict_pkl.keys()), cols= len(features_to_compare)*2)
    # for each pkl
    well_ind = 0
    
    df_outliers = pd.DataFrame(columns = ['Outliers','Total','feature','well','date','phenotype','Date + Well'])
    df_outliers = pd.DataFrame()
    for pkl_ind,(name_pkl, info_exp) in enumerate(dict_pkl.items()):
       
        print(f'Date = {name_pkl}')
        # Run analyze trajectories
        df_pkl = info_exp['df']
        wells_to_keep = info_exp['wells_to_keep']
        df_pkl_analyzed, _ = process_traj_all_wells(df_pkl, config_path,
                                                 progress_callback=None)
        df_pkl_analyzed = df_pkl_analyzed[df_pkl_analyzed['phenotype']!='Discarded']
        
        # Remove CT and undesired wells
        # Remove control wells and keep only the desired wells
        CT_wells = df_pkl_analyzed['Control Well'].drop_duplicates().tolist()  # Convert to list directly
        df_pkl_analyzed = df_pkl_analyzed[~df_pkl_analyzed['Well'].isin(CT_wells)]  # Use ~ and isin() for filtering
        
        # Keep only the wells listed in 'wells_to_keep'
        wells_to_keep = info_exp['wells_to_keep']
        df_pkl_analyzed = df_pkl_analyzed[df_pkl_analyzed['Well'].isin(wells_to_keep)]
        
        # Remove dead cells and divided cells
        print(cutoff_time)
        print(list(df_pkl_analyzed['Death Time']))
        df_pkl_analyzed = df_pkl_analyzed[pd.to_numeric(df_pkl_analyzed['Death Time'], errors='coerce')*time_step>= cutoff_time]
        print(list(df_pkl_analyzed['Death Time']))
        # df_pkl_analyzed = df_pkl_analyzed[df_pkl_analyzed['Death Time']> 0]

        df_pkl_analyzed = df_pkl_analyzed.copy()
        for feature in features_to_compare:
            if feature in df_pkl_analyzed.columns:
                df_pkl_analyzed[feature] = pd.to_numeric(df_pkl_analyzed[feature], errors='coerce')
        
        
        # print(list(df_pkl_analyzed.columns))
        # plot
        if df_pkl_analyzed.shape[0] == 0:
            fig.add_trace(go.Scatter(
                    x=[0],
                    y=[1],
                    mode='text',
                    text="Only CT wells",
                    textfont=dict(
                        size=18,
                        color="DarkSlateGrey"
                    )
                ),
                row= pkl_ind + 1,
                col= int(len(features_to_compare)/2)+1)
            fig.update_xaxes(
                title=" Only CT wells",
                    row= pkl_ind + 1,
                    col= int(len(features_to_compare)/2)+1
            )
            # Update y-axis for each subplot
            fig.update_yaxes(
                title=name_pkl.split('_')[0],
                row= pkl_ind + 1,
                col= int(len(features_to_compare)/2)+1
            )
      
        for feat_ind,feature in enumerate(features_to_compare):
            for well in list(df_pkl_analyzed['Well'].drop_duplicates()):
                df_pkl_analyzed_per_well = df_pkl_analyzed[df_pkl_analyzed['Well'] == well].copy()
               
                df_pkl_analyzed_per_well.loc[:,'hover_text'] = 'W: '+\
                    df_pkl_analyzed_per_well.loc[:,'Well'].astype(str) +\
                    ' P: '+df_pkl_analyzed_per_well.loc[:,'Position'].astype(str) +\
                    ' ID: '+df_pkl_analyzed_per_well.loc[:,'Original Cell ID'].astype(str) 
                tol_df = df_pkl_analyzed_per_well[df_pkl_analyzed_per_well['phenotype']=='Tolerant']
                sen_df = df_pkl_analyzed_per_well[df_pkl_analyzed_per_well['phenotype']=='Sensitive']
                
                
                # Count outliers
                sen_total = sen_df.shape[0]
                tol_total = tol_df.shape[0]
                
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','Total'] = tol_total
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','phenotype'] = 'Tolerant'
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','Total'] = sen_total
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','phenotype'] = 'Sensitive'
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','feature'] = feature
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','date'] = name_pkl.split('_')[0]
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','well',] = well
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','feature'] = feature
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','date'] = name_pkl.split('_')[0]
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','well'] = well
                
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','Date + Well'] = name_pkl.split('_')[0]+'-'+well 
                df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','Date + Well'] = name_pkl.split('_')[0]+'-'+well 
                print(f'sen_df[{feature}] and cutoff = {cutoff_time} and name_pkl = {name_pkl}', sen_df[feature])
                print(f'tol_df[{feature}]',tol_df[feature])
                
                try:
                    
                    t_threshold = np.nanmin(sen_df[feature])
                    tol_outliers_df = tol_df[tol_df[feature]<t_threshold]
                    nb_of_outlier_tol = tol_df[tol_df[feature]<t_threshold].shape[0]
                    df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','Outliers'] = nb_of_outlier_tol
                    presence_of_tol_outlier = True
                    
                except (ValueError, TypeError):
                    nb_of_outlier_tol = "-"
                    df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'T','Outliers'] = 0
                    presence_of_tol_outlier = False
                
               
                try:
                    s_threshold = np.nanmax(tol_df[feature])
                    sen_outliers_df = sen_df[sen_df[feature]>s_threshold]
                    nb_of_outlier_sen = sen_df[sen_df[feature]>s_threshold].shape[0]
                    df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','Outliers'] = nb_of_outlier_sen
                    presence_of_sen_outlier = True
                except (ValueError, TypeError):
                    nb_of_outlier_sen = "-" 
                    df_outliers.loc[name_pkl.split('_')[0] + '-'+well+'-'+feature+'-'+'S','Outliers'] = 0
                    presence_of_sen_outlier = False
                
                # Create labels & color map
                custom_label = [p+ f" - {well} ({nb_of_outlier_sen}/{sen_total})" if p=='Sensitive' else p+ f" - {well} ({nb_of_outlier_tol}/{tol_total})" \
                                    for p in df_pkl_analyzed_per_well['phenotype']]
                df_pkl_analyzed_per_well.loc[:,'custom_label'] = custom_label 
            
                colors =  df_pkl_analyzed_per_well['phenotype_color'].drop_duplicates().tolist()
                
                # print('row',[row for i,row in df_pkl_analyzed[['custom_label','phenotype_color']].drop_duplicates().iterrows()])
                colors = {row['custom_label']:row['phenotype_color'] for i,row in df_pkl_analyzed_per_well[['custom_label','phenotype_color']].drop_duplicates().iterrows()}
                
                # print('colors = ', colors)
                
                # Create violin plots
                fig2 = px.violin(df_pkl_analyzed_per_well.sort_values('custom_label', 
                                   ascending = True),
                                 x='custom_label', y=feature,
                                        color='custom_label',
                    color_discrete_map=colors, hover_data=['hover_text'],
                    # Set the width of the figure
                     height=400)
                
                # Add in the dataset points with jitter
                fig2.update_traces(box_visible=False, meanline_visible=False,
                                   points='all', pointpos=-0, jitter=0.5,
                                   marker_line_color='rgba(0,0,0,0.5)',
                                   marker_line_width=1,
                                   showlegend=True,
                                   hoveron='points')
                # Update hover text to remove some unnecessary stuff
                fig2.update_traces(hovertemplate='%{y} <br>%{customdata[0]}<extra></extra>')
    
                # For as many traces that exist per Express figure, get the traces from each plot and store them in an array.
                # This is essentially breaking down the Express fig into its traces
                fig2_traces = []
                for trace in range(len(fig2["data"])):
                    fig2_traces.append(fig2["data"][trace])
    
                # Get the Express fig broken down as traces and add the traces to the proper plot within in the subplot
                for traces in fig2_traces:
                    fig.add_trace(traces, 
                         row= pkl_ind + 1,
                         col= 2*feat_ind + 1)
                    
                # Update x-axis for each subplot
                fig.update_xaxes(
                    title=feature,
                        row= pkl_ind + 1,
                        col= 2*feat_ind + 1
                )
                if feat_ind ==0:
                    # Update y-axis for each subplot
                    fig.update_yaxes(
                        title=name_pkl.split('_')[0],
                        row= pkl_ind + 1,
                        col= 2*feat_ind + 1
                    )
                else:
                    pass
                
                # add traj
                config_features = configparser.ConfigParser()
                # Read the config file
                config_features.read(config_path, encoding='utf-8')
                time_step = \
                    config_features.getfloat('TimeInMinutes', 'time_step')
                ind_cutoff = int(
                    config_features.getfloat(
                        'TimeInMinutes',
                        'time_limit_cutoff') /time_step)
                
                time_vector = [
                    time_step * col for col in df_pkl_analyzed_per_well.columns if isinstance(col, int)][:ind_cutoff]
                if feature == 'k':
                    tt_columns_names = [col for col in df_pkl_analyzed_per_well.columns if 'C8_model' in str(col)]
                else:
                    tt_columns_names = [col for col in df_pkl_analyzed_per_well.columns if 'slope_' in str(col) and 'deriv' not in str(col) and 'max' not in str(col) and 'mean' not in str(col) ]
               
                for i_cell, row_cell in df_pkl_analyzed_per_well.iterrows():
                    fig.add_trace(
                        go.Scatter(
                            x=time_vector,
                            y=row_cell[tt_columns_names],
                            mode='lines',
                            name=row_cell['hover_text'],
                            hovertext=row_cell['hover_text'],
                            showlegend=False,
                            line=dict(
                                color='rgba(128, 128, 128, 0.5)')),
                        row=pkl_ind + 1,
                        col=2*feat_ind + 2)
                if presence_of_sen_outlier:
                    for i_cell, row_cell in sen_outliers_df.iterrows():
                        fig.add_trace(
                            go.Scatter(
                                x=time_vector,
                                y=row_cell[tt_columns_names],
                                mode='lines',
                                name=row_cell['hover_text'],
                                hovertext=row_cell['hover_text'],
                                showlegend=False,
                                line=dict(
                                    color='red')),
                            row=pkl_ind + 1,
                            col=2*feat_ind + 2)
                else:
                    pass
                if presence_of_tol_outlier:
                    for i_cell, row_cell in tol_outliers_df.iterrows():
                        fig.add_trace(
                            go.Scatter(
                                x=time_vector,
                                y=row_cell[tt_columns_names],
                                mode='lines',
                                name=row_cell['hover_text'],
                                hovertext=row_cell['hover_text'],
                                showlegend=False,
                                line=dict(
                                    color='blue')),
                            row=pkl_ind + 1,
                            col=2*feat_ind + 2)
                else:
                    pass
                # Update x-axis for each subplot
                fig.update_xaxes(
                    title='Time in min',
                       row=pkl_ind + 1,
                       col=2*feat_ind + 2
                )
    
                # Update y-axis for each subplot
                fig.update_yaxes(
                    title='FRET',
                    row=pkl_ind + 1,
                    col=2*feat_ind + 2
                )
               

    # fig.update_layout(showlegend=False) #, height = 400 * len(dict_pkl.keys()), width = 500*len(features_to_compare) 
    fig.update_layout(
    showlegend=False,
    autosize=True,  # Allow figure to resize
    height=400 * len(dict_pkl.keys()),    # Remove any fixed height
    width=None,     # Remove any fixed width \
    )

          
               
    # save_fig_as_html_and_open_it(fig,
    #                              "/mnt/nas/02_Analyzed_data/Image_analysis/datasets/train_non_overlapping_method/test_html.html")
    return fig, df_outliers



if __name__ == "__main__":
    
    print('Train non overlapping method')
    config_path = "ScPARK/post_raw_data_processing/report_generation/LCMM_reports/config_files_template/config_uDIS_plot.ini"
    path_to_xl = '/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/Database/03_RNAseq_data/test_2/20250821_0930_LCM_experiments.xlsx'
    
    generate_comparative_html_report(path_to_xl = path_to_xl,
                         cutoff_time_list=[90,60], #[60,90,120]
                         config_path = config_path ,
                         features_to_compare = ['slope_max','slope_mean_four_last_frames','k'],
                         additional_saving_name  = '') #'k','slope_max','slope_mean_four_last_frames'