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
'/Volumes/meister.data/meli/daf19_imaging/20261108_ma_crest_sd_1566_hs_l3/dw'
)
filter_in=('001')
filter_out=(.DS_Store bf 10x 20x max)
mask_dir='masks/channel_1_mCherry'
mask_str='_mask.tif'
qc_dir=/Volumes/meister.data/meli/daf19_imaging/20261108_ma_crest_sd_1566_hs_l3/dw/qc
channel=1
percentiles=(0 99.9)
slices=(0.25 0.5 0.75)
dpi=450
pixi_dir=/Volumes/meister.data/dario/code/cpsam

#### Script ####
cd "${pixi_dir/Volumes/mnt}"

pixi run python utils/qc.py \
--src "${src[@]}" \
--filter_in "${filter_in[@]}" \
--filter_out "${filter_out[@]}" \
--mask_dir "${mask_dir/Volumes/mnt}" \
--mask_str "$mask_str" \
--qc_dir "${qc_dir/Volumes/mnt}" \
--channel "$channel" \
--percentiles "${percentiles[@]}" \
--slices "${slices[@]}" \
--dpi "$dpi"
