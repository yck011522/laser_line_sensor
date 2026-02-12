import sensor, time, image, math

# --- Camera setup ---
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)          # 320x240
sensor.skip_frames(time=1200)
sensor.set_auto_gain(False); sensor.set_auto_whitebal(False)
sensor.set_auto_exposure(False, exposure_us=8000)

# Auto-contrast (percentile stretch)
CLIP_LOW, CLIP_HIGH, MAXC = 0.25, 0.95, 6.0

# LSD tuned to keep the two edges separate
MERGE_DIST = 5           # small => don’t fuse both sides of stripe
THETA_DIFF = 10
MIN_LEN    = 50
MIN_MAG    = 6

# Pairing rules (two strongest, nearly parallel edges)
TOPK      = 8
ANG_MATCH = 3.0          # deg: parallelism requirement between the two edges
MIN_SEP   = 12.0         # px: min normal separation between edges to accept a pair

# Post-merge (bridge small gaps on each edge)
ANG_KEEP  = 5.0          # deg: keep segs within ± this of chosen theta
RHO_TOL   = 2.0          # px: same side if rho close
GAP_MAX   = 12.0         # px: max gap along edge (t-axis) to merge intervals

clock = time.clock()

# ---------- helpers ----------
def autocontrast(img):
    h = img.get_histogram()
    lo = h.get_percentile(CLIP_LOW).value()
    hi = h.get_percentile(CLIP_HIGH).value()
    c  = min(MAXC, 255.0 / max(1, hi - lo))
    b  = - (lo / 255.0) * c
    img.gamma_corr(gamma=1.0, contrast=c, brightness=b)

def theta_float(L):
    x1, y1, x2, y2 = L.line()
    # Tangent direction of segment:
    t = math.degrees(math.atan2(y2 - y1, x2 - x1))
    # Convert to normal direction (perpendicular) for rho projection:
    t = (t + 90.0) % 180.0
    return t

def angdiff(a, b):
    d = abs(a - b) % 180.0
    return d if d <= 90.0 else 180.0 - d

def rho_theta_of_segment(theta_deg, L):
    """Project segment endpoints to (rho, t1, t2) for a given theta."""
    th = math.radians(theta_deg)
    c, s = math.cos(th), math.sin(th)
    x1,y1,x2,y2 = L.line()
    # normal n=(c,s), tangent u=(-s,c)
    rho = 0.5 * ((x1*c + y1*s) + (x2*c + y2*s))
    t1  =  x1*(-s) + y1*c
    t2  =  x2*(-s) + y2*c
    if t2 < t1: t1, t2 = t2, t1
    return rho, t1, t2

def draw_rho_theta(img, rho, theta_deg, color=255, thickness=2):
    th = math.radians(theta_deg); c, s = math.cos(th), math.sin(th)
    w,h = img.width(), img.height()
    P=[]
    if abs(s) > 1e-6:
        y = (rho - 0*c)/s
        if 0 <= y < h: P.append((0,int(y)))
        y = (rho - (w-1)*c)/s
        if 0 <= y < h: P.append((w-1,int(y)))
    if abs(c) > 1e-6:
        x = (rho - 0*s)/c
        if 0 <= x < w: P.append((int(x),0))
        x = (rho - (h-1)*s)/c
        if 0 <= x < w: P.append((int(x),h-1))
    if len(P) >= 2:
        (x1,y1),(x2,y2) = P[0], P[1]
        img.draw_line(x1,y1,x2,y2, color=color, thickness=thickness)

def merge_side(interval_items):
    """Merge collinear fragments along t-axis; items = [(rho,t1,t2,W), ...]."""
    if not interval_items: return None
    items = sorted(interval_items, key=lambda x: x[1])  # by t1
    crho, ct1, ct2, cW = items[0]
    merged = []
    for (rho,t1,t2,W) in items[1:]:
        if abs(rho - crho) <= RHO_TOL and (t1 - ct2) <= GAP_MAX:
            totalW = cW + W
            crho   = (crho*cW + rho*W)/max(1e-6, totalW)  # weighted rho
            ct2    = max(ct2, t2)
            cW     = totalW
        else:
            merged.append((crho, ct1, ct2, cW))
            crho, ct1, ct2, cW = rho, t1, t2, W
    merged.append((crho, ct1, ct2, cW))
    # return the longest span
    return max(merged, key=lambda m: (m[2]-m[1]))

