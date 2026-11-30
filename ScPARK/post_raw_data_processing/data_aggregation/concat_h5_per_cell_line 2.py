#!/usr/bin/env python3
import h5py
import numpy as np
import argparse
from pathlib import Path
from datetime import date as _date
 
# ── Datasets to exclude from the output ───────────────────────────────────────
# Only the /data leaf is excluded; /offsets and /shapes are kept so the ragged
# group structure remains valid for any downstream reader that inspects it.
EXCLUDED_EXACT = {
    "features/coords/data",
    "features/coords_scaled/data",
    "features/image/data",
    "features/image_convex/data",
    "features/image_filled/data",
    "features/image_intensity/data",
}
 
_EPOCH = _date(1970, 1, 1)
 
def _date_str_to_float(s: str) -> float:
    """Convert 'YYYY-MM-DD' to days since 1970-01-01 as float32."""
    try:
        y, m, d = s.split('-')
        return float((_date(int(y), int(m), int(d)) - _EPOCH).days)
    except Exception:
        return float('nan')
 
def _looks_like_date(s: str) -> bool:
    """True if the string matches YYYY-MM-DD."""
    parts = s.split('-')
    return len(parts) == 3 and all(p.isdigit() for p in parts) and len(parts[0]) == 4
 
 
def should_exclude(name: str) -> bool:
    """Return True if this exact dataset path should be skipped."""
    return name in EXCLUDED_EXACT
 
 
def get_all_h5_files(folder_path):
    h5_files = sorted(Path(folder_path).glob("*.h5"))
    print(f"\nFound {len(h5_files)} .h5 files:")
    for f in h5_files:
        print(f"  {f.name}")
    return h5_files
 
 
def decode_array(raw):
    """Decode bytes/object array to strings."""
    if raw.dtype.kind in ('S', 'O', 'U'):
        return np.array(
            [v.decode('utf-8') if isinstance(v, bytes) else str(v) for v in raw],
            dtype=object
        )
    return raw.astype(np.float32)
 
 
def get_all_dataset_names(h5_file):
    """Return all dataset paths in an h5 file, excluding unwanted ones.
    Renames 'cells/meta/Cell Type' → 'cells/meta/Cell Line' for consistency."""
    names = []
    h5_file.visititems(lambda name, obj: names.append(name)
                       if isinstance(obj, h5py.Dataset) and not should_exclude(name) else None)
    # Normalise Cell Type → Cell Line
    names = [n.replace('cells/meta/Cell Type', 'cells/meta/Cell Line') for n in names]
    return names
 
 
def get_ragged_group_parents(dataset_names):
    ragged_parents = set()
    name_set = set(dataset_names)
    for name in dataset_names:
        if name.endswith('/data'):
            parent = name[:-5]
            if f"{parent}/offsets" in name_set and f"{parent}/shapes" in name_set:
                ragged_parents.add(parent)
    return ragged_parents
 
 
def collect_structure(h5_files):
    dataset_info = {}
 
    max_frames = 0
    for h5_path in h5_files:
        with h5py.File(h5_path, 'r') as f:
            if 'frames' in f:
                n = f['frames'].shape[0]
                if n > max_frames:
                    max_frames = n
    print(f"  Max frames across all files: {max_frames} ({max_frames * 3} min)")
 
    for h5_path in h5_files:
        with h5py.File(h5_path, 'r') as f:
            names = get_all_dataset_names(f)
            ragged_parents = get_ragged_group_parents(names)
 
            for name in names:
                if name == 'frames':
                    continue
                # name may be remapped (e.g. Cell Type → Cell Line); resolve actual key in file
                actual_name = name.replace('cells/meta/Cell Line', 'cells/meta/Cell Type') \
                    if 'cells/meta/Cell Line' in name and 'cells/meta/Cell Line' not in f else name
                obj = f[actual_name] if actual_name in f else f[name]
                shape = obj.shape
                dtype = obj.dtype
                if dtype.kind in ('S', 'O', 'U'):
                    # Peek at first value to detect date strings
                    try:
                        first = obj[0]
                        first = first.decode('utf-8') if isinstance(first, bytes) else str(first)
                        stored_dtype = object  # dates and all other strings stay as object
                    except Exception:
                        stored_dtype = object
                else:
                    stored_dtype = np.float32
 
                parent = '/'.join(name.split('/')[:-1])
                is_ragged = parent in ragged_parents
                basename = name.split('/')[-1]
 
                if name not in dataset_info:
                    dataset_info[name] = {
                        'dtype': stored_dtype,
                        'ndim': len(shape),
                        'max_shape': shape,
                        'attrs': dict(obj.attrs),
                        'is_ragged': is_ragged,
                        'ragged_role': basename if is_ragged else None
                    }
                else:
                    existing = dataset_info[name]['max_shape']
                    dataset_info[name]['max_shape'] = (
                        existing[0] + shape[0],
                    ) + tuple(max(existing[i + 1], shape[i + 1]) for i in range(len(shape) - 1))
                    # Once a column is seen as string in any file, keep it as object
                    if stored_dtype == object:
                        dataset_info[name]['dtype'] = object
 
    print("\n=== Dataset structure ===")
    for name, info in dataset_info.items():
        ragged_tag = f" [RAGGED:{info['ragged_role']}]" if info['is_ragged'] else ""
        print(f"  {name}: max_shape={info['max_shape']}, dtype={info['dtype']}{ragged_tag}")
 
    return dataset_info, max_frames
 
 
