function xl_file = search_metadata_xl(searchDirectory)
  
    % Use dir to search for all Excel files starting with 'metadata_EndFrame'
    filePattern = fullfile(searchDirectory, 'metadata_EndFrame*.xlsx'); % Adjust the extension if needed
    files = dir(filePattern); % Get a list of matching files
    
    maxNumber = -Inf; % Start with a very low number
    selectedFile = ''; % Initialize the selected file name
    
    % Check if any files were found
    if isempty(files)
        disp('No matching Excel files found.');
    else
        % Loop through each found file
        for i = 1:length(files)
            fileName = files(i).name; % Get the file name
            
            % Extract the number at the end of the file name
            % Use regex to find the number
            numberStr = regexp(fileName, '(?<=metadata_EndFrame)(\d+)(?=\.xl)', 'match');
            
            % Check if a number was found and convert it to double
            if ~isempty(numberStr)
                currentNumber = str2double(numberStr{1});
                % Update maxNumber and selectedFile if currentNumber is greater
                if currentNumber > maxNumber
                    maxNumber = currentNumber;
                    selectedFile = fileName;
                end
            end
        end
        
        % Display the selected file with the maximum number
        if ~isempty(selectedFile)
            disp(['The file with the largest number is: ', selectedFile]);
        else
            disp('No valid numbers found in the file names.');
        end
    end
    xl_file = selectedFile;

end