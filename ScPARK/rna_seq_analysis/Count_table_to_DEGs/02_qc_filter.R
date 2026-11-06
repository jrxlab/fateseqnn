# ============================================================================
# 02_qc_filter.R - Cell QC + filtering on the merged dataset
# ============================================================================

# ==== EDIT PATHS HERE =======================================================
results_root <-  "C:/Users/FlowUP/Downloads/fateseq_for_v3/Results_Final"   # must match 01_combine_data.R
# ============================================================================

CUT <- list(lib = 1e5, genes = 3000, mito = 20)  # cell filter
pcribo.range <- c(0, 100)   # display range for the % ribo diagnostic
min.cells    <- 4           # gene-detection diagnostic line
species      <- "human"     # "human" -> ^MT- / ^RP[LS] ;

suppressPackageStartupMessages({
  library(data.table)
  library(ggplot2)
  library(patchwork)
  library(Seurat)
  library(scDblFinder)
  library(scds)
  library(SingleCellExperiment)
})

if (species == "human") {
  mito_patern <- "^MT-"; ribo_patern <- "^RP[LS][[:digit:]]"
} else {
  mito_patern <- "^mt-"; ribo_patern <- "^Rp[ls][[:digit:]]"
}

obj <- readRDS(file.path(results_root, "merged", "merged_raw.rds"))
merged <- obj$counts
meta <- obj$meta
lines <- levels(meta$line)

# QC metrics + the filter (computed once, on all cells)
meta$complexity <- meta$n_genes / meta$lib_size
meta$qc_pass <- meta$lib_size >= CUT$lib & meta$n_genes >= CUT$genes & meta$pct_mito < CUT$mito
# to the condition above. By default doublets are only plotted, not removed.

