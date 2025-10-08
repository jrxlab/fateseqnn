#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Oct  8 16:28:27 2025

@author: mpere
"""


import pandas as pd
import argparse
import configparser
import numpy as np

def parse_arguments():
    
    parser = argparse.ArgumentParser(description='Attribute death time from corrected pickle to uncorrected_pickle')
    parser.add_argument('path_to_corrected_pickle', help='Path to corrected pickle')
    parser.add_argument('path_to_uncorrected_pickle', help='Path to uncorrected pickle')

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_arguments()
    # read pickles
    path_to_corrected_pickle =  args.path_to_corrected_pickle
    path_to_uncorrected_pickle = args.path_to_uncorrected_pickle
    path_to_saving_new_pickle = path_to_uncorrected_pickle.split('.pkl')[0]+'_corrected.pkl'
    
    corrected_pkl = pd.read_pickle(path_to_corrected_pickle)
    uncorrected_pkl = pd.read_pickle(path_to_uncorrected_pickle)
    
    # # Check alignement
    # print(uncorrected_pkl['Death Time'])
    # print(corrected_pkl['Death Time'])
    if not np.array_equal(uncorrected_pkl['Original Cell ID'].values,
                      corrected_pkl['Original Cell ID'].values):
        raise ValueError(f"{path_to_uncorrected_pickle} and {path_to_corrected_pickle}  do not match!")
    
    # attribute death time
    uncorrected_pkl['Death Time'] = corrected_pkl['Death Time'] 
    
    # print(uncorrected_pkl['Death Time'])
    # print(corrected_pkl['Death Time'])
    # save corrected pickle
    uncorrected_pkl.to_pickle(path_to_saving_new_pickle)
    
    print(f"{path_to_saving_new_pickle} generated!")