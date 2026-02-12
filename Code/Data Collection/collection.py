# -*- coding: utf-8 -*-
"""
OpenMV Laser-Line Data Collector (single-file, stdlib-only except pyserial)
----------------------------------------------------------------------------
What this script does:
1) Auto-detects the OpenMV serial port and PING/PONG handshakes.
2) Prompts for:
   - dataset_number (int)   -> stored in output CSV filename
   - micrometer Z position  -> required, printed into CSV
   - laser distance (mm)    -> default remembers last; else 400
   - num samples per resolution -> default remembers last; else 10
3) Sends "MEASURE N" to OpenMV; the device sweeps 7 resolutions and streams CSV.
4) Parses device CSV that may have 9–12 columns (defensive parsing),
   then PREPENDS dataset metadata and writes to dataset_T{N}.csv.40
5) Crash/partial-run protection:
   if the target CSV already contains rows for the same (dataset, Z, D),
   we purge those rows first (so the new sweep cleanly replaces them).

Notes
-----
- The OpenMV-side CSV lines are expected to start with:
    sample_idx, resolution_str, width, height, capture_ms, y_int, y_sub_3pt, [y_sub_5pt], [avg_win], [t_filter_ms], [t_fit3_ms], [t_fit5_ms]
  We accept 9..12 fields and map best-effort.
- This controller does NOT change exposure/gain/resolution itself; that’s all inside OpenMV "MEASURE N".
- If you need SNAP, you can add a tiny helper; but the current request focuses on MEASURE & PING.

Author: you + ChatGPT
"""

import csv
import json
import os
import sys
import time

# You need pyserial installed:  pip install pyserial
import serial

# Optional helper (zero dependency fallback if serial.tools.list_ports isn't available)
try:
    from serial.tools import list_ports
except Exception:
    list_ports = None


# -------------------------- Config & Constants --------------------------

BAUD = 115200
READ_TIMEOUT = 6.0          # seconds per read attempt
PING_RETRY = 3
LASTS_FILE = "collector_last.json"  # remembers last laser_distance & num_samples

# The header we WILL write (controller-side) — includes dataset metadata first
CSV_HEADER = [
    "dataset_number",
    "micrometer_position_um",
    "laser_distance_mm",
    "sample_idx",
    "resolution",
    "width",
    "height",
    "avg_window_size",  # k_used
    "y_int",            # integer peak index
    "y_sub_3pt",
    "y_sub_5pt",
    "v_m2",
    "v_m1",
    "v_0",
    "v_p1",
    "v_p2",
    "t_snap",
    "t_stat",
    "t_peak",
]


# -------------------------- Serial Helpers --------------------------

def find_openmv_port():
    """
    Try to locate an OpenMV board:
    - Prefer serial.tools.list_ports if present.
    - Otherwise, attempt a few common port names by brute force.
    Returns a port string or raises RuntimeError.
    """
    candidates = []
    if list_ports is not None:
        for p in list_ports.comports():
            # Heuristics: include everything; we'll probe PING anyway
            candidates.append(p.device)

    # Fallback brute force (Windows COM1..COM30; Unix /dev/ttyACM*, /dev/ttyUSB*)
    if not candidates:
        if os.name == "nt":
            candidates = [f"COM{i}" for i in range(1, 31)]
        else:
            # very loose sweep; you can trim if needed
            for base in ("/dev/ttyACM", "/dev/ttyUSB", "/dev/cu.usbmodem", "/dev/cu.usbserial"):
                for i in range(0, 10):
                    path = f"{base}{i}"
                    if os.path.exists(path):
                        candidates.append(path)

    if not candidates:
        raise RuntimeError("No serial ports found. Is the OpenMV board connected?")

    # Probe with PING
    for port in candidates:
        try:
            with serial.Serial(port, BAUD, timeout=READ_TIMEOUT) as ser:
                # Clear buffers
                ser.reset_input_buffer()
                ser.reset_output_buffer()
                # Send PING
                ser.write(b"PING\n")
                ser.flush()
                line = ser.readline().decode(errors="ignore").strip()
                if line == "PONG":
                    return port
        except Exception:
            pass

    raise RuntimeError("No OpenMV device responded to PING on any candidate port.")


