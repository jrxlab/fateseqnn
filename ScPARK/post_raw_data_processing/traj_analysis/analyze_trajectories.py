__version__ = '1.0.2'
import pandas as pd
import numpy as np
from scipy.ndimage import uniform_filter1d as filt
from scipy.signal import  filtfilt
from scipy.signal import savgol_filter
import copy
import matplotlib.pyplot as plt
from lmfit import Model
from lmfit import Parameters
import configparser
import seaborn as sns
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed


def _process_traj_all_wells(df_all_exp, palette_phenotype, palette_fate, indice_phenotyping, indice_fate,
                           time_step, print_track_lost, processing_traj_arguments_for_slope,
                           processing_traj_arguments_for_C8_model, processing_traj_arguments_for_plotting_traj,
                           dict_initial_guess_jr_mod, dict_param_jr_mod_calibration, progress_callback, cutoff):
    """
        Process time trajectories for all wells, including phenotype and fate analysis,
        slope computation, and C8 model fitting.

          Parameters:
        - df_all_exp (pd.DataFrame): DataFrame containing all experimental data.
        - palette_phenotype (dict): Color palette for phenotypes.
        - palette_fate (dict): Color palette for fates.
        - indice_phenotyping (int): Index for phenotyping.
        - time_step (float): Time step for the data.
        - print_track_lost (bool): Flag to print information about lost tracks.
        - processing_traj_arguments_for_slope (dict): Arguments for slope processing.
        - processing_traj_arguments_for_C8_model (dict): Arguments for C8 model processing.
        - processing_traj_arguments_for_plotting_traj (dict): Arguments for plotting trajectories.
        - dict_initial_guess_jr_mod (dict): Initial guesses for JR model parameters.
        - dict_param_jr_mod_calibration (dict): Calibration parameters for JR model.

        Returns:
        - df (pd.DataFrame): DataFrame with processed time trajectories for plotting
        - fig_arguments (dict): Arguments for figures (e.g. x-axis time trajectories)
        """
    df = _extract_phenotype_and_colors(df=df_all_exp, time_step=time_step, indice_phenotyping=indice_phenotyping,
                                       indice_fate=indice_fate, palette_phenotype=palette_phenotype,
                                       palette_fate=palette_fate, print_track_lost=print_track_lost)
    if progress_callback:
        progress_callback(20, 'Processing trajectories for C8 model fitting')
    print('Processing trajectories for C8 model fitting')
    # Process trajectories for each cell for C8 model fitting
    df = _process_traj(df, name_processing_for_df='C8_model', **processing_traj_arguments_for_C8_model)
    if progress_callback:
        progress_callback(30, 'Processing trajectories for slope')
    print('Processing trajectories for slope')
    # Process trajectories for slope computation
    df = _process_traj(df, name_processing_for_df='slope', **processing_traj_arguments_for_slope)
    if progress_callback:
        progress_callback(40, 'Processing trajectories for plotting')
    print('Processing trajectories for plotting')
    # Process trajectories for plotting
    df = _process_traj(df, name_processing_for_df='plot_traj', **processing_traj_arguments_for_plotting_traj)
    # Retrieve arguments for figure creation
    fig_arguments = _get_fig_arguments(df.columns, time_step, print_track_lost, indice_phenotyping, indice_fate, cutoff)

    # Define column names for C8 model and slope data
    # print('\n\ncut off', cutoff,'\n\n')
    name_frames_col_C8_model = ['C8_model_' + str(col) for col in df.columns if not isinstance(col, str)][:cutoff]
    name_frames_col_slope = ['slope_' + str(col) for col in df.columns if not isinstance(col, str)][:cutoff]


    if progress_callback:
        progress_callback(50, 'Extracting mechanistic features')
    print('Extracting mechanistic features')
    # Extract mechanistic features from the C8 model and slope data
    # print(name_frames_col_C8_model)
    df = _extract_mechanistic_features(df, progress_callback, name_frames_col_C8_model, name_frames_col_slope,
                                      time_vector_phenotype=fig_arguments["time_vector_phenotype"][:cutoff],
                                      dict_initial_guess_jr_mod=dict_initial_guess_jr_mod,
                                      dict_param_jr_mod_calibration=dict_param_jr_mod_calibration)

    return df, fig_arguments

def _process_single_row(ind_row, df, name_frames_col_C8_model, name_frames_col_slope,
                        time_vector_phenotype, dict_initial_guess_jr_mod, dict_param_jr_mod_calibration):
    row_result = [np.nan] * 9
    deriv_result = [np.nan] * len(name_frames_col_slope)
    if df['fate'].iloc[ind_row] != 'Discarded':

        tt = df[name_frames_col_C8_model].iloc[ind_row].to_numpy()
        # print('_process_single_row',ind_row, len(name_frames_col_C8_model),len(time_vector_phenotype), len(tt))
        # print(df.loc[ind_row,:])
        k, t0, successfully_optimized, goodness_of_fit_aic, goodness_of_fit_bic, goodness_of_fit_r2 = _fit_C8_phenomenological_model_one_cell(
            tt, time_vector_phenotype, dict_initial_guess_jr_mod, dict_param_jr_mod_calibration)

        tt_slope = df[name_frames_col_slope].iloc[ind_row]
        derivative = np.gradient(tt_slope)
        slope_max = np.nanmax(derivative)
        # Get the last 4 elements
        last_four_elements = derivative[-4:]

        if np.all(np.isnan(last_four_elements)):
            slope_mean_four_last_frames = np.nan
            # print('k',tt,'slope',tt_slope,'name k',name_frames_col_slope)
            # print('name_frames_col_C8_model',name_frames_col_C8_model,tt)
        else:
            slope_mean_four_last_frames = np.nanmean(last_four_elements)

        time_max_C8_activity = np.nanargmax(derivative)

        row_result = [k, t0, successfully_optimized, goodness_of_fit_aic, goodness_of_fit_bic,
                      goodness_of_fit_r2, slope_max, slope_mean_four_last_frames, time_max_C8_activity]
        deriv_result = derivative

    return ind_row, row_result, deriv_result

