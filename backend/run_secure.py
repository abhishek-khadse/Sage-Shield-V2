#!/usr/bin/env python3
"""
Secure production-ready entry point for SageShield Backend
"""

import os
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

def create_app():
    """Create Flask application with secure configuration"""
    from app import create_app as app_factory
    
    # Determine environment
    env = os.environ.get('FLASK_ENV', 'development')
    
    # Create app with appropriate configuration
    app = app_factory(config_name=env)
    
    return app

def main():
    """Main entry point"""
    # Load environment variables from .env file if it exists
    from dotenv import load_dotenv
    load_dotenv()
    
    # Validate required environment variables for production
    env = os.environ.get('FLASK_ENV', 'development')
    if env == 'production':
        required_vars = ['SECRET_KEY', 'DATABASE_URL']
        missing_vars = [var for var in required_vars if not os.environ.get(var)]
        
        if missing_vars:
            print(f"ERROR: Missing required environment variables: {', '.join(missing_vars)}")
            print("Please set these variables in your environment or .env file")
            sys.exit(1)
    
    # Create and configure the app
    app = create_app()
    
    # Get configuration
    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))
    debug = app.config.get('DEBUG', False)
    
    if env == 'production':
        print(f"Starting SageShield Backend in production mode on {host}:{port}")
        print(f"Debug mode: {debug}")
        print(f"Database URL: {app.config['DATABASE_URL']}")
        
        # In production, use Gunicorn via subprocess
        import subprocess
        
        gunicorn_cmd = [
            'gunicorn',
            '--config', 'gunicorn.conf.py',
            '--bind', f'{host}:{port}',
            'run_secure:app'
        ]
        
        try:
            subprocess.run(gunicorn_cmd, check=True)
        except subprocess.CalledProcessError as e:
            print(f"Failed to start Gunicorn: {e}")
            sys.exit(1)
        except KeyboardInterrupt:
            print("\nShutting down gracefully...")
            sys.exit(0)
    else:
        print(f"Starting SageShield Backend in development mode on {host}:{port}")
        print(f"Debug mode: {debug}")
        
        # Development server
        try:
            app.run(host=host, port=port, debug=debug)
        except KeyboardInterrupt:
            print("\nShutting down gracefully...")
            sys.exit(0)

if __name__ == '__main__':
    main()
