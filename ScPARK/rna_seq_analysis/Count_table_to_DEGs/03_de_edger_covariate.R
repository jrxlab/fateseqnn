# ============================================================================
# 03_de_edger_covariate.R - Per-line DE: Hi vs Lo, edgeR with batch covariate
# ============================================================================
# Step 3. For each cell line: "Covariate + edgeR" :
#     design = ~ batch_nested + phenotype      (batch-corrected, per line)
#     edgeR QLF: TMM -> estimateDisp(robust) -> glmQLFit(robust) -> glmQLFTest
#     coefficient tested: phenotypehi  (log2FC > 0 = up in Hi)
#
# DEG rule (primary):  FDR < 0.1 & |logFC| > 1 & logCPM > 1
# Second heatmap uses the stricter rule: FDR < 0.05 & |logFC| > 1 & logCPM > 1
#
# ----------------------------------------------------------------------------

# ==== EDIT PATHS HERE =======================================================
results_root <-  "C:/Users/FlowUP/Downloads/fateseq_for_v3/Results_Final"   # must match 01/02
# ============================================================================

PADJ_CUT <- 0.10; LFC_CUT <- 1; LOGCPM_CUT <- 1  # primary DEG rule
STRICT <- list(fdr = 0.05, lfc = 1, logcpm = 1)  # strict rule (2nd heatmap only)

suppressPackageStartupMessages({
  library(edgeR)
  library(ggplot2)
  library(pheatmap)
  library(plotly)
  library(Seurat)
  library(data.table)
})

obj <- readRDS(file.path(results_root, "merged", "merged_qc.rds"))
counts_all <- obj$counts
meta_all <- obj$meta
lines <- levels(meta_all$line)