def _extract_mechanistic_features_chunk(df_chunk, name_frames_col_C8_model, name_frames_col_slope,
                                        time_vector_phenotype, dict_initial_guess_jr_mod,
                                        dict_param_jr_mod_calibration):
    """
    Process a chunk of the DataFrame.
    """
    # print(name_frames_col_C8_model,'_extract_mechanistic_features_chunk')
    # print(df_chunk[name_frames_col_C8_model])
    n_deriv_cols = len(name_frames_col_slope)
    df_mechanistic_features = pd.DataFrame(
        np.nan * np.ones((df_chunk.shape[0], 9 + n_deriv_cols)),
        index=df_chunk.index,
        columns=['k', 't0', 'successfully_optimized', 'goodness_of_fit_aic', 'goodness_of_fit_bic',
                 'goodness_of_fit_r2', 'slope_max', 'slope_mean_four_last_frames', 'time_max_C8_activity'] +
                ['deriv_' + col for col in name_frames_col_slope]
    )
    # To comment when debug is over
    # for i in range(len(df_chunk)):
    #     _process_single_row( i, df_chunk, name_frames_col_C8_model, name_frames_col_slope,
    #                                time_vector_phenotype, dict_initial_guess_jr_mod, dict_param_jr_mod_calibration)
    # print(df_chunk.index.duplicated().any())
    with ProcessPoolExecutor() as executor:
        futures = {executor.submit(_process_single_row, i, df_chunk, name_frames_col_C8_model, name_frames_col_slope,
                                   time_vector_phenotype, dict_initial_guess_jr_mod, dict_param_jr_mod_calibration): i
                   for i in range(len(df_chunk))}

        for future in as_completed(futures):
            ind_row, row_result, deriv_result = future.result()
            df_mechanistic_features.iloc[ind_row, :9] = row_result
            df_mechanistic_features.iloc[ind_row, 9:] = deriv_result

    return pd.concat((df_chunk, df_mechanistic_features), axis=1)

# Function to split DataFrame into chunks manually
def split_dataframe(df, chunk_size):
    num_chunks = (len(df) + chunk_size - 1) // chunk_size
    for i in range(num_chunks):
        yield df[i*chunk_size:(i+1)*chunk_size]

def _extract_mechanistic_features(df, progress_callback, name_frames_col_C8_model, name_frames_col_slope,
                                  time_vector_phenotype, dict_initial_guess_jr_mod,
                                  dict_param_jr_mod_calibration, chunk_size=1000):
    """
    Process the DataFrame in chunks.
    """
    num_chunks = (len(df) + chunk_size - 1) // chunk_size  # Calculate number of chunks
    result_chunks = []

    for i, df_chunk in enumerate(split_dataframe(df, chunk_size)):
        print(f"Processing chunk {i + 1}/{num_chunks}")

        # Reindex each chunk with integer indices starting from 0
        df_chunk = df_chunk.reset_index(drop=True)
        # print(name_frames_col_C8_model,'_extract_mechanistic_features_chunk')
        chunk_result = _extract_mechanistic_features_chunk(df_chunk, name_frames_col_C8_model,
                                                           name_frames_col_slope, time_vector_phenotype,
                                                           dict_initial_guess_jr_mod, dict_param_jr_mod_calibration)
        result_chunks.append(chunk_result)

    # Combine all processed chunks back into a single DataFrame
    return pd.concat(result_chunks, axis=0)


