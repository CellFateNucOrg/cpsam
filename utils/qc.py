import argparse
from pathlib import Path
import sys

from bioio import BioImage
from matplotlib.figure import Figure
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from skimage.color import label2rgb
from skimage.segmentation import find_boundaries

sys.path.append(str(Path(__file__).resolve().parent.parent))
from utils.io import collect_images


def plot_2d_mask(
    img: np.ndarray,
    mask: np.ndarray,
    percentiles: tuple[int, int] = (0, 100),
    dpi: int = 300,
    path: str | Path = None,
    show: bool = False
) -> None:
    """
    Plot image slices overlaid with the contours of corresponding masks.

    Args:
        img: Image data with dims ZYX or YX.
        mask: Mask data with dims ZYX or YX.
        percentiles: Percentiles defining the data range for the plots. Defaults to (0, 100).
        dpi: Resolution in DPI.
        show: Whether to print the figure inline.
        path: Path for saving the figure. If None, the figure is not saved.
    """
    # Set data range
    min_value = np.percentile(img, min(percentiles))
    max_value = np.percentile(img, max(percentiles))

    # Label edges
    edges = find_boundaries(mask, mode='thick')
    contours = label2rgb(edges * mask, bg_label=0)

    # Make figure
    fig = plt.figure(
        figsize=(2, 2),
        dpi=dpi,
        layout='tight'
    )

    # Plot image & contours
    plt.imshow(
        img[:, :],
        cmap='gray_r',
        vmin=min_value,
        vmax=max_value
    )
    plt.imshow(contours, alpha=(edges != 0))

    # Remove ticks & axes
    plt.xticks([])
    plt.yticks([])
    for axis in ['top','bottom','left','right']:
        plt.gca().spines[axis].set_linewidth(0.5)
    
    # Save figure
    fig.savefig(path)
    plt.close()


def plot_3d_mask(
    img: np.ndarray,
    mask: np.ndarray,
    percentiles: tuple[int, int] = (0, 100),
    slices: tuple[float, ...] = (0.25, 0.5, 0.75),
    dpi: int = 300,
    show: bool = False,
    path: str | Path = None
) -> None:
    """
    Plot image slices overlaid with the contours of corresponding masks.

    Args:
        img: Image data with dims ZYX or YX.
        mask: Mask data with dims ZYX or YX.
        percentiles: Percentiles defining the data range for the plots. Defaults to (0, 100).
        slices: Which slices to plot if the input has dims ZYX. Floats are multiplied by the number pixels in a given dim. Defaults to (0.3, 0.5, 0.7).
        dpi: Resolution in DPI.
        show: Whether to print the figure inline.
        path: Path for saving the figure. If None, the figure is not saved.
    """
    # Get dims
    z, y, x = img.shape

    # Set data range
    min_value = np.percentile(img, min(percentiles))
    max_value = np.percentile(img, max(percentiles))

    # Make a figure with one subfigure each for y-x, y-z, x-z
    fig = plt.figure(
        figsize=(len(slices) * 2, 1.6 * 2),
        dpi=dpi,
        layout='tight'
    )
    subfigs = fig.subfigures(
        nrows=3,
        ncols=1,
        height_ratios=(1, 0.2, 0.2)
    )

    # Add one subplot per slice
    yx_axs = subfigs[0].subplots(
        nrows=1,
        ncols=len(slices),
        squeeze=False,
        sharex=True,
        sharey=True
    )
    yz_axs = subfigs[1].subplots(
        nrows=1,
        ncols=len(slices),
        squeeze=False,
        sharex=True,
        sharey=True
    )
    xz_axs = subfigs[2].subplots(
        nrows=1,
        ncols=len(slices),
        squeeze=False,
        sharex=True,
        sharey=True
    )

    # Remove ticks & axes
    for axs in (yx_axs, yz_axs, xz_axs):
        for col in range(len(slices)):
            axs[0, col].set_xticks([])
            axs[0, col].set_yticks([])
            for axis in ['top','bottom','left','right']:
                axs[0, col].spines[axis].set_linewidth(0.5)

    # Make plots
    for i, s in enumerate(slices):
        # Get slices
        zi = min(int(z * s), z - 1)            
        yi = min(int(y * s), y - 1)
        xi = min(int(x * s), x - 1)

        # Label edges
        edges_z = find_boundaries(mask[zi, :, :], mode='thick')
        contours_z = label2rgb(edges_z * mask[zi, :, :], bg_label=0)
        edges_y = find_boundaries(mask[:, yi, :], mode='thick')
        contours_y = label2rgb(edges_y * mask[:, yi, :], bg_label=0)
        edges_x = find_boundaries(mask[:, :, xi], mode='thick')
        contours_x = label2rgb(edges_x * mask[:, :, xi], bg_label=0)

        # Plot slices
        yx_axs[0, i].imshow(
            img[zi, :, :],
            cmap='gray_r',
            vmin=min_value,
            vmax=max_value
        )
        yx_axs[0, i].imshow(contours_z, alpha=(edges_z != 0))
        yx_axs[0, i].set_title(f'Z={zi}/{z}', fontsize=6)

        xz_axs[0, i].imshow(
            img[:, yi, :],
            cmap='gray_r',
            vmin=min_value,
            vmax=max_value
        )
        xz_axs[0, i].imshow(contours_y, alpha=(edges_y != 0))
        xz_axs[0, i].set_title(f'Y={yi}/{y}', fontsize=6)

        yz_axs[0, i].imshow(
            img[:, :, xi],
            cmap='gray_r',
            vmin=min_value,
            vmax=max_value
        )
        yz_axs[0, i].imshow(contours_x, alpha=(edges_x != 0))
        yz_axs[0, i].set_title(f'X={xi}/{x}', fontsize=6)

    # Save figure
    fig.savefig(path)
    plt.close()


