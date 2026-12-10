# SmartGuards

A small monitor that reports **contention** on a PC/SC smart card reader: moments
when its own requests are delayed, typically because another process holds an
exclusive lock.

It is the detection counterpart to
[LockLeak](https://github.com/Akshoww/LockLeak), a covert channel built on those
locks.

## How it works

SmartGuards repeatedly sends a read-only `SELECT` command and times the response.
When another process is inside a transaction (`SCardBeginTransaction`), `pcscd`
makes the request wait. A response time of 80 ms or more is reported.

## Requirements

- Linux with `pcscd`
- Python 3 with `pyscard`
- A smart card reader with a card inserted

```bash
sudo apt-get install pcscd pcsc-tools python3-pyscard
```

## Usage

```bash
sudo python3 smart_guards.py
```

If several readers are connected, you are asked to pick one. Stop with `Ctrl+C`.

| Message                         | Meaning                                    |
|---------------------------------|--------------------------------------------|
| `CARD INSERTED  ATR=...`        | A card was detected                        |
| `LOCKED  (N ms)`                | A request took 80 ms or more               |
| `LOCKED >2s (still waiting...)` | A request has been waiting for over 2 s    |
| `CARD REMOVED / transmit error` | The card was removed or the request failed |

## Calibration

Run SmartGuards while nothing else uses the reader. If `LOCKED` appears, raise
`LOCKED_THRESHOLD_MS` in `smart_guards.py` above your reader's normal response
time.

Results:
<img width="738" height="291" alt="image" src="https://github.com/user-attachments/assets/35365d00-baa5-4ded-8227-82bf1f0b2131" />

## Limitations

- It does not identify the other process or what it did.
- It does not block anything.
- Short or infrequent locks can fall between two polls.
- Access without a transaction may be too short to be noticed.
- A delay is not proof of an attack: a slow reader or a legitimate application
  can cause it.

## License

MIT
