import os
from dotenv import load_dotenv

try:
    from inference_sdk import InferenceHTTPClient
except ImportError:
    InferenceHTTPClient = None

load_dotenv()

ROBOFLOW_API_KEY = os.getenv("ROBOFLOW_API_KEY")
ROBOFLOW_MODEL_ID = os.getenv("ROBOFLOW_MODEL_ID")

CLIENT = None

if InferenceHTTPClient and ROBOFLOW_API_KEY:
    CLIENT = InferenceHTTPClient(
        api_url="https://serverless.roboflow.com",
        api_key=ROBOFLOW_API_KEY
    )

WASTE_CLASSES = [
    "garbage",
    "trash",
    "waste",
    "plastic",
    "plastic_bag",
    "bottle",
    "paper",
    "cardboard",
    "carton",
    "can",
    "metal",
    "glass",
    "litter"
]

def analyze_image(image_path):
    if not CLIENT or not ROBOFLOW_MODEL_ID:
        # Keep reporting flow usable in environments where AI SDK/env is unavailable.
        print("⚠️ AI SDK or model config missing. Using fallback AI result.")
        return "Garbage", 50.0, "Low", 30

    try:
        result = CLIENT.infer(
            image_path,
            model_id=ROBOFLOW_MODEL_ID
        )

        predictions = result.get("predictions", [])

        print("🧠 ROBOFLOW RAW RESULT:", result)
        print("🧠 ROBOFLOW PREDICTIONS:", predictions)

        valid_predictions = []

        for p in predictions:
            class_name = p.get("class", "").lower()
            confidence = p.get("confidence", 0)

            if any(word in class_name for word in WASTE_CLASSES) and confidence >= 0.30:
                valid_predictions.append(p)

        if not valid_predictions:
            return "Not Garbage", 0, "Low", 10

        best = max(valid_predictions, key=lambda x: x.get("confidence", 0))
        confidence_percent = round(best.get("confidence", 0) * 100, 2)

        count = len(valid_predictions)

        if count >= 3 or confidence_percent >= 80:
            severity = "High"
            priority = 90
        elif count == 2 or confidence_percent >= 55:
            severity = "Medium"
            priority = 60
        else:
            severity = "Low"
            priority = 30

        return "Garbage", confidence_percent, severity, priority

    except Exception as e:
        print("❌ ROBOFLOW AI ERROR:", e)
        return "Not Garbage", 0, "Low", 10