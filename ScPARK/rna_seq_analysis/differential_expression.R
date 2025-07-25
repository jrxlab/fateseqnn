# Title: Differential Expression Analysis
# Author: Agnes Paquet
# Date: 10 June 2024
# Description: This script performs differential expression analysis using edgeR

# Load necessary libraries for the analysis and plotting
library(edgeR)         # for differential expression analysis
library(cowplot)       # for arranging plots
library(ggplot2)       # for creating plots
library(ggrepel)       # for adding labels to ggplot2 plots without overlap
library(RColorBrewer)  # for color palettes
library(pheatmap)      # for heatmaps
library(gplots)        # for color palettes and additional plotting functions

# Read in the data
sc <- read.delim("Full_RawCounts_N19_FINAL.txt", stringsAsFactors = FALSE, row.names=1)
serie <- read.delim(file = "serie.FinalN19.txt", stringsAsFactors = FALSE)

# Change the cell names to their final shiny names
# Reorder columns by decreasing slope
ix <- match(serie$sc.id, colnames(sc))
sc <- sc[, ix]  # Reorder the columns: High, then Low
colnames(sc) <- serie$final.names

## Placeholder for future steps
## Cell cycle assignment: Not Run
## Will need some kind of PCA
## corrplot - given count matrix, helps find outliers
## QC graphs before differential analysis
## there should not be a lot of correlation
## there should be relatively flat values lib size per cell

# Prepare design matrix for differential analysis
pheno <- factor(serie$pheno, levels = c("Low", "High"))
names(pheno) <- colnames(sc)

# Remove spike-in controls if present
ercc <- grep("ERCC-", rownames(sc))
dge <- DGEList(counts=sc[-ercc,], group=serie$pheno)
keep <- rowSums(sc[-ercc, ] > 5) > 5
dge <- dge[keep,]
dim(dge)  # Check dimensions, here 3095

# Normalize data and prepare design matrix
dge <- calcNormFactors(dge)
design <- model.matrix(~serie$pheno)
colnames(design) <- c("Int", "HighvsLow")

# Perform edgeR robust analysis
dge <- estimateGLMRobustDisp(dge, design = design)
fit <- glmFit(dge, design = design)
lrt <- glmLRT(fit)
tt <- topTags(lrt, n = Inf)

# Save results to file (uncomment to use)
# write.table(tt$table, file="Results_edgeR_Robust_GLM_N19_FINAL.xls", sep="\t", quote=FALSE, col.names=NA)

# Optional plots for quality control (uncomment to use)
# plotBCV(dge)
# hist(tt$table$PValue, 50)
# hist(tt$table$FDR, 50)

# Predicted trail-response signature
# Differential expression analysis: high vs low

# Read in results and identify differentially expressed genes
res <- read.delim("Results_edgeR_Robust_GLM_N19_FINAL.xls", stringsAsFactors = FALSE, row.names=1)
# res = tt$table
deg <- which(res$FDR < 0.05)

# Specify genes of interest
res$Geneid <- rownames(res)
mygenes <- sort(c("PRSS56", "SIVA1", "SLC25A1", "DNM1L", "C11orf83", "UBE2D4", "BLOC1S1"))

# Prepare data for plotting
res$toplot <- ifelse(res$FDR < 0.05, 1, 0)
res$toplot[res$Geneid %in% mygenes] <- 0
res$target <- rep(0, nrow(res))
res[mygenes, "target"] <- 1

# MA plot for target genes
pdf("MAplot_targetgenes_only_V3.pdf", width=6, height=6, useDingbats = FALSE, compress = FALSE)
gg <- ggplot(data=res, aes(x=logCPM, y=logFC)) +
      geom_point(colour="grey") +
      # geom_point(data=subset(res, toplot==1), colour = "blue") +
      # geom_text_repel(data=subset(res, toplot==1), aes(label=Geneid), size=4, show.legend=FALSE, force=4) +
      geom_point(data=subset(res, target==1), colour = "red", size=2) +
      geom_text_repel(data=subset(res, target==1), aes(label=Geneid), size=3, show.legend=FALSE, force=2) +
      theme_classic() +
      theme(legend.position="none")
gg + ggtitle("MA-plot: High vs Low")
dev.off()

# Volcano plot for target genes
pdf("Volcano_plot_targetgenes_only_V3.pdf", width=6, height=6, useDingbats = FALSE, compress = FALSE)
gg <- ggplot(data=res, aes(x=logFC, y=-log10(FDR))) +
      geom_point(color="grey") +
      # geom_point(data=subset(res, toplot==1), colour = "blue", size=1) +
      # geom_text_repel(data=subset(res, toplot==1), aes(label=Geneid), size=4, show.legend=FALSE, force=4) +
      geom_point(data=subset(res, target==1), colour = "red", size=2) +
      geom_text_repel(data=subset(res, target==1), aes(label=Geneid), size=3, show.legend=FALSE, force=2) +
      theme_classic() +
      theme(legend.position="none")
gg + ggtitle("Volcano-plot: High vs Low")
dev.off()

# Additional MA plot and Volcano plot including significant genes
res$toplot2 <- ifelse(res$FDR < 0.05 | res$Geneid %in% mygenes, 1, 0)

pdf("MAplot_FDR_target.pdf", width=6, height=6, useDingbats = FALSE, compress = FALSE)
gg <- ggplot(data=res, aes(x=logCPM, y=logFC)) +
      geom_point(colour="grey") +
      geom_point(data=subset(res, toplot2==1), colour = "red", size=3) +
      geom_text_repel(data=subset(res, toplot2==1), aes(label=Geneid), size=5, show.legend=FALSE, force=5) +
      theme_classic() +
      theme(legend.position="none")
gg + ggtitle("MA-plot: High vs Low")
dev.off()

