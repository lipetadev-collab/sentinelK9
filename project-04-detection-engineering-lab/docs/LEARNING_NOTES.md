# Learning Notes — Project 4

## SOC / SIEM / EDR (lab-scale)

- **SIEM idea:** collect + normalize + detect + alert
- **EDR idea:** host telemetry + behavioural detections
- **Detection engineering:** write, test, tune rules; map to ATT&CK

## Atomic vs behavioural

- Atomic: one event matches an IOC/pattern
- Behavioural: multiple events / thresholds / sequences

## MITRE ATT&CK

Rules in this lab include technique IDs (e.g. T1486 ransomware-like mass modify, T1547.001 startup persistence) so you practice linking alerts to adversary behaviours.

## False positives

Real detection work is mostly tuning. Overly broad strings (e.g. matching `lsass` everywhere) create noise — we intentionally kept lab IOCs narrow.

## Interview prompts

1. What is detection engineering?
2. Difference between IOC and TTP-based detection?
3. How would you correlate FIM bursts with high CPU?
4. Why map alerts to MITRE ATT&CK?
5. How do you reduce false positives without missing true positives?
