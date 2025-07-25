import pandas as pd
import numpy as np
import plotly.express as px

from sklearn.metrics import roc_curve, auc

# Define the objective function with a penalty for ambiguous cases
def objective_function(PPV, NPV, ambiguous_count, alpha=0.5):
    # Here, alpha is a tuning parameter to balance between the PPV/NPV maximization and minimizing ambiguity.
    # You'll need to adjust this parameter based on how much you want to weigh each part of the objective.
    return (PPV + NPV) - alpha * (ambiguous_count / len(df))

# Define a function to calculate PPV and NPV
def calculate_ppv_npv(TP, FP, TN, FN):
    PPV = TP / (TP + FP) if (TP + FP) > 0 else 0
    NPV = TN / (TN + FN) if (TN + FN) > 0 else 0
    return PPV, NPV


# Prepare data
df = pd.read_pickle("~/Downloads/dataset_train_test_no_controls_1h30.pkl")
df['label'] = df['phenotype'].map({'Sensitive': 1, 'Tolerant': 0})
# Extract the unique phenotype-color mappings directly
color_map = df[['phenotype', 'phenotype_color']].drop_duplicates().set_index('phenotype')['phenotype_color'].to_dict()

# Create the box plot with the corrected color map
fig = px.box(df, x='phenotype', y='k', title='Box Plot of k for Phenotypes', labels={'k': 'Value of k'}, color='phenotype', color_discrete_map=color_map)
fig.show()

max_score = 0  # Initialize maximum score

# Initialize variables to store the optimal thresholds and values
optimal_lower_threshold = None
optimal_upper_threshold = None
max_ppv = 0
max_npv = 0
min_ambiguous = len(df)  # Start with the maximum possible value

# Define the range of potential thresholds for 'k'
# thresholds = np.linspace(df['k'].min(), df['k'].max(), num=500)
#
# # Calculation of PPV and NPV during threshold optimization
# # Iterate over all pairs of thresholds
# # Iterate over all pairs of thresholds
# for lower_threshold in thresholds:
#     for upper_threshold in thresholds:
#         if lower_threshold < upper_threshold:
#             # Apply the thresholds
#             df['predicted'] = 'Ambiguous'
#             df.loc[df['k'] > upper_threshold, 'predicted'] = 'Sensitive'
#             df.loc[df['k'] < lower_threshold, 'predicted'] = 'Tolerant'
#
#             # Calculate TP, FP, TN, FN
#             TP = sum((df['label'] == 1) & (df['predicted'] == 'Sensitive'))
#             FP = sum((df['label'] == 0) & (df['predicted'] == 'Sensitive'))
#             TN = sum((df['label'] == 0) & (df['predicted'] == 'Tolerant'))
#             FN = sum((df['label'] == 1) & (df['predicted'] == 'Tolerant'))
#
#             # Calculate PPV and NPV
#             PPV, NPV = calculate_ppv_npv(TP, FP, TN, FN)
#             ambiguous_count = sum((df['k'] > upper_threshold) & (df['label'] == 0) | (df['k'] < lower_threshold) & (df['label'] == 1))
#
#             # Calculate the objective function score
#             score = objective_function(PPV, NPV, ambiguous_count)
#
#             # Check if this pair of thresholds gives a better score
#             if score > max_score:
#                 max_score = score
#                 optimal_lower_threshold = lower_threshold
#                 optimal_upper_threshold = upper_threshold
#                 # Store these for output
#                 max_ppv = PPV
#                 max_npv = NPV
#                 min_ambiguous = ambiguous_count

# Output the optimal thresholds and corresponding PPV and NPV
# print(f"Optimal lower threshold: {optimal_lower_threshold}")
# print(f"Optimal upper threshold: {optimal_upper_threshold}")
# print(f"Max PPV: {max_ppv}")
# print(f"Max NPV: {max_npv}")
# print(f"Ambiguous Count: {min_ambiguous}")

optimal_lower_threshold = 5.466541062354666e-07
optimal_upper_threshold = 1.7762262773364297e-05
# Update the phenotype based on ambiguous definition
df['phenotype1'] = np.where((df['k'] > optimal_upper_threshold) & (df['label'] == 0) |
                           (df['k'] < optimal_lower_threshold) & (df['label'] == 1),
                           'Ambiguous', df['phenotype'])

num_ambiguous = df[df['phenotype1'] == 'Ambiguous'].shape[0]

# Update phenotype_color
df['phenotype_color'] = np.where(df['phenotype1'] == 'Ambiguous', 'gray',
                                 np.where(df['phenotype1'] == 'Sensitive', 'red', 'blue'))
