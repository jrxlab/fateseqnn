function [status, cmdout] = launch_json2mat_from_matlab(cell_of_excels,saving_folder,list_of_features)
% Launch json2mat.py from matlab, UNRECOMMENDED
% example :
    % Define the path to your DATA folder
    % global_folderPath = '/home/mpere/Desktop/Marielle_OneDrive/03_Data/json2mat';
    % Create all the .mat with python
    % % Python cell ({elt1,elt2,elt3,...}) each value is the excel metadata
    % % file path ending by EndFrame...
    % cell_of_excels = {fullfile(global_folderPath,'20240710_LCMM_PANC01KC8_CT_petridish35/metadata_EndFrame241.xlsx')...
    %                   fullfile(global_folderPath,'20240710_LCMM_PANC01KC8_CT_petridish35/metadata_EndFrame241.xlsx')}
    % 
    % % 'Directory where to save all .mat'
    % saving_folder = '/home/mpere/Desktop/Marielle_OneDrive/03_Data/json2mat/mat_folder/';
    % % List of all the features we want to extract, respect the typology
    % list_of_features =  "['centroid']"; %'Edginess','avg(CFP⊖bckgnd÷YFP⊖bckgnd)',
    % launch_json2mat_from_matlab(cell_of_excels,saving_folder,list_of_features)
%%%
    % install json_any
    % Define the package name
    package_name = 'json_any';
    
    % Install the package using pip
    status = system(['pip install ' package_name]);
    
    % Check if the installation was successful
    if status == 0
        disp(['Successfully installed ' package_name]);
    else
        disp(['Failed to install ' package_name]);
    end
    
    % Name of the cell events file
    cell_events_from_file = 'cell_events.xlsx';
    python_py = '/home/mpere/Desktop/Marielle_OneDrive/07_Code/fateseq/post_processing/matlab_utilities/json2mat/json2mat.py'

    
    % Construct the command to call the Python script with the list argument
    command = sprintf("python %s --list_of_excels ",python_py)
    for c = 1:length(cell_of_excels)
        if c == 1
            command = sprintf(strcat(command,"'%s'"),cell_of_excels{c})
        else
            command = sprintf(strcat(command,",'%s'"),cell_of_excels{c})
        end
    end
    command = sprintf(strcat(command, " --saving_folder %s --list_of_features %s --cell_events_from_file %s"),...
        saving_folder, list_of_features,cell_events_from_file)
    
    
    [status, cmdout] = system(command)
    disp(cmdout)
end