for (ln in lines) {
  message("=== ", ln, " ===")
  output.dir <- file.path(results_root, ln, "DEA_edgeR_SC")
  dir.create(output.dir, recursive = TRUE, showWarnings = FALSE)
  
  counts <- counts_all[, meta_all$line == ln, drop = FALSE]
  meta <- droplevels(meta_all[meta_all$line == ln, ])
  meta$phenotype <- factor(meta$phenotype, levels = c("lo", "hi"))
  if (nlevels(meta$phenotype) < 2 || any(table(meta$phenotype) < 3)) {
    message("  skipped: need both phenotypes with >=3 cells each")
    next
  }
  
  # ---------------- edgeR: batch-corrected QLF --------------------------------
  # full-rank design: drop aliased columns (e.g. batches with one phenotype)
  mm <- model.matrix(~ batch_nested + phenotype, meta)
  q <- qr(mm)
  if (q$rank < ncol(mm)) {
    dropped <- colnames(mm)[q$pivot[(q$rank + 1):ncol(mm)]]
    message("  rank fix: dropping ", ncol(mm) - q$rank, " dependent column(s): ",
            paste(dropped, collapse = ", "))
    mm <- mm[, q$pivot[seq_len(q$rank)], drop = FALSE]
  }
  if (!"phenotypehi" %in% colnames(mm)) {
    message("  skipped: phenotype is confounded with batch (no testable coefficient)")
    next
  }
  
  keep <- filterByExpr(counts, design = mm)   # gene filter
  # keep <- filterByExpr(counts, design = mm, min.count = 20)  # stricter middle ground
  dge <- calcNormFactors(DGEList(counts[keep, ]))
  dge <- estimateDisp(dge, mm, robust = TRUE)
  fit <- glmQLFit(dge, mm, robust = TRUE)
  tst <- glmQLFTest(fit, coef = "phenotypehi")
  tab <- topTags(tst, n = Inf, sort.by = "none")$table
  
  # per-group mean CPM (normalized) so DEG abundance is checkable per direction
  cpm_mat <- cpm(dge)
  is_hi <- meta$phenotype == "hi"
  
  res <- data.frame(
    gene       = rownames(tab),
    log2FC     = tab$logFC,
    logCPM     = tab$logCPM,   # average log2-CPM across all cells
    meanCPM_hi = rowMeans(cpm_mat[, is_hi, drop = FALSE]),
    meanCPM_lo = rowMeans(cpm_mat[, !is_hi, drop = FALSE]),
    F          = tab$F,
    pvalue     = tab$PValue,
    FDR        = tab$FDR,
    stringsAsFactors = FALSE)
  
  # DEG calls
  res$deg <- "NS"
  res$deg[!is.na(res$FDR) & res$FDR < PADJ_CUT & res$log2FC >=  LFC_CUT & res$logCPM > LOGCPM_CUT] <- "Up"
  res$deg[!is.na(res$FDR) & res$FDR < PADJ_CUT & res$log2FC <= -LFC_CUT & res$logCPM > LOGCPM_CUT] <- "Down"
  res$deg_strict <- "NS"
  res$deg_strict[!is.na(res$FDR) & res$FDR < STRICT$fdr & res$log2FC >=  STRICT$lfc & res$logCPM > STRICT$logcpm] <- "Up"
  res$deg_strict[!is.na(res$FDR) & res$FDR < STRICT$fdr & res$log2FC <= -STRICT$lfc & res$logCPM > STRICT$logcpm] <- "Down"
  
  res <- res[order(res$FDR), ]
  write.csv(res, file.path(output.dir, paste0("edgeR_", ln, "_results_with_deg_information.csv")),
            row.names = FALSE)
  write.csv(res[, !(names(res) %in% c("deg", "deg_strict"))],
            file.path(output.dir, paste0("edgeR_", ln, "_results.csv")),
            row.names = FALSE)
  
  # ---------------- edgeR diagnostic plots ---------------
  pdf(file.path(output.dir, "edgeR_BCV.pdf"), width = 7, height = 6)
  plotBCV(dge, main = paste0(ln, " - BCV"))
  dev.off()
  svg(file.path(output.dir, "edgeR_BCV.svg"), width = 7, height = 6)
  plotBCV(dge, main = paste0(ln, " - BCV"))
  dev.off()
  
  pdf(file.path(output.dir, "edgeR_MD.pdf"), width = 7, height = 6)
  plotMD(tst, main = paste0(ln, " - MD (hi vs lo)"))
  abline(h = c(-1, 1), col = "red", lty = 2)
  dev.off()
  svg(file.path(output.dir, "edgeR_MD.svg"), width = 7, height = 6)
  plotMD(tst, main = paste0(ln, " - MD (hi vs lo)"))
  abline(h = c(-1, 1), col = "red", lty = 2)
  dev.off()
  
  pdf(file.path(output.dir, "edgeR_dispersion.pdf"), width = 7, height = 6)
  plotQLDisp(fit, main = paste0(ln, " - QL dispersion"))
  dev.off()
  svg(file.path(output.dir, "edgeR_dispersion.svg"), width = 7, height = 6)
  plotQLDisp(fit, main = paste0(ln, " - QL dispersion"))
  dev.off()
  
  # ---------------- log-CPM matrix (PCA / correlation / heatmaps) --------------
  logcpm <- cpm(dge, log = TRUE, prior.count = 1)
  
  # ---------------- PCA (from log-CPM) ------------------------------------------
  pca <- prcomp(t(logcpm), scale. = FALSE)
  var_exp <- 100 * (pca$sdev^2 / sum(pca$sdev^2))
  pca_df <- data.frame(PC1 = pca$x[, 1], PC2 = pca$x[, 2],
                       phenotype = meta$phenotype, batch = meta$batch_nested)
  p_pca <- ggplot(pca_df, aes(PC1, PC2, color = phenotype, shape = batch)) +
    geom_point(size = 2, alpha = 0.8) +
    scale_color_manual(values = c(lo = "lightblue", hi = "orange1")) +
    labs(x = paste0("PC1 (", round(var_exp[1], 1), "%)"),
         y = paste0("PC2 (", round(var_exp[2], 1), "%)"),
         title = paste0(ln, " - PCA (log-CPM)")) +
    theme_minimal()
  ggsave(file.path(output.dir, "PCA_logCPM.pdf"), p_pca, width = 10, height = 8)
  ggsave(file.path(output.dir, "PCA_logCPM.svg"), p_pca, width = 10, height = 8)
  
  # ---------------- correlation heatmap (log-CPM, ward.D) ------------------------
  cor_mat <- cor(logcpm, method = "pearson")
  ann <- data.frame(Phenotype = meta$phenotype, Batch = meta$batch_nested)
  rownames(ann) <- colnames(logcpm)
  
  pdf(file.path(output.dir, "Correlation_heatmap.pdf"), width = 9, height = 8)
  pheatmap(cor_mat, clustering_method = "ward.D", annotation_col = ann,
           show_rownames = FALSE, show_colnames = FALSE,
           color = colorRampPalette(c("navy", "white", "firebrick"))(100),
           main = paste0(ln, " - cell-cell correlation (log-CPM)"))
  dev.off()
  svg(file.path(output.dir, "Correlation_heatmap.svg"), width = 9, height = 8)
  pheatmap(cor_mat, clustering_method = "ward.D", annotation_col = ann,
           show_rownames = FALSE, show_colnames = FALSE,
           color = colorRampPalette(c("navy", "white", "firebrick"))(100),
           main = paste0(ln, " - cell-cell correlation (log-CPM)"))
  dev.off()
  
  # ----------------  UMAP ------------------------------------------------
  seu <- CreateSeuratObject(counts = counts, meta.data = meta)
  seu <- NormalizeData(seu, verbose = FALSE)
  seu <- FindVariableFeatures(seu, verbose = FALSE)
  seu <- ScaleData(seu, verbose = FALSE)
  seu <- RunPCA(seu, npcs = 20, verbose = FALSE)
  seu <- RunUMAP(seu, dims = 1:10, verbose = FALSE)
  umap_df <- data.frame(UMAP1 = Embeddings(seu, "umap")[, 1],
                        UMAP2 = Embeddings(seu, "umap")[, 2],
                        phenotype = meta$phenotype, batch = meta$batch_nested)
  p_umap <- ggplot(umap_df, aes(UMAP1, UMAP2, color = phenotype, shape = batch)) +
    geom_point(size = 2, alpha = 0.8) +
    scale_color_manual(values = c(lo = "lightblue", hi = "orange1")) +
    labs(title = paste0(ln, " - UMAP (light Seurat pass)")) +
    theme_minimal()
  ggsave(file.path(output.dir, "UMAP.pdf"), p_umap, width = 10, height = 8)
  ggsave(file.path(output.dir, "UMAP.svg"), p_umap, width = 10, height = 8)
  rm(seu)
  gc(verbose = FALSE)
  
  # ---------------- volcano + MA  -----------
  res$hover <- paste0(
    res$gene,
    "<br>log2FC (log2): ", round(res$log2FC, 3),
    "<br>logCPM (log2): ", round(res$logCPM, 3),
    "<br>FDR: ", signif(res$FDR, 3),
    "<br>p-value: ", signif(res$pvalue, 3))
  
  p_volcano <- ggplot(res, aes(x = log2FC, y = -log10(FDR), text = hover, color = deg)) +
    geom_point(alpha = 0.6) +
    geom_vline(xintercept = c(-LFC_CUT, LFC_CUT), linetype = "dashed") +
    geom_hline(yintercept = -log10(PADJ_CUT), linetype = "dashed") +
    scale_color_manual(values = c("NS" = "grey70", "Up" = "red3", "Down" = "blue3")) +
    theme_minimal() +
    labs(title = "Volcano Plot",
         x = "Log2 Fold Change",
         y = "-Log10 FDR",
         color = "Groupe")
  p_volcano_edger <- ggplotly(p_volcano, tooltip = "text")
  htmlwidgets::saveWidget(p_volcano_edger,
                          file.path(output.dir, "Volcano_plot_hover.html"),
                          selfcontained = TRUE)
  ggsave(file.path(output.dir, "Volcano_plot.pdf"), p_volcano, width = 10, height = 8)
  ggsave(file.path(output.dir, "Volcano_plot.svg"), p_volcano, width = 10, height = 8)
  
  p_ma <- ggplot(res, aes(x = logCPM, y = log2FC, text = hover, color = deg)) +
    geom_point(alpha = 0.6) +
    geom_vline(xintercept = 1, linetype = "dashed") +   # logCPM = 1 cutoff (primary rule)
    geom_hline(yintercept = c(-LFC_CUT, LFC_CUT), linetype = "dashed") +
    scale_color_manual(values = c("NS" = "grey70", "Up" = "red3", "Down" = "blue3")) +
    theme_minimal(base_size = 13) +
    labs(title = "MA Plot",
         x = "Log2 (CPM)",
         y = "Log2 Fold Change",
         color = "Groupe")
  p_ma_edger <- ggplotly(p_ma, tooltip = "text")
  htmlwidgets::saveWidget(p_ma_edger,
                          file.path(output.dir, "MA_plot_hover.html"),
                          selfcontained = TRUE)
  ggsave(file.path(output.dir, "MA_plot.pdf"), p_ma, width = 10, height = 8)
  ggsave(file.path(output.dir, "MA_plot.svg"), p_ma, width = 10, height = 8)
  
  # ---------------- DEG heatmap ------------------------------------
  degs <- res$gene[res$deg %in% c("Up", "Down")]
  if (length(degs) >= 2) {
    mat <- logcpm[rownames(logcpm) %in% degs, , drop = FALSE]
    pdf(file.path(output.dir, "Heatmap_edgeR_DEG.pdf"), width = 10, height = 12)
    pheatmap(mat, scale = "row", clustering_method = "ward.D",
             show_rownames = FALSE, show_colnames = FALSE,
             annotation_col = ann[, "Phenotype", drop = FALSE],
             color = colorRampPalette(c("blue", "white", "orange"))(100),
             main = paste0(ln, " - DEGs (FDR<", PADJ_CUT, " & |log2FC|>", LFC_CUT,
                           " & logCPM>", LOGCPM_CUT, "; n=", nrow(mat), ")"))
    dev.off()
    svg(file.path(output.dir, "Heatmap_edgeR_DEG.svg"), width = 10, height = 12)
    pheatmap(mat, scale = "row", clustering_method = "ward.D",
             show_rownames = FALSE, show_colnames = FALSE,
             annotation_col = ann[, "Phenotype", drop = FALSE],
             color = colorRampPalette(c("blue", "white", "orange"))(100),
             main = paste0(ln, " - DEGs (FDR<", PADJ_CUT, " & |log2FC|>", LFC_CUT,
                           " & logCPM>", LOGCPM_CUT, "; n=", nrow(mat), ")"))
    dev.off()
  } else message("  <2 DEGs (primary rule) - heatmap skipped")
  
  degs_strict <- res$gene[res$deg_strict %in% c("Up", "Down")]
  if (length(degs_strict) >= 2) {
    mat <- logcpm[rownames(logcpm) %in% degs_strict, , drop = FALSE]
    pdf(file.path(output.dir, "Heatmap_edgeR_DEG_strict.pdf"), width = 10, height = 12)
    pheatmap(mat, scale = "row", clustering_method = "ward.D",
             show_rownames = FALSE, show_colnames = FALSE,
             annotation_col = ann[, "Phenotype", drop = FALSE],
             color = colorRampPalette(c("blue", "white", "orange"))(100),
             main = paste0(ln, " - DEGs (strict: FDR<", STRICT$fdr, " & |logFC|>",
                           STRICT$lfc, " & logCPM>", STRICT$logcpm, "; n=", nrow(mat), ")"))
    dev.off()
    svg(file.path(output.dir, "Heatmap_edgeR_DEG_strict.svg"), width = 10, height = 12)
    pheatmap(mat, scale = "row", clustering_method = "ward.D",
             show_rownames = FALSE, show_colnames = FALSE,
             annotation_col = ann[, "Phenotype", drop = FALSE],
             color = colorRampPalette(c("blue", "white", "orange"))(100),
             main = paste0(ln, " - DEGs (strict: FDR<", STRICT$fdr, " & |logFC|>",
                           STRICT$lfc, " & logCPM>", STRICT$logcpm, "; n=", nrow(mat), ")"))
    dev.off()
  } else message("  <2 DEGs (strict rule) - heatmap skipped")
  
  # ---------------- summary --------------------------------------------------------
  summ <- data.frame(line = ln, cells = ncol(counts),
                     genes_tested = nrow(res),
                     DEGs = sum(res$deg != "NS"),
                     DEGs_up = sum(res$deg == "Up"), DEGs_down = sum(res$deg == "Down"),
                     DEGs_strict = sum(res$deg_strict != "NS"))
  write.csv(summ, file.path(output.dir, paste0("DE_summary_", ln, ".csv")), row.names = FALSE)
  message(ln, ": ", summ$genes_tested, " genes tested, ", summ$DEGs,
          " DEGs (", summ$DEGs_up, " up / ", summ$DEGs_down, " down), ",
          summ$DEGs_strict, " strict")
}

cat("03_de_edger_covariate done\n")