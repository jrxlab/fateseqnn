#!/usr/bin/env python3
"""
Cross-check the pkl, the .h5 and the JSON feature-books of one experiment.

Checks
  1. pkl       : the pkl recorded in the h5 is the one that would be chosen today (most corrected)
  2. cells     : every valid cell of the pkl is in the h5, and the h5 has no invalid / unknown cells
  3. death time: h5 corrected_death_time == pkl 'Death Time'
                 h5 original_death_time  == JSON 'death time'
                 (+ how many cells the correction changed)
  4. features  : the pkl 'Feature' name(s) exist in the JSON and in the h5
                 every JSON feature is in the h5 (except 'death time', stored as original_death_time)
  5. values    : the trajectory stored in the pkl (frame columns) == the same feature in the h5

Usage:
    python verify_experiment.py <experiment_folder>
    python verify_experiment.py <experiment_folder> --h5 /other/place/experiment.h5
    python verify_experiment.py <experiment_folder> --csv per_cell_check.csv   # save the per-cell table
    python verify_experiment.py <experiment_folder> --no-json                  # skip loading the JSONs (faster)
"""

import argparse
import os
import sys

import h5py
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from json_to_h5 import (JSON_DEATH_TIME, PKL_CELL_ID, PKL_DEATH_TIME,  # noqa: E402
                        find_corrected_pkl, find_feature_books, first_valid, is_frame_column,
                        load_cells, norm_id, norm_position, parse_position, safe_key)

OK, BAD, WARN = "  [OK]  ", "  [FAIL]", "  [WARN]"


class Checker:
    def __init__(self):
        self.fails, self.warns = [], []

    def ok(self, msg):
        print(f"{OK} {msg}")

    def fail(self, msg):
        print(f"{BAD} {msg}")
        self.fails.append(msg)

    def warn(self, msg):
        print(f"{WARN} {msg}")
        self.warns.append(msg)

    def check(self, cond, ok_msg, fail_msg, warn_only=False):
        if cond:
            self.ok(ok_msg)
        elif warn_only:
            self.warn(fail_msg)
        else:
            self.fail(fail_msg)


def section(title):
    print("\n" + "-" * 80)
    print(title)
    print("-" * 80)


