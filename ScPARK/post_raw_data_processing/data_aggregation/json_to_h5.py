#!/usr/bin/env python3
"""
Aggregate all position feature-books (JSON) of one experiment into a single HDF5 file.

Input: an experiment folder such as
    20250114_LCM_SW837_MM10_TRAIL/
        20250114_..._treat-01-Scene-01-P1-B02EndFrame235/json/feature-book.json.bz2
        20250114_..._treat-01-Scene-02-P2-B03EndFrame235/json/feature-book.json.bz2
        ...
        20250114_LCM_SW837_MM10_TRAILEndFrame235_corrected_corrected.pkl

Output: <experiment_folder_name>.h5, written to the output folder AND copied to the experiment folder.
Only cells with a valid (non-NaN) corrected death time in the pkl are kept. All frames and all JSON
features are saved.

File layout
-----------
/frames                               (n_frames,)  time points
/cells/uids                           (n_cells,)   "<date>_<position>_<cell id>"
/cells/position, /cells/track_label   (n_cells,)
/cells/original_death_time            (n_cells,)   death time stored in the JSON (before correction)
/cells/corrected_death_time           (n_cells,)   death time from the most corrected pkl
/cells/meta/<column>                  (n_cells,)   every metadata column of the pkl (Date, Well, Treatment, Dose, ...)

/features/<name>   one entry per JSON feature, in one of three forms (see its "kind" attribute):
  kind = "fixed"   dataset (n_cells, n_frames, *shape), float32, NaN where missing
                   e.g. area -> (cells, frames), Edginess -> (cells, frames, 8),
                        inertia_tensor -> (cells, frames, 2, 2)
  kind = "ragged"  size changes from frame to frame (coords, image, ...). Group with:
                     data    (N,)                        all values concatenated
                     offsets (n_cells, n_frames)         start of each value in data (-1 = missing)
                     shapes  (n_cells, n_frames, ndim)   shape of each value
                   -> use read_ragged() below
  kind = "text"    values that are not numbers, stored as strings (n_cells, n_frames)

Usage
-----
    python json_to_h5.py <experiment_folder> <output_folder>

Reading
-------
    import h5py
    from json_to_h5 import load_cells, read_ragged

    cells = load_cells("experiment.h5")                    # pandas DataFrame, one row per cell
    with h5py.File("experiment.h5", "r") as f:
        print(list(f["features"]))                          # all feature names
        area = f["features/area"][:]                        # (cells, frames)
        edg = f["features/Edginess"][:10]                   # first 10 cells only
        mask = read_ragged(f, "image", cell=0, frame=5)     # one variable-size value
"""

import argparse
import glob
import json
import os
import re
import shutil
import sys
from datetime import datetime

import h5py
import numpy as np
import pandas as pd

try:
    from tqdm import tqdm
except ImportError:  # tqdm is optional
    def tqdm(it, **_):
        return it

PKL_CELL_ID = "Original Cell ID"
PKL_DEATH_TIME = "Death Time"
JSON_DEATH_TIME = "death time"
COMPRESSION = dict(compression="gzip", compression_opts=4, shuffle=True)
STR_DTYPE = h5py.string_dtype(encoding="utf-8")


# ============================================================================= reading helpers
def read_ragged(f, name, cell, frame):
    """Return the value of a ragged feature for one cell and frame (None if missing)."""
    g = f["features"][name]
    off = int(g["offsets"][cell, frame])
    if off < 0:
        return None
    shape = [int(s) for s in g["shapes"][cell, frame] if s >= 0]
    n = int(np.prod(shape)) if shape else 1
    return g["data"][off:off + n].reshape(shape)


def print_h5_structure(path, max_attr_len=120):
    """Print the groups, datasets (shape, dtype) and attributes of an HDF5 file."""
    def fmt_attr(v):
        s = str(v)
        return s if len(s) <= max_attr_len else s[:max_attr_len] + "..."

    with h5py.File(path, "r") as f:
        print(f"{os.path.basename(path)}  ({os.path.getsize(path) / 1024 ** 2:.1f} MB)")
        for k, v in f.attrs.items():
            print(f"  @{k} = {fmt_attr(v)}")

        def visit(name, obj):
            depth = name.count("/") + 1
            pad = "  " * depth
            short = name.split("/")[-1]
            if isinstance(obj, h5py.Group):
                kind = f"  [{obj.attrs['kind']}]" if "kind" in obj.attrs else ""
                print(f"{pad}{short}/{kind}")
            else:
                kind = f"  [{obj.attrs['kind']}]" if "kind" in obj.attrs else ""
                print(f"{pad}{short}  {obj.shape} {obj.dtype}{kind}")
                for k, v in obj.attrs.items():
                    if k != "kind":
                        print(f"{pad}  @{k} = {fmt_attr(v)}")
        f.visititems(visit)


