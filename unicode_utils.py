"""Utility to read images whose paths may contain non-ASCII characters."""

import cv2
import numpy as np


def imread_unicode(path: str, flags: int = cv2.IMREAD_COLOR):
    """Read an image file that may have a Unicode path.

    OpenCV's cv2.imread fails on some platforms when the path contains
    non-ASCII characters. This wrapper uses numpy to read raw bytes and
    then decodes via cv2.imdecode.
    """
    try:
        data = np.fromfile(path, dtype=np.uint8)
        img = cv2.imdecode(data, flags)
        return img
    except Exception as e:
        print(f"[imread_unicode] Error reading {path}: {e}")
        return None
