# -*- coding: utf-8 -*-
"""
OpenMV Laser-Line Data Collector + Motorized Laser Distance Sweep
-----------------------------------------------------------------
Moves the laser emitter (not the micrometer) between defined distances
and collects measurements for each position. After each sweep, user can
enter a new micrometer position to repeat.
"""

import sys
import time
from cable_robot import CABLE_ROBOT, list_com_ports
from collection import (
    find_openmv_port, open_serial, ping,
    run_measurement, load_lasts, save_lasts
)

# -------------------------- CONFIG --------------------------
PORT_MOTOR = "COM18"   # default motor port
ADDR = 1
PITCH_MM_PER_REV = 75.0
SPEED_RPM = 200.0
ACC_RPMS = 50.0
# -------------------------------------------------------------

def mm_to_deg(mm):
    """Convert linear motion (mm) to motor degrees."""
    return (mm / PITCH_MM_PER_REV) * 360.0


def main():
    print("Searching for OpenMV device...")
    port_cam = find_openmv_port()
    ser_cam = open_serial(port_cam)
    if not ping(ser_cam):
        print("❌ OpenMV did not respond to PING. Make sure main.py is running.")
        sys.exit(1)
    print(f"✅ OpenMV ready on {port_cam}.")

    print("\nSearching for motor controller...")
    print("Available ports:", list_com_ports())
    robot = CABLE_ROBOT(PORT_MOTOR)
    if not robot.probe_motor(ADDR):
        print(f"❌ Motor {ADDR} not responding.")
        sys.exit(1)
    print(f"✅ Motor ready on {PORT_MOTOR}.")

    lasts = load_lasts()
    dataset_number = int(input("Dataset number (e.g. 1): ").strip())

    # --- Ask for travel parameters (with defaults) ---
    start_in = input("Starting laser distance (mm) [default 60]: ").strip()
    start_mm = float(start_in) if start_in else 60.0

    end_in = input("Furthest laser distance (mm) [default 860]: ").strip()
    end_mm = float(end_in) if end_in else 860.0

    step_in = input("Step size (mm) [default 50]: ").strip()
    step_mm = float(step_in) if step_in else 50.0

    # Prepare motion sequence
    positions = [start_mm + i * step_mm for i in range(int((end_mm - start_mm) / step_mm) + 1)]
    print(f"Planned laser positions (mm): {positions}")

    # Get base motor position
    pos0_deg = robot.read_motor_position(ADDR)

    while True:
        # Ask for micrometer position (fixed for this run)
        micrometer_um = float(input("\nCurrent micrometer position (µm): ").strip())
        print(f"Recording dataset #{dataset_number} for micrometer {micrometer_um:.0f} µm")

        for i, laser_mm in enumerate(positions):
            print(f"\n--- Step {i+1}/{len(positions)}: Moving laser to {laser_mm:.1f} mm ---")
            target_deg = pos0_deg + mm_to_deg(laser_mm - start_mm)
            robot.set_motor_target(ADDR, target_deg, SPEED_RPM, ACC_RPMS)
            time.sleep(2.0)  # can replace with arrived-flag polling later

            run_measurement(ser_cam, dataset_number, micrometer_um, laser_mm, lasts["num_samples"])

        again = input("\nDo you want to test another micrometer position? [Y/n]: ").strip().lower()
        if again == "n":
            break
        dataset_number += 1  # increment dataset number for next run

    print("\nReturning motor to start position...")
    robot.set_motor_target(ADDR, pos0_deg, SPEED_RPM, ACC_RPMS)
    time.sleep(2.0)

    ser_cam.close()
    robot.close()
    print("✅ All data collections completed. Bye!")


if __name__ == "__main__":
    main()
