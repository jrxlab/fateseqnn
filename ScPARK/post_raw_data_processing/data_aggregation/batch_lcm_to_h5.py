#!/usr/bin/env python3
"""
Convert every LCM experiment listed (by date) in an xlsx to HDF5 with json_to_h5.

For each date in the 'Date' column of the xlsx:
  - find the experiment folders named  <YYYYMMDD>_LCM_<CellLine>_<Clone>...
    (experiments named ..._LCMM_... are ignored)
  - normalise the cell line name (PANC/Panc01/PANCKC8 -> PANC-1, MiaPacaII -> MIA-PaCa-2, ...)
  - run json_to_h5 on each experiment:
        <experiment>/<experiment>.h5                         copy in the experiment folder
        <output_folder>/<CellLine>/<experiment>.h5           grouped by cell line
  - the input xlsx is copied to <output_folder>/
  - <output_folder>/conversion_report.csv  : one row per experiment of the last run
  - <output_folder>/batch_runs.log         : everything printed, appended at every run (dry runs too)
  - at the end the structure of the last .h5 written is printed

Experiments are converted in parallel (--workers, default 20). The detailed output of each one is
written to <output_folder>/logs/<experiment>.log and appended to batch_runs.log.

Usage (xlsx and output folder default to DEFAULT_XLSX / DEFAULT_OUTPUT below):
    python batch_lcm_to_h5.py                                   # DRY RUN (default): list what would be done
    python batch_lcm_to_h5.py --no-dry_run                      # convert, 20 experiments at a time
    python batch_lcm_to_h5.py --no-dry_run --skip_existing      # don't redo finished ones
    python batch_lcm_to_h5.py --no-dry_run --workers 10
    python batch_lcm_to_h5.py --xlsx other.xlsx --output_folder /other/out --no-dry_run
"""

import argparse
import glob
import io
import multiprocessing as mp
import os
import re
import shutil
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime

import h5py
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from json_to_h5 import (convert_experiment, find_corrected_pkl,  # noqa: E402
                        find_feature_books, print_h5_structure)

DEFAULT_DATA_ROOT = "/mnt/nas/02_Analyzed_data/Image_analysis"
DEFAULT_XLSX = "/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/Database/Publication/filter_criteria_add_MIAPACA.xlsx"
DEFAULT_OUTPUT = ("/home/jrxlab/Workspace/01-Software/2025_fateNN_publication/FateSeqNN_20250725/fateseqnn/"
                  "Database/Publication/LCMs")
# <date>_LCM_<cell line>_...   "_LCM_" (underscores on both sides) never matches "_LCMM_"
LCM_PATTERN = re.compile(r"^(?P<date>\d{8})_LCM_(?P<cell_line>[^_]+)")

# Canonical cell-line names. A raw name matches when, upper-cased and stripped of '-', '_', '.', ' ',
# it STARTS WITH one of the prefixes (so PANC01, PANCKC8, SW837MM10, HelaJR2 ... are all recognised).
CELL_LINES = [
    ("MIA-PaCa-2", ("MIAPACA",)),
    ("HPAF-II", ("HPAF",)),
    ("PANC-1", ("PANC",)),
    ("SW-837", ("SW837",)),
    ("DLD-1", ("DLD",)),
    ("HeLa", ("HELA",)),
]


def canonical_cell_line(raw):
    """Return (canonical name, recognised?)."""
    key = re.sub(r"[-_.\s]", "", str(raw)).upper()
    for name, prefixes in CELL_LINES:
        if key.startswith(prefixes):
            return name, True
    return str(raw), False


# ============================================================================= logging
class Tee:
    """Write to the console and to a log file (progress bars with '\\r' are kept out of the log)."""

    def __init__(self, stream, log):
        self.stream, self.log = stream, log

    def write(self, text):
        self.stream.write(text)
        if "\r" not in text:
            self.log.write(text)
            self.log.flush()

    def flush(self):
        self.stream.flush()
        self.log.flush()

    def isatty(self):
        return getattr(self.stream, "isatty", lambda: False)()