def open_serial(port):
    ser = serial.Serial(port, BAUD, timeout=READ_TIMEOUT)
    # Some boards need a short settle
    time.sleep(0.2)
    ser.reset_input_buffer()
    ser.reset_output_buffer()
    return ser


def ping(ser):
    """Return True if device responds 'PONG' within a couple of tries."""
    for _ in range(PING_RETRY):
        ser.write(b"PING\n")
        ser.flush()
        line = ser.readline().decode(errors="ignore").strip()
        if line == "PONG":
            return True
    return False


# -------------------------- Persistence for defaults --------------------------

def load_lasts():
    """Load last-used laser_distance & num_samples (if any)."""
    if os.path.exists(LASTS_FILE):
        try:
            with open(LASTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"laser_distance_mm": 400, "num_samples": 10}


def save_lasts(laser_distance_mm, num_samples):
    data = {"laser_distance_mm": laser_distance_mm, "num_samples": num_samples}
    try:
        with open(LASTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


# -------------------------- CSV I/O & Crash-Protection --------------------------

def ensure_csv_with_header(path):
    """Create CSV with header if it doesn't exist."""
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(CSV_HEADER)


def purge_rows_for_combo(path, dataset_number, micrometer_um, laser_mm):
    """
    For crash recovery: remove existing rows that match (dataset, Z, D).
    We rewrite the file (simple & robust).
    """
    if not os.path.exists(path):
        return

    keep = []
    changed = False

    with open(path, "r", newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        rows = list(r)

    if not rows:
        ensure_csv_with_header(path)
        return

    header = rows[0]
    # Defensive: accept only our expected header, else recreate.
    if header != CSV_HEADER:
        # Rebuild file with our header only
        ensure_csv_with_header(path)
        return

    # Collect rows that do NOT match the trio
    for row in rows[1:]:
        try:
            ds = int(row[0])
            z  = float(row[1])
            d  = float(row[2])
            if not (ds == dataset_number and z == micrometer_um and d == laser_mm):
                keep.append(row)
            else:
                changed = True
        except Exception:
            # If a bad row slips in, keep it rather than losing data
            keep.append(row)

    if changed:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(CSV_HEADER)
            w.writerows(keep)


def append_row(path, row):
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(row)


# -------------------------- Parsing device CSV --------------------------

def parse_device_line(line):
    """
    Parse one line from OpenMV into a dict with device-side fields only.

    Expected 16 fields (fixed order):
      0: sample_idx (int)
      1: resolution_str
      2: width (int)
      3: height (int)
      4: k_used (int)
      5: y_idx (int)
      6: y_sub_3pt (float)
      7: y_sub_5pt (float)
      8–12: v_m2..v_p2 (float)
      13: t_snap (ms)
      14: t_stat (ms)
      15: t_peak (ms)
    """
    parts = [p.strip() for p in line.split(",")]
    if len(parts) != 16:
        raise ValueError(f"Expected 16 fields, got {len(parts)}")

    try:
        out = {
            "sample_idx": int(parts[0]),
            "resolution": parts[1],
            "width": int(parts[2]),
            "height": int(parts[3]),
            "avg_window_size": int(parts[4]),  # 'k_used'
            "y_int": int(parts[5]),            # integer peak index
            "y_sub_3pt": float(parts[6]),
            "y_sub_5pt": float(parts[7]),
            "v_m2": float(parts[8]),
            "v_m1": float(parts[9]),
            "v_0": float(parts[10]),
            "v_p1": float(parts[11]),
            "v_p2": float(parts[12]),
            "t_snap": int(parts[13]),
            "t_stat": int(parts[14]),
            "t_peak": int(parts[15]),
        }
        return out
    except Exception as e:
        raise ValueError(f"parse error: {e}")


def try_float_or(s, default=""):
    try:
        return float(s)
    except Exception:
        return default


def try_int_or(s, default=""):
    try:
        return int(float(s))
    except Exception:
        return default


# -------------------------- Measurement Loop --------------------------

def run_measurement(ser, dataset_number, micrometer_um, laser_mm, num_samples):
    """
    Send MEASURE command, read lines until 'COMPLETE'.
    For each device CSV line, parse and append a fully-decorated row.
    """
    csv_path = f"dataset_T{dataset_number}.csv"
    ensure_csv_with_header(csv_path)

    # Crash protection: purge existing rows for same (dataset, Z, D)
    purge_rows_for_combo(csv_path, dataset_number, micrometer_um, laser_mm)

    # Issue command
    cmd = f"MEASURE {int(num_samples)}\n".encode()
    ser.reset_input_buffer()
    ser.write(cmd)
    ser.flush()

    print(f"▶ Measuring {num_samples} samples at 7 resolutions...")

    while True:
        raw = ser.readline()
        if not raw:
            # Timeout — allow a few retries; surface useful hint
            print("⚠️  Read timeout — waiting…")
            continue

        line = raw.decode(errors="ignore").strip()
        if not line:
            continue

        if line == "COMPLETE":
            print("✅ Measurement complete.")
            break

        # Device may print diagnostic lines; only parse numeric CSV
        if not (line[0].isdigit() or (line[0] == '-' and len(line) > 1 and line[1].isdigit())):
            # Non-data line, show and continue
            print(f"ℹ️  Device: {line}")
            continue

        # Try to parse device CSV and decorate
        try:
            dev = parse_device_line(line)
        except Exception:
            print(f"⚠️ Skipping invalid line: {line}")
            continue

        # Echo parsed data row from OpenMV
        print(line)

        full_row = [
            dataset_number,
            micrometer_um,
            laser_mm,
            dev["sample_idx"],
            dev["resolution"],
            dev["width"],
            dev["height"],
            dev["avg_window_size"],
            dev["y_int"],
            dev["y_sub_3pt"],
            dev["y_sub_5pt"],
            dev["v_m2"],
            dev["v_m1"],
            dev["v_0"],
            dev["v_p1"],
            dev["v_p2"],
            dev["t_snap"],
            dev["t_stat"],
            dev["t_peak"],
        ]

        append_row(csv_path, full_row)


# -------------------------- Main Program --------------------------

def main():
    print("Searching for OpenMV device...")
    try:
        port = find_openmv_port()
    except Exception as e:
        print(f"❌ {e}")
        sys.exit(0)

    try:
        ser = open_serial(port)
    except Exception as e:
        print(f"❌ Failed to open {port}: {e}")
        sys.exit(0)

    print(f"Connected to {port}. Waiting for response...")
    if not ping(ser):
        print("❌ OpenMV did not respond to PING. Make sure main.py is running.")
        sys.exit(0)

    print("✅ OpenMV is ready.")

    # Load last-used defaults
    lasts = load_lasts()

    # Dataset (fixed for the whole session)
    while True:
        ds = input("Dataset number (e.g. 1) [Required]: ").strip()
        if ds.isdigit():
            dataset_number = int(ds)
            break
        print("Please enter an integer.")

    # Output file initialized now (header if new)
    ensure_csv_with_header(f"dataset_T{dataset_number}.csv")

    # Interactive loop to collect multiple positions
    while True:
        # Micrometer Z (required)
        while True:
            z = input("Micrometer Z-position (μm) [Required] [X to stop recording]: ").strip()
            if z.lower() == "x":
                break
            try:
                micrometer_um = float(z)
                break
            except Exception:
                print("Please enter a numeric value (e.g., 230).")

        # Exit if user chose to stop
        if z.lower() == "x":
            break

        # Laser distance with default (remember last)
        d = input(f"Laser distance (mm) [Enter for {lasts['laser_distance_mm']}]: ").strip()
        laser_mm = lasts["laser_distance_mm"] if d == "" else float(d)

        # Number of samples (default/rememb4er)
        n = input(f"Number of samples [Enter for {lasts['num_samples']}]: ").strip()
        num_samples = lasts["num_samples"] if n == "" else int(n)

        # Persist new defaults
        save_lasts(laser_mm, num_samples)

        # Run the sweep (this purges prior partial data for same (dataset, Z, D))
        run_measurement(ser, dataset_number, micrometer_um, laser_mm, num_samples)

    ser.close()
    print("Bye.")


if __name__ == "__main__":
    main()