def _process_single_traj(ind_row, df, extract_frame_cols, name_processing_for_df,
                         indice_last_frame_to_use_to_compute_min, subtract_mean_CTRL_tt,
                         rescale_by_min, preprocessing_method, preprocessing_method_arguments):
    row_result = [np.nan] * len(extract_frame_cols)
    df_modified = df.copy()

    if df_modified['fate'].iloc[ind_row] != 'Discarded':
        current_traj = df_modified[extract_frame_cols].iloc[ind_row].copy()
        death_time = df_modified['death_time_indice'].iloc[ind_row]
        if death_time is not None and not np.isnan(death_time):
            current_traj[int(death_time):] = np.nan

        if subtract_mean_CTRL_tt:
            CTRL_well = df['Control Well'].iloc[ind_row]
            if CTRL_well in df['Well'].values:
                df_CTRL_well_traj = df[(df['Well'] == CTRL_well) & (df['fate'] != 'Discarded')][extract_frame_cols]
                df_CTRL_well_traj = df_CTRL_well_traj.dropna()
                if not df_CTRL_well_traj.empty:
                    mean_CTRL_traj = np.mean(df_CTRL_well_traj.to_numpy(), axis=0, dtype='float32')
                    current_traj -= mean_CTRL_traj

        if preprocessing_method is not None and preprocessing_method != 'None':
            if preprocessing_method == 'filter':
                current_traj = _filter_tt(current_traj, **preprocessing_method_arguments)
            elif preprocessing_method == 'msb_filter':
                current_traj = _zero_phase_digital_filter_tt(current_traj, **preprocessing_method_arguments)
            else:
                current_traj = _smooth_tt(current_traj, **preprocessing_method_arguments)

        if rescale_by_min:
            current_traj -= np.nanmin(current_traj[:indice_last_frame_to_use_to_compute_min])

        row_result = current_traj

    return ind_row, row_result


def _process_traj_chunk(df_chunk, name_processing_for_df, indice_last_frame, preprocessing_method,
                        preprocessing_method_arguments, indice_last_frame_to_use_to_compute_min,
                        subtract_mean_CTRL_tt=True, rescale_by_min=True):
    """
    Process a chunk of the DataFrame.
    """
    extract_frame_cols = [col for col in df_chunk.columns if not isinstance(col, str)][:indice_last_frame]

    df_processed_traj = pd.DataFrame(
        np.nan * np.ones((df_chunk.shape[0], len(extract_frame_cols))),
        index=df_chunk.index,
        columns=[name_processing_for_df + '_' + str(col) for col in extract_frame_cols])

    with ProcessPoolExecutor() as executor:
        futures = {executor.submit(_process_single_traj, i, df_chunk, extract_frame_cols, name_processing_for_df,
                                   indice_last_frame_to_use_to_compute_min, subtract_mean_CTRL_tt,
                                   rescale_by_min, preprocessing_method, preprocessing_method_arguments): i for i in
                   range(len(df_chunk))}

        for future in as_completed(futures):
            ind_row, row_result = future.result()
            df_processed_traj.iloc[ind_row, :len(row_result)] = row_result

    return pd.concat((df_chunk, df_processed_traj), axis=1)


def _process_traj(df, name_processing_for_df, indice_last_frame, preprocessing_method,
                  preprocessing_method_arguments, indice_last_frame_to_use_to_compute_min,
                  subtract_mean_CTRL_tt=True, rescale_by_min=True, chunk_size=1000):
    """
        Process time trajectories in the DataFrame. Process in chunks to optimize parallel processing

        Parameters:
        - df (pd.DataFrame): DataFrame containing the data.
        - name_processing_for_df (str): Prefix for naming processed trajectory columns.
        - indice_last_frame (int): Index of the last frame to use for processing
        - preprocessing_method (str): Method for preprocessing ('filter' or 'smooth').
         - preprocessing_method_arguments (dict): Arguments for the preprocessing method.
        - indice_last_frame_to_use_to_compute_min (int): Index of the last frame to use for computing min for normalization.
        - subtract_mean_CTRL_tt (bool): Flag to indicate if the mean CTRL time trajectory should be subtracted.
        - rescale_by_min (bool): Flag to indicate if the trajectory should be rescaled by its minimum.

        Returns:
        - pd.DataFrame: Modified DataFrame with processed trajectories.
        """
    num_chunks = (len(df) + chunk_size - 1) // chunk_size  # Calculate number of chunks
    result_chunks = []

    for i, df_chunk in enumerate(split_dataframe(df, chunk_size)):
        print(f"Processing chunk {i + 1}/{num_chunks}")

        # Reindex each chunk with integer indices starting from 0
        df_chunk = df_chunk.reset_index(drop=True)

        chunk_result = _process_traj_chunk(df_chunk, name_processing_for_df, indice_last_frame,
                                           preprocessing_method, preprocessing_method_arguments,
                                           indice_last_frame_to_use_to_compute_min, subtract_mean_CTRL_tt,
                                           rescale_by_min)
        result_chunks.append(chunk_result)

    # Combine all processed chunks back into a single DataFrame
    return pd.concat(result_chunks, axis=0)


