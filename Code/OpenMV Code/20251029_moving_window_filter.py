# Peak row detector + benchmark (WQXGA2-ready)  — Victor, 2025-10
import sensor, image, time, math

# -------------------- CONFIG --------------------
USE_WQXGA2   = True           # set False for QVGA quick tests
EXPOSURE_US  = 8000           # tune for your light
PRINT_HEADER = True           # one-time CSV header
DRAW_OVERLAY = False           # draw detected row

# Adaptive sampling: ~400 samples per row keeps work constant across resolutions
def choose_x_stride(w): return max(1, w // 200)

# Auto-window clamp (in rows)
WIN_MIN, WIN_MAX = 9, 71

# -------------------- CAMERA --------------------
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.WQXGA2 if USE_WQXGA2 else sensor.QVGA)
sensor.skip_frames(time=1200)
# sensor.set_auto_gain(False)
sensor.set_auto_whitebal(False)
# sensor.set_auto_exposure(False, exposure_us=EXPOSURE_US)

# -------------------- 1D helpers --------------------
def moving_avg(arr, k):
    """Moving average via prefix sum. Returns (smoothed, used_k)."""
    k = int(max(3, k) | 1)
    n = len(arr)
    ps = [0]*(n+1)
    for i in range(n):
        ps[i+1] = ps[i] + arr[i]
    out = [0.0]*n
    pad = k//2
    for i in range(n):
        a = 0 if i-pad < 0 else i-pad
        b = n-1 if i+pad >= n else i+pad
        out[i] = (ps[b+1] - ps[a]) / (b - a + 1)
    return out, k

def auto_window(rows):
    """Estimate smoothing window from bright-run length."""
    n = len(rows)
    mu = sum(rows)/n
    var = sum((v-mu)*(v-mu) for v in rows)/n
    sd  = math.sqrt(var)
    thr = mu + 0.5*sd

    best = cur = 0
    for v in rows:
        if v >= thr:
            cur += 1;  best = cur if cur > best else best
        else:
            cur = 0
    k = max(WIN_MIN, min(WIN_MAX, (best//2) | 1))
    return k

def argmax(arr):
    m, idx = -1e18, 0
    for i, v in enumerate(arr):
        if v > m: m, idx = v, i
    return idx

# -------------------- MAIN --------------------
clock = time.clock()
frame_id = 0

if PRINT_HEADER:
    # CSV header (stable for logging via USB)
    # ts_ms,frame,w,h,x_stride,win,peak_row,peak_row_sub,peak_val,fps
    print("ts_ms,frame,w,h,x_stride,win,peak_row,peak_row_sub,peak_val,fps")

while True:
    clock.tick()
    t0 = time.ticks_ms()

    img = sensor.snapshot()
    w, h = img.width(), img.height()
    X_STRIDE = choose_x_stride(w)

    # --- Row brightness sums with column stride ---
    # Striding makes WQXGA2 feasible while preserving the peak (stripe spans width).
    rows = [0]*h
    for y in range(h):
        s = 0
        for x in range(0, w, X_STRIDE):
            s += img.get_pixel(x, y)
        rows[y] = s

    # --- Smooth + peak ---
    k = auto_window(rows)
    smooth, k_used = moving_avg(rows, k)
    y0 = argmax(smooth)
    y_sub = float(y0)

    # Sub-row quadratic interpolation (three-point)
    if 1 <= y0 < h-1:
        a, b, c = smooth[y0-1], smooth[y0], smooth[y0+1]
        denom = (a - 2*b + c)
        if abs(denom) > 1e-6:
            y_sub = y0 + 0.5*(a - c)/denom

    peak_val = smooth[y0]

    # --- Overlay (optional) ---
    if DRAW_OVERLAY:
        img.draw_line(0, int(round(y_sub)), w-1, int(round(y_sub)), color=255, thickness=2)
        img.draw_string(2, 2, "y=%.2f k=%d s=%d FPS=%.1f" %
                        (y_sub, k_used, X_STRIDE, clock.fps()), color=255)

    # --- CSV print for logging over USB ---
    ts = time.ticks_ms()
    print("%d,%d,%d,%d,%d,%d,%d,%.3f,%.3f,%.3f" %
          (ts, frame_id, w, h, X_STRIDE, k_used, y0, y_sub, peak_val, clock.fps()))

    frame_id += 1
