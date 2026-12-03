"""Streaming age encryption for hosts with pyrage installed instead of age(1)."""
import argparse
import sys
from pathlib import Path
from pyrage import decrypt_io, encrypt_io, x25519

parser = argparse.ArgumentParser()
group = parser.add_mutually_exclusive_group(required=True)
group.add_argument("--recipient")
group.add_argument("--identity-file", type=Path)
args = parser.parse_args()
if args.recipient:
    encrypt_io(sys.stdin.buffer, sys.stdout.buffer, [x25519.Recipient.from_str(args.recipient)])
else:
    key = next(s.strip() for s in args.identity_file.read_text().splitlines() if s.startswith("AGE-SECRET-KEY-"))
    decrypt_io(sys.stdin.buffer, sys.stdout.buffer, [x25519.Identity.from_str(key)])
