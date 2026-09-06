#!/usr/bin/env python3

import os
import select
import signal
import time

import gpiod
from gpiod.line import Edge


GPIO_CHIP = "/dev/gpiochip0"
GPIO_LINE = 17

PULSES_PER_REV = 2
MEASURE_SECONDS = 5.0

RUNTIME_DIR = "/run/otterpi"
RPM_FILE = os.path.join(RUNTIME_DIR, "fan-rpm")

running = True


def handle_signal(signum, frame):
    global running
    running = False


def write_rpm(rpm):
    os.makedirs(RUNTIME_DIR, mode=0o755, exist_ok=True)

    tmp_file = RPM_FILE + ".tmp"

    with open(tmp_file, "w", encoding="ascii") as f:
        f.write(f"{rpm:.0f}\n")

    os.replace(tmp_file, RPM_FILE)


def main():
    global running

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    try:
        os.unlink(RPM_FILE)
    except FileNotFoundError:
        pass

    request = gpiod.request_lines(
        GPIO_CHIP,
        consumer="otterpi-fan-rpm",
        config={
            GPIO_LINE: gpiod.LineSettings(
                direction=gpiod.line.Direction.INPUT,
                edge_detection=Edge.RISING,
            )
        },
    )

    try:
        print("otterpi fan-rpm started", flush=True)

        while running:
            start = time.monotonic()
            end = start + MEASURE_SECONDS
            pulses = 0

            while running:
                remaining = end - time.monotonic()

                if remaining <= 0:
                    break

                ready, _, _ = select.select(
                    [request.fd],
                    [],
                    [],
                    remaining,
                )

                if not ready:
                    break

                events = request.read_edge_events()

                for event in events:
                    if event.event_type == gpiod.EdgeEvent.Type.RISING_EDGE:
                        pulses += 1

            if not running:
                break

            elapsed = time.monotonic() - start

            if elapsed > 0:
                frequency = pulses / elapsed
                rpm = frequency * 60.0 / PULSES_PER_REV
            else:
                rpm = 0.0

            write_rpm(rpm)

            print(
                f"pulses={pulses} "
                f"time={elapsed:.3f}s "
                f"rpm={rpm:.0f}",
                flush=True,
            )

    finally:
        request.release()

        try:
            os.unlink(RPM_FILE)
        except FileNotFoundError:
            pass

        print("otterpi fan-rpm stopped", flush=True)


if __name__ == "__main__":
    main()
