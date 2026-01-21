"""
Precompiled JavaScript Scripts for Spoofers

This package is reserved for shipping JS payloads used by fingerprint spoofers.

Rationale:
- Keeping JS in dedicated files/modules makes it easier to review, test, and
  reuse across multiple spoofers.
- In later phases, individual spoofers can import prebuilt scripts from this
  package and parameterize them with values derived from FingerprintProfile.

Phase 1:
- Only the package structure is created. No concrete scripts are included yet.
"""
