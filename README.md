# CPSAM
Segmentation of C. elegans microscopy images using Cellpose-SAM.

# Installation
Installation instructions are given for pixi, but you can also use conda/mamba.
1. If you don't have pixi yet, install it from:`https://pixi.prefix.dev/latest/installation/`.
2. Navigate to where you want to place the repository.
3. Clone the repository: `git clone https://github.com/CellFateNucOrg/CPSAM/`.
4. Install the required packages: `pixi install`.
5. Confirm that CUDA is available (so you can run the pipeline with GPU support):
```
srun --gres gpu:1 --pty bash
pixi run python -c "import torch; print(torch.__version__); print(torch.version.cuda); print(torch.cuda.is_available())"
```
This should print something like:
```
2.14.0+cu130
13.0
True # This confirms that CUDA is available
```

# Use
## Input
Input data can be anything from 2D to 5D, but note that:
* Full 3D segmentation of ring-like shapes (such as EMR-1::mCherry) does not work well, which is why this pipeline relies on Cellpose's 2.5D segmentation (segmentation in 2D, followed by vertical stitching).
* Segmentation of time series is done frame-wise. To ensure each label is unique, duplicates are relabelled before saving the mask.
* An option to track cells across frames and cell divisions is WIP.

## Output
Segmented masks are stored as a `.tif`, `.npy`, or a `.npz` in `/masks`. A QC figure containing plots in y-x, x-z, and y-z (x-y only if the input is 2D) of the segmented image with contours of the segmented objects is saved as `.pdf` in `/masks/qc`.

## Segmentation
Before running the pipeline, open `segment.sh` and specify the parameters as follows:
* `input-dir=()`: List of one or more directories (separated by space or line) with images you want to segment.
* `filter_out=()`: Filter out images containing ANY of these expressions.
* `skip_old`: Whether to skip images if a corresponding mask file already exists. `true` or `false`.
* `channel`: Which channel you want to segment.
* `batch_size`: Number of tiles processed in parallel. Default is 64. Decrease if you get out-of-memory errors.
* `cellprob_threshold`: Threshold for deciding whether a pixel belongs to a mask. -6 to +6; default is 0. Decrease if your images are under-segmented and vice versa.
* `stitch_threshold`: Threshold for 3D stitching. Masks in adjacent planes which overlap by more than this value are stitched together, i.e., become part of the same 3D mask. 0 to 1; default is 0. Decrease if your images are under-segmented (in 3D) and vice versa.
* `min_size`: Minimum mask size in pixels. Smaller segmentations are discarded. Default is 15.
* `max_size`: Maximum mask size as a fraction of total image size. Default is 0.4.
* `cpsam_model`: Name of the CPSAM model to use or a path to a custom-trained model. Default is `cpsam_v2`.
* `tack_cells`: Whether to track cells using btrack. This is work in progress and should NOT be set to `true` right now.
* `mask_str`: Suffix that differentiates the mask from its corresponding image (e.g., _mask.tif).
* `folder`: Name of a subfolder (inside the `masks` folder) in which to save the masks.
* `percentiles=()`: Minimum and maximum percentile of the data to plot in the QC figure. What works best will depend on the input and may need some testing. Defaults to `(0, 100)`.
* `slices=()`: Which slices to plot in the QC figure. Should one or more float(s) `[0, 1]`, each of which is then multiplied by the number of slices X, Y, and Z. For example, if an image is 1000 x 1000 pixels big and contains 50 planes, and slice `0.5` is selected, then plane 25 (in x-y) , column 500 (in y-z) , and row 500 (in x-z) will be plotted. Defaults to `(0.25 0.5 0.75)`. Ignored if the input is not 3D.
* `dpi`: Resolution of the QC figure in DPI. Defaults to 300.
* `pixi_dir`: Path to this repository (including the `cpsam` folder itself).

Once all the parameters are set, launch the script: `sbatch segment.sh`.

## QC (only)
In case you already have segmented images and want do to only the QC, use the script `utils/run_qc.sh`. Specify the parameters as follows:
* `input_dir`: Images and/or directories containing the images (not masks) to plot.
* `filter_in`: Filter out images NOT containing ANY of these expressions.
* `mask_dir`: Relative (to the specified input) or absolute path of the directory containing the masks.
* `qc_dir`: Relative (to the specified input) or absolute path of the directory in which the QC figures will be saved.
* `channel`: Which channel to plot.

The parameters `filter_out`, `mask_str`, `percentiles`, `slices`, and `dpi` work as explained in the section above.

To launch the script: `sbatch utils/run_qc.sh`.


