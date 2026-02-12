import sensor, time, image, math

# --- Camera setup (your tested block) ---
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)          # 320x240
sensor.skip_frames(time=1500)
sensor.set_auto_gain(False)
sensor.set_auto_whitebal(False)
sensor.set_auto_exposure(False, exposure_us=8000)

CLIP_LOW, CLIP_HIGH = 0.05, 0.95
MAX_CONTRAST = 6.0

# --- Tunables for edge/line ---
CANNY_LOW, CANNY_HIGH = 130, 200           # raise to reduce noise, e.g., (60, 180)
HOUGH_THR = 1000                           # raise to require stronger lines
THETA_MARG, RHO_MARG = 1, 1                # merging tolerances
MIN_MAG = 1200

clock = time.clock()

while True:
    clock.tick()
    img = sensor.snapshot()

    # Auto-contrast (Photoshop-like stretch via percentiles)
    h  = img.get_histogram()
    lo = h.get_percentile(CLIP_LOW ).value()
    hi = h.get_percentile(CLIP_HIGH).value()
    rng = max(1, hi - lo)
    c   = min(MAX_CONTRAST, 255.0 / rng)
    b   = - (lo / 255.0) * c
    img.gamma_corr(gamma=1.0, contrast=c, brightness=b)

    # Optional mild denoise (comment out if it hurts edges)
    # img.mean(1)

    # --- Canny → Hough lines ---
    img.find_edges(image.EDGE_CANNY, threshold=(CANNY_LOW, CANNY_HIGH))
    img.dilate(1)
    best = None; best_len2 = -1
    lines = img.find_lines(
        threshold=HOUGH_THR,
        theta_margin=THETA_MARG,
        rho_margin=RHO_MARG,
        x_stride = 5,
        y_stride = 5
        ) or []
    for L in lines:
        # Draw every line
        if L.magnitude() >= MIN_MAG:
            img.draw_line(L.line(), color=88, thickness=1)

        # Track longest
        x1,y1,x2,y2 = L.line()
        ln2 = (x2-x1)*(x2-x1) + (y2-y1)*(y2-y1)
        if ln2 > best_len2 and L.magnitude() >= MIN_MAG:
            best_len2 = ln2
            best = L

    print("line count =%i" % len(lines))
    print("magnitude = ", [L.magnitude() for L in lines])
    print("thetas = ", [L.theta() for L in lines])

    if best:
        img.draw_line(best.line(), color=200, thickness=2)


    img.draw_string(2, 2, "FPS =%.2f" % clock.fps(), color=255)