def load_cells(path):
    """Return a DataFrame with one row per cell: ids, death times and all pkl metadata."""
    with h5py.File(path, "r") as f:
        cols = {}
        for k, ds in f["cells"].items():
            if isinstance(ds, h5py.Dataset):
                cols[k] = ds.asstr()[:] if h5py.check_string_dtype(ds.dtype) else ds[:]
        for k, ds in f["cells/meta"].items():
            cols[k] = ds.asstr()[:] if h5py.check_string_dtype(ds.dtype) else ds[:]
    return pd.DataFrame(cols)


# ============================================================================= finding inputs
def end_frame_of(name):
    """'..._P1-B02EndFrame235' -> 235, '...EndFrame235_corrected.pkl' -> 235, None if absent."""
    m = re.search(r"EndFrame(\d+)", name)
    return int(m.group(1)) if m else None


def find_feature_books(experiment_folder):
    """
    Return ({position_folder: feature-book path}, end_frame).

    If the experiment was analysed several times with different EndFrames (folders ...EndFrame120 and
    ...EndFrame235), only the positions of the highest EndFrame are kept, as in the old scripts.
    """
    found = {}
    for pattern in ("feature-book.json*", "feature_book.json*"):
        for path in glob.glob(os.path.join(experiment_folder, "*", "json", pattern)):
            found.setdefault(os.path.dirname(os.path.dirname(path)), path)
    end_frames = {f: end_frame_of(os.path.basename(f)) for f in found}
    known = [e for e in end_frames.values() if e is not None]
    end_frame = max(known) if known else None
    if end_frame is not None:
        found = {f: p for f, p in found.items() if end_frames[f] == end_frame}
    return dict(sorted(found.items())), end_frame


def find_corrected_pkl(experiment_folder, end_frame=None):
    """
    Pick the pkl holding the corrected death times.

    Candidates are the .pkl files of the experiment folder for this EndFrame (dataset*.pkl excluded).
    Among them, the one with the most 'corrected' in its name wins (each run of the correction adds one),
    ties -> most recently modified. Returns (path, is_corrected, all_candidates).
    """
    candidates = [p for p in glob.glob(os.path.join(experiment_folder, "*.pkl"))
                  if not os.path.basename(p).startswith("dataset")]
    if end_frame is not None:
        same_end = [p for p in candidates if end_frame_of(os.path.basename(p)) == end_frame]
        candidates = same_end or candidates
    if not candidates:
        return None, False, []
    best = max(candidates, key=lambda p: (os.path.basename(p).count("corrected"), os.path.getmtime(p)))
    return best, "corrected" in os.path.basename(best), candidates


# ============================================================================= small utilities
def norm_id(x):
    """1, 1.0 and '1' all become '1'."""
    try:
        f = float(x)
        return str(int(f)) if f.is_integer() else str(f)
    except (TypeError, ValueError):
        return str(x)


def norm_position(x):
    m = re.search(r"(\d+)", str(x))
    return str(int(m.group(1))) if m else str(x)


def parse_position(folder_name):
    m = re.search(r"[-_](P\d+)(?=[-_]|$)", folder_name)
    return m.group(1) if m else folder_name


def format_date(value, fallback):
    if is_missing(value):
        return fallback
    s = str(value).strip()
    if re.fullmatch(r"\d{8}", s):
        return s
    try:
        return pd.to_datetime(s).strftime("%Y%m%d")
    except (ValueError, TypeError):
        return fallback


def is_missing(v):
    if v is None:
        return True
    if isinstance(v, (float, np.floating)):
        return bool(np.isnan(v))
    return False


def first_valid(values):
    for v in values:
        if not is_missing(v):
            return v
    return None


def _slice_to_list(s):
    return [np.nan if x is None else x for x in (s.start, s.stop, s.step)]


