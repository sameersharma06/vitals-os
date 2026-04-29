f## 🫀 VitalsOS

**VitalsOS** is a real-time ECG-driven clinical intelligence system that converts raw wearable cardiac data into explainable cardiovascular insights.

It is designed to solve the three core hackathon problems directly:

* **Problem 1:** Heart rate detection from a single-lead ECG
* **Problem 2:** Irregular rhythm detection and possible atrial fibrillation
* **Problem 4:** Stress detection from ECG and autonomic nervous system activity 

VitalsOS is built to be:

* **Real-time**
* **Explainable**
* **Trust-aware**
* **Deterministic**
* **Streaming-ready**

---

## What VitalsOS Does

VitalsOS processes ECG signals end to end:

**ECG input** → **binary parsing** → **signal processing** → **feature extraction** → **clinical inference** → **trust validation** → **WebSocket streaming** → **Next.js dashboard**

It produces:

* Heart rate
* RR interval metrics
* AFib probability
* Stress score
* Signal quality
* Trust level
* Reasoning output

---

## Why This Exists

Traditional ECG systems either:

* show raw waveforms that are hard to interpret, or
* return black-box predictions without clinical reasoning

VitalsOS solves that gap by turning ECG into **structured, explainable, real-time intelligence**.

---

## Supported ECG Format

VitalsOS is built for the Innovative Vitals binary ECG format:

* **10 bytes per record**
* **Bytes 0–1:** ECG value (`int16`)
* **Bytes 2–9:** timestamp (`int64`, little-endian)

The sampling rate is inferred from timestamp differences. 

---

## System Architecture

```text
ECG Input (Binary / AECG)
        ↓
Parsing Layer
        ↓
Signal Processing
        ↓
R-Peak Detection
        ↓
RR Interval Computation
        ↓
Feature Engineering
        ↓
Clinical Intelligence Layer
        ↓
Trust + Validation Layer
        ↓
Structured JSON Output
        ↓
FastAPI Backend
        ↓
WebSocket Stream (~200ms)
        ↓
Next.js Frontend
        ↓
Live Clinical Dashboard
```

---

## Project Structure

```text
vitals-os/
│
├── apps/
│   └── web/                      # Next.js frontend dashboard
│
├── services/
│   ├── intelligence/             # FastAPI ECG intelligence engine
│   │   ├── pipeline.py           # Core signal + inference pipeline
│   │   ├── api.py                # REST + WebSocket backend
│   │   └── test_pipeline.py      # Pipeline validation
│   │
│   ├── gateway/                  # Go gateway scaffold
│   └── device-simulator/         # ECG stream simulator
│
├── packages/
│   └── shared/                   # Shared schemas and contracts
│
├── infra/
│   ├── docker/                   # Container assets
│   └── k8s/                      # Deployment manifests scaffold
│
└── data/                         # ECG files and local test data
```

---

## Core Intelligence Layer

VitalsOS reads ECG data, reconstructs the signal, and extracts physiological features.

### Signal Processing

* Convert binary records into arrays
* Infer sampling rate
* Filter noise and baseline drift
* Detect R-peaks
* Compute RR intervals

### Feature Extraction

* Heart rate
* SDNN
* RMSSD
* CV
* Entropy
* Signal integrity metrics

### Clinical Inference

* AFib probability
* Stress score
* Risk level
* Reasoning explanation

---

## Trust Layer

VitalsOS does not only predict — it checks whether the prediction is trustworthy.

The trust layer considers:

* signal quality
* RR integrity
* temporal stability
* feature agreement

This is what prevents bad ECG data from producing confident wrong answers.

---

## Backend

VitalsOS uses a FastAPI backend for:

* REST responses
* WebSocket streaming
* continuous processing loop
* live state updates

### Main endpoints

* `/latest` → returns the newest computed result
* `/ws/stream` → streams live updates every ~200ms

---

## Frontend

VitalsOS uses a Next.js dashboard to display:

* live heart rate
* AFib status
* stress state
* trust level
* alert queue
* recent analysis history

The frontend connects to the backend through WebSocket and updates in real time.

---

## Quick Start

### 1. Start the web app

```bash
corepack pnpm install
corepack pnpm dev
```

### 2. Start the intelligence API

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r services/intelligence/requirements.txt
python3 services/intelligence/api.py
```

### 3. Run the streaming demo

In a third terminal:

```bash
source .venv/bin/activate
python3 services/device-simulator/stream_device.py --file services/intelligence/sample_ecg.bin --loop
```

Then open:

```text
http://localhost:3000/dashboard
```

You should see the Patient Monitoring Panel and Alert Queue refresh automatically.

---

## Validation

Run the validation suite:

```bash
source .venv/bin/activate
python3 services/intelligence/test_suite/validation_runner.py
```

Run the file-based pipeline test:

```bash
python3 services/intelligence/test_pipeline.py
```

VitalsOS was designed and tested across:

* pipeline-level validation
* backend-level validation
* end-to-end live dashboard behavior

---

## Example Output

```json
{
  "heart_rate": 71.37,
  "afib": {
    "probability": 0.18,
    "label": "possible-afib"
  },
  "stress": {
    "score": 25.07,
    "state": "low"
  },
  "signal_quality": {
    "status": "noisy",
    "confidence": 0.4
  },
  "trust": {
    "level": "low"
  }
}
```

---

## Performance

VitalsOS is designed for near real-time monitoring:

* streaming interval: ~200ms
* dashboard refresh: ~2–3 seconds
* end-to-end pipeline: low-latency, deterministic, reproducible

---

## Current Limitations

* AFib logic is heuristic-based
* No clinically approved diagnosis claim
*
*
* Production deployment is scaffolded, not finalized

---

## Roadmap

*
* ML-based inference upgrade
* Production deployment with Docker and Kubernetes
* Full device-to-dashboard scaling

---

## Summary

VitalsOS is a real-time, explainable, trust-aware clinical intelligence engine for wearable ECG monitoring.

It is not just a signal processor.
It is not just a dashboard.
It is a system that turns cardiac data into actionable intelligence.

**VitalsOS — from signal to understanding.**
