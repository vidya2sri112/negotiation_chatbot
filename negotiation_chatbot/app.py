import os
import logging
from flask import Flask
from flask_cors import CORS
from flask_login import LoginManager
from extensions import db  # Import db from extensions

# Configure logging for debugging and error tracking
logging.basicConfig(level=logging.DEBUG)

def create_app():
    app = Flask(__name__)
    
    # Setup secret key for session management
    app.secret_key = os.environ.get("SESSION_SECRET", "negotiation-chatbot-secret-key-2024")
    
    # Enable Cross-Origin Resource Sharing (CORS)
    CORS(app)
    
    # Initialize Flask-Login manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    @login_manager.user_loader
    def load_user(user_id):
        from models import User  # Import inside function to avoid circular imports
        return User.query.get(int(user_id))
    
    # Encode special characters in password properly for the URL
    # '!' -> '%21'
    database_url = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://root:NewPassword123%21@localhost/negotiation_chatbot"
    )
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    # Initialize SQLAlchemy with the Flask app
    db.init_app(app)
    
    with app.app_context():
        # Import models to ensure tables get created
        import models  # noqa: F401
        
        try:
            db.create_all()
            logging.info("Database tables created successfully")
        except Exception as e:
            logging.error(f"Error creating database tables: {e}")
        
        # Import and register blueprints inside app context to avoid circular import issues
        from auth_routes import auth
        from routes import main
        
        app.register_blueprint(auth, url_prefix='/auth')
        app.register_blueprint(main)
    
    return app

from waitress import serve

app = create_app()

if __name__ == "__main__":
    serve(app, host='0.0.0.0', port=5000)
