from flask import Flask
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import os

def create_app(config_name=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    
    # Load configuration
    if config_name:
        app.config.from_object(f'app.config_production.{config_name.title()}Config')
    else:
        from app.config_production import get_config
        config_class = get_config()
        app.config.from_object(config_class)
    
    # Initialize extensions
    # CORS with secure configuration
    cors_config = {
        'origins': app.config['CORS_ORIGINS'],
        'methods': app.config['CORS_METHODS'],
        'allow_headers': app.config['CORS_ALLOW_HEADERS'],
        'supports_credentials': True,
        'max_age': 86400  # 24 hours
    }
    
    if app.config.get('ENV') == 'production':
        CORS(app, **cors_config)
    else:
        # More permissive for development
        CORS(app, resources={r"/*": {"origins": "*"}})
    
    # Rate limiting
    limiter = Limiter(
        app,
        key_func=get_remote_address,
        default_limits=["1000 per hour"]
    )
    app.extensions['limiter'] = limiter
    
    # Initialize database
    from app.models.database import init_db
    init_db(app)
    
    # Initialize services
    from app.services.network_service import NetworkService
    network_service = NetworkService(app)
    app.extensions['network_service'] = network_service
    
    # Initialize logging
    from app.utils.logger import setup_logging
    setup_logging(app)
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.network_secure import network_bp
    from app.routes.prediction import prediction_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(network_bp)
    app.register_blueprint(prediction_bp)
    
    # Initialize model
    with app.app_context():
        from app.models.predictor_secure import init_model
        model_loaded = init_model()
        if model_loaded:
            app.logger.info("Model initialized successfully")
        else:
            app.logger.warning("Model initialization failed")
    
    # Start network monitoring
    network_service.start_monitoring()
    
    # Health check endpoint
    @app.route('/health')
    def health_check():
        return {
            'status': 'healthy',
            'service': 'SageShield Backend',
            'version': '2.0.0',
            'environment': app.config.get('ENV', 'development')
        }
    
    # Root endpoint
    @app.route('/')
    def home():
        return {
            'message': 'SageShield Backend API',
            'version': '2.0.0',
            'endpoints': {
                'auth': '/api/auth',
                'network': '/api/network',
                'prediction': '/api/predict',
                'health': '/health'
            }
        }
    
    # Application teardown
    @app.teardown_appcontext
    def teardown_db(exception):
        """Clean up database session"""
        db_session = app.config.get('DATABASE_SESSION')
        if db_session:
            db_session.remove()
    
    @app.teardown_appcontext
    def teardown_services(exception):
        """Clean up services"""
        network_service = app.extensions.get('network_service')
        if network_service:
            # Network service cleanup if needed
            pass
    
    return app
