# openmv_test.py — minimal 2-way USB CDC echo for communication test
import time
from pyb import USB_VCP

vcp = USB_VCP()

vcp.write(b"[OpenMV Ready]\n")

while True:
    if vcp.any():
        line = vcp.read().strip()
        if line:
            # Echo back with a marker to show it's from OpenMV
            vcp.write(b"[OpenMV Echo] " + line + b"\n")
    time.sleep_ms(10)
