# OpenMV FPS ceiling benchmark across 4:3 resolutions (OV5640)
# Prints: size_name,width,height,frames,seconds,fps
import sensor, time

# ---- config ----
WARMUP_FRAMES   = 12     # discard unstable frames after each size switch
MEASURE_FRAMES  = 60     # higher -> more stable average
PRINT_HEADER    = True

# 4:3 sizes commonly available on OpenMV+OV5640
SIZES = [
    ("QQVGA",   sensor.QQVGA),    # 160x120
    ("QVGA",    sensor.QVGA),     # 320x240
    ("VGA",     sensor.VGA),      # 640x480
    ("SVGA",    sensor.SVGA),     # 800x600
    ("XGA",     sensor.XGA),      # 1024x768
    ("UXGA",    sensor.UXGA),     # 1600x1200
    ("WQXGA2",  sensor.WQXGA2),   # 2592x1944 (OV5640 full 4:3)
]

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)   # smallest bandwidth on bus/RAM
# Keep auto features off to avoid exposure-driven variability
sensor.set_auto_gain(False)
sensor.set_auto_whitebal(False)
sensor.set_auto_exposure(False, exposure_us=8000)

if PRINT_HEADER:
    print("size,width,height,frames,seconds,fps")

for name, sz in SIZES:
    sensor.set_framesize(sz)
    # Let sensor/PLL settle after size change
    sensor.skip_frames(time=700)

    # Discard a few frames (stabilize timing, AE disabled anyway)
    for _ in range(WARMUP_FRAMES):
        sensor.snapshot()

    # Measure
    t0 = time.ticks_us()
    for _ in range(MEASURE_FRAMES):
        sensor.snapshot()
    t1 = time.ticks_us()

    dt_s = time.ticks_diff(t1, t0) / 1_000_000.0
    fps  = MEASURE_FRAMES / dt_s

    # Grab dimensions from a fresh frame to be accurate
    img = sensor.snapshot()
    w, h = img.width(), img.height()
    print("%s,%d,%d,%d,%.3f,%.2f" % (name, w, h, MEASURE_FRAMES, dt_s, fps))

# Notes:
# - Running from the IDE typically shows ~50% of the true max. Unplug USB/IDE
#   and power from a battery to see higher numbers (or use "Tools > Stop Script"
#   profiling trick). The print()s require USB, so observed fps is still the
#   IDE-tethered ceiling.
# - For absolute sensor ceiling without Python/USB overhead, remove print() and
#   replace measurement loop with `clock.tick()` and `clock.fps()` display on LCD.
