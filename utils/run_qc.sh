#!/bin/bash
#SBATCH -J  cpsam_qc
#SBATCH -o logs/%x_%j.out
#SBATCH -t 1500
#SBATCH -c 8
#SBATCH --mem 16GB
#SBATCH --mail-type END,FAIL
#SBATCH --mail-user dario.bernasconi@unibe.ch

#### Config ####

src=(
'/Volumes/meister.data/dario/imaging/1548/20261006_l1'
)
filter_in=(001)
filter_out=(bf 10x 20x max)
mask_folder='dw/masks/'
mask_suffix='_dw_mask.tif'
channel=0
slices=(0.25 0.5 0.75)
percentiles=(0 99.9)
dpi=450

#### Script ####

pixi run python qc.py \
--src "${src[@]}" \
--filter_in "${filter_in[@]}" \
--filter_out "${filter_out[@]}" \
--mask_folder "$mask_folder" \
--mask_suffix "$mask_suffix" \
--channel "$channel" \
--slices "${slices[@]}" \
--percentiles "${percentiles[@]}" \
--dpi "$dpi"