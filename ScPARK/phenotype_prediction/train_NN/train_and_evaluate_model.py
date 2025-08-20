import numpy as np
from torch.utils.tensorboard import SummaryWriter
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
import pandas as pd
from sklearn.model_selection import StratifiedKFold
import os
import re
import argparse
import configparser

def compute_metrics(y_true, y_pred):
    y_true = y_true.flatten()
    y_pred = y_pred.flatten()

    mask = y_pred >= 0
    y_true_filtered = y_true[mask]
    y_pred_filtered = y_pred[mask]

    if len(y_true_filtered) == 0 or len(y_pred_filtered) == 0:
        return 0, 0, 0, 0, 0

    accuracy = accuracy_score(y_true_filtered, y_pred_filtered)
    precision = precision_score(y_true_filtered, y_pred_filtered, zero_division=0)
    recall = recall_score(y_true_filtered, y_pred_filtered, zero_division=0)
    f1 = f1_score(y_true_filtered, y_pred_filtered, zero_division=0)
    cm = confusion_matrix(y_true_filtered, y_pred_filtered, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    npv = tn / (tn + fn) if (tn + fn) > 0 else 0

    return accuracy, precision, recall, f1, npv


class BinaryClassificationNN(nn.Module):
    def __init__(self, input_size, hidden_layers, dropout_rate=0.1):
        super(BinaryClassificationNN, self).__init__()
        self.layers = nn.ModuleList()

        prev_size = input_size
        for hidden_size in hidden_layers:
            self.layers.append(nn.Linear(prev_size, hidden_size))
            prev_size = hidden_size

        self.layer_out = nn.Linear(prev_size, 1)
        self.dropout = nn.Dropout(dropout_rate)

    def forward(self, x):
        for layer in self.layers:
            x = F.relu(layer(x))
            x = self.dropout(x)
        x = self.layer_out(x)
        return x  # Note: Output logits directly


def weights_init(m):
    if isinstance(m, nn.Linear):
        nn.init.xavier_uniform_(m.weight)
        nn.init.constant_(m.bias, 0)

def add_gaussian_noise(X, mean=0.0, std=0.1):
    noise = np.random.normal(mean, std, X.shape)
    return X + noise

# Extract base UID by removing the trailing '_t\d+' part if present
def extract_base_uid(uid):
    # Remove '_t<number>' if it exists
    return re.sub(r'_t\d+$', '', uid)


def train_and_evaluate_model(X_train_tensor, y_train_tensor, X_val_tensor, y_val_tensor, X_test_tensor, y_test_tensor,
                             input_size, layers, class_weights, fold, log_dir, patience=50, min_delta=0.001):
    model = BinaryClassificationNN(input_size, list(layers))
    model.apply(weights_init)

    # Use BCEWithLogitsLoss to combine sigmoid and BCE in one step
    criterion = nn.BCEWithLogitsLoss(pos_weight=class_weights[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

    best_val_loss = float('inf')
    epochs_no_improve = 0
    writer = SummaryWriter(comment=f'{fold}_Layers_{"_".join(map(str, layers))}', log_dir=log_dir)

    for epoch in range(10000):
        model.train()
        optimizer.zero_grad()
        output = model(X_train_tensor)
        loss = criterion(output, y_train_tensor)
        loss.backward()
        optimizer.step()

        model.eval()
        with torch.no_grad():
            val_output = model(X_val_tensor)
            val_loss = criterion(val_output, y_val_tensor)
            val_loss = (val_loss * class_weights[y_val_tensor.long().view(-1)]).mean()
            # Calculate training accuracy
            train_predictions = torch.round(torch.sigmoid(output))
            train_correct = (train_predictions == y_train_tensor).sum().item()
            train_accuracy = train_correct / y_train_tensor.size(0)

            # Calculate validation accuracy
            val_predictions = torch.round(torch.sigmoid(val_output))
            val_correct = (val_predictions == y_val_tensor).sum().item()
            val_accuracy = val_correct / y_val_tensor.size(0)
            writer.add_scalar('Loss/train', loss.item(), epoch)
            writer.add_scalar('Loss/validation', val_loss.item(), epoch)
            writer.add_scalar('Accuracy/train', train_accuracy, epoch)
            writer.add_scalar('Accuracy/validation', val_accuracy, epoch)

        if val_loss.item() < best_val_loss - min_delta:
            best_val_loss = val_loss.item()
            epochs_no_improve = 0
        else:
            epochs_no_improve += 1

        if epochs_no_improve >= patience:
            print(f"Early stopping triggered at epoch {epoch}")
            break

    model.eval()
    with torch.no_grad():
        probabilities = torch.sigmoid(model(X_test_tensor)).numpy().flatten()

        num_samples = len(probabilities)
        top_12_5_percent = int(0.125 * num_samples)
        sorted_indices = np.argsort(probabilities)
        confident_indices = np.concatenate([sorted_indices[:top_12_5_percent], sorted_indices[-top_12_5_percent:]])
        confident_probabilities = probabilities[confident_indices]
        confident_labels = y_test_tensor[confident_indices].numpy().flatten()
        predictions = np.where(confident_probabilities >= 0.5, 1, 0)
        #predictions = np.where(probabilities >= 0.5, 1, 0)
        #confident_labels = y_test_tensor.numpy().flatten()

        accuracy, precision, recall, f1, npv = compute_metrics(confident_labels, predictions)

        writer.add_scalar('Accuracy/test', accuracy)
        writer.add_scalar('Precision/test', precision)
        writer.add_scalar('Recall/test', recall)
        writer.add_scalar('F1-score/test', f1)
        writer.add_scalar('NPV/test', npv)
        writer.add_hparams({'layers': str(layers)},
                           {'accuracy': accuracy, 'precision': precision, 'recall': recall, 'f1_score': f1,
                            'npv': npv})

    writer.close()
    print(f'Finished training with layers={layers}: '
          f'Accuracy={accuracy:.2f}, Precision={precision:.2f}, Recall={recall:.2f}, F1={f1:.2f}, NPV={npv:.2f}')
    return accuracy, precision, recall, f1, npv

def parse_layer_config(layer_str):
    # Convert a comma-separated string into a tuple of integers
    return tuple(map(int, layer_str.split(',')))


def get_final_time_frame_and_training_dataset_path_for_PP():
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
    final_time_frame = config_glow.getint('PhenotypePrediction','final_time_frame')
    training_dataset_path = config_glow.get('Paths','path_to_training_PP_folder')
  
    return final_time_frame, training_dataset_path


def main():
    parser = argparse.ArgumentParser(description='Train and evaluate model.')
    parser.add_argument('--name', type=str, required=True, help='Dataset name: dataset_train_{name}.npz')
    parser.add_argument('--last_frame', type=int, help='The time cutoff in frames (e.g. 20 for 1 hr); this is where slope_max will be calculated'
                                                     'and the features used will be up to 23*{last_frame}',
                                                     default = 17)
    parser.add_argument('--layers', type=str, help='Layer configuration, e.g., "4096,2048"')
    parser.add_argument('--saving_model_directory', type=str, help='to save the model if it is not root directory',
                        default = None)
    
    args = parser.parse_args()

    name = args.name
    layers = parse_layer_config(args.layers) if args.layers else None
    
 
    final_time_frame, training_dataset_path = get_final_time_frame_and_training_dataset_path_for_PP()
    root_directory = os.path.join(training_dataset_path,'PP_NN_original_dataset')
 
    
    data = np.load(os.path.join(root_directory, f'dataset_train_{name}_{args.last_frame}.npz'))
    
    log_dir = os.path.join(root_directory,'runs')
    os.makedirs(log_dir,exist_ok=True)

    # if layers sent in, this is the final layer configuration and we train the model and store it
    if layers:
        X_train, X_val, y_train, y_val = train_test_split(data['features'], data['labels'],
                                                          test_size=0.20, random_state=43, stratify=data['labels'])

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        print("Tolerant:", sum(y_train == 0))
        print("Sensitive:", sum(y_train == 1))

        # Add Gaussian noise to the training data
        #X_train_noisy = add_gaussian_noise(X_train, mean=0.0, std=0.1)  # Adjust mean and std as needed
        #X_train_scaled = scaler.fit_transform(X_train_noisy)
        X_val_scaled = scaler.transform(X_val)

        input_size = X_train_scaled.shape[1]
        X_train_tensor = torch.tensor(X_train_scaled).float()
        y_train_tensor = torch.tensor(y_train).view(-1, 1).float()
        X_val_tensor = torch.tensor(X_val_scaled).float()
        y_val_tensor = torch.tensor(y_val).view(-1, 1).float()

        class_weights = compute_class_weight(class_weight='balanced', classes=np.unique(y_train), y=y_train)
        class_weights = torch.tensor(class_weights, dtype=torch.float)
        model = BinaryClassificationNN(input_size, list(layers))
        model.apply(weights_init)

        # Use BCEWithLogitsLoss to combine sigmoid and BCE in one step
        criterion = nn.BCEWithLogitsLoss(pos_weight=class_weights[1])
        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

        writer = SummaryWriter(comment=f'Layers_{"_".join(map(str, layers))}', log_dir=log_dir)

        patience = 50
        min_delta = 0.001
        best_val_loss = float('inf')
        epochs_no_improve = 0
        for epoch in range(10000):
            model.train()
            optimizer.zero_grad()
            output = model(X_train_tensor)
            loss = criterion(output, y_train_tensor)
            loss.backward()
            optimizer.step()
            model.eval()
            with torch.no_grad():
                val_output = model(X_val_tensor)
                val_loss = criterion(val_output, y_val_tensor)
                val_loss = (val_loss * class_weights[y_val_tensor.long().view(-1)]).mean()
                train_predictions = torch.round(torch.sigmoid(output))

                # Calculate training accuracy
                train_correct = (train_predictions == y_train_tensor).sum().item()
                train_accuracy = train_correct / y_train_tensor.size(0)
                val_predictions = torch.round(torch.sigmoid(val_output))
                val_correct = (val_predictions == y_val_tensor).sum().item()
                val_accuracy = val_correct / y_val_tensor.size(0)
                writer.add_scalar('Loss/train', loss.item(), epoch)
                writer.add_scalar('Loss/validation', val_loss.item(), epoch)
                writer.add_scalar('Accuracy/train', train_accuracy, epoch)
                writer.add_scalar('Accuracy/validation', val_accuracy, epoch)

            if val_loss.item() < best_val_loss - min_delta:
                best_val_loss = val_loss.item()
                epochs_no_improve = 0
            else:
                epochs_no_improve += 1

            if epochs_no_improve >= patience:
                print(f"Early stopping triggered at epoch {epoch}")
                break

        model_state = {
            'input_size': input_size,
            'layers': layers,
            'state_dict': model.state_dict()
        }
        # Save the final model
        if args.saving_model_directory:
            model_path =  os.path.join(root_directory,args.saving_model_directory, f'model_{name}_{args.last_frame}.pth')
            os.makedirs(os.path.join(root_directory,args.saving_model_directory), exist_ok=True)
        else:
            model_path =  os.path.join(root_directory, f'model_{name}_{args.last_frame}.pth')
            os.makedirs(root_directory, exist_ok=True)
      
        torch.save(model_state,model_path)
        writer.close()

        print(f'Finished final training with layers={layers}')

    else:
        metadata = pd.read_pickle(os.path.join(root_directory, f'dataset_train_{name}_{args.last_frame}.pkl'))

        metadata['UID'] = data['uids']
        original_uids = metadata['UID'].apply(extract_base_uid)

        # Create a DataFrame to facilitate group splitting
        df = pd.DataFrame({
            'features': list(data['features']),
            'labels': list(data['labels']),
            'uids': list(data['uids']),
            'original_uids': original_uids,
            'group': metadata['Group']
        })

        # Group by original UID and stratify based on the first element's group in each group
        grouped = df.groupby('original_uids')
        unique_groups = grouped.first().reset_index()

        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=43)

        df_result = pd.DataFrame()
        layer_configurations = [
            (256,256),
            (512,256),
            (512, 512, 512, 512),
            (1024, 512, 256),
            (1024, 512, 256, 128, 64),
            (1024, 1024),
            (2048, 1024),
            (512, 1024, 512),
            (256, 512, 256, 128),
            (1024, 256, 128),
            (512, 256, 128, 64, 32, 16, 8)
        ]
        
        df_result = pd.DataFrame(index=[str(lc) for lc in layer_configurations],
                                 columns = [ metric
                                                for f in range(5)
                                                for metric in [
                                                    f'accuracy_fold_{f}',
                                                    f'precision_fold_{f}',
                                                    f'recall_fold_{f}',
                                                    f'f1_fold_{f}',
                                                    f'npv_fold_{f}'
                                                ]
                                            ]+[f'accuracy_mean',
                                            f'precision_mean',
                                            f'recall_mean',
                                            f'f1_mean',
                                            f'npv_mean', f'accuracy_std',
                                            f'precision_std',
                                            f'recall_std',
                                            f'f1_std',
                                            f'npv_std'])
        for fold_idx, (train_groups_idx, test_groups_idx) in enumerate(
                skf.split(unique_groups, unique_groups['group'])):
            train_groups = unique_groups.iloc[train_groups_idx]['original_uids']
            test_groups = unique_groups.iloc[test_groups_idx]['original_uids']

            train_df = df[df['original_uids'].isin(train_groups)]
            test_df = df[df['original_uids'].isin(test_groups)]
            meta_test = metadata.loc[test_df.index]
            valid_uids = meta_test.loc[~meta_test['UID'].str.contains(r'_t\d+$'), 'UID']

            # Filter test_df based on valid_test_indices before creating X_test, y_test, etc.
            test_df_filtered = test_df[test_df['uids'].isin(valid_uids)]
            
            X_train = np.stack(train_df['features'].values)
            X_test = np.stack(test_df_filtered['features'].values)
            y_train = np.stack(train_df['labels'].values)
            y_test = np.stack(test_df_filtered['labels'].values)
            uid_test = test_df_filtered['uids'].values

            print(f"Fold {fold_idx} - X_test shape: {X_test.shape}, y_test shape: {y_test.shape}")
            print(f"Fold {fold_idx} - X_train shape: {X_train.shape}, y_train shape: {y_train.shape}")

            X_train, X_val, y_train, y_val = train_test_split(X_train, y_train,
                                                            test_size=0.20, random_state=43, stratify=y_train)

            print(f"Fold {fold_idx} - Tolerant: {sum(y_train == 0)}")
            print(f"Fold {fold_idx} - Sensitive: {sum(y_train == 1)}")

            # Add Gaussian noise to the training data
            #X_train_noisy = add_gaussian_noise(X_train, mean=0.0, std=0.1)  # Adjust mean and std as needed

            scaler = StandardScaler()
            #X_train_scaled = scaler.fit_transform(X_train_noisy)
            X_train_scaled = scaler.fit_transform(X_train)
            X_val_scaled = scaler.transform(X_val)
            X_test_scaled = scaler.transform(X_test)

            input_size = X_train_scaled.shape[1]
            
            #dropout_rates = [0.1]
            #learning_rates = [0.001, 0.0005]
            patience = 50
            min_delta = 0.001

            X_train_tensor = torch.tensor(X_train_scaled).float()
            y_train_tensor = torch.tensor(y_train).view(-1, 1).float()
            X_val_tensor = torch.tensor(X_val_scaled).float()
            y_val_tensor = torch.tensor(y_val).view(-1, 1).float()
            X_test_tensor = torch.tensor(X_test_scaled).float()
            y_test_tensor = torch.tensor(y_test).view(-1, 1).float()

            class_weights = compute_class_weight(class_weight='balanced', classes=np.unique(y_train), y=y_train)
            class_weights = torch.tensor(class_weights, dtype=torch.float)

            for layers in layer_configurations:
                           
                accuracy, precision, recall, f1, npv = train_and_evaluate_model(X_train_tensor = X_train_tensor, y_train_tensor= y_train_tensor, 
                                                                                X_val_tensor=X_val_tensor, y_val_tensor=y_val_tensor,
                                                                                X_test_tensor = X_test_tensor, y_test_tensor = y_test_tensor,
                                     input_size = input_size, layers =  layers,  class_weights = class_weights,fold = "fold"+str(fold_idx),
                                     patience =  patience, min_delta=min_delta, log_dir=log_dir)
                df_result.loc[str(layers),f'accuracy_fold_{fold_idx}'] = accuracy
                df_result.loc[str(layers),f'precision_fold_{fold_idx}'] = precision
                df_result.loc[str(layers),f'recall_fold_{fold_idx}'] = recall
                df_result.loc[str(layers),f'f1_fold_{fold_idx}'] = f1
                df_result.loc[str(layers),f'npv_fold_{fold_idx}'] = npv
     
        for metric in ['accuracy','precision','recall','f1','npv']:
             # Select only columns that start with 'accuracy_fold_'
            acc_cols = [col for col in df_result.columns if col.startswith(f'{metric}_fold_')]
            print(acc_cols)
            # Compute row-wise mean (skip NaN automatically)
            df_result[f'{metric}_mean'] = df_result[acc_cols].mean(axis=1)
            df_result[f'{metric}_std'] = df_result[acc_cols].std(axis=1)
        col_stat = [c for c in df_result.columns if c.endswith('mean') or c.endswith('std')]
        print(df_result[ col_stat])
        df_result.to_excel(os.path.join(root_directory, f'stratified_5_fold_train_{name}_{args.last_frame}.xlsx'))
        

if __name__ == "__main__":
    main()