def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input_dir', nargs='+', required=True, help='List of images and/or directories containing images.')
    parser.add_argument('--filter_in', nargs='*', required=False, help='Filter out images not containing any of these strings.')
    parser.add_argument('--filter_out', nargs='*', required=False, help='Filter out images containing any of these strings.')
    parser.add_argument('--mask_dir', required=False, help='Subfolder containing the mask.')
    parser.add_argument('--mask_str', required=True, help='Suffix and file extension of the mask. File extension should be .tif, .npy or .npz')
    parser.add_argument('--qc_dir', required=False, help='Subfolder containing the mask.')
    parser.add_argument('--channel', required=True, help='Which channel to plot.')
    parser.add_argument('--percentiles', nargs=2, required=False, help='Minimum and maximum percentile of the data to plot')
    parser.add_argument('--slices', nargs='+', required=False, help='Float(s) specifying which slices to plot if input is 3D.')
    parser.add_argument('--dpi', required=True, help='Resolution of the QC figure in DPI.')
    return parser.parse_args()


def main():
    args = get_args()
    input_dir = [Path(e.replace('Volumes', 'mnt')) for e in args.input_dir]
    filter_in = [e for e in args.filter_in]
    filter_out = [e for e in args.filter_out]
    mask_dir = Path(args.mask_dir)
    mask_str = args.mask_str
    qc_dir = Path(args.qc_dir)
    channel = int(args.channel)
    percentiles = tuple(float(f) for f in args.percentiles)
    slices = tuple(float(f) for f in args.slices)
    dpi = int(args.dpi)

    # Collect raw images
    imgs = []
    for path in input_dir:
        # p = Path(path.replace('Volumes', 'mnt'))
        imgs += collect_images(
            path,
            in_or=filter_in,
            out_or=filter_out
        ) if path.is_dir() else [path]

    # Make a list of dicts, each containing an image-mask pair & the path of the output plot
    img_pairs = [
        {
            'image': path,
            'mask': (
                mask_dir / f'{path.stem}{mask_str}'
                if mask_dir.is_absolute() else
                path.parent / mask_dir / f'{path.stem}{mask_str}'
            ),
            'plot': (
                qc_dir / f'{path.stem}.pdf'
                if qc_dir.is_absolute() else
                path.parent / qc_dir / f'{path.stem}.pdf'
            )
        } for path in imgs
    ]

    # Make plots
    for img in img_pairs:
        # Get image & mask data
        read_img = BioImage(img['image'])
        img_data = read_img.get_image_data('TCZYX', C=channel).squeeze()
        read_mask = BioImage(img['mask'])
        mask_data = read_mask.get_image_data('TCZYX').squeeze()

        # Set path of the output plot
        fig_path = img['plot']
        fig_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Plot slices in y-x, y-z, x-z if input is 3D
        if read_img.dims['Z'][0] > 1:
            plot_3d_mask(
                img_data.squeeze(),
                mask_data.squeeze(),
                percentiles = percentiles,
                slices=slices,
                dpi=dpi,
                path=fig_path
            )

        # Else make a single y-x plot
        else:            
            plot_2d_mask(
                img_data.squeeze(),
                mask_data.squeeze(),
                percentiles = percentiles,
                dpi=dpi,
                path=fig_path,
            )


if __name__=='__main__':
    # Use matplotlib backend without qt
    import matplotlib
    matplotlib.use("Agg")

    main()