def start_log(output_folder, argv):
    os.makedirs(output_folder, exist_ok=True)
    log_path = os.path.join(output_folder, "batch_runs.log")
    log = open(log_path, "a", encoding="utf-8")
    sys.stdout = Tee(sys.__stdout__, log)
    sys.stderr = Tee(sys.__stderr__, log)
    print("\n" + "=" * 90)
    print(f"RUN {datetime.now().isoformat(timespec='seconds')}")
    print(f"Command: {' '.join(argv)}")
    print("=" * 90)
    return log, log_path


def stop_log(log):
    sys.stdout.flush()
    sys.stdout, sys.stderr = sys.__stdout__, sys.__stderr__
    log.close()


# ============================================================================= finding experiments
def read_dates(xlsx_path, date_column="Date"):
    """Return [(YYYYMMDD, xlsx row)], one per date."""
    df = pd.read_excel(xlsx_path)
    if date_column not in df.columns:
        raise SystemExit(f"Column '{date_column}' not found in {xlsx_path}. Columns: {list(df.columns)}")
    dates = pd.to_datetime(df[date_column], errors="coerce")
    bad = df.loc[dates.isna() & df[date_column].notna(), date_column].tolist()
    if bad:
        print(f"WARNING: could not read these dates, skipped: {bad}")
    seen, out = set(), []
    for i, d in dates.dropna().items():
        key = d.strftime("%Y%m%d")
        if key not in seen:
            seen.add(key)
            out.append((key, df.loc[i]))
    return out


def find_lcm_experiments(data_root, date):
    """Folders <date>_LCM_... directly in data_root or one level below (year folders)."""
    hits = set()
    for pattern in (os.path.join(data_root, f"{date}_LCM_*"), os.path.join(data_root, "*", f"{date}_LCM_*")):
        for path in glob.glob(pattern):
            if os.path.isdir(path) and LCM_PATTERN.match(os.path.basename(path)):
                hits.add(os.path.abspath(path))
    return sorted(hits)


def pkl_that_would_be_used(exp):
    """Same choice json_to_h5 makes, without converting anything."""
    try:
        books, end_frame = find_feature_books(exp)
        pkl, corrected, _ = find_corrected_pkl(exp, end_frame)
        if pkl is None:
            return "NO PKL FOUND", len(books)
        return os.path.basename(pkl) + ("" if corrected else "   <-- NOT corrected"), len(books)
    except Exception as e:  # never stop the dry run
        return f"error: {e}", 0


# ============================================================================= worker
def convert_one(entry, exp, cell_dir, log_dir):
    """
    Runs in a separate process: convert one experiment, capture everything it prints into
    <log_dir>/<experiment>.log and return the report row (with the captured text in '_log').
    """
    buf = io.StringIO()
    sys.stdout = sys.stderr = buf  # keep the 20 workers from writing over each other on the console
    try:
        summary = convert_experiment(exp, cell_dir)
        with h5py.File(summary["h5"], "r") as f:  # read back what is stored in the file
            pkl_in_h5 = str(f.attrs["pkl"])
        print(f"pkl stored in h5 : {pkl_in_h5}")
        result = {**entry, "status": "ok", **summary, "pkl_in_h5": pkl_in_h5}
    except Exception as e:
        traceback.print_exc()
        result = {**entry, "status": f"FAILED: {e}"}
    finally:
        sys.stdout, sys.stderr = sys.__stdout__, sys.__stderr__
    text = "\n".join(line.split("\r")[-1] for line in buf.getvalue().splitlines()) + "\n"  # drop progress bars
    with open(os.path.join(log_dir, f"{entry['experiment']}.log"), "w", encoding="utf-8") as fh:
        fh.write(f"{datetime.now().isoformat(timespec='seconds')}  {exp}\n{text}")
    result["_log"] = text
    return result


