# OpenMV Laser Line Detector - Command-Driven Script
# Supports: PING, MEASURE <N>, SNAP
# Performs peak row detection with subpixel accuracy and timing info.

import sensor, time, math, sys, pyb
from machine import LED
usb = pyb.USB_VCP()

# -------------------- CONFIGURATION --------------------
EXPOSURE_US = 18000     # fixed exposure time in microseconds
GAIN_DB = 30           # analog gain, fixed
USE_RAW = True         # if True, SNAP will send compressed image binary
led = LED("LED_BLUE")  # You can also try "LED_RED", "LED_GREEN" depending on board

# Output resolution settings
WIN_MIN, WIN_MAX = 9, 71  # bounds for auto smoothing window

MAX_SAMPLES = 500  # prevent accidental overrun from host script

# List of resolutions to sweep during MEASURE command
RES_LIST = [
    # (sensor.QQVGA, "QQVGA"),
    # (sensor.QVGA,  "QVGA"),
    (sensor.VGA,   "VGA"),
    # (sensor.HQVGA, "HQVGA"),
    # (sensor.SVGA,  "SVGA"),
    # (sensor.XGA,   "XGA"),
    # (sensor.WQXGA2,"WQXGA2")
]

# -------------------- SENSOR INITIALIZATION --------------------
def init_sensor(res):
    """Initialize the camera sensor to grayscale mode with fixed settings."""
    sensor.reset()
    sensor.set_pixformat(sensor.GRAYSCALE)
    sensor.set_framesize(res)
    # sensor.set_auto_gain(False, gain_db=GAIN_DB)
    sensor.set_auto_whitebal(False)
    # sensor.set_auto_exposure(False, exposure_us=EXPOSURE_US)
    sensor.skip_frames(time=1200)
    # Capture one image to stablize the result
    sensor.snapshot()

# -------------------- 1D SIGNAL PROCESSING HELPERS --------------------
def moving_avg(arr, k):
    """
    Simple moving average over a 1D array.
    Returns smoothed array and actual window size used.
    """
    k = int(max(3, k) | 1)  # ensure odd window
    n = len(arr)
    ps = [0] * (n + 1)  # prefix sum
    for i in range(n):
        ps[i+1] = ps[i] + arr[i]
    out = [0.0] * n
    pad = k // 2
    for i in range(n):
        a = max(0, i - pad)
        b = min(n - 1, i + pad)
        out[i] = (ps[b+1] - ps[a]) / (b - a + 1)
    return out, k

