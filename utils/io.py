from pathlib import Path

from bioio_ome_tiff.writers import OmeTiffWriter
import numpy as np


def collect_images(
    dir_: str | Path,
    ftypes: list[str] | None = None,
    in_and: list[str] | None = None,
    in_or: list[str] | None = None,
    out_and: list[str] | None = None,
    out_or: list[str] | None = None,
) -> list[Path]:
    """
    Collect image files from a directory based on file types and filename filters.

    Args:
        dir_: Directory to search.
        ftypes: File extensions to include. Defaults to ['.tif', '.nd2', '.czi', '.lif'].
        in_and: Include files containing all specified strings.
        in_or: Include files containing at least one specified string.
        out_and: Exclude files containing all specified strings.
        out_or: Exclude files containing any specified string.

    Returns:
        Sorted list of matching file paths.
    """
    p = Path(dir_)
    ftypes = ['.tif', '.nd2', '.czi', '.lif'] if ftypes is None else ftypes
    imgs = []

    for item in p.iterdir():
        if item.suffix not in ftypes:
            continue
        if in_or and not any(f in item.name for f in in_or):
            continue
        if in_and and not all(f in item.name for f in in_and):
            continue
        if out_or and any(f in item.name for f in out_or):
            continue
        if out_and and all(f in item.name for f in out_and):
            continue
        imgs.append(item)

    return sorted(imgs)


def save_mask(mask: np.ndarray, mask_path: str | Path) -> None:
    """Save a mask as .tif, .npy, or .npz."""
    if mask_path.suffix == '.tif':
        OmeTiffWriter.save(mask, mask_path)
    elif mask_path.suffix == '.npy':
        np.save(mask_path, mask)
    elif mask_path.suffix == '.npz':
        np.savez(mask_path, mask)
    else:
        raise ValueError(f'Unsupported mask format: {mask_path.suffix}. Use .tif, .npy, or .npz.')