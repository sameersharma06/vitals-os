# Device Simulator

Streams ECG binary data to the VitalsOS intelligence service `/stream` endpoint.

## Usage

```bash
python3 stream_device.py --file ../intelligence/sample_ecg.bin --url http://127.0.0.1:8000/stream --device-id demo-device
```

Options:
- `--rate`: samples per second (default 180)
- `--batch`: samples per request (default 45)
- `--loop`: restart the file when it ends