def same(a, b, rtol=1e-5, atol=1e-6):
    """Element-wise equality that treats NaN == NaN and inf == inf."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return np.isclose(a, b, rtol=rtol, atol=atol, equal_nan=True)


def cell_key_pkl(row, use_folder):
    loc = os.path.basename(os.path.normpath(str(row["result_folder"]))) if use_folder \
        else norm_position(row["Position"])
    return loc, norm_id(row[PKL_CELL_ID])


def show_examples(df, cols, n=10):
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(df[cols].head(n).to_string(index=False))
    if len(df) > n:
        print(f"      ... {len(df) - n} more")


def main():
    p = argparse.ArgumentParser(description="Cross-check pkl, h5 and JSON feature-books of one experiment.")
    p.add_argument("--experiment_folder", default = "/mnt/nas/02_Analyzed_data/Image_analysis/2026/20260203_LCM_MiaPaca2_BB6_TRAIL")
    p.add_argument("--h5", default=None, help="h5 to check (default: <experiment>/<experiment>.h5)")
    p.add_argument("--csv", default=None, help="Save the per-cell comparison table to this csv")
    p.add_argument("--no-json", dest="use_json", action="store_false", help="Do not load the JSON feature-books")
    args = p.parse_args()

    exp = os.path.abspath(args.experiment_folder.rstrip("/"))
    name = os.path.basename(exp)
    h5_path = args.h5 or os.path.join(exp, f"{name}.h5")
    c = Checker()

    print("=" * 80)
    print(f"Experiment : {exp}")
    print(f"h5         : {h5_path}")
    print("=" * 80)
    if not os.path.isfile(h5_path):
        sys.exit(f"h5 not found: {h5_path}")

    # ------------------------------------------------------------------ 1. pkl
    section("1. pkl used")
    books, end_frame = find_feature_books(exp)
    chosen_now, corrected_now, candidates = find_corrected_pkl(exp, end_frame)
    with h5py.File(h5_path, "r") as f:
        pkl_in_h5 = str(f.attrs.get("pkl", ""))
        h5_corrected = bool(f.attrs.get("pkl_is_corrected", False))
        h5_features = {f["features"][k].attrs.get("original_name", k) for k in f["features"]}
        frames_h5 = f["frames"][:]
    print(f"  pkl files in folder : {[os.path.basename(x) for x in candidates]}")
    print(f"  pkl stored in h5    : {os.path.basename(pkl_in_h5)}  (corrected: {h5_corrected})")
    print(f"  pkl chosen today    : {os.path.basename(chosen_now) if chosen_now else None}  "
          f"(corrected: {corrected_now})")
    c.check(os.path.isfile(pkl_in_h5), "pkl stored in the h5 still exists", f"pkl stored in the h5 is missing: {pkl_in_h5}")
    c.check(chosen_now is not None and os.path.abspath(pkl_in_h5) == os.path.abspath(chosen_now),
            "h5 was built from the pkl that would be chosen today",
            "h5 was built from a DIFFERENT pkl than the one chosen today (new correction since? re-run json_to_h5)")
    c.check(h5_corrected, "pkl is a corrected one", "pkl used is NOT corrected")
    pkl_path = pkl_in_h5 if os.path.isfile(pkl_in_h5) else chosen_now
    if pkl_path is None:
        sys.exit("No pkl to compare with.")
    pkl = pd.read_pickle(pkl_path)
    print(f"  comparing with      : {os.path.basename(pkl_path)}  ({len(pkl)} rows)")

    # ------------------------------------------------------------------ 2. cells
    section("2. Cells (pkl vs h5)")
    cells = load_cells(h5_path)
    use_folder = "result_folder" in pkl.columns and "result_folder" in cells.columns
    pkl = pkl.copy()
    pkl["_key"] = [cell_key_pkl(r, use_folder) for _, r in pkl.iterrows()]
    if use_folder:
        cells["_key"] = [(os.path.basename(os.path.normpath(str(rf))), norm_id(t))
                         for rf, t in zip(cells["result_folder"], cells["track_label"])]
    else:
        cells["_key"] = [(norm_position(pp), norm_id(t)) for pp, t in zip(cells["position"], cells["track_label"])]
    print(f"  matching cells by   : {'position folder' if use_folder else 'Position'} + cell id")

    dup_pkl = pkl["_key"].duplicated().sum()
    c.check(dup_pkl == 0, "no duplicated cells in the pkl", f"{dup_pkl} duplicated cells in the pkl")
    dup_h5 = cells["_key"].duplicated().sum()
    c.check(dup_h5 == 0, "no duplicated cells in the h5", f"{dup_h5} duplicated cells in the h5")

    pkl_valid = pkl[pkl[PKL_DEATH_TIME].notna()]
    pkl_keys, valid_keys, h5_keys = set(pkl["_key"]), set(pkl_valid["_key"]), set(cells["_key"])
    print(f"  pkl: {len(pkl)} cells, {len(pkl_valid)} valid   |   h5: {len(cells)} cells")
    missing = valid_keys - h5_keys
    extra_unknown = h5_keys - pkl_keys
    extra_invalid = (h5_keys & pkl_keys) - valid_keys
    c.check(not missing, "every valid pkl cell is in the h5", f"{len(missing)} valid pkl cells are missing from the h5")
    c.check(not extra_unknown, "every h5 cell exists in the pkl", f"{len(extra_unknown)} h5 cells are not in the pkl")
    c.check(not extra_invalid, "no invalid (NaN death time) cell in the h5",
            f"{len(extra_invalid)} h5 cells have a NaN death time in the pkl")
    if missing:
        print(f"      missing (location, cell): {sorted(missing)[:10]}{' ...' if len(missing) > 10 else ''}")

    # ------------------------------------------------------------------ 3. death times
    section("3. Death times")
    merged = cells.merge(pkl[["_key", PKL_DEATH_TIME]].rename(columns={PKL_DEATH_TIME: "pkl_death_time"}),
                         on="_key", how="left")
    eq = same(merged["corrected_death_time"], merged["pkl_death_time"])
    merged["corrected_matches_pkl"] = eq
    n_bad = int((~eq).sum())
    c.check(n_bad == 0, f"h5 corrected_death_time == pkl 'Death Time' for all {len(merged)} cells",
            f"{n_bad} cells: h5 corrected_death_time != pkl 'Death Time'")
    if n_bad:
        show_examples(merged[~eq], ["uids", "corrected_death_time", "pkl_death_time"])

    # a newer correction exists: how different is it from what is in the h5?
    if chosen_now is not None and os.path.abspath(chosen_now) != os.path.abspath(pkl_path):
        newer = pd.read_pickle(chosen_now)
        newer["_key"] = [cell_key_pkl(r, use_folder) for _, r in newer.iterrows()]
        dt_new = merged["_key"].map(dict(zip(newer["_key"], newer[PKL_DEATH_TIME])))
        diff_new = ~same(merged["corrected_death_time"], dt_new)
        c.check(not diff_new.any(),
                f"newer pkl {os.path.basename(chosen_now)} has the same death times as the h5",
                f"{int(diff_new.sum())} cells have a different death time in the newer pkl "
                f"{os.path.basename(chosen_now)} -> re-run json_to_h5")
        if diff_new.any():
            tmp = merged.assign(newer_pkl_death_time=dt_new)[diff_new]
            show_examples(tmp, ["uids", "corrected_death_time", "newer_pkl_death_time"])
        newly_invalid = set(merged["_key"]) & set(newer.loc[newer[PKL_DEATH_TIME].isna(), "_key"])
        newly_valid = set(newer.loc[newer[PKL_DEATH_TIME].notna(), "_key"]) - set(merged["_key"])
        if newly_invalid or newly_valid:
            c.fail(f"newer pkl: {len(newly_invalid)} h5 cells became invalid, "
                   f"{len(newly_valid)} valid cells are not in the h5")

    changed = ~same(merged["corrected_death_time"], merged["original_death_time"])
    print(f"  correction changed the death time of {int(changed.sum())} / {len(merged)} cells "
          f"(original_death_time vs corrected_death_time)")
    if changed.any():
        show_examples(merged[changed], ["uids", "original_death_time", "corrected_death_time"], n=5)

    # ------------------------------------------------------------------ JSON
    json_features, json_dt = None, {}
    if args.use_json:
        section("Loading JSON feature-books")
        from json_any.task.storage import LoadFromJSON
        json_features = set()
        for i, (pos_folder, book) in enumerate(books.items(), 1):
            print(f"  [{i}/{len(books)}] {os.path.basename(pos_folder)}", flush=True)
            df = LoadFromJSON(book)
            json_features |= set(df.columns.get_level_values(0).unique())
            loc = os.path.basename(pos_folder) if use_folder else norm_position(parse_position(os.path.basename(pos_folder)))
            if JSON_DEATH_TIME in df.columns.get_level_values(0):
                for t in df[JSON_DEATH_TIME].columns:
                    v = first_valid(df[JSON_DEATH_TIME][t].to_numpy())
                    json_dt[(loc, norm_id(t))] = float(v) if v is not None and np.isscalar(v) else np.nan

        section("3b. Original death time (h5 vs JSON)")
        merged["json_death_time"] = merged["_key"].map(json_dt)
        not_found = merged["json_death_time"].isna() & ~merged["_key"].isin(json_dt.keys())
        c.check(not not_found.any(), "every h5 cell exists in the JSON", f"{int(not_found.sum())} h5 cells not found in the JSON")
        eq_o = same(merged["original_death_time"], merged["json_death_time"])
        n_bad_o = int((~eq_o & ~not_found).sum())
        c.check(n_bad_o == 0, "h5 original_death_time == JSON 'death time' for all cells",
                f"{n_bad_o} cells: h5 original_death_time != JSON 'death time'")
        if n_bad_o:
            show_examples(merged[~eq_o & ~not_found], ["uids", "original_death_time", "json_death_time"])

    # ------------------------------------------------------------------ 4. feature names
    section("4. Feature names")
    pkl_feats = sorted(pkl["Feature"].dropna().astype(str).unique()) if "Feature" in pkl.columns else []
    print(f"  pkl 'Feature'       : {pkl_feats if pkl_feats else '(no Feature column)'}")
    print(f"  h5 features         : {len(h5_features)}")
    if json_features is not None:
        print(f"  JSON features       : {len(json_features)}")
        for feat in pkl_feats:
            c.check(feat in json_features, f"pkl feature {feat!r} is in the JSON",
                    f"pkl feature {feat!r} is NOT in the JSON")
        expected = json_features - {JSON_DEATH_TIME}
        not_in_h5 = sorted(expected - h5_features)
        not_in_json = sorted(h5_features - expected)
        c.check(not not_in_h5, f"all {len(expected)} JSON features are in the h5",
                f"JSON features missing from the h5: {not_in_h5}")
        c.check(not not_in_json, "the h5 has no feature that is not in the JSON",
                f"h5 features not in the JSON: {not_in_json}")
    for feat in pkl_feats:
        c.check(feat in h5_features, f"pkl feature {feat!r} is in the h5", f"pkl feature {feat!r} is NOT in the h5")

    # ------------------------------------------------------------------ 5. values
    section("5. Trajectory values (pkl frame columns vs h5)")
    frame_cols = [col for col in pkl.columns if is_frame_column(col) and str(col).isdigit()]
    frame_cols = sorted(frame_cols, key=lambda x: int(x))
    if not pkl_feats or not frame_cols:
        c.warn("no 'Feature' column or no frame columns in the pkl: values not compared")
    else:
        pkl_by_key = {k: r for k, (_, r) in zip(pkl["_key"], pkl.iterrows())}
        frame_pos = {int(fr): i for i, fr in enumerate(frames_h5)}
        n_cells_bad, n_compared, worst = 0, 0, []
        with h5py.File(h5_path, "r") as f:
            for feat in pkl_feats:
                key = safe_key(feat)
                if key not in f["features"] or f["features"][key].attrs.get("kind") != "fixed" \
                        or f["features"][key].ndim != 2:
                    c.warn(f"{feat!r}: not a scalar feature in the h5, values not compared")
                    continue
                data = f["features"][key][:]
                for i, k in enumerate(cells["_key"]):
                    row = pkl_by_key.get(k)
                    if row is None:
                        continue
                    if "Feature" in row and str(row["Feature"]) != feat:
                        continue
                    cols = [fc for fc in frame_cols if int(fc) in frame_pos]
                    a = row[cols].to_numpy(dtype=float)
                    b = data[i, [frame_pos[int(fc)] for fc in cols]].astype(float)
                    n_compared += 1
                    mismatch = ~same(a, b, rtol=1e-4, atol=1e-6)  # h5 stores float32
                    if mismatch.any():
                        n_cells_bad += 1
                        worst.append((cells["uids"][i], int(mismatch.sum()), len(cols)))
        if n_compared:
            c.check(n_cells_bad == 0, f"pkl trajectory == h5 values for all {n_compared} compared cells",
                    f"{n_cells_bad} / {n_compared} cells have different values in the pkl and the h5")
            for uid, nb, nt in worst[:10]:
                print(f"      {uid}: {nb}/{nt} frames differ")

    # ------------------------------------------------------------------ summary
    if args.csv:
        merged.drop(columns=["_key"]).to_csv(args.csv, index=False)
        print(f"\nPer-cell table saved to {args.csv}")
    print("\n" + "=" * 80)
    if c.fails:
        print(f"RESULT: {len(c.fails)} check(s) FAILED, {len(c.warns)} warning(s)")
        for m in c.fails:
            print(f"  - {m}")
    else:
        print(f"RESULT: all checks passed ({len(c.warns)} warning(s))")
    print("=" * 80)
    return 1 if c.fails else 0


if __name__ == "__main__":
    code = main()
    if code:
        sys.exit(code)
