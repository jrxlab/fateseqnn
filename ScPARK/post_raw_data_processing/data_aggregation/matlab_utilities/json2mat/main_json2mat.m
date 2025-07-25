% main_json2mat
% Created on: 15-Oct-2024
% Author: Marielle Péré
%
% Description:
% Load all .mat created by json2mat & concatenate them into one unique structure
%
% Usage:
%   Modify saving_folder then F5.
%
% Notes:
%% Run json2mat.py first

% 'Directory where all .mat are saved
saving_folder = '/home/mpere/Desktop/Marielle_OneDrive/03_Data/json2mat/mat_folder/';

% Run json2mat.py, modify defaults arguments inside the function
% parse_arguments() if necessary

% % Load .mat & create a unique struct for all experiments
ALL_EXPS = load_all_mat_into_one_struct(saving_folder);
disp('Struct with all exp. data:')
disp(ALL_EXPS);

% save the struct into all_exp.mat inside the saving folder
name_saving_folder_all_exp = fullfile(saving_folder,'ALL_EXPS.mat');
save(name_saving_folder_all_exp, 'ALL_EXPS');

% Check success
clear()
saving_folder = '/home/mpere/Desktop/Marielle_OneDrive/03_Data/json2mat/mat_folder/';
name_saving_folder_all_exp = fullfile(saving_folder,'ALL_EXPS.mat');
load(name_saving_folder_all_exp)
