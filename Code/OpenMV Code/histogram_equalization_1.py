# This work is licensed under the MIT license.
# Copyright (c) 2013-2023 OpenMV LLC. All rights reserved.
# https://github.com/openmv/openmv/blob/master/LICENSE
#
# Histogram Equalization
#
# This example shows off how to use histogram equalization to improve
# the contrast in the image.

import sensor
import time

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(time=2000)
clock = time.clock()

while True:
    clock.tick()

    # img = sensor.snapshot().histeq(adaptive=True, clip_limit = 10)
    img = sensor.snapshot().invert()
    # roi_of_dark_area = img.binary([(0,30)], invert=True, to_bitmap=True, copy=True)

    # Create a mask of the area near the dark pixels. Expend the dark area by swelling.
    roi_of_dark_area = img.binary([(220,255)], to_bitmap=True, copy=True).dilate(3)

    # Mask the original image with the dark area mask.
    # img = img.b_and(roi_of_dark_area)

    print(clock.fps())
