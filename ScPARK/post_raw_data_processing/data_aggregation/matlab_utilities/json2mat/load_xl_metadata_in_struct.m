function [struct_result, result_table] = load_xl_metadata_in_struct(metadata_path)
    % Search for the Excel file named 'metadata_EndFrame.xlsx'
    
    filePath = fullfile(metadata_path);
    
    % Check if the file exists
    if isfile(filePath)
        % Open and read the Excel file
        [~, sheets] = xlsfinfo(filePath); % Get sheet names
        struct_result = struct(); % Initialize an empty struct
        
        % Loop through each sheet and read its contents
        for i = 1:length(sheets)
            sheetName = sheets{i}; % Get the current sheet name
            result_table = readtable(filePath, 'Sheet', sheetName,...
                'ReadRowNames', false); % Store data in struct
        end
        
        disp('File loaded successfully:');
        struct_result = table2struct(result_table)
    else
        disp('File not found:');
        disp(filePath);
        struc_result = nan;
        result_table = nan;
    end
    
end