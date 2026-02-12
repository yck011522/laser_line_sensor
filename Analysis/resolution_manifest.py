# ============================================================
# Resolution manifest (auto-derived from scanned datasets)
# Ordered by vertical pixel height ascending.
# ============================================================

from collections import OrderedDict

RESOLUTION_INFO = OrderedDict([
    ("QQVGA",   (160, 120)),
    ("HQVGA",   (240, 160)),
    ("QVGA",    (320, 240)),
    ("VGA",     (640, 480)),
    ("SVGA",    (800, 600)),
    ("XGA",     (1024, 768)),
    ("WQXGA2",  (2592, 1944)),   # Full native resolution
])

RESOLUTIONS_ORDERED = list(RESOLUTION_INFO.keys())

def legend_label(res_name: str) -> str:
    """
    Returns legend format like: 'VGA (480)'
    """
    width, height = RESOLUTION_INFO[res_name]
    return f"{res_name} ({height})"

def get_resolution_height(res_name: str) -> int:
    return RESOLUTION_INFO[res_name][1]

def get_resolution_width(res_name: str) -> int:
    return RESOLUTION_INFO[res_name][0]
