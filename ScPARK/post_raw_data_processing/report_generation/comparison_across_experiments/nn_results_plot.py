import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly
import numpy as np
import argparse

def assign_color(row):

    if 'Label' in row:
        if row['Label'] == 'Ambiguous':
            return 'gray'
        if row['Label'] != row['phenotype']:
            if row['phenotype'] == 'Tolerant':
                return 'orange'
            elif row['phenotype'] == 'Sensitive':
                return 'purple'
        else:
            if row['phenotype'] == 'Sensitive':
                return 'red'
            elif row['phenotype'] == 'Tolerant':
                return 'blue'
    return 'gray'


def compute_color_counts(df):
    counts = df['plot_color'].value_counts()
    color_counts = {
        'True Sensitive': counts.get('red', 0),
        'False Sensitive': counts.get('orange', 0),
        'True Tolerant': counts.get('blue', 0),
        'False Tolerant': counts.get('purple', 0),
        'Ambiguous': counts.get('gray', 0)
    }
    return color_counts


def show_plots(df, parameters,pkl_filename):
    if 'Group' not in df.columns:
        df['Group'] = df['Date']
    df = df.sort_values(by='Group')
    df['Date'] = pd.to_datetime(df['Date'])
    df['hover_text'] = df.Date.dt.month.astype(str) + "-" + df.Date.dt.day.astype(str) + " " + df['Position'] + ', ' + \
                       df['Original Cell ID'].astype(str)
    legend_names = {
        'orange': 'False Sensitive',
        'purple': 'False Tolerant',
        'blue': 'True Tolerant',
        'red': 'True Sensitive',
        'gray': 'Ambiguous'
    }

    num_plots = len(parameters)
    fig = make_subplots(cols=num_plots, rows=2, shared_xaxes=False)

    for i, (label, parameter) in enumerate(parameters):
        df['Label'] = df[label]

        # Apply color assignment
        df['plot_color'] = df.apply(assign_color, axis=1)
        color_counts = compute_color_counts(df)

        x_tick_nums = []
        x_tick_labels = []
        legend_added = {}
        current_x_position = 0

        for group_name, group_df in df.groupby('Group'):
            phenotypes_in_group = group_df['phenotype'].unique()
            group_name_str = group_name
            for phenotype in phenotypes_in_group:
                phenotype_df = group_df[group_df['phenotype'] == phenotype].copy()
                x_tick_nums.append(current_x_position)
                x_tick_labels.append(f"{group_name_str}-{phenotype}")

                for color, color_df in phenotype_df.groupby('plot_color'):
                    jitter = np.random.uniform(-0.2, 0.2, size=len(color_df))
                    show_legend = legend_added.get(color, False)
                    fig.add_trace(go.Scatter(
                        x=current_x_position + jitter,
                        y=color_df[parameter],
                        mode='markers',
                        marker=dict(size=10, color=color),
                        hoverinfo='y+text',
                        text=color_df['hover_text'],
                        name=legend_names.get(color, 'Unknown'),
                        showlegend=not show_legend,
                    ), col=i + 1, row=1)
                    legend_added[color] = True

                    current_x_position += 1

        fig.update_xaxes(
            tickmode='array',
            tickvals=x_tick_nums,
            ticktext=x_tick_labels,
            tickangle=-45,
            automargin=True,
            col=i + 1, row=1
        )

        df = df.sort_values(by='plot_color')
        
        frame_final = 120
        frames_col = [col for col in df.columns if not isinstance(col, str)]
        if np.max(frames_col)<frame_final:
            frame_final = np.max(frames_col)

        time_vector = 3 * np.array([col for col in df if not isinstance(col, str)][:frame_final])
        tt_columns_names = ['plot_traj_' + str(col) for col in df if not isinstance(col, str)][:frame_final]
        # print(tt_columns_names)
        for _, row_data in df[df['Label'] == 'Ambiguous'].iterrows():
            fig.add_trace(go.Scatter(
                x=time_vector,
                y=row_data[tt_columns_names],
                mode='lines',
                name=row_data['hover_text'],
                showlegend=True,
                line=dict(color=row_data['plot_color'])
            ), col=i + 1, row=2)

        for phenotype, phenotype_df in df[df['Label'] != 'Ambiguous'].groupby('phenotype', sort=False):
            for _, row_data in phenotype_df.iterrows():
                fig.add_trace(go.Scatter(
                    x=time_vector,
                    y=row_data[tt_columns_names],
                    mode='lines',
                    name=row_data['hover_text'],
                    showlegend=True,
                    line=dict(color=row_data['plot_color'])
                ), col=i + 1, row=2)

                if row_data['phenotype'] in ['Sensitive', 'Dead', 'Lost']:
                    last_valid_index = row_data[tt_columns_names].last_valid_index()
                    if last_valid_index is not None:
                        last_value = row_data[tt_columns_names].loc[last_valid_index]
                        last_time_point = time_vector[tt_columns_names.index(last_valid_index)]
                        fig.add_trace(go.Scatter(
                            x=[last_time_point],
                            y=[last_value],
                            mode='markers',
                            showlegend=False,
                            marker_symbol='x',
                            marker_size=7,
                            marker_color='black'
                        ), col=i + 1, row=2)

        # Update the title for the scatter plot with color counts
        scatter_title = (f"{parameter} (True Sen={color_counts['True Sensitive']}, "
                         f"False Sen={color_counts['False Sensitive']}, "
                         f"True Tol={color_counts['True Tolerant']}, "
                         f"False Tol={color_counts['False Tolerant']}, "
                         f"Amb={color_counts['Ambiguous']})")
        fig.update_xaxes(title_text=scatter_title, col=i + 1, row=1)
    if 'Cell Type' in df.columns:
        cell_type = 'Cell Type' 
    else:
        cell_type = 'Cell Line' 
    fig.update_layout(
        width=700 * num_plots,
        title=f"Phenotypes per Group with Scatter and FRET Trajectories - {df['Date'].iloc[0]} - {df[cell_type].iloc[0]}. "
    )

    # fig.show()
    plotly.offline.plot(fig, filename= pkl_filename.replace('.pkl','.html'))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Display neural net results')
    parser.add_argument('filename', type=str, help='Pickle file to load')
    args = parser.parse_args()

    df_test = pd.read_pickle(args.filename)

    parameters = [
        ('Label_NN_confidence', 'NN_confidence'),
        ('Label_slope_max', 'slope_max'),
        ('Label_slope_mean_four_last_frames', 'slope_mean_four_last_frames'),
        ('Label_k', 'k')
    ]

    show_plots(df_test, parameters,args.filename)