pdf("Volcano_plot_FDR_target.pdf", width=6, height=6, useDingbats = FALSE, compress = FALSE)
gg <- ggplot(data=res, aes(x=logFC, y=-log10(FDR))) +
      geom_point(color="grey") +
      geom_point(data=subset(res, toplot2==1), colour = "red", size=3) +
      geom_text_repel(data=subset(res, toplot2==1), aes(label=Geneid), size=4, show.legend=FALSE, force=5) +
      theme_classic() +
      theme(legend.position="none")
gg + ggtitle("Volcano-plot: High vs Low")
dev.off()

# Normalize data and calculate number of zeros per group
norm <- cpm(dge)
nzero.low <- apply(norm[rownames(res), grep("Low", colnames(norm))], 1, function(x) { sum(x == 0) })
nzero.high <- apply(norm[rownames(res), grep("Low", colnames(norm))], 1, function(x) { sum(x == 0) })

# Save normalized data with zero counts
write.table(data.frame(res, Nb.Zeros.Low=nzero.low, Nb.Zeros.High=nzero.high, norm[rownames(res),]),
            file="N19_stats_edgeR_norm_zeros.xls", sep="\t", quote=FALSE, col.names=NA)

## Boxplot, about 80 genes manually selected based on NomP, and max nb of zeros/group < 50%
# glist <- sort(as.character(as.matrix(read.delim("DEG_Boxplot_Symbols.txt", stringsAsFactors = FALSE))))
# glist

# Heatmap of differentially expressed genes
# Create annotation for heatmap
annotation_col2 <- data.frame(Pheno=serie$pheno, Slope=serie$slope)
rownames(annotation_col2) <- serie$final.names
mycols <- brewer.pal(8, "Set1")
ann_colors2 <- list(Pheno = c(Low=mycols[2], High=mycols[1]), Slope=rev(brewer.pal(6, "Spectral")))

# Heatmap with Blue-Red color palette
pdf("heatmap_DEG_BlueRed.pdf", width=10, height=10, useDingbats = FALSE, compress = FALSE)
pheatmap(norm[res$Geneid[res$toplot2 == 1],], scale="row", border_color=NA,
         clustering_method="ward.D", cutree_cols=2, cutree_rows=3,
         # clustering_distance_rows = "correlation",
         # clustering_distance_cols = "euclidean",
         col=bluered(11), annotation_col=annotation_col2, annotation_colors=ann_colors2)
dev.off()

# Heatmap with custom color palette
color.palette <- colorRampPalette(c("midnightblue", "dodgerblue3", "white", "goldenrod1", "darkorange2"), space="Lab")(15)

pdf("heatmap_DEG_CustomCol.pdf", width=10, height=10, useDingbats = FALSE, compress = FALSE)
pheatmap(norm[res$Geneid[res$toplot2 == 1],], scale="row", border_color=NA,
         clustering_method="ward.D", cutree_cols=2, cutree_rows=3,
         # clustering_distance_rows = "correlation",
         # clustering_distance_cols = "euclidean",
         col=color.palette, # breaks=palette.breaks,
         annotation_col=annotation_col2, annotation_colors=ann_colors2)
dev.off()

# Export normalized data
write.table(norm[rownames(res),], file="Normalized_Count_N19_Lun_Filtered.xls", sep="\t", quote=FALSE, col.names=NA)
write.table(norm, file="Normalized_Count_N19_Lun_All.xls", sep="\t", quote=FALSE, col.names=NA)

# Boxplot plot of differentially expressed genes
# deg = rownames(res)[res$PValue < 0.001]
deg <- unique(c(mygenes, sort(rownames(res[1:49,]))))

# Function to create boxplots for given genes
# Parameters:
#   x: Gene name
# Returns:
#   A ggplot object of the boxplot for the specified gene
doBoxplot <- function(x) {
  tmp <- data.frame(Pheno=serie$pheno, norm=norm[x,])
  gg <- ggplot(data=tmp, aes(factor(Pheno), norm, fill=factor(Pheno))) +
        geom_boxplot(aes(fill = factor(Pheno))) +
        # geom_jitter(height = 0, width = 0.25) +
        theme_classic() + ggtitle(x) +
        labs(x=NULL, y=NULL) + scale_fill_manual(values=mycols[2:1]) +
        theme(legend.position="none") + theme(plot.title = element_text(hjust = 0.5))
  return(gg)
}

lp <- lapply(deg, doBoxplot)

# Uncomment to plot the first few boxplots for testing
# plot_grid(plotlist = lp[1:3], nrow=1, ncol=3)

pdf("DEG_Boxplot.pdf", width=15, height=10, useDingbats = FALSE, compress = FALSE)
plot_grid(plotlist = lp, nrow=5, ncol=10)
dev.off()

# Below depends on glist, which we don't have
# doBoxplot2 <- function(x) {
#   tmp <- data.frame(Pheno=pheno, norm=norm[x,])
#   gg <- ggplot(data=tmp, aes(factor(pheno), norm)) +
#         geom_boxplot() +
#         geom_jitter(height = 0, width = 0.2) +
#         theme_classic() + ggtitle(x) +
#         labs(x=NULL, y=NULL) + # scale_fill_manual(values=mycols[2:1]) +
#         theme(legend.position="none") + theme(plot.title = element_text(hjust = 0.5))
#   return(gg)
# }
#
# lp2 <- lapply(glist, doBoxplot2)
# plot_grid(plotlist = lp2[1:3], nrow=1, ncol=3)
# pdf("DEG_Boxplot_Selection.pdf", width=20, height=25, useDingbats = FALSE, compress = FALSE)
# plot_grid(plotlist = lp2, nrow=9, ncol=15)
# dev.off()
