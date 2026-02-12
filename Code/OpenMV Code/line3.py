import sensor, time, image, math

# --- Camera setup (your tested block) ---
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)          # 320x240
sensor.skip_frames(time=1500)
sensor.set_auto_gain(False)
sensor.set_auto_whitebal(False)
sensor.set_auto_exposure(False, exposure_us=8000)

CLIP_LOW, CLIP_HIGH = 0.25, 0.95
MAX_CONTRAST = 6.0

# --- Tunables for segment detection ---
MERGE_DIST = 25           # pixels apart to merge segments
THETA_DIFF = 8            # deg apart to merge segments
MIN_LEN = 30              # ignore tiny fragments
clock = time.clock()

while True:
    clock.tick()
    img = sensor.snapshot()

    # --- Auto-contrast (Photoshop-like stretch via percentiles) ---
    h  = img.get_histogram()
    lo = h.get_percentile(CLIP_LOW ).value()
    hi = h.get_percentile(CLIP_HIGH).value()
    rng = max(1, hi - lo)
    c   = min(MAX_CONTRAST, 255.0 / rng)
    b   = - (lo / 255.0) * c
    img.gamma_corr(gamma=1.0, contrast=c, brightness=b)

    # Optional mild denoise
    # img.mean(1)

    # --- LSD line-segment detection (no Canny) ---
    segs = img.find_line_segments(merge_distance=MERGE_DIST,
                                  max_theta_diff=THETA_DIFF) or []

    # Draw and record info
    best = None
    best_len = 0
    magnitudes, thetas, lengths = [], [], []

    for L in segs:
        if L.length() < MIN_LEN:
            continue
        img.draw_line(L.line(), color=88, thickness=1)

        magnitudes.append(L.magnitude())
        thetas.append(L.theta())
        lengths.append(L.length())

        if L.length() > best_len:
            best_len = L.length()
            best = L

    # Highlight best segment
    if best:
        img.draw_line(best.line(), color=200, thickness=2)
        img.draw_string(2, 10, "Angle=%.2f Mag=%.2f Length==%.2f" % (best.theta(), best.magnitude(), best.length()), color=255)

    # Debug prints
    print("segment count =", len(segs))
    print("lengths =", lengths)
    print("magnitudes =", magnitudes)
    print("thetas =", thetas)

    img.draw_string(2, 2, "FPS =%.2f" % clock.fps(), color=255)

