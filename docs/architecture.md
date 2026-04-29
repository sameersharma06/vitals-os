# VitalsOS Architecture

- `apps/web` provides the clinical and executive UI.
- `services/gateway` is the future public API edge in Go.
- `services/intelligence` parses ECG binaries and computes heart rate, rhythm, AFib risk, and stress.