def _extract_phenotype_and_colors(df, time_step, indice_phenotyping, indice_fate, palette_phenotype, palette_fate, print_track_lost):
    """
    Extracts and assigns phenotype and fate information to cells, along with their respective colors.

    Parameters:
    - df (pd.DataFrame): DataFrame containing cell data.
    - indice_phenotyping (int): Index used for phenotyping.
    - indice_fate (int): Index used for fate.
    - palette_phenotype (dict): Color palette for phenotype classification.
    - palette_fate (dict): Color palette for fate classification.
    - print_track_lost (bool): Flag to indicate whether to print lost tracks.

    Returns:
    - pd.DataFrame: DataFrame with phenotype and fate information and colors added.
    """
    # Initialize lists to store fate, phenotype, death time, and color information
    fate_list, phenotype_list, death_time_list, death_time_indice_list, phenotype_color_list, fate_color_list = [], [], [], [], [], []

    # Iterate over each row in the DataFrame
    for ind_row in range(df.shape[0]):
        # Determine cell fate and phenotype based on specific criteria
        if np.isnan(df['Death Time'].iloc[ind_row]):
            # Assign 'Discarded' fate and phenotype for NaN initial values
            fate, phenotype = 'Discarded', 'Discarded'
            death_time, death_time_indice = np.nan, None
        elif np.isinf(df['Death Time'].iloc[ind_row]):
            # Determine fate and phenotype for surviving cells
            fate = 'Surviving'
            phenotype = 'Tolerant'
            death_time, death_time_indice = np.nan, None
        else:
            # Assign fate based on 'Death Time' values

            if df['Death Time'].iloc[ind_row] > 0:
                death_time = df['Death Time'].iloc[ind_row] * time_step  # Scale death time to minutes
                death_time_indice = df['Death Time'].iloc[ind_row]
                # Assign phenotype based on 'Death Time' relative to phenotyping index
                fate = 'Dead' if death_time_indice <= indice_fate else 'Surviving'
                # Assign phenotype based on 'Death Time' relative to phenotyping index
                # print(death_time_indice)#, df.iloc[ind_row,:]
                phenotype = 'Sensitive' if death_time_indice <= indice_phenotyping else 'Tolerant'
            elif df['Death Time'].iloc[ind_row] < 0:
                # Regardless of "print track lost", if cell has survived beyond time of phenotyping it's resistant
                if np.isnan(df[indice_phenotyping].iloc[ind_row]):
                    if print_track_lost:
                        phenotype = 'Sensitive'
                    else:
                        phenotype = 'Discarded'
                else:
                    phenotype = 'Tolerant'
                # Handle lost tracks based on 'print_track_lost' flag
                if print_track_lost:
                    fate = 'Lost' # or discarded
                else:
                    fate = 'Discarded'
                death_time, death_time_indice = np.nan, -df['Death Time'].iloc[ind_row] if print_track_lost else None
            else: # Death Time == 0. This shouldn't happen, might indicate old files
                raise ValueError("Death Time is 0, which is no longer defined.")

        # Fetch colors from the palettes
        fate_color = palette_fate[fate]
        phenotype_color = palette_phenotype[phenotype]

        # Append the determined values to their respective lists
        fate_list.append(fate)
        phenotype_list.append(phenotype)
        death_time_list.append(death_time)
        death_time_indice_list.append(death_time_indice)
        phenotype_color_list.append(phenotype_color)
        fate_color_list.append(fate_color)

    # Insert the collected information into the DataFrame
    df.insert(0, 'fate_color', fate_color_list)
    df.insert(0, 'phenotype_color', phenotype_color_list)
    df.insert(0, 'death_time_in_min', death_time_list)
    df.insert(0, 'death_time_indice', death_time_indice_list)
    df.insert(0, 'fate', fate_list)
    df.insert(0, 'phenotype', phenotype_list)

    return df


def _smooth_tt(tt, nb_repeat=2, size=13, mode='nearest'):
    """
    Smooths a time trajectory using a uniform filter.

    Parameters:
    - tt (array-like): Time trajectory to be smoothed.
    - nb_repeat (int): Number of times the smoothing operation is repeated.
    - size (int): The size of the filter window.
    - mode (str): The mode of the filter.

    Returns:
    - array-like: Smoothed time trajectory.
    """
    traj_smoothed = tt.copy()
    traj_smoothed_with_nan = tt.copy()

    # Remove NaN values for smoothing
    traj_smoothed = traj_smoothed[~np.isnan(traj_smoothed)]

    # Apply the smoothing filter repeatedly
    # print('nb_reapt',nb_repeat)
    for _ in range(nb_repeat):
        traj_smoothed = filt(traj_smoothed, size=size, mode=mode)

    # Replace the smoothed values back, keeping NaN positions
    traj_smoothed_with_nan[:len(traj_smoothed)] = traj_smoothed

    return traj_smoothed_with_nan

def _filter_tt(traj_for_filtration, window_length=7, polyorder=3):
    """
    Filters a time trajectory using a Savitzky-Golay filter.

    Parameters:
    - traj_for_filtration (array-like): Time trajectory to be filtered.
    - window_length (int): Length of the filter window (must be odd).
    - polyorder (int): Polynomial order to be used in filtering.

    Returns:
    - array-like: Filtered time trajectory.
    """
    # Remove NaN values for filtration
    traj_for_filtration = traj_for_filtration[~np.isnan(traj_for_filtration)]

    # Apply Savitzky-Golay filter if the trajectory length is sufficient
    if len(traj_for_filtration) != 0:
        try:
            traj_for_filtration = savgol_filter(traj_for_filtration, window_length=window_length, polyorder=polyorder)
        except ValueError:
            # Reduce window size and try again if ValueError is raised
            window_length = max(3, window_length - 2)  # Ensure window_length is at least 3
            try:
                traj_for_filtration = savgol_filter(traj_for_filtration, window_length=window_length, polyorder=polyorder)
            except ValueError:
                # If still not possible to filter, pass
                pass

    return traj_for_filtration

