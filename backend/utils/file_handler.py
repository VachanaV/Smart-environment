import os
from werkzeug.utils import secure_filename
import time

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def save_file(file, upload_folder):
    if not file:
        raise ValueError("No file provided")

    if not allowed_file(file.filename):
        raise ValueError("Only image files allowed (png, jpg, jpeg)")

    ext = file.filename.rsplit(".", 1)[1].lower()

    # ✅ UNIQUE NAME (VERY IMPORTANT)
    filename = f"{int(time.time())}.{ext}"

    file_path = os.path.join(upload_folder, filename)

    file.save(file_path)

    return filename