def to_array(v):
    """Convert a cell value to a numeric numpy array; None if missing, 'TEXT' if not numeric."""
    if is_missing(v):
        return None
    if isinstance(v, slice):
        v = _slice_to_list(v)
    elif isinstance(v, (tuple, list)) and any(isinstance(x, slice) for x in v):
        v = [_slice_to_list(x) if isinstance(x, slice) else x for x in v]
    if isinstance(v, str):
        return "TEXT"
    try:
        arr = np.asarray(v)
        if arr.dtype == object:
            arr = arr.astype(float)
        if arr.dtype.kind not in "biuf":
            return "TEXT"
        return arr
    except (TypeError, ValueError):
        return "TEXT"


def storage_dtype(arr):
    if arr.dtype.kind == "b":
        return np.bool_
    if arr.dtype.kind in "iu":
        return np.int32 if np.abs(arr).max(initial=0) < 2 ** 31 else np.int64
    return np.float32


def safe_key(name):
    return re.sub(r"[/\\]", "_", str(name))


def is_frame_column(col):
    """Columns of the pkl holding per-frame values rather than metadata."""
    if isinstance(col, (int, np.integer)):
        return True
    s = str(col)
    return s.isdigit() or s.startswith("NaN_col") or s.startswith("centroid_")


def to_saveable(values):
    """Numeric array if every value is a number, else an array of strings."""
    s = pd.Series(values, dtype=object)
    num = pd.to_numeric(s, errors="coerce")
    if num.notna().sum() == s.map(lambda v: not is_missing(v)).sum():
        return num.to_numpy(dtype=float)
    return np.array(["" if is_missing(v) else str(v) for v in values], dtype=object)


def grow(ds, n_cells, n_frames):
    """Resize a (cells, frames, ...) dataset so it is at least n_cells x n_frames."""
    new = (max(ds.shape[0], n_cells), max(ds.shape[1], n_frames)) + ds.shape[2:]
    if new != ds.shape:
        ds.resize(new)


