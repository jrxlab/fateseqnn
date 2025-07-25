function key_without_unicode = remove_unicode(str)
    substringToRemove_list = {'u2296b','u00f7','u22','u229'};
    key_without_unicode = str;
        for s = 1:length(substringToRemove_list)
            substringToRemove = substringToRemove_list(s);
            key_without_unicode = strrep(key_without_unicode,...
                substringToRemove, '') ;
            key_without_unicode = strtrim(key_without_unicode);
        end
end