def _zero_phase_digital_filter_tt(traj_for_filtration, window_length=7,
                                  nb_repeat = 2, size = 13, mode = 'nearest' ):
    """
    Filters a time trajectory using a Savitzky-Golay filter.

    Parameters:
    - traj_for_filtration (array-like): Time trajectory to be filtered.
    - window_length (int): Length of the filter window (must be odd).
    - polyorder (int): Polynomial order to be used in filtering.

    Returns:
    - array-like: Filtered time trajectory.
    """
    # Remove NaN values for filtration
    traj_for_filtration = traj_for_filtration[~np.isnan(traj_for_filtration)]

    # Apply Savitzky-Golay filter if the trajectory length is sufficient
    if len(traj_for_filtration) != 0:
        try:

            b = np.ones(window_length)/window_length
            a =  1
            traj_for_filtration = filtfilt(b,a,traj_for_filtration)
        except ValueError as va:
            # Reduce window size and try again if ValueError is raised
            window_length = max(3, window_length - 2)  # Ensure window_length is at least 3
            try:
                b, a = np.ones(window_length)/window_length,1
                traj_for_filtration = filtfilt(b,a,traj_for_filtration)
            except ValueError as ve:
                traj_for_filtration = _smooth_tt(traj_for_filtration, nb_repeat,size, mode)
                # If still not possible to filter, pass
                pass

    return traj_for_filtration


def _fit_C8_phenomenological_model_one_cell(tt, time_vector_phenotype,
                                            dict_initial_guess_jr_mod,
                                            dict_param_jr_mod_calibration):
    """
    Fits the C8 phenomenological model to a cell's trajectory.

    Parameters:
    - tt (array-like): Time trajectory of a cell.
    - time_vector_phenotype (array-like): Time vector corresponding to the phenotype.
    - dict_initial_guess_jr_mod (dict): Initial guess parameters for JR model fitting.
    - dict_param_jr_mod_calibration (dict): Calibration parameters for JR model fitting.

    Returns:
    - k (float): Fitted parameter k of the C8 model.
    - t0 (float): Fitted parameter t0 of the C8 model.
    - successfully_optimized (bool): Indicates if the fit was successful.
    - goodness_of_fit_aic (float): Akaike Information Criterion for the fit.
    - goodness_of_fit_bic (float): Bayesian Information Criterion for the fit.
    - goodness_of_fit_r2 (float): Coefficient of determination (R-squared) for the fit.
    """
    # Define the C8 model function
    model_func = Model(_C8Phen_MSB)

    # Create parameters with initial guesses
    params = model_func.make_params(**dict_initial_guess_jr_mod)



    # Fit the model to the data
    # print(tt.shape,dict_param_jr_mod_calibration, params,time_vector_phenotype)
    # print(len(tt), len(time_vector_phenotype))
    result = model_func.fit(data=tt, params=params, time=time_vector_phenotype,
                            **dict_param_jr_mod_calibration)

    # Extract the fitted parameters and goodness of fit metrics
    k, t0 = result.values.values()
    successfully_optimized = result.success

    goodness_of_fit_r2 = result.rsquared
    goodness_of_fit_aic = result.aic
    goodness_of_fit_bic = result.bic
    # print(k,successfully_optimized,goodness_of_fit_r2,tt)

    old_k, old_t0, old_r2 = k, t0, goodness_of_fit_r2

    bad_pred = False
    result_short_term_r2 = np.nan
    if goodness_of_fit_r2 < 0.9 :

        result_short_term = model_func.fit(data=tt[:40], params=params,
                                time=time_vector_phenotype[:40],
                                **dict_param_jr_mod_calibration)

        # print('short',result_short_term.rsquared)
        result_short_term_r2 = result_short_term.rsquared
        if result_short_term.rsquared<0.95 :

            dict_param_jr_mod_calibration_copy = copy.deepcopy(dict_param_jr_mod_calibration)
            # print('Bad fit, apply weights')
            bad_pred = True
            weights = [10]*5 + [100] * 20 + [10]* 20 + [1] * len(tt)
            dict_param_jr_mod_calibration_copy['weights'] = np.array(weights[:len(time_vector_phenotype)])


            try:
                params = Parameters()
                # add with tuples: (NAME VALUE VARY MIN  MAX  EXPR  BRUTE_STEP)

                params.add_many(('k', dict_initial_guess_jr_mod['k'], True, None, None, "abs(k)>1e-7", None),

                                ('t0',dict_initial_guess_jr_mod['t0'], True, None, None, None, None))
                # print(tt)
                # Fit the model to the data
                result = model_func.fit(data=tt, params=params, time=time_vector_phenotype,

                                        **dict_param_jr_mod_calibration_copy)

                # Extract the fitted parameters and goodness of fit metrics
                # print(result.values.values())
                k, t0, k_abs = result.values.values()
                # print(k,t0,k_abs)
            except RecursionError:
                params = Parameters()
                # add with tuples: (NAME VALUE VARY MIN  MAX  EXPR  BRUTE_STEP)

                params.add_many(('k', dict_initial_guess_jr_mod['k'], True, None, None, None, None),

                                ('t0',dict_initial_guess_jr_mod['t0'], True, None, None, None, None))
                # print(tt)
                # Fit the model to the data
                result = model_func.fit(data=tt, params=params, time=time_vector_phenotype,

                                        **dict_param_jr_mod_calibration_copy)

                # Extract the fitted parameters and goodness of fit metrics
                # print(result.values.values())
                k, t0 = result.values.values()
                # k = np.nan
                #print(k,t0)


            goodness_of_fit_r2 = result.rsquared
            # print(old_r2,result_short_term.rsquared,goodness_of_fit_r2 )
            # print(successfully_optimized,goodness_of_fit_r2)
            goodness_of_fit_aic = result.aic
            goodness_of_fit_bic = result.bic
            successfully_optimized = result.success
    elif not successfully_optimized:
        dict_param_jr_mod_calibration_copy = copy.deepcopy(dict_param_jr_mod_calibration)
        # print('Bad fit, apply weights')
        bad_pred = True
        weights = [10]*5 + [100] * 20 + [10]* 20 + [1] * len(tt)
        dict_param_jr_mod_calibration_copy['weights'] = np.array(weights[:len(time_vector_phenotype)])

        # Fit the model to the data
        result = model_func.fit(data=tt, params=params, time=time_vector_phenotype,
                                **dict_param_jr_mod_calibration_copy)

        # Extract the fitted parameters and goodness of fit metrics
        k, t0 = result.values.values()

        goodness_of_fit_r2 = result.rsquared
        # print(old_r2,result_short_term.rsquared,goodness_of_fit_r2 )
        # print(successfully_optimized,goodness_of_fit_r2)
        goodness_of_fit_aic = result.aic
        goodness_of_fit_bic = result.bic
        successfully_optimized = result.success
    # plt.figure()
    # plt.plot(time_vector_phenotype,tt,'k')
    # plt.plot(time_vector_phenotype,_C8Phen_MSB(time_vector_phenotype, k, t0),'m')
    # plt.title("Bad_prep_1st_time " + str(bad_pred) + 'r2 '+str(goodness_of_fit_r2))
    # plt.show()
    # plt.close()


    return k, t0, successfully_optimized, goodness_of_fit_aic, goodness_of_fit_bic, goodness_of_fit_r2


