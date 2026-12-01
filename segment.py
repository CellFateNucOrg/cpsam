import argparse
from datetime import datetime
from pathlib import Path
import sys

from bioio import BioImage
from cellpose import models
import json
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from utils.io import collect_images, save_mask
from utils.qc import plot_2d_mask, plot_3d_mask


def relabel_dupes(mask: np.ndarray) -> np.ndarray:
    """Relabel duplicate labels across time points."""
    for ti in range(mask.shape[0]):
        data_t = mask[ti, ...]
        labels = np.unique(data_t[data_t > 0])
        if ti == 0:
            used_labels = set(labels.tolist())
        else:
            for label in labels:
                if label in used_labels:
                    next_label = max(used_labels) + 1
                    data_t[data_t == label] = next_label
                    used_labels.add(next_label)
                else:
                    used_labels.add(label)
    return mask


# def track_cells():
#     """WIP: Track cells across frames using btrack and update the labels accordingly."""
#     import btrack
#     tracker = btrack.BayesianTracker()


def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input_dir', required=True, help='Directories with images to segment.')
    parser.add_argument('--filter_out', required=False, nargs='*', help='Filter out files containing any of these expressions.')
    parser.add_argument('--skip_old', required=False, help='Whether to skip previously segmented images.')
    parser.add_argument('--channel', required=True, type=int, help='Which channel to segment.')
    parser.add_argument('--batch_size', required=False, type=int, help='Number of tiles processed in parallel.')
    parser.add_argument('--cellprob_threshold', required=False, type=float, help='Pixels are segmented if their probability of being part of an object is bigger than this.')
    parser.add_argument('--stitch_threshold', required=False, type=float, help='Masks in adjacent planes are stitched in 3D if the overlap is bigger than this.')
    parser.add_argument('--min_size', required=False, type=int, help='Minimum object size in pixel. Smaller segmentations are discarded.')
    parser.add_argument('--max_size_fraction', required=False, type=float, help='Maximum object size as a fraction of image size. Bigger segmentations are discarded.')
    parser.add_argument('--cpsam_model', required=False, help='Name of the CPSAM (or path to a custom) model to use.')
    parser.add_argument('--track_cells', required=False, help='Whether to track cell nuclei across time points and through cell divisions.')
    parser.add_argument('--mask_str', required=True, help='Suffix and file extension of the mask. File extension should be .tif, .npy or .npz')
    parser.add_argument('--folder', required=False, help='Optional subfolder (inside masks folder) in which the masks will be saved.')
    parser.add_argument('--percentiles', required=False, nargs=2, help='Minimum and maximum percentile of the data to plot.')
    parser.add_argument('--slices', required=False, nargs='+', help='Float(s) specifying which slices to plot if input is 3D.')
    parser.add_argument('--dpi', required=False, help='Resolution of the QC figure in DPI.')
    return parser.parse_args()


def main():
    args = get_args()
    input_dir = Path(args.input_dir)
    filter_out = [s for s in args.filter_out]
    skip_old = args.skip_old.lower() in ('1', 'true')
    channel = int(args.channel)
    batch_size = int(args.batch_size)
    cellprob_threshold = float(args.cellprob_threshold)
    stitch_threshold = float(args.stitch_threshold)
    min_size = int(args.min_size)
    max_size_fraction = float(args.max_size_fraction)
    cpsam_model = args.cpsam_model
    track_cells = args.track_cells.lower() in ('1', 'true')
    mask_str = args.mask_str
    folder = args.folder
    percentiles = tuple(float(f) for f in args.percentiles)
    slices = tuple(float(f) for f in args.slices)
    dpi = int(args.dpi)
    
    # Collect images
    imgs = collect_images(input_dir, out_or=filter_out)

    # Load model
    model = models.CellposeModel(
        pretrained_model=cpsam_model or 'cpsam_v2',
        gpu=True
    )
    

    # Make dirs
    masks_dir = input_dir / 'masks' / folder
    masks_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = masks_dir / 'logs'
    logs_dir.mkdir(parents=True, exist_ok=True)
    qc_dir = masks_dir / 'qc'
    qc_dir.mkdir(parents=True, exist_ok=True)

    for img_path in imgs:
        # Make path for the mask
        mask_path = masks_dir / f'{img_path.stem}{mask_str}'

        # Segment image if a mask doesn't exist yet or skip_old is False
        if mask_path.exists() and skip_old:
            continue
        else:
            print(f'Segmenting image {img_path.name}')

            # Read image & get dims
            img = BioImage(img_path)
            t, z = img.dims['T', 'Z']

            # Set CPSAM parameters
            cpsam_params = {
                'batch_size': batch_size or 64,
                'cellprob_threshold': cellprob_threshold or 0,
                'min_size': min_size or 15,
                'max_size_fraction': max_size_fraction or 0.1,
            }

            # Set Z axis & add stitching threshold if the image is 3D
            if z > 1:
                cpsam_params['z_axis'] = 0
                cpsam_params['stitch_threshold'] = stitch_threshold or 0.5

            # Make list for the masks
            t_masks = []

            # Loop over time points
            for ti in range(t):
                # Segment data from current time point
                data = img.get_image_data(
                    'TCZYX',
                    T=ti,
                    C=channel
                ).squeeze()
                mask, _, _ = model.eval(data, **cpsam_params)

                # If the mask contains a single frame, plot it and expand its dims for saving
                if t == 1:
                    # Set path
                    qc_path = qc_dir / f'{img_path.stem}.pdf'

                    # Plot image & mask
                    if z > 1:
                        plot_3d_mask(
                            img=data,
                            mask=mask,
                            percentiles=percentiles,
                            slices=slices,
                            dpi=dpi,
                            path=qc_path
                        )
                    else:
                        plot_2d_mask(
                            img=data,
                            mask=mask,
                            percentiles=percentiles,
                            dpi=dpi,
                            path=qc_path
                        )
                    mask = np.expand_dims(mask, axis=(0, 1)) # Add back T & C axes

                # Else add it to the list for stacking
                else:
                    t_masks.append(mask)

            # If the mask contains multiple frames...
            if t > 1:
                # ...stack the frames
                mask = np.stack(t_masks, axis=0)

                # ...either track the cells with btrack or relabel duplicates manually
                if track_cells:
                    continue
                else:
                    mask = relabel_dupes(mask)

                # ...make one QC plot each
                for ti in range(t):
                    # Set path
                    qc_path = qc_dir / f'{img_path.stem}_t{ti:03}.pdf'

                    # Get data for current time point
                    data_t = img.get_image_data(
                        'TCZYX',
                        T=ti,
                        C=channel
                    ).squeeze()
                    mask_t = mask[ti, ...]

                    # Plot image & mask
                    if z > 1:
                        plot_3d_mask(
                            img=data,
                            mask=mask,
                            percentiles=percentiles,
                            slices=slices,
                            dpi=dpi,
                            path=qc_path
                        )
                    else:
                        plot_2d_mask(
                            img=data,
                            mask=mask,
                            percentiles=percentiles,
                            dpi=dpi,
                            path=qc_path
                        )

                # ...and lastly expand the dims for saving
                mask = np.expand_dims(mask, axis=1) # Add C axis

            # Save mask
            save_mask(mask, mask_path)

            # Save metadata
            metadata_path = logs_dir / f'{img_path.stem}.json'
            params = {
                'image': img_path.name,
                'model': model.pretrained_model,
                'parameters': cpsam_params,
                'created': datetime.now().isoformat(timespec='seconds')
            }
            with open(metadata_path, 'w') as f:
                json.dump(params, f, indent=4)


if __name__=='__main__':
    main()
