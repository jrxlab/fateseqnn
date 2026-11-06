# ============================================================================
# 01_combine_data.R - Combine all cell lines into one counts + metadata table
# ============================================================================

# ==== EDIT PATHS HERE =======================================================
data_root    <- "C:/Users/FlowUP/Downloads/fateseq_for_v3/Data"      # folder with ONE subfolder per line
results_root <- "C:/Users/FlowUP/Downloads/fateseq_for_v3/Results_Final"    
fc_filename  <- "featurecount_v4.txt"
md_filename  <- "sample_desc.txt"

# Lines to combine = subfolder names under data_root.
lines  <- c("DLD1", "MIAPACA2", "PANC1", "SW837")
tissue <- c(DLD = "colon", SW = "colon", MIAPACA = "pancreas", PANC = "pancreas")
# ============================================================================

suppressPackageStartupMessages(library(data.table))

out_dir <- file.path(results_root, "merged")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
log_msg <- function(...) cat(paste(format(Sys.time(), "[%H:%M:%S]"), ...), "\n")

counts_list <- list(); meta_list <- list(); audit <- list()
for (ln in lines) {
  fc <- fread(file.path(data_root, ln, fc_filename), header = TRUE,
              data.table = FALSE, check.names = FALSE)
  md <- fread(file.path(data_root, ln, md_filename), header = TRUE, sep = "\t",
              data.table = FALSE, check.names = FALSE, quote = "", fill = TRUE)
  md <- md[!is.na(md$Sample) & trimws(md$Sample) != "", ]
  md$Phenotype <- tolower(trimws(md$Phenotype))
  md <- md[md$Phenotype %in% c("hi", "lo"), ]
  meta_keep <- data.frame(cell_id = md$Sample,
                          well = if ("Well" %in% names(md)) md$Well else NA_character_,
                          batch = as.character(md$Batch), phenotype = md$Phenotype,
                          stringsAsFactors = FALSE)

  cmat <- as.matrix(fc[, -(1:6), drop = FALSE]); storage.mode(cmat) <- "integer"
  rownames(cmat) <- fc$Geneid
  is_ctrl <- grepl("CT_NEG|_CT_|^empty$", colnames(cmat), ignore.case = TRUE)
  cmat <- cmat[, !is_ctrl, drop = FALSE]
  common <- intersect(colnames(cmat), meta_keep$cell_id)
  cmat <- cmat[, common, drop = FALSE]
  meta_keep <- meta_keep[match(common, meta_keep$cell_id), ]
  date_prefix <- regmatches(common, regexpr("\\d{8}", common))
  bt <- table(batch = meta_keep$batch, date = date_prefix)
  if (sum(rowSums(bt > 0) > 1) > 0 | sum(colSums(bt > 0) > 1) > 0)
    meta_keep$batch <- as.character(match(date_prefix, sort(unique(date_prefix))))
  meta_keep$exp_date <- date_prefix
  meta_keep$line    <- ln
  meta_keep$tissue  <- if (ln %in% names(tissue)) tissue[[ln]] else NA_character_
  # Nested batch IDs: LINE_bNN  (used as the batch covariate in DE)
  meta_keep$batch_nested <- paste0(ln, "_b", sprintf("%02d", as.integer(meta_keep$batch)))

  counts_list[[ln]] <- cmat; meta_list[[ln]] <- meta_keep
  audit[[ln]] <- data.frame(line = ln, count_cols = ncol(cmat),
                            cells_matched = length(common),
                            n_batches = length(unique(meta_keep$batch)),
                            n_hi = sum(meta_keep$phenotype == "hi"),
                            n_lo = sum(meta_keep$phenotype == "lo"))
  log_msg(ln, ":", ncol(cmat), "cells,", length(unique(meta_keep$batch)), "batches")
}
stopifnot(all(sapply(counts_list[-1], function(m)
  identical(rownames(m), rownames(counts_list[[1]])))))

merged <- do.call(cbind, counts_list)
meta <- do.call(rbind, meta_list); rownames(meta) <- meta$cell_id

# ---- per-cell QC metrics (used by 02_qc_filter.R) --------------------------
lib <- colSums(merged)
meta$lib_size <- lib
meta$n_genes  <- colSums(merged > 0)
meta$pct_mito <- 100 * colSums(merged[grepl("^MT-", rownames(merged)), , drop = FALSE]) / lib
meta$pct_ribo <- 100 * colSums(merged[grepl("^RP[LS][[:digit:]]", rownames(merged)), , drop = FALSE]) / lib
meta$pct_ercc <- 100 * colSums(merged[grepl("^ERCC", rownames(merged)), , drop = FALSE]) / lib
meta$phenotype    <- factor(meta$phenotype, levels = c("lo", "hi"))
meta$line         <- factor(meta$line, levels = lines)
meta$tissue       <- factor(meta$tissue)
meta$batch_nested <- factor(meta$batch_nested)

fwrite(as.data.frame(merged) |> tibble::rownames_to_column("gene"),
       file.path(out_dir, "merged_counts_all_cells.tsv.gz"), sep = "\t")
fwrite(meta, file.path(out_dir, "merged_metadata_all_cells.tsv"), sep = "\t")
fwrite(do.call(rbind, audit), file.path(out_dir, "ingest_audit.tsv"), sep = "\t")
saveRDS(list(counts = merged, meta = meta), file.path(out_dir, "merged_raw.rds"))
log_msg("merged:", nrow(merged), "genes x", ncol(merged), "cells ->", out_dir)
