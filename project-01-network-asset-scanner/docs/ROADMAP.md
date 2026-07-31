# Roadmap — Project 1 (Network Asset Scanner)

## Completed in this project

- [x] Host discovery (CIDR expansion)
- [x] Ping sweep
- [x] TCP port scanning
- [x] Banner grabbing (basic)
- [x] Service identification (heuristic)
- [x] JSON export
- [x] CSV export
- [x] HTML reporting
- [x] Logging system (console + file)
- [x] Unified CLI
- [x] Automated unit tests
- [x] GitHub-ready documentation set

## Nice-to-have improvements (future)

- [ ] Distinguish closed vs filtered ports
- [ ] TLS/HTTPS certificate peek for 443
- [ ] UDP probing (carefully, lab-only)
- [ ] AsyncIO backend comparison lesson
- [ ] MAC/vendor hints via ARP on local LAN (platform-specific)
- [ ] Diff mode: compare two JSON reports for change detection
- [ ] Packaging (`pip install -e .`) with console entry point

## Next SentinelK9 project

**Project 2 — File Integrity Monitoring System**

Monitor a lab directory for create/modify/delete events, hash files (SHA-256), store events in SQLite, and alert.