def _get_fig_arguments(df_columns, time_step, print_track_lost, indice_phenotyping, indice_fate, cutoff):
    """
    Generates arguments for figure creation based on data columns and time vectors.

    Parameters:
    - df_columns (list): List of columns in the DataFrame.
    - time_step (float): Time step between measurements.
    - indice_phenotyping (int): Index used for phenotyping.
    - indice_fate (int): Index used for fate.
    - palette_fate (dict): Color palette for cell fates.
    - palette_phenotype (dict): Color palette for cell phenotypes.

    Returns:
    - fig_arguments (dict): Dictionary containing arguments for figure generation.
    """
    # Create time vectors for fate and phenotype
    time_vector_fate = time_step * np.array([col for col in df_columns if not isinstance(col, str)][:indice_fate])
    time_vector_phenotype = time_step * np.array([col for col in df_columns if not isinstance(col, str)][:indice_phenotyping])

    # Define names for columns to plot
    name_frames_plot_traj_fate = ['plot_traj_' + str(col) for col in df_columns if not isinstance(col, str)][:indice_fate]
    name_frames_plot_traj_phenotype = ['plot_traj_' + str(col) for col in df_columns if not isinstance(col, str)][:indice_phenotyping]

    # Create a dictionary of arguments for figure generation
    fig_arguments = {
        'print_track_lost': print_track_lost,
        'time_step': time_step,
        'time_vector_fate': time_vector_fate,
        'time_vector_phenotype': time_vector_phenotype,
        'time_phenotyping_in_min': time_step * indice_phenotyping,
        'cutoff_time': time_step * cutoff,
        'tt_columns_names_list_for_phenotype': name_frames_plot_traj_phenotype,
        'tt_columns_names_list_for_fate': name_frames_plot_traj_fate
    }

    return fig_arguments

def _C8Phen_MSB(time, k, t0):
    """
    C8 phenomenological model function. Need to give a function to Model for fitting.

    Parameters:
    - time (array-like): Time vector.
    - k (float): Model parameter representing the speed of activation.
    - t0 (float): Model parameter.

    Returns:
    - array-like: Computed C8 phenomenological values at each time point.
    """
    if not isinstance(time, np.ndarray):
        time = np.array(time)
    return k*(time - t0)**2

