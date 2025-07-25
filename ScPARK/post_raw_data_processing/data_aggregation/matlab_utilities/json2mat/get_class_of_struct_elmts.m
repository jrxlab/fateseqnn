function classTable = get_class_of_struct_elmts(myStruct)
    % Get the class (type in Python) of each variable to adapt the table

    
    % Initialize a cell array to hold the classes
    fieldClasses = cell(length(fieldnames(myStruct)), 2);
    
    % Get field names
    fields = fieldnames(myStruct);
    
    % Loop through each field and get the class
    for i = 1:length(fields)
        fieldClasses{i, 1} = fields{i};          % Field name
        fieldClasses{i, 2} = class(myStruct.(fields{i})); % Field class
    end
    
    % Convert to table for better visualization
    classTable = cell2table(fieldClasses, 'VariableNames', {'FieldName', 'FieldClass'});
    
   
end