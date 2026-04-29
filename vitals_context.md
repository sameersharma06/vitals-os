# 🧠 VITALSOS — MASTER SYSTEM CONTEXT (READ COMPLETELY BEFORE ANY ACTION)

This document defines the **complete system understanding, constraints, architecture, and current engineering phase** of VitalsOS.

This file MUST be read before making any change.

---

# 🚀 SYSTEM IDENTITY

VitalsOS is a:

👉 **Streaming-ready cardiovascular intelligence system**

It is designed for:

* Continuous ECG monitoring
* Real-time (streaming-based) signal analysis
* Early detection of cardiovascular irregularities
* Alerting clinicians/patients for proactive intervention

---

# 🧠 CORE PROBLEM BEING SOLVED

Traditional systems:

* Analyze ECG as static files
* Do not operate continuously
* Lack early detection capabilities

VitalsOS:

* Processes **continuous ECG stream**
* Detects **minute irregularities**
* Produces **actionable alerts**
* Enables **preventive healthcare**

---

# ⚙️ SYSTEM ARCHITECTURE (END-TO-END FLOW)

Device (binary ECG stream)
→ Ingestion API (/stream)
→ Stateful Buffer (rolling time window)
→ Sliding Window Intelligence Engine
→ Feature Extraction + Signal Analysis
→ AI Decision Layer (AFib + Stress)
→ Confidence / Trust Layer
→ Alert Engine
→ Storage Layer
→ Dashboard (Doctor + Monitoring UI)

---

# 📡 INPUT DATA SPECIFICATION (CRITICAL)

ECG data format:

* Each sample = 10 bytes

  * 2 bytes → int16 ECG value
  * 8 bytes → int64 timestamp (microseconds or ms)

Properties:

* Continuous stream (not batch)
* Irregular arrival possible
* Noise and artifacts expected
* Sampling rate inferred from timestamps

---

# 🧠 CORE INTELLIGENCE PIPELINE (DO NOT MODIFY)

## 1. Parsing

* Read binary chunks
* Extract ECG + timestamp
* Maintain temporal ordering

---

## 2. Signal Processing

* Bandpass filtering
* Baseline drift removal
* Noise reduction
* Normalization

---

## 3. Feature Extraction

* R-peak detection
* RR interval calculation
* Heart rate (BPM)
* HRV metrics:

  * RMSSD
  * SDNN
  * pNN50

---

## 4. Rhythm Analysis (AFib Detection)

Core principle:

👉 AFib detection is based on **RR interval irregularity**

Features used:

* RMSSD
* Coefficient of Variation (CV)
* Entropy / irregularity
* Poincaré analysis (optional)

Important:

* P-wave detection is NOT reliable in single-lead ECG
* RR variability is primary indicator

---

## 5. Stress Analysis

* Based on HRV (autonomic balance)
* Lower HRV → higher stress indication

Important:

* This is NOT clinical diagnosis
* This is indicative signal

---

## 6. Signal Quality Scoring

* Detect noise
* Detect motion artifacts
* Detect signal degradation

Output:

* good / moderate / bad

---

## 7. Trust Layer

Confidence is derived from:

* signal quality
* feature stability
* temporal consistency

---

# 🔄 STREAMING SYSTEM DESIGN

## Ingestion

Endpoint:

POST /stream

* receives chunked ECG data
* updates buffer

---

## Stateful Buffer

* Stores last 5–10 seconds of ECG
* Maintains timestamp consistency
* Handles partial data

---

## Sliding Window Analysis

* Runs every ~2–3 seconds
* Uses latest buffer slice
* Produces continuous outputs

---

# 🚨 ALERT ENGINE (CRITICAL LOGIC)

## AFib Alert

Trigger if:

* AFib probability > threshold
  AND
* trust is high

---

## Stress Alert

Trigger if:

* stress elevated continuously over time

---

## Noise Handling

If:

* signal_quality = bad

Then:

* reduce confidence
* suppress alerts

---

# 📊 OUTPUT STRUCTURE

Each analysis produces:

* heart_rate
* afib_probability
* afib_label
* stress_score
* stress_state
* signal_quality
* trust_level
* reasoning (AFib + stress)

---

# 🖥️ FRONTEND (NEXT.JS)

Displays:

* Live vitals
* Alert queue
* Patient status
* Trust indicators
* Validation summary
* Trends over time

Auto-refresh:

* every 2–3 seconds

---

# 🧠 CURRENT SYSTEM STATUS

System is:

* fully functional
* streaming-enabled
* generating live outputs
* integrated end-to-end

BUT:

👉 NOT yet fully **validated at advanced level**

---

# 🎯 CURRENT ENGINEERING PHASE

We are NOT building features.

We are performing:

👉 **Advanced Validation & Reliability Engineering**

---

# 🔥 VALIDATION OBJECTIVES

System must prove:

1. Stability
2. Predictability
3. Noise robustness
4. Temporal consistency
5. Failure resilience
6. Performance reliability

---

# 🧪 VALIDATION LAYERS (MUST IMPLEMENT)

## 1. Statistical Stability

* Run same input multiple times
* measure:

  * mean
  * variance
  * std deviation

Goal:

* low variance (< 0.05)

---

## 2. Scenario-Based Testing

Scenarios:

* clean signal
* irregular rhythm
* noisy signal
* edge cases

Each must have expected output

---

## 3. Perturbation Testing

Inject:

* Gaussian noise
* baseline drift
* spikes
* dropout

Expected:

* graceful degradation
* confidence adjustment

---

## 4. Temporal Consistency

* smooth outputs
* avoid sudden spikes
* use rolling averages / hysteresis

---

## 5. Drift Testing

Simulate:

normal → irregular → normal

System must:

* detect transition
* recover correctly

---

## 6. Failure Handling

Test:

* empty input
* corrupted data
* missing timestamps

System must:

* not crash
* fallback safely

---

## 7. Latency Benchmarking

Measure:

* processing time per window

Goal:

* consistent low latency

---

## 8. Repeatability

Same input:

* must produce similar output

---

# 🚨 STRICT RULES

* DO NOT modify core intelligence pipeline
* DO NOT rewrite signal processing
* DO NOT simplify system
* DO NOT introduce fake outputs
* DO NOT break streaming architecture

---

# 🧠 SYSTEM DEFINITIONS

Stable:
→ outputs consistent across runs

Reliable:
→ behaves correctly under varying conditions

Validated:
→ behavior is test-backed and measurable

---

# 🏁 FINAL OBJECTIVE

Build a system where:

* outputs are consistent
* alerts are trustworthy
* behavior is explainable
* performance is measurable

So that:

👉 The system is **defensible, predictable, and reliable**

---

# 🧠 ENGINEERING MINDSET

You are NOT:

* building UI
* adding features
* writing demo code

You ARE:

* validating a signal processing system
* engineering reliability
* ensuring correctness

---

# ⚡ FINAL PRINCIPLE

> A working system is not enough
> A validated system wins