# ============================================================================= main
def run(args):
    if not os.path.isfile(args.xlsx):
        raise SystemExit(f"xlsx not found: {args.xlsx}")
    if not os.path.isdir(args.data_root):
        raise SystemExit(f"data_root not found: {args.data_root}")

    dates = read_dates(args.xlsx, args.date_column)
    print(f"{len(dates)} date(s) in {os.path.basename(args.xlsx)}")
    print(f"Searching in {args.data_root}\n")

    # ---- match dates to experiment folders
    jobs, report, unknown = [], [], set()
    for date, row in dates:
        exps = find_lcm_experiments(args.data_root, date)
        if not exps:
            print(f"  {date}: no LCM experiment found")
            report.append({"date": date, "status": "no LCM experiment found"})
            continue
        for exp in exps:
            name = os.path.basename(exp)
            raw = LCM_PATTERN.match(name).group("cell_line")
            cell_line, known = canonical_cell_line(raw)
            if not known:
                unknown.add(raw)
            pkl, n_pos = pkl_that_would_be_used(exp)
            flag = "" if known else "   <-- UNKNOWN cell line, folder name kept"
            print(f"  {date}: {name}")
            print(f"            cell line {raw!r} -> {cell_line}{flag}")
            print(f"            {n_pos} position(s), pkl: {pkl}")
            xlsx_line = row.get("Cell Line")
            if isinstance(xlsx_line, str) and xlsx_line.strip():
                xlsx_canon, _ = canonical_cell_line(xlsx_line)
                if xlsx_canon != cell_line:
                    print(f"            NOTE: xlsx 'Cell Line' is {xlsx_line!r} ({xlsx_canon}); folder name is used")
            jobs.append((date, raw, cell_line, exp))

    print(f"\n{len(jobs)} experiment(s) found:")
    for cl, n in pd.Series([j[2] for j in jobs]).value_counts().items():
        print(f"  {cl:<12} {n}")
    if unknown:
        print(f"WARNING: unrecognised cell lines (add them to CELL_LINES): {sorted(unknown)}")

    if args.dry_run:
        print("\nDry run: nothing converted. Add --no-dry_run to convert.")
        return

    # ---- copy of the xlsx
    shutil.copy2(args.xlsx, os.path.join(args.output_folder, os.path.basename(args.xlsx)))

    # ---- convert, args.workers experiments at a time
    todo = []
    for date, raw, cell_line, exp in jobs:
        name = os.path.basename(exp)
        cell_dir = os.path.join(args.output_folder, cell_line)
        target = os.path.join(cell_dir, f"{name}.h5")
        entry = {"date": date, "cell_line": cell_line, "cell_line_in_folder": raw, "experiment": name}
        if args.skip_existing and os.path.isfile(target):
            print(f"Already done, skipped: {name}")
            report.append({**entry, "status": "skipped (exists)", "h5": target})
        else:
            todo.append((entry, exp, cell_dir))

    n_workers = max(1, min(args.workers, len(todo)))
    log_dir = os.path.join(args.output_folder, "logs")
    os.makedirs(log_dir, exist_ok=True)
    print(f"\nConverting {len(todo)} experiment(s) with {n_workers} parallel worker(s). "
          f"Detailed output of each experiment: {log_dir}/<experiment>.log\n")

    last_h5, done = None, 0
    ctx = mp.get_context("fork")  # Linux: workers inherit the loaded modules
    with ProcessPoolExecutor(max_workers=n_workers, mp_context=ctx) as pool:
        futures = {pool.submit(convert_one, entry, exp, cell_dir, log_dir): entry for entry, exp, cell_dir in todo}
        for fut in as_completed(futures):
            done += 1
            entry = futures[fut]
            try:
                result = fut.result()
            except Exception as e:  # the worker process itself crashed (e.g. out of memory)
                result = {**entry, "status": f"FAILED: worker crashed: {e!r}"}
            report.append(result)
            if result["status"] == "ok":
                last_h5 = result["h5"]
                print(f"[{done}/{len(todo)}] OK      {entry['experiment']}  ({entry['cell_line']}) "
                      f"cells={result['cells_kept']}  {result['size_mb']} MB")
                print(f"              pkl stored in h5: {result['pkl_in_h5']}  "
                      f"(corrected: {result['pkl_is_corrected']})")
            else:
                print(f"[{done}/{len(todo)}] FAILED  {entry['experiment']}  ({entry['cell_line']}): "
                      f"{result['status'][8:]}")
            # full output of this experiment goes into the run log (not the console)
            log_text = result.pop("_log", "")
            if hasattr(sys.stdout, "log"):
                sys.stdout.log.write(f"\n----- output of {entry['experiment']} -----\n{log_text}"
                                     f"----- end of {entry['experiment']} -----\n")
                sys.stdout.log.flush()

    # ---- report
    rep = pd.DataFrame(report).sort_values(["date", "experiment"], na_position="last", ignore_index=True) \
        if "experiment" in pd.DataFrame(report).columns else pd.DataFrame(report)
    rep_path = os.path.join(args.output_folder, "conversion_report.csv")
    rep.to_csv(rep_path, index=False)
    status = rep["status"].astype(str)
    print("\n" + "=" * 90)
    print(f"Done: {(status == 'ok').sum()} ok, {status.str.startswith('FAILED').sum()} failed, "
          f"{status.str.startswith('skipped').sum()} skipped, "
          f"{status.str.startswith('no LCM').sum()} date(s) without experiment")
    failed = rep.loc[status.str.startswith("FAILED"), ["experiment", "status"]]
    for _, r in failed.iterrows():
        print(f"  FAILED {r['experiment']}: {r['status'][8:]}")
    if "pkl_is_corrected" in rep.columns:
        uncorrected = rep.loc[rep["pkl_is_corrected"] == False, "experiment"].tolist()  # noqa: E712
        if uncorrected:
            print(f"WARNING: no corrected pkl for: {uncorrected}")
    print(f"Report: {rep_path}")

    # ---- structure of the last h5
    if last_h5:
        print("\n" + "=" * 90)
        print("STRUCTURE OF THE LAST H5")
        print("=" * 90)
        print_h5_structure(last_h5)