def resolve_cell_line_key(f, cell_line_key='Cell Line', fallback='Cell Type'):
    """Return the actual metadata key to use for cell line, with fallback."""
    meta = f.get('cells/meta', {})
    if cell_line_key in meta:
        return cell_line_key
    if fallback in meta:
        print(f"  INFO: '{cell_line_key}' not found, using '{fallback}' instead.")
        return fallback
    raise KeyError(f"Neither '{cell_line_key}' nor '{fallback}' found in cells/meta.")
 
 
def scan_combinations(h5_files, cell_line_key='Cell Line', drug_key='Treatment', dose_key='Dose'):
    combinations = {}
 
    for h5_path in h5_files:
        print(f"\nScanning: {h5_path.name}")
        with h5py.File(h5_path, 'r') as f:
            try:
                cl_key     = resolve_cell_line_key(f, cell_line_key)
                cell_lines = decode_array(f[f'cells/meta/{cl_key}'][:])
                drugs      = decode_array(f[f'cells/meta/{drug_key}'][:])
                doses      = decode_array(f[f'cells/meta/{dose_key}'][:])
            except KeyError as e:
                print(f"  WARNING: missing key {e}, skipping file.")
                continue
 
            n_cells = len(cell_lines)
            print(f"  {n_cells} cells found")
 
            for i in range(n_cells):
                key = (str(cell_lines[i]), str(drugs[i]), str(doses[i]).replace(',', '.'))
                if key not in combinations:
                    combinations[key] = {}
                if h5_path not in combinations[key]:
                    combinations[key][h5_path] = []
                combinations[key][h5_path].append(i)
 
    print(f"\n=== Found {len(combinations)} unique (CellLine, Drug, Dose) combinations ===")
    for k, v in combinations.items():
        total = sum(len(idx) for idx in v.values())
        print(f"  {k}: {total} cells across {len(v)} files")
 
    return combinations
 
 
def write_ragged_group(f_out, parent, accum, dataset_info):
    if not accum['data']:
        return
 
    if '/' in parent:
        f_out.require_group('/'.join(parent.split('/')[:-1]))
    grp = f_out.require_group(parent)
 
    new_data = np.concatenate(accum['data'])
    if new_data.dtype.kind in ('S', 'O', 'U'):
        dt = h5py.special_dtype(vlen=str)
        grp.create_dataset('data',
                           data=np.array([str(v) for v in new_data], dtype=object),
                           dtype=dt)
    else:
        grp.create_dataset('data', data=new_data,
                           compression='gzip', compression_opts=4, shuffle=True)
 
    new_offsets = np.array(accum['offsets'])
    grp.create_dataset('offsets', data=new_offsets,
                       compression='gzip', compression_opts=4)
 
    shapes_list = accum['shapes']
    try:
        new_shapes = np.array(shapes_list)
        grp.create_dataset('shapes', data=new_shapes,
                           compression='gzip', compression_opts=4)
    except ValueError:
        dt = h5py.special_dtype(vlen=np.dtype('int64'))
        shapes_obj = np.empty(len(shapes_list), dtype=object)
        for idx, s in enumerate(shapes_list):
            shapes_obj[idx] = np.array(s).flatten().astype(np.int64)
        grp.create_dataset('shapes', data=shapes_obj, dtype=dt)
 
    for suffix in ['data', 'offsets', 'shapes']:
        full_name = f"{parent}/{suffix}"
        if full_name in dataset_info:
            for attr_key, attr_val in dataset_info[full_name]['attrs'].items():
                grp[suffix].attrs[attr_key] = attr_val
 
 