# ============================================================================= feature writers
class FeatureStore:
    """Creates /features/<name> on first use and appends one position at a time."""

    def __init__(self, h5):
        self.h5 = h5
        self.grp = h5.require_group("features")
        self.kinds = {}        # name -> ("fixed", shape) | ("ragged", ndim, dtype) | ("text",)
        self.bad = {}          # name -> number of values with an unexpected shape

    def classify(self, name, values):
        arrays = []
        for v in values:
            a = to_array(v)
            if a is None:
                continue
            if isinstance(a, str):
                return ("text",)
            arrays.append(a)
            if len(arrays) >= 2000:
                break
        if not arrays:
            return None  # no values yet -> decide on a later position
        shapes = {a.shape for a in arrays}
        if len(shapes) == 1:
            return ("fixed", shapes.pop())
        dtype = storage_dtype(np.concatenate([a.ravel() for a in arrays]))
        return ("ragged", max(a.ndim for a in arrays), dtype)

    def create(self, name, kind):
        key = safe_key(name)
        if kind[0] == "fixed":
            shape = kind[1]
            ds = self.grp.create_dataset(key, shape=(0, 0) + shape, maxshape=(None, None) + shape,
                                         dtype="f4", fillvalue=np.nan, chunks=True, **COMPRESSION)
            ds.attrs["kind"] = "fixed"
            ds.attrs["value_shape"] = shape
        elif kind[0] == "ragged":
            g = self.grp.create_group(key)
            g.attrs["kind"] = "ragged"
            g.create_dataset("data", shape=(0,), maxshape=(None,), dtype=kind[2], chunks=True, **COMPRESSION)
            g.create_dataset("offsets", shape=(0, 0), maxshape=(None, None), dtype="i8",
                             fillvalue=-1, chunks=True, **COMPRESSION)
            g.create_dataset("shapes", shape=(0, 0, kind[1]), maxshape=(None, None, kind[1]), dtype="i4",
                             fillvalue=-1, chunks=True, **COMPRESSION)
        else:
            ds = self.grp.create_dataset(key, shape=(0, 0), maxshape=(None, None), dtype=STR_DTYPE,
                                         chunks=True, **COMPRESSION)
            ds.attrs["kind"] = "text"
        if key != name:
            self.grp[key].attrs["original_name"] = name

    def write(self, name, vals, c0):
        """vals: object array (n_frames, n_tracks) for the kept cells of one position."""
        if name not in self.kinds or self.kinds[name] is None:
            self.kinds[name] = self.classify(name, vals.ravel())
            if self.kinds[name] is None:
                return
            self.create(name, self.kinds[name])
        kind = self.kinds[name]
        node = self.grp[safe_key(name)]
        nf, n = vals.shape

        if kind[0] == "fixed":
            shape = kind[1]
            block = np.full((n, nf) + shape, np.nan, dtype=np.float32)
            if shape == ():
                block[:] = pd.DataFrame(vals).apply(pd.to_numeric, errors="coerce").to_numpy(float).T
            else:
                for fi in range(nf):
                    for ti in range(n):
                        a = to_array(vals[fi, ti])
                        if a is None:
                            continue
                        if isinstance(a, str) or a.shape != shape:
                            self.bad[name] = self.bad.get(name, 0) + 1
                            continue
                        block[ti, fi] = a
            grow(node, c0 + n, nf)
            node[c0:c0 + n, :nf] = block

        elif kind[0] == "ragged":
            ndim, dtype = kind[1], kind[2]
            offsets = np.full((n, nf), -1, dtype=np.int64)
            shapes = np.full((n, nf, ndim), -1, dtype=np.int32)
            chunks, pos = [], node["data"].shape[0]
            for ti in range(n):
                for fi in range(nf):
                    a = to_array(vals[fi, ti])
                    if a is None:
                        continue
                    if isinstance(a, str):
                        self.bad[name] = self.bad.get(name, 0) + 1
                        continue
                    shp = a.shape if a.ndim == ndim else (a.size,) + (1,) * (ndim - 1)
                    offsets[ti, fi] = pos
                    shapes[ti, fi, :len(shp)] = shp
                    chunks.append(a.ravel().astype(dtype))
                    pos += a.size
            if chunks:
                data = np.concatenate(chunks)
                ds = node["data"]
                start = ds.shape[0]
                ds.resize((start + data.size,))
                ds[start:] = data
            grow(node["offsets"], c0 + n, nf)
            grow(node["shapes"], c0 + n, nf)
            node["offsets"][c0:c0 + n, :nf] = offsets
            node["shapes"][c0:c0 + n, :nf] = shapes

        else:  # text
            block = np.array([["" if is_missing(vals[fi, ti]) else str(vals[fi, ti]) for fi in range(nf)]
                              for ti in range(n)], dtype=object)
            grow(node, c0 + n, nf)
            node[c0:c0 + n, :nf] = block

    def finalize(self, n_cells, n_frames):
        """Make every feature exactly (n_cells, n_frames, ...); missing parts keep their fill value."""
        for name, kind in self.kinds.items():
            if kind is None:
                continue
            node = self.grp[safe_key(name)]
            targets = [node["offsets"], node["shapes"]] if kind[0] == "ragged" else [node]
            for ds in targets:
                ds.resize((n_cells, n_frames) + ds.shape[2:])


# ============================================================================= main
def parse_arguments():
    p = argparse.ArgumentParser(description="Aggregate all position feature-book JSONs of an experiment "
                                            "into one HDF5 file (valid cells only, all frames, all features).")
    p.add_argument("--experiment_folder",default = "/mnt/nas/02_Analyzed_data/Image_analysis/2023/20230427_LCM_HelaJR2_BB1_ICRP_TRAIL_granules", help="Experiment folder containing one sub-folder per position")
    p.add_argument("--output_folder",default = "/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/Database/Publication/LCMs/test" , help="Where to save the .h5 (a copy is also saved in the experiment folder)")
    p.add_argument("--pkl", default=None, help="Use this pkl instead of the most corrected one")
    return p.parse_args()


