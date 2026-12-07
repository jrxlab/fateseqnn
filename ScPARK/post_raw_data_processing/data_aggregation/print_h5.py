#!/usr/bin/env python3
import h5py
import numpy as np
import argparse
 
 
def explore_h5(file_path, verbose=False):
    with h5py.File(file_path, 'r') as f:
 
        # ── 1. Structure summary (always printed) ─────────────────────────────
        print("\n=== HDF5 File Structure ===")
        def print_structure(name, obj):
            indent = "  " * name.count("/")
            if isinstance(obj, h5py.Dataset):
                print(f"{indent}[Dataset] {name} | shape: {obj.shape} | dtype: {obj.dtype}")
            elif isinstance(obj, h5py.Group):
                print(f"{indent}[Group]   {name}")
        f.visititems(print_structure)
 
        if not verbose:
            return
 
        # ── 2. First-cell preview for every dataset (--verbose) ───────────────
        print("\n=== First cell value per dataset ===")
        def print_first(name, obj):
            if not isinstance(obj, h5py.Dataset):
                return
            try:
                data = obj[:]
                if data.ndim == 0:
                    preview = data.item()
                else:
                    val = data[0]
                    if isinstance(val, (bytes, np.bytes_)):
                        val = val.decode('utf-8')
                    if isinstance(val, np.ndarray):
                        preview = val.flat[:5].tolist()
                    else:
                        preview = val
                print(f"  {name}: {preview}")
            except Exception as e:
                print(f"  {name}: <could not read: {e}>")
        f.visititems(print_first)
 
        # ── 3. Label search (--verbose) ───────────────────────────────────────
        print("\n=== Looking for labels and timeseries ===")
        all_datasets = {}
        def collect_datasets(name, obj):
            if isinstance(obj, h5py.Dataset):
                all_datasets[name] = obj[:]
        f.visititems(collect_datasets)
 
        label_matches = {k: v for k, v in all_datasets.items() if 'label' in k.lower()}
        if label_matches:
            for k, v in label_matches.items():
                print(f"\nLabels found at '{k}':")
                print(f"  Shape : {v.shape}")
                print(f"  Dtype : {v.dtype}")
                print(f"  Values: {v}")
        else:
            print("No label dataset found anywhere in the file.")
 
        ts_keywords = ['time', 'series', 'signal', 'trace', 'data', 'feature']
        ts_matches = {k: v for k, v in all_datasets.items()
                      if any(kw in k.lower() for kw in ts_keywords)}
        if ts_matches:
            for k, v in ts_matches.items():
                print(f"\nTimeseries found at '{k}':")
                print(f"  Shape : {v.shape}")
                print(f"  Dtype : {v.dtype}")
                print(f"  First entry: {v[0] if v.ndim > 0 else v}")
        else:
            print("No timeseries dataset found.")
 
        if not label_matches and not ts_matches:
            print("\nAll datasets in file:")
            for k, v in all_datasets.items():
                print(f"  {k}: shape={v.shape}, dtype={v.dtype}, preview={v.flat[:5]}")
 
        # ── 4. Features group detail (--verbose) ──────────────────────────────
        if 'features' in f:
            print("\n=== Values of all datasets in 'features/' ===")
            for name, obj in f['features'].items():
                if isinstance(obj, h5py.Dataset):
                    data = obj[:]
                    print(f"\n  [{name}]")
                    print(f"  Shape : {data.shape}")
                    print(f"  Dtype : {data.dtype}")
                    print(f"  Min   : {np.min(data):.4f}")
                    print(f"  Max   : {np.max(data):.4f}")
                    print(f"  Mean  : {np.mean(data):.4f}")
                    print(f"  Full array:\n{data}")
        else:
            print("\nNo 'features' group found in the file.")
 
 
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Print HDF5 structure and optionally full dataset details.")
    parser.add_argument("h5_file", type=str, help="Path to the .h5 file")
    parser.add_argument("--verbose", action="store_true", default=False,
                        help="Also print first-cell values, label search, and feature details (default: off)")
    args = parser.parse_args()
    explore_h5(args.h5_file, verbose=args.verbose)
