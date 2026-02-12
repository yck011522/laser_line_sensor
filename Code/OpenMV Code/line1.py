import sensor, image, time, math

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.VGA)
sensor.skip_frames(time=1200)
sensor.set_auto_gain(True)
sensor.set_auto_whitebal(False)  # keep WB off in GS
sensor.set_auto_exposure(True)
INVERT = True
CLIP_LOW, CLIP_HIGH = 0.01, 0.99
MAXC = 6.0

def auto_contrast(img):
    # percentile linear stretch (Photoshop-like)
    h  = img.get_histogram()
    lo = h.get_percentile(CLIP_LOW ).value()
    hi = h.get_percentile(CLIP_HIGH).value()
    c  = min(MAXC, 255.0 / max(1, hi - lo))
    b  = -(lo/255.0) * c
    img.gamma_corr(gamma=1.0, contrast=c, brightness=b)

def coarse_theta(img):
    # work on a small copy for speed
    small = img.copy()
    small.resize(320, 240)  # QVGA
    small.find_edges(image.EDGE_CANNY, threshold=(40,120))
    best = None
    for L in small.find_lines(threshold=1200, theta_margin=2, rho_margin=6):
        if (best is None) or (L.length() > best.length()):
            best = L
    if best:
        return math.radians(best.theta())  # θ in radians
    return None

def profile_peak_subpx(img, x0, y0, nx, ny, halfw=20, step=1):
    # sample intensities along the normal line, integer sampling
    vals = []
    pts  = []
    for s in range(-halfw, halfw+1, step):
        x = int(round(x0 + nx*s)); y = int(round(y0 + ny*s))
        if 0 <= x < img.width() and 0 <= y < img.height():
            vals.append(img.get_pixel(x, y))
            pts.append((x, y, s))
    if len(vals) < 5: return None  # too short
    # find brightest sample index i0
    i0 = max(range(1, len(vals)-1), key=lambda i: vals[i])
    im1, i0v, ip1 = vals[i0-1], vals[i0], vals[i0+1]
    denom = (im1 - 2*i0v + ip1)
    if denom == 0: delta = 0.0
    else:
        # 3-point parabola vertex offset in sample units
        delta = 0.5 * (im1 - ip1) / denom
    s_peak = pts[i0][2] + delta  # sub-pixel position along normal
    return s_peak  # signed offset (pixels) from (x0,y0) toward +n

while True:
    img = sensor.snapshot()
    if INVERT: img.invert()
    auto_contrast(img)

    # 1) coarse θ (reuse occasionally; not every frame if stable)
    theta = coarse_theta(img)
    if theta is None: continue
    # line normal (unit)
    nx, ny = math.cos(theta + math.pi/2), math.sin(theta + math.pi/2)

    # pick a few anchor points across the frame (equally spaced along tangent)
    K = 16
    offsets = []
    for k in range(K):
        t = (k + 0.5) / K
        x0 = int(t * (img.width()-1))
        y0 = int(math.tan(theta) * (x0 - img.width()/2) + img.height()/2)
        # keep y0 in bounds; skip bad anchors
        if 2 <= y0 < img.height()-2:
            s = profile_peak_subpx(img, x0, y0, nx, ny, halfw=24, step=1)
            if s is not None:
                offsets.append(s)

    if offsets:
        # average signed normal offset → refine rho; low-pass if needed
        mean_off = sum(offsets)/len(offsets)
        # (Optional) draw a visual: shift points by mean_off*normal
        for k in range(0, img.width(), 40):
            x = int(k + nx*mean_off); y = int(int(math.tan(theta)*(k - img.width()/2) + img.height()/2) + ny*mean_off)
            if 0 <= x < img.width() and 0 <= y < img.height():
                img.draw_cross(x, y, 5, color=255)

    # (Optional) print sub-pixel normal offset in px
    # print("mean normal offset:", mean_off if offsets else None)
