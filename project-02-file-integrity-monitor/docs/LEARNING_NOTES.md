# Learning Notes — Project 2

## Defensive concept: FIM

File Integrity Monitoring answers: **“Did trusted files change?”**

Used in PCI DSS environments, servers, and endpoints to detect tampering.

## Hashing

- SHA-256 maps arbitrary bytes → fixed 256-bit digest
- Same input → same digest
- Tiny change → completely different digest
- Hashing is one-way (not encryption)

## Event-driven monitoring

`watchdog` subscribes to OS filesystem notifications instead of constantly re-scanning everything (though `verify` still does a full compare when you want).

## SQLite as evidence store

Tables:

- `baseline` — known-good hashes
- `events` — what happened
- `alerts` — operator-facing warnings

## Interview prompts

1. What is FIM and why do enterprises use it?
2. Difference between hashing and encryption?
3. How would ransomware show up in FIM alerts?
4. Pros/cons of real-time watchers vs scheduled verify jobs?
5. How would you reduce false positives from noisy applications?
