# JSON2MAT

json2mat consists into two executable files to be run one after this other


1 - [json2mat.py](json2mat.py) that reads the .xlsx given by *list_of_excels* 
(one .xlsx per experiment),
load all the corresponding jsons, create the *saving_folder*. The saving_folder
 will be organized as Analyzed_Data: One folder per experiment (same name than 
 Analyzed_Data), each containing a folder per Position (same name again).
Inside each Position folder, you can find a .mat per feature. 

By default, the
 following features are saved ("CFP⊖bckgnd", "avg(CFP⊖bckgnd÷YFP⊖bckgnd)", 
 "Edginess", "POL", "POL entropy", "YFP⊖bckgnd", "area",
"area_convex", "axis_major_length", "axis_minor_length", "feret_diameter_max", 
"inertia_tensor","perimeter_crofton").


 Modify *list_of_features*  in parse_arguments() to shorten the list.

2 - [main_json2mat.m](main_json2mat.m) that will automatically open the 
*saving_folder*, read all the folders inside (their name will be the fieldname 
in the final struct), concatenate all the .mat to create a unique struct and
save it in *ALL_EXPS.mat* inside *saving_folder*. The final struct is organized as follow:
experience_name>feature> table of data (similar to the FRET .pkl but for each feature). 

If you change the *saving_folder* in one of the two codes, don't forget to modify it also in the other.

To run **json2mat.py**, open Pycharm or Spyder then F5 except if you prefer using line calling with the parser.

To run **main_json2mat.mat** open Matlab then F5.