# ---------- main loop ----------
while True:
    clock.tick()
    img = sensor.snapshot()
    autocontrast(img)

    # Detect raw segments (LSD). Keep thin overlay for context.
    segs = img.find_line_segments(merge_distance=MERGE_DIST,
                                  max_theta_diff=THETA_DIFF) or []

    cand = []
    for L in segs:
        if L.length() < MIN_LEN or L.magnitude() < MIN_MAG:
            continue
        img.draw_line(L.line(), color=60, thickness=1)
        t = theta_float(L)  # float degrees
        score = L.length() * max(1, L.magnitude())
        cand.append((score, t, L))

    cand.sort(reverse=True, key=lambda x: x[0])
    cand = cand[:TOPK]

    # Find the best parallel pair among top-K
    best_pair = None
    best_pair_score = -1
    for i in range(len(cand)):
        si, ti, Li = cand[i]
        for j in range(i+1, len(cand)):
            sj, tj, Lj = cand[j]
            if angdiff(ti, tj) > ANG_MATCH:
                continue
            theta_pair = 0.5*(ti + tj)
            rho_i, _, _ = rho_theta_of_segment(theta_pair, Li)
            rho_j, _, _ = rho_theta_of_segment(theta_pair, Lj)
            sep = abs(rho_i - rho_j)
            if sep < MIN_SEP:
                continue
            sc = si + sj
            if sc > best_pair_score:
                best_pair_score = sc
                if rho_i <= rho_j:
                    best_pair = (theta_pair, rho_i, rho_j)
                else:
                    best_pair = (theta_pair, rho_j, rho_i)

    if not best_pair:
        img.draw_string(2,2,"FPS=%.2f  no pair" % clock.fps(), color=255)
        print("segs=%d  no valid pair" % len(cand))
        continue

    theta, rho_a, rho_b = best_pair
    rho_mid = 0.5*(rho_a + rho_b)

    # Collect segments near chosen angle; split by side using rho vs rho_mid
    nearA, nearB = [], []
    for (s, t, L) in cand:
        if angdiff(t, theta) > ANG_KEEP:
            continue
        rho, t1, t2 = rho_theta_of_segment(theta, L)
        W = L.length() * max(1, L.magnitude())
        if rho <= rho_mid + RHO_TOL:
            nearA.append((rho, t1, t2, W))
        if rho >= rho_mid - RHO_TOL:
            nearB.append((rho, t1, t2, W))

    spanA = merge_side(nearA)
    spanB = merge_side(nearB)

    if spanA and spanB:
        rhoA, _, _, _ = spanA
        rhoB, _, _, _ = spanB
        rhoM = 0.5*(rhoA + rhoB)
        width_px = abs(rhoB - rhoA)
        # draw edges + midline
        # draw_rho_theta(img, rhoA, theta, 255, 1)
        # draw_rho_theta(img, rhoB, theta, 255, 1)
        draw_rho_theta(img, rhoM, theta, 200, 2)
        img.draw_string(2,2,"FPS=%.2f th=%.2f w=%.1f" % (clock.fps(), theta, width_px), color=255)
        print("theta=%.3f  width=%.2f  segs=%d" % (theta, width_px, len(segs)))
    else:
        # fallback: draw pair midline
        draw_rho_theta(img, rho_mid, theta, 200, 2)
        img.draw_string(2,2,"FPS=%.2f th=%.2f (one side)" % (clock.fps(), theta), color=255)
        print("theta=%.3f (one side) segs=%d" % (theta, len(segs)))
