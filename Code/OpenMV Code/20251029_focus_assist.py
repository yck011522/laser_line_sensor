# Manual focus aid for OpenMV (OV5640) — maximize the printed SCORE by turning the lens.
# Use a high-contrast printed chart at ~50 mm distance. Keep target and sensor as parallel as possible.

import sensor, image, time

# ---- Camera setup ----
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.VGA)  # fast & sufficient for focus metric
sensor.skip_frames(time=800)
sensor.set_auto_gain(False, gain_db=30)             # lock AGC
sensor.set_auto_whitebal(False)                     # lock AWB
sensor.set_auto_exposure(False, exposure_us=20000)  # lock AE (adjust per lighting)

clock = time.clock()

def rois(w, h, pad=40, box=120):
    # 5 ROIs: center + 4 corners
    c  = ((w - box) // 2, (h - box) // 2, box, box)
    tl = (pad, pad, box, box)
    tr = (w - pad - box, pad, box, box)
    bl = (pad, h - pad - box, box, box)
    br = (w - pad - box, h - pad - box, box, box)
    return [c, tl, tr, bl, br]

WEIGHTS = [0.4, 0.15, 0.15, 0.15, 0.15]
DRAW = True

while True:
    clock.tick()
    img = sensor.snapshot()
    w, h = img.width(), img.height()
    R = rois(w, h)

    stdevs = []
    for (x, y, w0, h0) in R:
        s = img.get_statistics(roi=(x, y, w0, h0))  # ✅ FIXED
        stdevs.append(s.stdev())
        if DRAW:
            img.draw_rectangle(x, y, w0, h0, color=200)
            img.draw_string(x + 2, y + 2, "%.1f" % s.stdev(), color=255)

    SCORE = sum(wi * si for wi, si in zip(WEIGHTS, stdevs))

    if DRAW:
        img.draw_string(2, 2, "SCORE=%.1f  FPS=%.1f" % (SCORE, clock.fps()), color=255)

    print("%d,%.2f,%s" % (
        time.ticks_ms(),
        SCORE,
        ",".join("%.2f" % s for s in stdevs)
    ))
