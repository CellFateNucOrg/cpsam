#!/bin/bash
#SBATCH -J  cpsam_qc
#SBATCH -o logs/%x_%j.out
#SBATCH -t 1500
#SBATCH -c 8
#SBATCH --mem 16GB

#### Config ####

input_dir=(

)
filter_in=()
filter_out=()
mask_dir='masks'
mask_str='_mask.tif'
qc_dir='qc'
channel=1
percentiles=(0 99.9)
slices=(0.25 0.5 0.75)
dpi=600
pixi_dir='/path/to/cpsam'

#### Script ####

cd "${pixi_dir/Volumes/mnt}"

pixi run python utils/qc.py \
--input_dir "${input_dir[@]}" \
--filter_in "${filter_in[@]}" \
--filter_out "${filter_out[@]}" \
--mask_dir "${mask_dir/Volumes/mnt}" \
--mask_str "$mask_str" \
--qc_dir "${qc_dir/Volumes/mnt}" \
--channel "$channel" \
--percentiles "${percentiles[@]}" \
--slices "${slices[@]}" \
--dpi "$dpi"