def process_traj_all_wells(df_all_exp, config_path, progress_callback=None):
    """
        Process time trajectories for all wells, including phenotype and fate analysis,
        slope computation, and C8 model fitting. Reads config_plot.ini file from config path.
        The below will be defined in the config path: palette_phenotype (dict): Color palette for phenotypes,
        palette_fate (dict): Color palette for fates, indice_phenotyping (int): Index for phenotyping,
        time_step (float): Time step for the data, print_track_lost (bool): Flag to treat lost as dead,
        processing_traj_arguments_for_slope (dict): Arguments for slope processing,
        processing_traj_arguments_for_C8_model (dict): Arguments for C8 model processing,
        processing_traj_arguments_for_plotting_traj (dict): Arguments for plotting trajectories,
        dict_initial_guess_jr_mod (dict): Initial guesses for JR model parameters,
        dict_param_jr_mod_calibration (dict): Calibration parameters for JR model


        Parameters:
        - df_all_exp (pd.DataFrame): DataFrame containing all experimental data.
        - config_path (str): Path to config_plot.ini

        Returns:
        - df (pd.DataFrame): DataFrame with processed time trajectories for plotting
        - fig_arguments (dict): Arguments for figures (e.g. x axis time trajectories)
        """
    # Create a ConfigParser object
    config = configparser.ConfigParser()
    # Read the config file
    config.read(config_path)

    # Drop previously calculated columns
    # Specific columns to drop
    specific_columns_to_drop = ['k', 'time_max_C8_activity', 'death_time_in_min', 'goodness_of_fit_bic',
                                'death_time_indice', 'successfully_optimized', 'goodness_of_fit_r2',
                                'phenotype', 't0', 'fate', 'fate_color', 'goodness_of_fit_aic',
                                'phenotype_color']
    # Prefixes of columns to drop
    prefixes_to_drop = ['C8_model', 'slope', 'plot_traj', 'deriv_slope','NaN_']
    # Collect all columns to drop
    columns_to_drop = specific_columns_to_drop + [col for col in df_all_exp.columns
                                                  if
                                                  any(str(col).startswith(prefix) for prefix in prefixes_to_drop)]
    # Drop duplicates in the list
    columns_to_drop = list(set(columns_to_drop))
    # Drop these columns from the DataFrame if they exist
    df_all_exp = df_all_exp.drop(columns=[col for col in columns_to_drop if col in df_all_exp.columns])

    # Time step between frames
    time_step = config.getint('TimeInMinutes', 'time_step')
    # Minutes at which to consider phenotype (sensitive or tolerant)
    time_limit_phenotyping = config.getint('TimeInMinutes', 'time_limit_phenotype')
    # Phenotyping time (give the last frame indice)
    indice_phenotyping = int(time_limit_phenotyping / time_step)
    # If indice_phenotyping is beyond the range of the data frame, make it the last column
    if indice_phenotyping not in df_all_exp.columns:
        indice_phenotyping = df_all_exp.columns[-1]
        warnings.warn(f"Phenotyping time limit given {time_limit_phenotyping} is beyond the last frame. Using last frame {indice_phenotyping}", UserWarning)

    time_limit_fate = config.get('TimeInMinutes', 'time_limit_fate')
    if time_limit_fate.isdigit():
        time_limit_fate = int(time_limit_fate)
        indice_fate = int(time_limit_fate / time_step)
        if indice_fate not in df_all_exp.columns:
            indice_fate = df_all_exp.columns[-1]
    elif time_limit_fate.lower() in ['none', 'null']:
        indice_fate = df_all_exp.columns[-1]
        warnings.warn(
            f"Fate time limit given {time_limit_fate} is beyond the last frame. Using last frame {indice_fate}",
            UserWarning)

    else:
        raise ValueError("Invalid value for time_limit_fate")

    if not isinstance(indice_fate, int):
        raise ValueError(f"Expected indice_fate to be an integer, but got {type(indice_fate).__name__}. This is "
                         f"because the data frame is expected to have the final columns be the raw scores with "
                         f"integer column names.")

    if not isinstance(indice_phenotyping, int):
        raise ValueError(f"Expected indice_fate to be an integer, but got {type(indice_fate).__name__}. This is "
                         f"because the data frame is expected to have the final columns be the raw scores with "
                         f"integer column names.")

    # Minutes at the beginning to consider when substracting the minimum
    time_limit_minimum = config.getint('TimeInMinutes', 'time_limit_minimum')
    indice_last_frame_to_use_to_compute_min = int(time_limit_minimum / time_step)
    time_limit_cutoff = config.getint('TimeInMinutes', 'time_limit_cutoff')
    indice_cutoff = int(time_limit_cutoff / time_step)
    if indice_cutoff not in df_all_exp.columns:
        indice_cutoff = df_all_exp.columns[-1]
        warnings.warn(
            f"Cutoff time limit given {time_limit_cutoff} is beyond the last frame. Using last frame {indice_cutoff}",
            UserWarning)
    if not isinstance(indice_cutoff, int):
        raise ValueError(f"Expected indice_fate to be an integer, but got {type(indice_fate).__name__}. This is "
                         f"because the data frame is expected to have the final columns be the raw scores with "
                         f"integer column names.")


    # JR C8 Phenomenological Model
    initial_guess_k = config.getfloat('C8ModelParameters', 'initial_guess_k')
    initial_guess_t0 = config.getint('C8ModelParameters', 'initial_guess_t0')
    nan_policy = config.get('C8ModelParameters', 'nan_policy')
    method = config.get('C8ModelParameters', 'method')
    verbose = config.get('C8ModelParameters', 'verbose')

    # Get flags - lost printed or discarded, subtract the control, subtract the minimum
    print_track_lost = config.getboolean('Flags', 'print_track_lost')
    subtract_mean_CTRL_tt = config.getboolean('Flags', 'subtract_mean_CTRL')
    rescale_by_min = config.getboolean('Flags', 'rescale_by_min')

    filter_preprocessing_method_arguments = dict(config.items('FilterParameters'))
