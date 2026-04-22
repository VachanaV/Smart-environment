from flask import Flask, send_from_directory
from flask_cors import CORS
from config import Config
from models.db import db
from routes.report_routes import report_bp
from routes.admin_routes import admin_bp
from flask_jwt_extended import JWTManager
import os

app = Flask(__name__)
app.config.from_object(Config)

# Enable CORS
CORS(app)

# Initialize extensions
db.init_app(app)
JWTManager(app)

# Register Blueprints
app.register_blueprint(report_bp, url_prefix="/api")
app.register_blueprint(admin_bp, url_prefix="/api")

# ✅ Upload folder setup
UPLOAD_FOLDER = Config.UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ✅ Serve uploaded images (VERY IMPORTANT FIX)
@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# Create database tables
with app.app_context():
    db.create_all()

# Root route (Health Check)
@app.route("/")
def home():
    return {
        "message": "Smart Environmental Monitoring Backend Running 🚀"
    }

# Debug: Print all routes
print(app.url_map)

# Run server
if __name__ == "__main__":
    app.run(debug=True)