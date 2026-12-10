# SmartGuards

A lightweight, dependency-light watchdog for smart card readers. SmartGuards watches
a PC/SC smart card reader in real time and tells you when something else — not you —
is actively communicating with your card at the same moment you are, or while you
believe nobody should be.

## Why

Most smart card readers (bank cards, ID cards, access badges, SIM-style cards, etc.)
are managed on Linux by `pcscd`, a system daemon that any local process can talk to.
Nothing stops a second, unexpected process — malware, a rogue background service, a
misbehaving browser extension — from opening its own connection to your reader and
reading or transacting with your card without you noticing, since the operating
system gives no visual indication that a card is "in use" the way a webcam LED does
for a camera.

SmartGuards exposes that invisible activity. It connects to a reader, watches for
card insertion/removal, and flags every time a communication with the card takes
noticeably longer than normal — the signature of another process holding an
exclusive lock on the reader at the same time.

This does not replace proper access controls or card-level security (PIN, secure
elements, etc.) — it is a visibility tool, similar in spirit to a firewall log or a
process monitor: it won't stop unauthorized access, but it will show you that it's
happening.

## Requirements

- Linux with `pcscd` running (the standard PC/SC middleware).
- Python 3 with the `pyscard` module.

Debian/Ubuntu:

```bash
sudo apt-get install pcscd pcsc-tools python3-pyscard
```

- A smart card reader with a card inserted (any ISO 7816 card works — the content of
  the card is irrelevant, only its presence and the reader's exclusive-lock behavior
  matter).

## Usage

```bash
sudo python3 smart_guards.py
```

If several readers are connected, you'll be asked to pick one:

```
Available readers:
  [0] Virtual PCD 00 00
  [1] Virtual PCD 00 01
  [2] Gemalto PC Twin Reader (040E1B43) 00 00
Select reader: 2
```

(With a single reader detected, it's selected automatically.)

SmartGuards then runs quietly and only prints when something changes:

```
Reader: Gemalto PC Twin Reader (040E1B43) 00 00
[11:34:06] CARD INSERTED  ATR=[59, 127, 150, 0, 0, 128, 49, ...]
[11:36:40] LOCKED  (912 ms)
[11:36:42] CARD REMOVED
```

- **CARD INSERTED** — a card was just detected (its ATR is shown for identification).
- **CARD REMOVED** — the card was taken out, or the connection was lost.
- **LOCKED (X ms)** — a request to the card took unusually long, meaning something
  else held an exclusive lock on the reader at that moment. This is the main signal
  SmartGuards is built to surface: in normal single-user operation, you should never
  see this line while you aren't the one issuing commands yourself.

Stop with `Ctrl+C`.

## How it works

PC/SC readers support an exclusive-locking mechanism (`SCardBeginTransaction` /
`SCardEndTransaction`) that any client application can use to get uninterrupted
access to a card. SmartGuards repeatedly issues a harmless, read-only command
(`SELECT`) to the card and times the response. A normal response on an idle reader
takes only a few milliseconds; if another process is mid-transaction, `pcscd` queues
the request until that lock is released — so the delay directly reveals concurrent
activity, even though SmartGuards never sees who the other process is or what it's
doing.

## Calibrating the detection threshold

The default threshold is 80 ms. On some readers or cards, normal single-user
latency can be higher. To calibrate: run SmartGuards while nothing else is touching
the card, and confirm no `LOCKED` line appears. If you do see one, raise the
threshold in the script (the `80` in `result["duration_ms"] >= 80`) to a safe margin
above your reader's normal response time.

## Limitations

- SmartGuards detects *that* contention is happening, not *what* the other process
  did or who it is.
- A sufficiently patient or low-frequency attacker that only grabs the lock briefly
  and rarely could, in principle, stay under the radar between polls — this is a
  monitoring aid, not a guarantee.
- It only covers readers managed through `pcscd` on Linux.

## License

MIT (or adapt to your project's license before publishing).
