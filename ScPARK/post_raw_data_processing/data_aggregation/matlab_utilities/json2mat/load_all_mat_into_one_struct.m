function all_exp_struc_2 = load_all_mat_into_one_struct(saving_folder)
    all_exp_struc = struct();
    all_exp_struc_2 = struct();

    % Read all experimentals folders
    % Get the contents of the directory
    folderContents = dir(saving_folder);
    
    % Filter out only the folders (excluding '.' and '..')
    subfolders = folderContents([folderContents.isdir]);  % Get only directories
    subfolders = subfolders(~ismember({subfolders.name}, {'.', '..'}));  % Exclude '.' and '..'
    
    % Display the folder names
    for i = 1:length(subfolders)
        disp(subfolders(i).name);
        
        exp_folder = fullfile(saving_folder,subfolders(i).name);
    
        % Get all positions folder of the directory
        exp_folderContents = dir(exp_folder );
        % Filter out only the folders (excluding '.' and '..')
        position_subfolders = exp_folderContents([exp_folderContents.isdir]);  % Get only directories
        position_subfolders = position_subfolders(~ismember({position_subfolders.name}, {'.', '..'})); 
        
        % Init final struc per experiment with all features
        struct_all_feat = struct();

        % Initialize table
        % Search for .xlsx files in the specified folder
        xl_metadata_file = dir(fullfile(exp_folder, '*.xlsx'));
        
        % Check if any .xlsx files exist
        if ~isempty(xl_metadata_file)
            % Get the full path of the first .xlsx file found
            filePath_xl = fullfile(exp_folder, xl_metadata_file(1).name);
            fprintf('Found .xlsx file: %s\n', filePath_xl);
        else
            filePath_xl = '';
            disp('No .xlsx file found in the folder.');
        end
        table_all_feat = readtable(filePath_xl);
        for pos_ind= 1:length(position_subfolders)
            % Create pathway to position folder
            position_folder = fullfile(exp_folder,position_subfolders(pos_ind).name);
    
            % Get the names of all feat
            list_feat = dir(position_folder );
            list_feat = list_feat(~ismember({list_feat.name}, {'.', '..'}));
            % for each feat, open the .mat and concatenate the struct for all
            % positions
            for feat_ind = 1: length(list_feat)
                feat_path = fullfile(position_folder,list_feat(feat_ind).name);
                feat_mat = load(feat_path);
                feat_name = list_feat(feat_ind)
                % disp(feat_mat)
                % disp(class(feat_mat))
                % Step 2: Extract columns starting with 'Frame'
                % Get all field names from the structure
                allFieldNames = fieldnames(feat_mat);
                
                % Filter field names that start with 'frame'
                framesFields = allFieldNames(startsWith(allFieldNames, 'Frame'));
                % Initialize an empty array to hold the concatenated data
                frameArray = [];
                % disp(framesFields);
                % Loop over the filtered fields and concatenate them into the array
                for frame = 1:length(framesFields)
                    % % Extract the data for each 'Frames' field and concatenate horizontally
                    % disp(framesFields{frame})
                    % disp(feat_mat.(framesFields{frame}))
                    % disp(class(feat_mat.(framesFields{frame})))
                    frameArray = [frameArray;feat_mat.(framesFields{frame})];
                    % disp(size(frameArray'))
                    % disp(size(frameArray))
                end
                % disp(frameArray)
                % cols_to_keep = startsWith(feat_mat.Properties.VariableNames, 'Frame');
                % T_frame_columns = table2array(feat_mat(:, cols_to_keep));
                % disp(class(table_all_feat))
                % disp(feat_name)
                fn =  erase(feat_name.name, '.mat');
                table_all_feat.(fn){pos_ind} =  frameArray'
            end
        end


        disp(class(table_all_feat))
        
        % % Concat all position struct together for each feature
        % for pos_ind= 1:length(position_subfolders)
        %     % Create pathway to position folder
        %     position_folder = fullfile(exp_folder,position_subfolders(pos_ind).name);
        % 
        %     % Get the names of all feat
        %     list_feat = dir(position_folder );
        %     list_feat = list_feat(~ismember({list_feat.name}, {'.', '..'}));
        %     % for each feat, open the .mat and concatenate the struct for all
        %     % positions
        %     for feat_ind = 1: length(list_feat)
        %         feat_path = fullfile(position_folder,list_feat(feat_ind).name);
        %         feat_mat = load(feat_path);
        %         % remove .mat and weird symbol and replace it by corresponding unicode"
        %         feat_name = transformToUnicode(list_feat(feat_ind).name);
        %         feat_name =  strrep(feat_name, '.mat', '');
        %         feat_name = strrep(feat_name,' ','_');
        %         if pos_ind == 1
        %            struct_all_feat.( feat_name)  = feat_mat;
        %         else
        %            struct_all_feat.( feat_name)  = [struct_all_feat.( feat_name), feat_mat];
        % 
        %         end
        %     end
        % 
        % 
        % end
        % % turn all feat into table or cells
        % name_all_feat =  fieldnames(struct_all_feat);
        % for feat_ind = 1: length(name_all_feat)
        %     % Get feature name
        %     feat_name =  name_all_feat{feat_ind};
        % 
        %     % Get correspongin data struct
        %     feat_data = struct_all_feat.(feat_name);
        % 
        %     % Get all variables names (correspond to columns in the pkl)
        %     names_col = fieldnames(feat_data);
        %     nb_col = length(names_col);
        % 
        %     % Get how many positions were used in this experiment
        %     [~,nb_positions] = size(feat_data);
        % 
        %     % For each position, retrieve number of cells and turn the struct
        %     % into table than concatenate all position tables into one table
        %     % per feat
        %     for pos = 1:nb_positions
        %         pos_data = feat_data(pos);
        %         [~,nb_cells] = size(pos_data .Folder);
        %         % Init table
        %         variables_class = get_class_of_struct_elmts(pos_data);
        %         variables_class_cell =  variables_class.FieldClass;
        %         table_pos =  table('Size', [nb_cells, nb_col],...
        %             'VariableTypes', variables_class_cell' ,...
        %             'VariableNames', names_col);
        %         for col= 1: nb_col
        %             col_name = names_col{col};
        %             for row = 1:nb_cells
        %                 table_pos.(col_name)(row) = pos_data.(col_name)(row);
        %             end
        %         end
        %         if pos ==1
        %            table_data = table_pos ;
        %         else
        %            table_data = vertcat(table_data,table_pos);
        %         end
        %     end
        %     struct_all_feat.(feat_name) = table_data ;
        % 
        % 
        % 
        % 
        % 
        % 
        % end
        % % save concatenate struct
        % all_exp_struc.(strcat('Exp_',subfolders(i).name)) =  struct_all_feat;
        disp(table_all_feat)
        all_exp_struc_2.(strcat('Exp_',subfolders(i).name)) =  table_all_feat
        
    end
end