import sensor, time, image

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(time=1500)
sensor.set_auto_gain(False)
sensor.set_auto_whitebal(False)
sensor.set_auto_exposure(False, exposure_us=8000)

CLIP_LOW, CLIP_HIGH = 0.01, 0.99
MAX_CONTRAST = 6.0  # cap to avoid blowing out

while True:
    img = sensor.snapshot().invert()           # no invert()

    h  = img.get_histogram()
    lo = h.get_percentile(CLIP_LOW ).value()   # 0..255
    hi = h.get_percentile(CLIP_HIGH).value()

    rng = max(1, hi - lo)             # avoid divide-by-zero
    c   = min(MAX_CONTRAST, 255.0 / rng)
    b   = - (lo / 255.0) * c

    img.gamma_corr(gamma=1.0, contrast=c, brightness=b)
    # print("lo:", lo, "hi:", hi, "c:", c, "b:", b)

    # for l in img.find_line_segments(merge_distance=0, max_theta_diff=5):
    #     img.draw_line(l.line(), color=(255, 0, 0))


    # after your preproc that produces `img` (full size)
    S = 0.25  # we’ll detect on a half-size copy for speed
    small = img.copy(x_scale=S, y_scale=S)

    # Edges → segments (tune thresholds)
    # small.find_edges(image.EDGE_CANNY, threshold=(40, 120))
    # img.draw_image(small, 0, 0, x_scale=1.0/S, y_scale=1.0/S, alpha=128)


    segs = img.find_line_segments(merge_distance=10, max_theta_diff=8)

    # Draw every segment on the full image
    if segs:
        invS = int(1.0 / S)
        for L in segs:
            # if L.length() < 20:   # reject tiny bits
            #     continue
            x1, y1, x2, y2 = L.x1()*invS, L.y1()*invS, L.x2()*invS, L.y2()*invS
            img.draw_line(x1, y1, x2, y2, color=255, thickness=2)
        img.draw_string(2, 2, "segments: %d" % len(segs), color=255)
    else:
        img.draw_string(2, 2, "no segments", color=255)





    # # make a half-size copy (faster Hough)
    # small = img.copy(x_scale=0.5, y_scale=0.5)
    # small.find_edges(image.EDGE_CANNY, threshold=(40,120))


    # # edges → lines
    # best = None; best_len = -1
    # for L in small.find_lines(threshold=1200, theta_margin=2, rho_margin=6):
    #     x1,y1,x2,y2 = L.line()
    #     ln2 = (x2-x1)*(x2-x1) + (y2-y1)*(y2-y1)
    #     if ln2 > best_len:
    #         best_len = ln2; best = L

    S = 2
    # 3a) overlay the edge map for intuition


    # # 3b) draw the detected line (scaled endpoints)
    # if best:
    #     x1,y1,x2,y2 = best.line()
    #     img.draw_line(int(x1*S), int(y1*S), int(x2*S), int(y2*S), color=255, thickness=2)


    # if best:
    #     print("theta_deg:", best.theta(), "rho:", best.rho())
    # else:
    #     print("no line")

