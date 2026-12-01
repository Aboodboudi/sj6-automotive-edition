"""SJ6 Automotive Edition — Phase 1A Read-Only Firmware & API Analyzer.

Strictly read-only diagnostic tooling for SJCAM SJ6 Legend (Novatek-class HTTP API).
Phase 1A allows ONLY reviewed query commands 3012 and 3002 against an explicit
local IPv4 address. No write commands, no network scanning, no firmware flashing.
"""

__version__ = "0.1.0-phase1a"
SCHEMA_VERSION = "1.0.0"
