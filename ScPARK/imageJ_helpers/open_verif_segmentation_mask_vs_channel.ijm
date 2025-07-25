// Variables
var position_number = "30";
var scene_number = "30"
var well = "A01";
var name_exp_given_by_scientist = "20250709_LCMM_PANC01_KC8_TRAIL";
var name_exp_file = "20250709_LCMM_PANC01_KC8_TRAIL";
var number_EndFrame = "400";
var raw_parent_folder = "/mnt/nas/01_Raw_data/2025/";
var analyzed_parent_folder =  "/mnt/nas/02_Analyzed_data/Image_analysis/2025/";
// Construct the position name
var name_position = name_exp_file + "_treat-01-Scene-" + scene_number + "-P" + position_number + "-" + well;
// Construct the raw data folder path
var raw_data_folder = raw_parent_folder + name_exp_given_by_scientist + "/";
// Correct the filename, replace '-' with '_'
var raw_data_filename = name_position + ".czi";
// Construct the TIFF filename path
var tiff_filename = analyzed_parent_folder + name_exp_file + "/" + name_position + "EndFrame" + number_EndFrame + "/tiff/sequence_annotations.tiff";
open(raw_data_folder+raw_data_filename)
selectWindow(raw_data_filename +" - C=0");
selectWindow(raw_data_filename +" - C=1");
setLocation(900,400);
selectWindow(raw_data_filename +" - C=2");
setLocation(1500,400);
open(tiff_filename);
selectWindow("sequence_annotations.tiff");
setLocation(300,400);
selectWindow(raw_data_filename +" - C=1");
selectWindow(raw_data_filename +" - C=0");
close();
selectWindow(raw_data_filename +" - C=2");