def auto_window(rows):
    """
    Auto-select a smoothing window size based on variance of the input.
    Uses standard deviation thresholding to estimate region width.
    """
    n = len(rows)
    mu = sum(rows) / n
    var = sum((v - mu) ** 2 for v in rows) / n
    sd = math.sqrt(var)
    thr = mu + 0.5 * sd  # threshold = μ + 0.5σ

    # Estimate "bright band width" as continuous region above threshold
    best = cur = 0
    for v in rows:
        if v >= thr:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return max(WIN_MIN, min(WIN_MAX, (best // 2) | 1))  # make it odd

def argmax(arr):
    """Return index of maximum value."""
    m, idx = -1e18, 0
    for i, v in enumerate(arr):
        if v > m:
            m, idx = v, i
    return idx

def subpixel_fit3(a, b, c):
    """
    3-point quadratic interpolation to refine peak position.
    Formula: x_peak = i + 0.5 * (a - c) / (a - 2b + c)
    Where:
      - a = f(i-1), b = f(i), c = f(i+1)
      - returns subpixel offset from index i
    """
    denom = (a - 2*b + c)
    if abs(denom) < 1e-6:
        return 0.0
    return 0.5 * (a - c) / denom

def subpixel_fit5(p):
    """
    Robust 5-point quadratic fit (approximation of Savitzky–Golay).
    p = [a,b,c,d,e] = [f(i-2), f(i-1), f(i), f(i+1), f(i+2)]
    Returns a subpixel offset δ such that peak ≈ i + δ.
    """
    a, b, c, d, e = p

    # --- Sanity checks ---
    # Pyramid shape: center must be the largest
    if not (c >= b and c >= d and c >= a and c >= e):
        return 0.0

    # --- Compute derivatives (central differences) ---
    # First derivative at center (f'(i))
    num = (a - 8*b + 8*d - e) / 12.0
    # Second derivative at center (f''(i))
    denom = ( -a + 16*b - 30*c + 16*d - e ) / 12.0

    if abs(denom) < 1e-6:
        return 0.0

    delta = -num / denom  # Vertex offset = -f'(i)/f''(i)

    # --- Range check ---
    if not (-1.5 <= delta <= 1.5):  # typical subpixel range
        return 0.0

    return delta


# -------------------- DATA COLLECTION --------------------
def take_measurement(sample_idx, res_name):
    """
    Captures one frame and analyzes the laser line peak.
    Outputs a single CSV line to stdout.
    """
    t0 = time.ticks_ms()
    img = sensor.snapshot()
    t1 = time.ticks_ms()

    w, h = img.width(), img.height()

    # Row brightness via mean gray levels (no column subsampling)
    rows = [0.0] * h
    for y in range(h):
        s = img.get_statistics(roi=(0, y, w, 1))
        rows[y] = s.l_mean() * w  # convert mean to total brightness

    t2 = time.ticks_ms()

    # Smoothing + peak detection
    k = auto_window(rows)
    smooth, k_used = moving_avg(rows, k)
    y0 = argmax(smooth)               # integer peak row (argmax on smoothed rows)
    y_idx = y0

    # --- Subpixel Estimation ---
    y_sub_3 = float(y0)
    if 1 <= y0 < h-1:
        y_sub_3 += subpixel_fit3(smooth[y0-1], smooth[y0], smooth[y0+1])

    # Prepare default 5-point neighborhood (safe for borders)
    p = [0.0, 0.0, 0.0, 0.0, 0.0]
    if 2 <= y0 < h-2:
        p = [smooth[y0+i] for i in [-2, -1, 0, 1, 2]]
    y_sub_5 = float(y0)
    if 2 <= y0 < h-2:
        y_sub_5 += subpixel_fit5(p)

    t3 = time.ticks_ms()

    # --- CSV Output ---
    # Format:
    # sample,res,w,h,k_used,y_idx,y3,y5,v_m2,v_m1,v_0,v_p1,v_p2,t_snap,t_stat,t_peak
    print("%d,%s,%d,%d,%d,%d,%.3f,%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%d,%d,%d" %
          (sample_idx, res_name, w, h, k_used, y_idx,
           y_sub_3, y_sub_5,
           p[0], p[1], p[2], p[3], p[4],
           time.ticks_diff(t1, t0),    # snap time
           time.ticks_diff(t2, t1),    # row stat
           time.ticks_diff(t3, t2)))   # subpixel+print


# -------------------- IMAGE SNAP --------------------
def send_snap_raw():
    """
    Sends one JPEG-compressed image to stdout for USB transfer.
    Useful for debugging visual alignment.
    """
    img = sensor.snapshot()
    sys.stdout.write(img.compress(quality=90).bytearray())

# -------------------- COMMAND INTERPRETER --------------------
# -------------------- MAIN LOOP --------------------
init_sensor(sensor.VGA)
take_measurement(0, 'VGA')
while True:
    try:
        # --- LED Heartbeat while waiting for command ---
        led.on()
        time.sleep_ms(500)
        led.off()
        time.sleep_ms(500)

        # --- Check for incoming command (non-blocking) ---
        if usb.any():
            cmd = usb.readline().decode().strip()

            # Turn off LED before entering work mode
            led.off()

            if cmd == "PING":
                print("PONG")

            elif cmd.startswith("MEASURE"):
                n = min(int(cmd.split()[1]), MAX_SAMPLES)
                for res, name in RES_LIST:
                    init_sensor(res)
                    for i in range(n):
                        take_measurement(i, name)
                        time.sleep_ms(100)  # Optional short pause between samples
                print("COMPLETE")

            elif cmd == "SNAP":
                send_snap_raw()

            else:
                print("ERR: Unknown command")

    except Exception as e:
        print("ERR:", str(e))
