# Low-Cost AI Pipeline

This backend now uses this workflow:

```text
Upload image + description + location
↓
Compress image to 640px JPEG
↓
Generate SHA-256 hash + perceptual hash
↓
Check duplicate/cache in Report table
↓
Run local authenticity validation
↓
Run local YOLOv8n garbage detection
↓
Calculate severity/priority
↓
Save final result to SQLite
```

## New files

- `utils/image_utils.py` - compresses and normalizes images
- `utils/hash_utils.py` - generates exact and perceptual hashes
- `utils/authenticity_model.py` - fake/original/suspicious validation placeholder
- `utils/yolo_detector.py` - local YOLO detector with safe fallback
- `utils/severity_engine.py` - severity and priority scoring
- `utils/ai_pipeline.py` - complete AI workflow

## Run

```bash
cd backend
pip install -r requirements.txt
python app.py
```

The first YOLO run may download `yolov8n.pt` once.

## Important

For MVP, the Hugging Face model is a placeholder in `authenticity_model.py` so your app works without paid API. Add a local Hugging Face model inside `run_huggingface_model()` when you choose the exact model.