#    msb_filter_preprocessing_method_arguments = dict(config.items('MSBFilterParameters'))
    smooth_preprocessing_method_arguments = dict(config.items('SmoothParameters'))

    # Convert values to appropriate types if necessary
    # For example, converting numerical values from strings to integers
    for key, value in filter_preprocessing_method_arguments.items():
        if value.isdigit():  # Simple check to convert strings that represent integers
            filter_preprocessing_method_arguments[key] = int(value)
    for key, value in smooth_preprocessing_method_arguments.items():
        if value.isdigit():  # Simple check to convert strings that represent integers
            smooth_preprocessing_method_arguments[key] = int(value)
#    for key, value in msb_filter_preprocessing_method_arguments.items():
#        if value.isdigit():  # Simple check to convert strings that represent integers
#            msb_filter_preprocessing_method_arguments[key] = int(value)

    # C8 preprocessing
    preprocessing_method = config.get('C8ModelParameters', 'preprocessing_method')
    # Determine the appropriate preprocessing method arguments
    if preprocessing_method == 'filter':
        preprocessing_method_arguments = filter_preprocessing_method_arguments

    else:
        preprocessing_method_arguments = smooth_preprocessing_method_arguments

    processing_traj_arguments_for_C8_model = {
        'indice_last_frame_to_use_to_compute_min': indice_last_frame_to_use_to_compute_min,
        'subtract_mean_CTRL_tt': subtract_mean_CTRL_tt,
        'indice_last_frame': indice_cutoff,
        'preprocessing_method': preprocessing_method,
        'rescale_by_min': rescale_by_min,
        'preprocessing_method_arguments': preprocessing_method_arguments
    }

    # Slope preprocessing
    preprocessing_method = config.get('SlopeModelParameters', 'preprocessing_method')
    # Determine the appropriate preprocessing method arguments
    if preprocessing_method == 'filter':
        preprocessing_method_arguments = filter_preprocessing_method_arguments
    else:
        preprocessing_method_arguments = smooth_preprocessing_method_arguments

    processing_traj_arguments_for_slope = {
        'indice_last_frame_to_use_to_compute_min': indice_last_frame_to_use_to_compute_min,
        'subtract_mean_CTRL_tt': subtract_mean_CTRL_tt,
        'indice_last_frame': indice_cutoff,
        'preprocessing_method': preprocessing_method,
        'rescale_by_min': rescale_by_min,
        'preprocessing_method_arguments': preprocessing_method_arguments
    }

    # Slope preprocessing
    preprocessing_method = config.get('PlottingParameters', 'preprocessing_method')
    # Determine the appropriate preprocessing method arguments
    if preprocessing_method == 'filter':
        preprocessing_method_arguments = filter_preprocessing_method_arguments
    else:
        preprocessing_method_arguments = smooth_preprocessing_method_arguments

    processing_traj_arguments_for_plotting_traj = {
        'indice_last_frame_to_use_to_compute_min': indice_last_frame_to_use_to_compute_min,
        'subtract_mean_CTRL_tt': subtract_mean_CTRL_tt,
        'indice_last_frame': indice_fate,
        'rescale_by_min': rescale_by_min,
        'preprocessing_method': preprocessing_method,
        'preprocessing_method_arguments': preprocessing_method_arguments
    }

    palette_phenotype = {
        'Sensitive': config.get('ColorPalettes', 'palette_phenotype_sensitive'),
        'Tolerant': config.get('ColorPalettes', 'palette_phenotype_tolerant'),
        'Lost': config.get('ColorPalettes', 'palette_phenotype_lost'),
        'Discarded': config.get('ColorPalettes', 'palette_phenotype_discarded')
    }

    palette_fate = {
        'Dead': config.get('ColorPalettes', 'palette_fate_dead'),
        'Surviving': config.get('ColorPalettes', 'palette_fate_surviving'),
        'Lost': config.get('ColorPalettes', 'palette_fate_lost'),
        'Discarded': config.get('ColorPalettes', 'palette_fate_discarded')
    }

    return _process_traj_all_wells(df_all_exp=df_all_exp,
        palette_phenotype=palette_phenotype,
        palette_fate=palette_fate,
        indice_phenotyping=indice_phenotyping,
        indice_fate=indice_fate,
        time_step=time_step,
        print_track_lost=print_track_lost,
        processing_traj_arguments_for_slope=processing_traj_arguments_for_slope,
        processing_traj_arguments_for_C8_model=processing_traj_arguments_for_C8_model,
        processing_traj_arguments_for_plotting_traj=processing_traj_arguments_for_plotting_traj,
        dict_initial_guess_jr_mod={'k': initial_guess_k, 't0': initial_guess_t0},
        dict_param_jr_mod_calibration={'nan_policy': nan_policy, 'method': method, 'verbose': verbose},
        progress_callback=progress_callback,
        cutoff=indice_cutoff)

if __name__ == "__main__" :
    plt.close('all')

    # Generate expetd pkl for tests
    input_file = '/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/ScPARK/tests/input_files/test_data.pkl'

    output_file = '/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/ScPARK/tests/expected_output/test_analysis.pkl'
    config_file = '/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/ScPARK/tests/input_files/config_LCM_plot.ini'


    df = pd.read_pickle(input_file)
    df_out, _ = process_traj_all_wells(df, config_file)



    df_out.to_pickle(output_file)