# Create a non-ambiguous DataFrame for ROC calculation
df_non_ambiguous = df[df['phenotype1'] != 'Ambiguous']

# Calculate the ROC curve treating 'Sensitive' as the positive outcome
fpr, tpr, thresholds = roc_curve(df_non_ambiguous['label'], df_non_ambiguous['k'])
roc_auc = auc(fpr, tpr)

# Create ROC curve plot treating 'Sensitive' as the positive class
roc_fig = px.area(
    x=fpr, y=tpr,
    title=f'Non-ambiguous ROC (AUC = {roc_auc:.2f}, amb = {num_ambiguous})',
    labels=dict(x='False Positive Rate', y='True Positive Rate'),
    width=500, height=500
)
roc_fig.add_shape(type='line', line=dict(dash='dash'), x0=0, x1=1, y0=0, y1=1)
roc_fig.update_yaxes(scaleanchor="x", scaleratio=1)
roc_fig.update_xaxes(constrain='domain')
roc_fig.show()

# Create the box plot with the corrected color map
color_map = {'Sensitive': 'red', 'Tolerant': 'blue', 'Ambiguous': 'gray'}
fig = px.box(df, x='phenotype1', y='k', title='Box Plot of k for Phenotypes',
             labels={'k': 'Value of k'}, color='phenotype', color_discrete_map=color_map)

threshold_text = f"{optimal_lower_threshold:.2e}"

fig.add_hline(y=optimal_lower_threshold, line_dash="dot",
              annotation_text=threshold_text, annotation_position="bottom right")
threshold_text = f"{optimal_upper_threshold:.2e}"

fig.add_hline(y=optimal_upper_threshold, line_dash="dot",
              annotation_text=threshold_text, annotation_position="bottom right")
fig.show()



# Get the unique k-values for Sensitive and Tolerant classes
k_sensitive = df[df['label'] == 1]['k'].unique()
k_tolerant = df[df['label'] == 0]['k'].unique()

# Sort these k-values
k_sensitive_sorted = np.sort(k_sensitive)
k_tolerant_sorted = np.sort(k_tolerant)
k_tolerant_sorted = k_tolerant_sorted[::-1]

# Set initial thresholds
optimal_lower_threshold = k_sensitive_sorted[92]
optimal_upper_threshold = k_tolerant_sorted[92]
# Update the phenotype based on ambiguous definition
df['phenotype2'] = np.where((df['k'] > optimal_upper_threshold) & (df['label'] == 0) |
                           (df['k'] < optimal_lower_threshold) & (df['label'] == 1),
                           'Ambiguous', df['phenotype'])

num_ambiguous = df[df['phenotype2'] == 'Ambiguous'].shape[0]

# Update phenotype_color
df['phenotype_color'] = np.where(df['phenotype2'] == 'Ambiguous', 'gray',
                                 np.where(df['phenotype2'] == 'Sensitive', 'red', 'blue'))
# Create a non-ambiguous DataFrame for ROC calculation
df_non_ambiguous = df[df['phenotype2'] != 'Ambiguous']

# Calculate the ROC curve treating 'Sensitive' as the positive outcome
fpr, tpr, thresholds = roc_curve(df_non_ambiguous['label'], df_non_ambiguous['k'])
roc_auc = auc(fpr, tpr)

# Create ROC curve plot treating 'Sensitive' as the positive class
roc_fig = px.area(
    x=fpr, y=tpr,
    title=f'Non-ambiguous ROC (AUC = {roc_auc:.2f}, amb = {num_ambiguous})',
    labels=dict(x='False Positive Rate', y='True Positive Rate'),
    width=500, height=500
)
roc_fig.add_shape(type='line', line=dict(dash='dash'), x0=0, x1=1, y0=0, y1=1)
roc_fig.update_yaxes(scaleanchor="x", scaleratio=1)
roc_fig.update_xaxes(constrain='domain')
roc_fig.show()

# Create the box plot with the corrected color map
color_map = {'Sensitive': 'red', 'Tolerant': 'blue', 'Ambiguous': 'gray'}
fig = px.box(df, x='phenotype2', y='k', title='Box Plot of k for Phenotypes',
             labels={'k': 'Value of k'}, color='phenotype', color_discrete_map=color_map)
# Adding horizontal lines at the specified values
threshold_text = f"{optimal_lower_threshold:.2e}"

fig.add_hline(y=optimal_lower_threshold, line_dash="dot",
              annotation_text=threshold_text, annotation_position="bottom right")
threshold_text = f"{optimal_upper_threshold:.2e}"

fig.add_hline(y=optimal_upper_threshold, line_dash="dot",
              annotation_text=threshold_text, annotation_position="bottom right")
fig.show()
