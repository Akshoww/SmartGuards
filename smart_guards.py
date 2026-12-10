#!/usr/bin/env python3
"""SmartGuards - watches a PC/SC smart card reader for concurrent/unauthorized access.

Connects to a smart card reader and reports, in real time:
  - card insertion / removal
  - any communication with the card that takes unusually long, which signals
    that another process is holding an exclusive PC/SC lock on the reader at
    that moment.

This is a visibility/monitoring tool, not an access control mechanism.
See README.md for details.
"""
import time
import threading
from smartcard.System import readers
from smartcard.Exceptions import NoCardException

SELECT_MF = [0x00, 0xA4, 0x00, 0x00, 0x02, 0x3F, 0x00]
LOCKED_THRESHOLD_MS = 80
POLL_DELAY = 0.1


def pick_reader():
    r = readers()
    if not r:
        print("No reader detected.")
        raise SystemExit(1)
    if len(r) == 1:
        return r[0]
    print("Available readers:")
    for i, rd in enumerate(r):
        print(f"  [{i}] {rd}")
    choice = int(input("Select reader: "))
    return r[choice]


def do_transmit(connection, result):
    t0 = time.perf_counter()
    try:
        connection.transmit(SELECT_MF)
        result["ok"] = True
    except Exception:
        result["ok"] = False
    result["duration_ms"] = (time.perf_counter() - t0) * 1000


def main():
    reader = pick_reader()
    print(f"Reader: {reader}")
    connection = reader.createConnection()

    card_present = False

    while True:
        if not card_present:
            try:
                connection.connect()
                print(f"[{time.strftime('%H:%M:%S')}] CARD INSERTED  ATR={connection.getATR()}")
                card_present = True
            except NoCardException:
                time.sleep(0.3)
                connection = reader.createConnection()
                continue

        result = {}
        t = threading.Thread(target=do_transmit, args=(connection, result))
        t.start()
        t.join(timeout=2.0)

        if t.is_alive():
            print(f"[{time.strftime('%H:%M:%S')}] LOCKED >2s (still waiting...)")
            t.join()

        if result.get("ok") and result["duration_ms"] >= LOCKED_THRESHOLD_MS:
            print(f"[{time.strftime('%H:%M:%S')}] LOCKED  ({result['duration_ms']:.0f} ms)")
        elif not result.get("ok"):
            print(f"[{time.strftime('%H:%M:%S')}] CARD REMOVED / transmit error")
            card_present = False
            connection = reader.createConnection()

        time.sleep(POLL_DELAY)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
