# VitalsOS

VitalsOS is a streaming-ready cardiovascular intelligence system with a trust-first Next.js dashboard and a FastAPI ECG intelligence engine.

## Structure

- `apps/web`: Next.js App Router frontend
- `services/intelligence`: FastAPI ECG analysis service
- `services/gateway`: Go gateway scaffold
- `packages/shared`: shared schemas and contracts
- `infra/docker`: container assets
- `infra/k8s`: deployment manifests scaffold

## Quick start

### Web

```bash
corepack pnpm install
corepack pnpm dev
```

### Intelligence API

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r services/intelligence/requirements.txt
python3 services/intelligence/api.py
```

### Streaming demo (device → stream → latest → alerts)

In one terminal, start the intelligence API:

```bash
source .venv/bin/activate
python3 services/intelligence/api.py
```

In a second terminal, start the web app:

```bash
corepack pnpm dev
```

In a third terminal, stream a sample ECG into the ingestion API:

```bash
source .venv/bin/activate
python3 services/device-simulator/stream_device.py --file services/intelligence/sample_ecg.bin --loop
```

Then open `http://localhost:3000/dashboard` to see the Patient Monitoring Panel and Alert Queue auto-refresh every ~2–3 seconds.

### Validation runner

```bash
source .venv/bin/activate
python3 services/intelligence/test_suite/validation_runner.py
```

### Pipeline test (file-based)

```bash
python3 services/intelligence/test_pipeline.py
```