def main():
    p = argparse.ArgumentParser(description="Convert all LCM experiments listed in an xlsx to HDF5.")
    p.add_argument("--xlsx", default=DEFAULT_XLSX, help=f"xlsx with a 'Date' column. Default: {DEFAULT_XLSX}")
    p.add_argument("--output_folder", default=DEFAULT_OUTPUT,
                   help=f"Output folder (one sub-folder per cell line is created). Default: {DEFAULT_OUTPUT}")
    p.add_argument("--data_root", default=DEFAULT_DATA_ROOT,
                   help=f"Where the experiment folders are (searched directly and one level below, e.g. year "
                        f"folders). Default: {DEFAULT_DATA_ROOT}")
    p.add_argument("--date_column", default="Date", help="Name of the date column (default: Date)")
    p.add_argument("--skip_existing", action="store_true",
                   help="Skip experiments whose .h5 already exists in the cell-line output folder")
    p.add_argument("--dry_run",  action=argparse.BooleanOptionalAction,
                   help="Only show which experiments would be converted (DEFAULT). "
                        "Use --no-dry_run to really convert.")
    p.add_argument("--workers", type=int, default=20,
                   help="Number of experiments converted in parallel (default: 20)")
    args = p.parse_args()

    log, log_path = start_log(args.output_folder, sys.argv)
    try:
        run(args)
    except SystemExit as e:
        if e.code not in (None, 0):
            print(f"Error: {e.code}")
        raise
    except BaseException:
        traceback.print_exc()
        raise
    finally:
        print(f"\nLog: {log_path}")
        stop_log(log)


if __name__ == "__main__":
    main()