def write_combination_h5(combo_key, file_to_indices, dataset_info, max_frames, output_path):
    cell_line, drug, dose = combo_key
    total_cells = sum(len(idx) for idx in file_to_indices.values())
    print(f"\n  Writing: {output_path.name} ({total_cells} cells)")
 
    all_names = list(dataset_info.keys())
    ragged_parents = get_ragged_group_parents(all_names)
    ragged_member_names = set()
    for parent in ragged_parents:
        ragged_member_names.update([
            f"{parent}/data",
            f"{parent}/offsets",
            f"{parent}/shapes"
        ])
 
    arrays = {}
    for name, info in dataset_info.items():
        if name in ragged_member_names or name == 'frames':
            continue
 
        max_shape = info['max_shape']
        is_numeric = info['dtype'] != object
        shape = (total_cells,) + max_shape[1:] if len(max_shape) > 1 else (total_cells,)
 
        if is_numeric:
            arrays[name] = np.full(shape, np.nan, dtype=np.float32)
        else:
            arrays[name] = np.empty(shape, dtype=object)
 
    fill_index   = {name: 0 for name in arrays}
    ragged_accum = {parent: {
        'data': [], 'offsets': [], 'shapes': [], 'current_offset': 0
    } for parent in ragged_parents}
 
    frames_array      = np.full((total_cells, max_frames), np.nan, dtype=np.float32)
    frames_fill_index = 0
 
    for h5_path, indices in file_to_indices.items():
        indices = np.array(indices)
        n = len(indices)
        print(f"    Reading {n} cells from {h5_path.name}")
 
        with h5py.File(h5_path, 'r') as f:
            names_in_file  = get_all_dataset_names(f)   # already filtered
            ragged_in_file = get_ragged_group_parents(names_in_file)
 
            for name in names_in_file:
                if name not in arrays:
                    continue
 
                # Read from the actual key in the file (may be Cell Type)
                raw_name = name.replace('cells/meta/Cell Line', 'cells/meta/Cell Type') \
                    if 'cells/meta/Cell Line' in name and 'cells/meta/Cell Line' not in f else name
                obj = f[raw_name] if raw_name in f else f[name]
                full_data = obj[:]
 
                if full_data.dtype.kind in ('S', 'O', 'U'):
                    flat = [v.decode('utf-8') if isinstance(v, bytes) else str(v)
                            for v in full_data.flat]
                    # Normalise French decimal commas → dots
                    flat = [v.replace(',', '.') for v in flat]
 
                    def _is_numeric(s):
                        try:
                            float(s)
                            return True
                        except ValueError:
                            return False
 
                    if flat and all(_looks_like_date(v) for v in flat):
                        # Date strings → keep as strings
                        full_data = np.array(flat, dtype=object).reshape(full_data.shape)
                    elif flat and all(_is_numeric(v) for v in flat):
                        # Numeric strings (doses, etc.) → float32
                        full_data = np.array([float(v) for v in flat],
                                             dtype=np.float32).reshape(full_data.shape)
                    else:
                        # Keep as strings (cell line names, treatment labels, etc.)
                        full_data = np.array(flat, dtype=object).reshape(full_data.shape)
                else:
                    try:
                        full_data = full_data.astype(np.float32)
                    except Exception:
                        flat = [float(str(v).replace(',', '.')) for v in full_data.flat]
                        full_data = np.array(flat, dtype=np.float32).reshape(full_data.shape)
 
                selected = full_data[indices]
                start    = fill_index[name]
                end      = start + n
 
                if selected.ndim == 1:
                    arrays[name][start:end] = selected
                elif selected.ndim == 2:
                    t_len = selected.shape[-1]
                    arrays[name][start:end, :t_len] = selected
                else:
                    slices = (slice(start, end),) + tuple(slice(0, s) for s in selected.shape[1:])
                    arrays[name][slices] = selected
 
                fill_index[name] = end
 
            for parent in ragged_in_file:
                if parent not in ragged_accum:
                    ragged_accum[parent] = {
                        'data': [], 'offsets': [], 'shapes': [], 'current_offset': 0
                    }
 
                data_arr    = f[f"{parent}/data"][:]
                offsets_arr = f[f"{parent}/offsets"][:].flatten()
                shapes_arr  = f[f"{parent}/shapes"][:]
                accum       = ragged_accum[parent]
 
                for i in indices:
                    i     = int(i)
                    start = int(offsets_arr[i])
                    end   = int(offsets_arr[i + 1]) if i + 1 < len(offsets_arr) else len(data_arr)
                    cell_data = data_arr[start:end]
 
                    accum['offsets'].append(accum['current_offset'])
                    accum['data'].append(cell_data)
                    accum['shapes'].append(shapes_arr[i])
                    accum['current_offset'] += len(cell_data)
 
            if 'frames' in f:
                file_frames   = f['frames'][:].flatten().astype(np.float32)
                n_file_frames = len(file_frames)
                start         = frames_fill_index
                end           = start + n
                for out_idx in range(n):
                    frames_array[start + out_idx, :n_file_frames] = file_frames
                frames_fill_index = end
 
    with h5py.File(output_path, 'w') as f_out:
 
        for name, data in arrays.items():
            if '/' in name:
                f_out.require_group('/'.join(name.split('/')[:-1]))
 
            if data.dtype == object or np.issubdtype(data.dtype, np.str_):
                dt = h5py.special_dtype(vlen=str)
                str_data = np.array(
                    [str(v) if v is not None else '' for v in data.flat],
                    dtype=object
                ).reshape(data.shape)
                ds = f_out.create_dataset(name, data=str_data, dtype=dt)
            else:
                ds = f_out.create_dataset(
                    name, data=data, dtype=data.dtype,
                    compression='gzip', compression_opts=4, shuffle=True
                )
            for attr_key, attr_val in dataset_info[name]['attrs'].items():
                ds.attrs[attr_key] = attr_val
 
        for parent, accum in ragged_accum.items():
            write_ragged_group(f_out, parent, accum, dataset_info)
 
        f_out.create_dataset('frames', data=frames_array,
                             compression='gzip', compression_opts=4, shuffle=True)
        f_out['frames'].attrs['time_step_minutes'] = 3.0
        f_out['frames'].attrs['description'] = (
            'Frame indices per cell. Shape: (n_cells, max_frames). '
            'NaN where experiment is shorter than max_frames.'
        )
 
        time_axis = np.arange(max_frames) * 3.0
        f_out.create_dataset('time_minutes', data=time_axis,
                             compression='gzip', compression_opts=4)
        f_out['time_minutes'].attrs['description'] = 'Time axis in minutes, one entry per frame.'
 
    print(f"  Saved: {output_path}")
 
 
