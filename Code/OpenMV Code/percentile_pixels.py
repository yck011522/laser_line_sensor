# Untitled - By: leungp - Tue Oct 7 2025

import sensor
import time

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(time=2000)
clock = time.clock()

P = 0.80  # 80th percentile -> top 20% kept

while True:
    img = sensor.snapshot()
    th = img.get_histogram().get_percentile(P).l_value()  # grayscale 'L' channel
    img.binary([(th, 255)])         # pixels >= th -> white, others -> black
    img.erode(1); img.dilate(1)     # optional cleanup
    print("thr:", th)