def convert_experiment(experiment_folder, output_folder, pkl=None):
    """
    Convert one experiment folder to <output_folder>/<experiment_name>.h5 and copy it into the
    experiment folder. Raises RuntimeError on problems. Returns a dict summarising the conversion.
    """
    exp_folder = os.path.abspath(experiment_folder.rstrip("/"))
    exp_name = os.path.basename(exp_folder)
    os.makedirs(output_folder, exist_ok=True)

    from json_any.task.storage import LoadFromJSON

    books, end_frame = find_feature_books(exp_folder)
    if not books:
        raise RuntimeError(f"No */json/feature-book.json* found in {exp_folder}")
    print(f"Experiment : {exp_name}")
    print(f"EndFrame   : {end_frame}")
    print(f"Positions  : {len(books)}")

    pkl_path = pkl
    pkl_is_corrected = pkl_path is not None and "corrected" in os.path.basename(pkl_path)
    if pkl_path is None:
        pkl_path, pkl_is_corrected, candidates = find_corrected_pkl(exp_folder, end_frame)
        if pkl_path is None:
            raise RuntimeError(f"No .pkl found in {exp_folder}")
        print(f"pkl files  : {[os.path.basename(c) for c in candidates]}")
    print(f"Using pkl  : {os.path.basename(pkl_path)}")
    if not pkl_is_corrected:
        print("\n" + "!" * 70)
        print("WARNING: no '*corrected*.pkl' found. The death times saved as 'corrected_death_time'")
        print("come from an UNCORRECTED pkl. Run the death-time correction first if you need it.")
        print("!" * 70 + "\n")

    pkl_df = pd.read_pickle(pkl_path)
    if PKL_CELL_ID not in pkl_df.columns or PKL_DEATH_TIME not in pkl_df.columns:
        raise RuntimeError(f"The pkl must contain '{PKL_CELL_ID}' and '{PKL_DEATH_TIME}' columns.")
    meta_cols = [c for c in pkl_df.columns if not is_frame_column(c) and c != PKL_DEATH_TIME]
    pkl_df["_cell_key"] = pkl_df[PKL_CELL_ID].map(norm_id)
    if "result_folder" in pkl_df.columns:
        pkl_df["_folder_key"] = pkl_df["result_folder"].map(lambda p: os.path.basename(os.path.normpath(str(p))))
    if "Position" in pkl_df.columns:
        pkl_df["_pos_key"] = pkl_df["Position"].map(norm_position)
    exp_date = (re.match(r"(\d{8})", exp_name) or [None, "unknown"])[1]

    out_path = os.path.join(output_folder, f"{exp_name}.h5")
    tmp_path = out_path + ".tmp"
    cells = {k: [] for k in ("uids", "position", "track_label", "original_death_time", "corrected_death_time")}
    meta = {c: [] for c in meta_cols}
    n_cells, n_frames, frames = 0, 0, None
    dropped_invalid, dropped_not_in_pkl = 0, 0

    try:
        h5 = h5py.File(tmp_path, "w")
    except OSError as e:
        raise RuntimeError(f"Cannot create {tmp_path}: {e}")
    try:
        store = FeatureStore(h5)

        for pos_folder, book in tqdm(books.items(), desc="Positions"):
            df = LoadFromJSON(book)
            folder_name = os.path.basename(pos_folder)
            pos_label = parse_position(folder_name)

            # pkl rows of this position
            if "_folder_key" in pkl_df.columns and (pkl_df["_folder_key"] == folder_name).any():
                pos_rows = pkl_df[pkl_df["_folder_key"] == folder_name]
            elif "_pos_key" in pkl_df.columns:
                pos_rows = pkl_df[pkl_df["_pos_key"] == norm_position(pos_label)]
            else:
                pos_rows = pkl_df.iloc[0:0]
            rows = {r["_cell_key"]: r for _, r in pos_rows.iterrows()}

            # keep only cells with a valid corrected death time
            tracks = []
            for t in df.columns.get_level_values("Track Label").unique():
                r = rows.get(norm_id(t))
                if r is None:
                    dropped_not_in_pkl += 1
                elif is_missing(r[PKL_DEATH_TIME]):
                    dropped_invalid += 1
                else:
                    tracks.append(t)
            if not tracks:
                continue

            nf = len(df.index)
            if nf > n_frames:
                n_frames, frames = nf, df.index.to_numpy()

            feature_names = df.columns.get_level_values(0).unique()
            for name in feature_names:
                if name == JSON_DEATH_TIME:
                    continue
                sub = df[name]
                if isinstance(sub, pd.Series):
                    sub = sub.to_frame()
                store.write(name, sub.reindex(columns=tracks).to_numpy(dtype=object), n_cells)

            for t in tracks:
                r = rows[norm_id(t)]
                odt = first_valid(df[JSON_DEATH_TIME][t].to_numpy()) \
                    if JSON_DEATH_TIME in feature_names and t in df[JSON_DEATH_TIME].columns else None
                pos = r["Position"] if "Position" in r else pos_label
                date = format_date(r["Date"] if "Date" in r else None, exp_date)
                cells["uids"].append(f"{date}_{pos}_{norm_id(t)}")
                cells["position"].append(str(pos))
                cells["track_label"].append(norm_id(t))
                cells["original_death_time"].append(float(odt) if odt is not None and np.isscalar(odt) else np.nan)
                cells["corrected_death_time"].append(float(r[PKL_DEATH_TIME]))
                for c in meta_cols:
                    meta[c].append(r[c])
            n_cells += len(tracks)

        if n_cells == 0:
            raise RuntimeError("No valid cells found (no cell has a non-NaN corrected death time).")

        store.finalize(n_cells, n_frames)
        h5.create_dataset("frames", data=frames)
        cg = h5.create_group("cells")
        for k in ("uids", "position", "track_label"):
            cg.create_dataset(k, data=np.array(cells[k], dtype=object), dtype=STR_DTYPE)
        cg.create_dataset("original_death_time", data=np.array(cells["original_death_time"]))
        cg.create_dataset("corrected_death_time", data=np.array(cells["corrected_death_time"]))
        cg["original_death_time"].attrs["source"] = "'death time' feature of the JSON feature-books"
        cg["corrected_death_time"].attrs["source"] = os.path.basename(pkl_path)
        mg = cg.create_group("meta")
        for c in meta_cols:
            arr = to_saveable(meta[c])
            if arr.dtype == object:
                mg.create_dataset(safe_key(c), data=arr, dtype=STR_DTYPE)
            else:
                mg.create_dataset(safe_key(c), data=arr)

        h5.attrs["experiment_folder"] = exp_folder
        h5.attrs["pkl"] = pkl_path
        h5.attrs["pkl_is_corrected"] = bool(pkl_is_corrected)
        h5.attrs["end_frame"] = -1 if end_frame is None else end_frame
        h5.attrs["feature_books"] = json.dumps(list(books.values()))
        h5.attrs["created"] = datetime.now().isoformat(timespec="seconds")
        h5.attrs["cells_dropped_invalid_death_time"] = dropped_invalid
        h5.attrs["cells_dropped_not_in_pkl"] = dropped_not_in_pkl
        kinds = {n: k[0] for n, k in store.kinds.items() if k is not None}
        empty = [n for n, k in store.kinds.items() if k is None]
        h5.close()
    except BaseException:
        h5.close()
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise

    os.replace(tmp_path, out_path)
    exp_copy = os.path.join(exp_folder, f"{exp_name}.h5")
    if os.path.abspath(exp_copy) != os.path.abspath(out_path):
        shutil.copy2(out_path, exp_copy)

    print("\n" + "=" * 70)
    print(f"Cells kept       : {n_cells}")
    print(f"Cells dropped    : {dropped_invalid} invalid corrected death time, {dropped_not_in_pkl} not in pkl")
    print(f"Frames           : {n_frames}")
    print(f"Features         : {len(kinds)}")
    for kind in ("fixed", "ragged", "text"):
        names = [n for n, k in kinds.items() if k == kind]
        if names:
            print(f"  {kind:<7} ({len(names)}): {names}")
    if empty:
        print(f"  never had a value (not saved): {empty}")
    if store.bad:
        print(f"WARNING: values with an unexpected shape were left empty: {store.bad}")
    print(f"File size        : {os.path.getsize(out_path) / 1024 ** 2:.1f} MB")
    print(f"Saved            : {out_path}")
    if os.path.abspath(exp_copy) != os.path.abspath(out_path):
        print(f"Copy             : {exp_copy}")

    return {
        "experiment": exp_name,
        "h5": out_path,
        "experiment_copy": exp_copy,
        "pkl": os.path.basename(pkl_path),
        "pkl_is_corrected": bool(pkl_is_corrected),
        "end_frame": end_frame,
        "positions": len(books),
        "cells_kept": n_cells,
        "cells_dropped_invalid": dropped_invalid,
        "cells_dropped_not_in_pkl": dropped_not_in_pkl,
        "frames": n_frames,
        "size_mb": round(os.path.getsize(out_path) / 1024 ** 2, 1),
    }


def main():
    args = parse_arguments()
    try:
        convert_experiment(args.experiment_folder, args.output_folder, pkl=args.pkl)
    except RuntimeError as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