def sanitize(s):
    return str(s).replace('/', '_').replace(' ', '_').replace('\\', '_')
 
 
def verify_datasets(h5_files, output_files, output_dir,
                    cell_line_key='Cell Line', drug_key='Treatment', dose_key='Dose'):
    print("\n=== Verifying datasets ===")
 
    input_dataset_names = set()
    for h5_path in h5_files:
        with h5py.File(h5_path, 'r') as f:
            f.visititems(lambda name, obj: input_dataset_names.add(name)
                         if isinstance(obj, h5py.Dataset) and not should_exclude(name) else None)
 
    all_ok         = True
    ragged_parents = get_ragged_group_parents(input_dataset_names)
 
    print(f"\n  Checking {len(input_dataset_names)} datasets...")
    for name in sorted(input_dataset_names):
        if name == 'frames':
            continue
 
        total_input = 0
        for h5_path in h5_files:
            with h5py.File(h5_path, 'r') as f:
                if name in f:
                    total_input += f[name].shape[0]
 
        total_output = 0
        missing_in   = []
        for h5_path in output_files:
            with h5py.File(h5_path, 'r') as f:
                if name in f:
                    total_output += f[name].shape[0]
                else:
                    missing_in.append(h5_path.name)
 
        match  = total_input == total_output
        status = "✓" if match else "✗ MISMATCH"
        print(f"  {status}  {name}: input={total_input}, output={total_output}", end="")
        if missing_in:
            print(f"  [missing in: {missing_in}]", end="")
        print()
        if not match:
            all_ok = False
 
    print("\n=== Spot checking values (first cell of first input file) ===")
    first_input = h5_files[0]
    with h5py.File(first_input, 'r') as f_in:
        names = get_all_dataset_names(f_in)   # already filtered
 
        def decode_val(v):
            return v.decode('utf-8') if isinstance(v, bytes) else str(v)
 
        cl_key    = resolve_cell_line_key(f_in, cell_line_key)
        cell_line = decode_val(f_in[f'cells/meta/{cl_key}'][0])
        drug      = decode_val(f_in[f'cells/meta/{drug_key}'][0])
        dose      = decode_val(f_in[f'cells/meta/{dose_key}'][0])
 
        expected_output = output_dir / f"{sanitize(cell_line)}_{sanitize(drug)}_{sanitize(dose)}.h5"
        print(f"\n  First cell: cell_line={cell_line}, drug={drug}, dose={dose}")
        print(f"  → Expected output file: {expected_output.name}")
 
        if expected_output.exists():
            with h5py.File(expected_output, 'r') as f_out:
                for name in names[:15]:
                    if name == 'frames':
                        continue
                    if name not in f_out:
                        print(f"  ✗  {name}: MISSING in output")
                        all_ok = False
                        continue
 
                    parent = '/'.join(name.split('/')[:-1])
                    if parent in ragged_parents and name.endswith('/data'):
                        print(f"  ~  {name}: ragged/data — skipping value spot check")
                        continue
 
                    actual_name = name.replace('cells/meta/Cell Line', 'cells/meta/Cell Type') \
                        if 'cells/meta/Cell Line' in name and 'cells/meta/Cell Line' not in f_in else name
                    val_in  = f_in[actual_name][0]
                    val_out = f_out[name][0]
 
                    try:
                        if isinstance(val_in, np.ndarray):
                            match = np.allclose(val_in, val_out, equal_nan=True)
                        elif isinstance(val_in, (bytes, np.bytes_)):
                            match = val_in.decode('utf-8') == (
                                val_out.decode('utf-8') if isinstance(val_out, bytes) else str(val_out))
                        else:
                            match = str(val_in) == str(val_out)
                    except Exception:
                        match = False
 
                    print(f"  {'✓' if match else '✗ MISMATCH'}  {name}: "
                          f"input={val_in if not isinstance(val_in, np.ndarray) else val_in[:3]}, "
                          f"output={val_out if not isinstance(val_out, np.ndarray) else val_out[:3]}")
                    if not match:
                        all_ok = False
        else:
            print(f"  ✗ Expected output file not found: {expected_output}")
            all_ok = False
 
    if all_ok:
        print("\n  ✓ All datasets verified successfully!")
    else:
        print("\n  ✗ Some datasets have mismatches — check above!")
 
 
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Split h5 files by (CellLine, Treatment, Dose) and save one h5 per combination.")
    parser.add_argument("folder", type=str, help="Path to the folder containing .h5 files")
    parser.add_argument("--cell_line_key", type=str, default="Cell Line")
    parser.add_argument("--drug_key",      type=str, default="Treatment")
    parser.add_argument("--dose_key",      type=str, default="Dose")
    parser.add_argument("--output_dir",    type=str, default=None)
    parser.add_argument("--verify_only",   action="store_true")
    args = parser.parse_args()
 
    folder_path = Path(args.folder)
    if not folder_path.is_dir():
        raise ValueError(f"'{folder_path}' is not a valid directory.")
 
    output_dir = Path(args.output_dir) if args.output_dir else folder_path
    output_dir.mkdir(parents=True, exist_ok=True)
 
    h5_files = get_all_h5_files(folder_path)
    h5_files = [f for f in h5_files if f.name[:8].isdigit()]
 
    if len(h5_files) == 0:
        print("No input .h5 files found. Exiting.")
    else:
        if not args.verify_only:
            print("\n=== Collecting dataset structure ===")
            dataset_info, max_frames = collect_structure(h5_files)
 
            combinations = scan_combinations(
                h5_files,
                cell_line_key=args.cell_line_key,
                drug_key=args.drug_key,
                dose_key=args.dose_key
            )
 
            print("\n=== Writing output files ===")
            for combo_key, file_to_indices in combinations.items():
                cell_line, drug, dose = combo_key
                fname = f"{sanitize(cell_line)}_{sanitize(drug)}_{sanitize(dose)}.h5"
                output_path = output_dir / fname
                write_combination_h5(
                    combo_key, file_to_indices,
                    dataset_info, max_frames, output_path
                )
 
        output_files = [f for f in output_dir.glob("*.h5") if not f.name[:8].isdigit()]
        print(f"\nFound {len(output_files)} output files to verify.")
        verify_datasets(
            h5_files, output_files, output_dir,
            cell_line_key=args.cell_line_key,
            drug_key=args.drug_key,
            dose_key=args.dose_key
        )
 
        print(f"\nAll done! Output files in: {output_dir}")