for (ln in lines) {
  message("=== ", ln, " ===")
  output.dir <- file.path(results_root, ln, "QC_Filtration")
  dir.create(output.dir, recursive = TRUE, showWarnings = FALSE)

  idx <- meta$line == ln
  qc <- droplevels(meta[idx, ])  
  cmat <- merged[, idx, drop = FALSE]

  # Seurat object only used for VlnPlot (not saved, no normalization)
  sobj <- CreateSeuratObject(counts = cmat, meta.data = qc)
  sobj$tmp_group <- "all"
  sobj$Batch <- qc$batch_nested

  # ---------------- violins, RAW ------------------------------------------
  Feature_violin <- VlnPlot(
    sobj, features = "nFeature_RNA", group.by = "tmp_group",
    pt.size = 1, cols = "steelblue"
  ) +
    # scale_y_continuous(limits = c(0, 12000), breaks = seq(0, 12000, 4000)) +  # adjust
    ggtitle("nFeature_RNA") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  Count_violin <- VlnPlot(
    sobj, features = "nCount_RNA", group.by = "tmp_group",
    pt.size = 1, cols = "firebrick"
  ) +
    # scale_y_continuous(limits = c(0, 5000000), breaks = seq(0, 5000000, 1000000)) +  # adjust 
    ggtitle("nCount_RNA") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  p_vln <- Feature_violin + Count_violin + plot_layout(ncol = 2)
  ggsave(file.path(output.dir, "Violin_nCount_nFeature_raw.pdf"), p_vln, width = 12, height = 6)
  ggsave(file.path(output.dir, "Violin_nCount_nFeature_raw.svg"), p_vln, width = 12, height = 6)

  Mito_violin <- VlnPlot(
    sobj, features = "pct_mito", group.by = "tmp_group",
    pt.size = 1, cols = "steelblue"
  ) +
    ggtitle("Mito %") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  Ribo_violin <- VlnPlot(
    sobj, features = "pct_ribo", group.by = "tmp_group",
    pt.size = 1, cols = "firebrick"
  ) +
    ggtitle("Ribo %") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  p_vln_mr <- Mito_violin + Ribo_violin + plot_layout(ncol = 2)
  ggsave(file.path(output.dir, "Violin_MitoRibo_raw.pdf"), p_vln_mr, width = 12, height = 6)
  ggsave(file.path(output.dir, "Violin_MitoRibo_raw.svg"), p_vln_mr, width = 12, height = 6)

  # complexity violin by batch
  p_vln_complexity <- VlnPlot(sobj, features = "complexity", group.by = "Batch") +
    coord_cartesian(ylim = c(0, 0.01))
  ggsave(file.path(output.dir, "Violin_Complexity.pdf"), p_vln_complexity, width = 10, height = 6)
  ggsave(file.path(output.dir, "Violin_Complexity.svg"), p_vln_complexity, width = 10, height = 6)

  # housekeeping gene expression by batch
  housekeeping_genes <- c("ACTB", "GAPDH", "RPL13A", "RPLP0", "B2M")
  housekeeping_present <- housekeeping_genes[housekeeping_genes %in% rownames(sobj)]
  for (gene in housekeeping_present) {
    p <- VlnPlot(sobj, features = gene, pt.size = 0.5, group.by = "Batch") +
      ggtitle(paste("Expression de", gene)) +
      theme_minimal()
    ggsave(file.path(output.dir, paste0("Housekeeping_Violin_", gene, ".pdf")), p, width = 10, height = 6)
    ggsave(file.path(output.dir, paste0("Housekeeping_Violin_", gene, ".svg")), p, width = 10, height = 6)
  }

  # ---------------- histograms, RAW ------------------------------------------
  p <- ggplot(qc, aes(x = lib_size)) +
    geom_histogram(bins = 40, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = median(qc$lib_size), color = "red", linetype = "dashed", linewidth = 1.2) +
    geom_vline(xintercept = mean(qc$lib_size), color = "blue", linetype = "dashed", linewidth = 1.2) +
    geom_vline(xintercept = CUT$lib, color = "darkgreen", linetype = "solid", linewidth = 1) +
    labs(x = "nCount_RNA", y = "Number of cells",
         title = paste0(ln, " - nCount_RNA (raw); green = cutoff ", CUT$lib)) +
    theme_minimal() +
    theme(plot.title = element_text(size = 13, face = "bold"))
  ggsave(file.path(output.dir, "Histogramme_nCount_raw.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Histogramme_nCount_raw.svg"), p, width = 10, height = 8)

  p <- ggplot(qc, aes(x = n_genes)) +
    geom_histogram(bins = 40, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = median(qc$n_genes), color = "red", linetype = "dashed", linewidth = 1.2) +
    geom_vline(xintercept = mean(qc$n_genes), color = "blue", linetype = "dashed", linewidth = 1.2) +
    geom_vline(xintercept = CUT$genes, color = "darkgreen", linetype = "solid", linewidth = 1) +
    labs(x = "nFeature_RNA", y = "Number of cells",
         title = paste0(ln, " - nFeature_RNA (raw); green = cutoff ", CUT$genes)) +
    theme_minimal() +
    theme(plot.title = element_text(size = 13, face = "bold"))
  ggsave(file.path(output.dir, "Histogramme_nFeature_raw.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Histogramme_nFeature_raw.svg"), p, width = 10, height = 8)

  # % mito / % ribo histograms with cutoff lines
  n_in <- sum(qc$pct_mito >= 0 & qc$pct_mito <= CUT$mito, na.rm = TRUE)
  p <- ggplot(qc, aes(x = pct_mito)) +
    geom_histogram(bins = 40, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = c(0, CUT$mito), col = "red", linetype = "dashed", linewidth = 1.2) +
    labs(x = "% mitochondrial", y = "Number of cells",
         title = paste0(ln, " - % mito\n(in [0;", CUT$mito, "]: ", n_in, " cells)")) +
    theme_minimal() +
    theme(plot.title = element_text(size = 12, face = "bold"))
  ggsave(file.path(output.dir, "Histogramme_Mito.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Histogramme_Mito.svg"), p, width = 10, height = 8)

  n_in <- sum(qc$pct_ribo >= pcribo.range[1] & qc$pct_ribo <= pcribo.range[2], na.rm = TRUE)
  p <- ggplot(qc, aes(x = pct_ribo)) +
    geom_histogram(bins = 40, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = pcribo.range, col = "red", linetype = "dashed", linewidth = 1.2) +
    labs(x = "% ribosomal", y = "Number of cells",
         title = paste0(ln, " - % ribo\n(in [", pcribo.range[1], ";", pcribo.range[2], "]: ", n_in, " cells)")) +
    theme_minimal() +
    theme(plot.title = element_text(size = 12, face = "bold"))
  ggsave(file.path(output.dir, "Histogramme_Ribo.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Histogramme_Ribo.svg"), p, width = 10, height = 8)

  # ---------------- scatter nCount vs nFeature, RAW ---------------------------
  p <- ggplot(qc, aes(lib_size, n_genes, color = qc_pass)) +
    geom_point(alpha = 0.6, size = 1) +
    scale_color_manual(values = c("TRUE" = "steelblue", "FALSE" = "red")) +
    labs(x = "nCount_RNA", y = "nFeature_RNA", color = "Passes filter",
         title = paste0(ln, " - nCount vs nFeature (raw)")) +
    theme_minimal()
  ggsave(file.path(output.dir, "Scatter_raw.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Scatter_raw.svg"), p, width = 10, height = 8)

  # ---------------- kneeplot ---------------------------------------------------
  umi_counts <- sort(qc$lib_size, decreasing = TRUE)
  knee_df <- data.frame(num_barcode = seq_along(umi_counts), nb_umi = umi_counts,
                        state = ifelse(umi_counts >= CUT$lib, "Cells", "Below cutoff"))
  p <- ggplot(knee_df, aes(num_barcode, nb_umi, color = state)) +
    geom_point(alpha = 0.8, size = 1) +
    scale_x_log10() + scale_y_log10() +
    scale_color_manual(values = c("Cells" = "royalblue4", "Below cutoff" = "cyan2")) +
    labs(x = "Droplet rank (log)", y = "Counts per droplet (log)",
         title = paste0(ln, " - Knee plot"), color = NULL) +
    theme_minimal()
  ggsave(file.path(output.dir, "Kneeplot.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Kneeplot.svg"), p, width = 10, height = 8)

  # ---------------- gene-detection diagnostic ----------------------------------
  cells_per_gene <- rowSums(cmat > 0)
  p <- ggplot(data.frame(nb_cells = cells_per_gene), aes(nb_cells)) +
    geom_histogram(bins = 60, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = min.cells, color = "red", linetype = "dashed", linewidth = 1.2) +
    labs(x = "Cells expressing a gene", y = "Number of genes",
         title = paste0(ln, " - gene detection (red = ", min.cells, " cells)")) +
    theme_minimal()
  ggsave(file.path(output.dir, "Histogramme_GeneDetection.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Histogramme_GeneDetection.svg"), p, width = 10, height = 8)

  # ---------------- DIAGNOSTIC: doublets (scDblFinder + scds, NOT applied) -----
  sce <- SingleCellExperiment(assays = list(counts = cmat))
  sce <- scDblFinder(sce)
  qc$scDblFinder <- as.logical(sce$scDblFinder.class == "doublet")
  qc$scDblFinder_score <- sce$scDblFinder.score
  qc$scds_score <- scds::cxds(sce)$cxds_score
  qc$scds <- qc$scds_score > quantile(qc$scds_score, 0.95, na.rm = TRUE)
  qc$doublet_status <- "Singlet"
  qc$doublet_status[qc$scDblFinder & !qc$scds] <- "scDblFinder only"
  qc$doublet_status[!qc$scDblFinder & qc$scds] <- "scds only"
  qc$doublet_status[qc$scDblFinder & qc$scds] <- "Both methods"

  p <- ggplot(qc, aes(scDblFinder_score, fill = doublet_status)) +
    geom_histogram(bins = 50, alpha = 0.8) +
    labs(x = "scDblFinder score", y = "Cells",
         title = paste0(ln, " - doublet diagnostic (NOT applied to DE cell set)")) +
    theme_minimal()
  ggsave(file.path(output.dir, "Doublet_diagnostic.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Doublet_diagnostic.svg"), p, width = 10, height = 8)

  # ---------------- DIAGNOSTIC: quantile trims (NOT applied) --------------------
  q1 <- quantile(qc$lib_size, 0.005)
  q99 <- quantile(qc$lib_size, 0.995)
  p <- ggplot(qc, aes(lib_size)) +
    geom_histogram(bins = 50, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = c(q1, q99), color = "purple", linetype = "dashed", linewidth = 1.1) +
    labs(x = "nCount_RNA", y = "Cells",
         title = paste0(ln, " - quantile-trim diagnostic (0.5%/99.5%, NOT applied)")) +
    theme_minimal()
  ggsave(file.path(output.dir, "QuantileTrim_diagnostic.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "QuantileTrim_diagnostic.svg"), p, width = 10, height = 8)

  # ---------------- DIAGNOSTIC: mito/ribo gene content (removal NOT applied) -----
  n_mito_genes <- sum(grepl(mito_patern, rownames(cmat)))
  n_ribo_genes <- sum(grepl(ribo_patern, rownames(cmat)))
  gene_removal <- data.frame(category = c("mito genes", "ribo genes", "other genes"),
                             count = c(n_mito_genes, n_ribo_genes,
                                       nrow(cmat) - n_mito_genes - n_ribo_genes))
  p <- ggplot(gene_removal, aes(category, count, fill = category)) +
    geom_col() + coord_flip() +
    labs(x = NULL, y = "Number of genes",
         title = paste0(ln, " - mito/ribo gene content (removal NOT applied)")) +
    theme_minimal() + theme(legend.position = "none")
  ggsave(file.path(output.dir, "MitoRibo_gene_content.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "MitoRibo_gene_content.svg"), p, width = 10, height = 8)

  # ---------------- FILTERED cells: same plots again ----------------------------
  qcf <- qc[qc$qc_pass, ]
  sobj_f <- subset(sobj, cells = rownames(qcf))

  Feature_violin_f <- VlnPlot(
    sobj_f, features = "nFeature_RNA", group.by = "tmp_group",
    pt.size = 1, cols = "steelblue"
  ) +
    ggtitle("nFeature_RNA (filtered)") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  Count_violin_f <- VlnPlot(
    sobj_f, features = "nCount_RNA", group.by = "tmp_group",
    pt.size = 1, cols = "firebrick"
  ) +
    ggtitle("nCount_RNA (filtered)") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  p_vln_f <- Feature_violin_f + Count_violin_f + plot_layout(ncol = 2)
  ggsave(file.path(output.dir, "Violin_nCount_nFeature_filtered.pdf"), p_vln_f, width = 12, height = 6)
  ggsave(file.path(output.dir, "Violin_nCount_nFeature_filtered.svg"), p_vln_f, width = 12, height = 6)

  Mito_violin_f <- VlnPlot(
    sobj_f, features = "pct_mito", group.by = "tmp_group",
    pt.size = 1, cols = "steelblue"
  ) +
    ggtitle("Mito % (filtered)") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  Ribo_violin_f <- VlnPlot(
    sobj_f, features = "pct_ribo", group.by = "tmp_group",
    pt.size = 1, cols = "firebrick"
  ) +
    ggtitle("Ribo % (filtered)") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"),
          axis.text = element_text(size = 12))

  p_vln_mr_f <- Mito_violin_f + Ribo_violin_f + plot_layout(ncol = 2)
  ggsave(file.path(output.dir, "Violin_MitoRibo_filtered.pdf"), p_vln_mr_f, width = 12, height = 6)
  ggsave(file.path(output.dir, "Violin_MitoRibo_filtered.svg"), p_vln_mr_f, width = 12, height = 6)

  p <- ggplot(qcf, aes(x = lib_size)) +
    geom_histogram(bins = 40, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = median(qcf$lib_size), color = "red", linetype = "dashed", linewidth = 1.2) +
    geom_vline(xintercept = mean(qcf$lib_size), color = "blue", linetype = "dashed", linewidth = 1.2) +
    labs(x = "nCount_RNA", y = "Number of cells",
         title = paste0(ln, " - nCount_RNA (filtered)")) +
    theme_minimal() +
    theme(plot.title = element_text(size = 13, face = "bold"))
  ggsave(file.path(output.dir, "Histogramme_nCount_filtered.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Histogramme_nCount_filtered.svg"), p, width = 10, height = 8)

  p <- ggplot(qcf, aes(x = n_genes)) +
    geom_histogram(bins = 40, fill = "lightblue", color = "black", alpha = 0.7) +
    geom_vline(xintercept = median(qcf$n_genes), color = "red", linetype = "dashed", linewidth = 1.2) +
    geom_vline(xintercept = mean(qcf$n_genes), color = "blue", linetype = "dashed", linewidth = 1.2) +
    labs(x = "nFeature_RNA", y = "Number of cells",
         title = paste0(ln, " - nFeature_RNA (filtered)")) +
    theme_minimal() +
    theme(plot.title = element_text(size = 13, face = "bold"))
  ggsave(file.path(output.dir, "Histogramme_nFeature_filtered.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Histogramme_nFeature_filtered.svg"), p, width = 10, height = 8)

  p <- ggplot(qcf, aes(lib_size, n_genes)) +
    geom_point(alpha = 0.6, size = 1, color = "steelblue") +
    labs(x = "nCount_RNA", y = "nFeature_RNA",
         title = paste0(ln, " - nCount vs nFeature (filtered)")) +
    theme_minimal()
  ggsave(file.path(output.dir, "Scatter_filtered.pdf"), p, width = 10, height = 8)
  ggsave(file.path(output.dir, "Scatter_filtered.svg"), p, width = 10, height = 8)

  # per-cell QC table (incl. doublet diagnostics) for this line
  fwrite(as.data.frame(qc), file.path(output.dir, "qc_metrics_per_cell.tsv"), sep = "\t")

  rm(sobj, sobj_f, sce)
  gc(verbose = FALSE)
}

# ---------------- retention table (all lines) ----------------------------------
ret <- as.data.frame(table(line = meta$line, pass = meta$qc_pass))
ret <- merge(ret[ret$pass == "TRUE", ], ret[ret$pass == "FALSE", ], by = "line",
             suffixes = c("_pass", "_fail"))
ret$pct_retained <- round(100 * ret$Freq_pass / (ret$Freq_pass + ret$Freq_fail), 1)
fwrite(ret, file.path(results_root, "merged", "qc_retention.tsv"), sep = "\t")
print(ret)

# ---------------- save the filtered merged object for 03 ------------------------
counts_qc <- merged[, meta$qc_pass]
meta_qc <- droplevels(meta[meta$qc_pass, ])
saveRDS(list(counts = counts_qc, meta = meta_qc),
        file.path(results_root, "merged", "merged_qc.rds"))
cat("filtered:", ncol(counts_qc), "/", ncol(merged), "cells retained ->",
    file.path(results_root, "merged", "merged_qc.rds"), "\n")
