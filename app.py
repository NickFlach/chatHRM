import os
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
# SocketIO removed for HTTP-only approach
# from flask_socketio import SocketIO
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
# socketio = SocketIO()  # Disabled for HTTP-only approach

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "hrm-chatbot-secret-key-2025")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///hrm_chatbot.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Initialize extensions
db.init_app(app)
# SocketIO disabled - using HTTP-only approach for Gunicorn compatibility
# socketio.init_app(app, cors_allowed_origins="*", async_mode='threading', 
#                   engineio_logger=False, socketio_logger=False,
#                   ping_timeout=60, ping_interval=25)

with app.app_context():
    # Import models to ensure tables are created
    import models
    db.create_all()

# Import routes
import routes
