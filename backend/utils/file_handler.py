import os
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def save_file(file, upload_folder):
    if not allowed_file(file.filename):
        raise ValueError("Only image files allowed (png, jpg, jpeg)")

    filename = secure_filename(file.filename)

    file_path = os.path.join(upload_folder, filename)
    file.save(file_path)

    return filename  # only filename