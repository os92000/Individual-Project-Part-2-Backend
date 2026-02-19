from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from models import db
from routes.films_routes import films_bp, actors_bp
from routes.customers_routes import customers_bp


def create_app(config_class=Config):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    CORS(app)  # Enable CORS for all routes

    # Register blueprints
    app.register_blueprint(films_bp)
    app.register_blueprint(actors_bp)
    app.register_blueprint(customers_bp)

    # Health check endpoint
    @app.route('/')
    @app.route('/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'message': 'Sakila Rental Store API is running',
            'version': '1.0.0'
        })

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'error': 'Resource not found'
        }), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

    return app


if __name__ == '__main__':
    app = create_app()

    # Test database connection
    with app.app_context():
        try:
            db.engine.connect()
            print("✓ Database connection successful!")
        except Exception as e:
            print(f"✗ Database connection failed: {e}")
            exit(1)

    # Run the application
    print("\n" + "="*50)
    print("Sakila Rental Store API")
    print("="*50)
    print("Server running on: http://localhost:5000")
    print("API endpoints:")
    print("  - GET  /api/films/top-rented")
    print("  - GET  /api/films/<id>")
    print("  - GET  /api/films/search")
    print("  - GET  /api/actors/top")
    print("  - GET  /api/actors/<id>")
    print("  - GET  /api/customers")
    print("  - GET  /api/customers/<id>")
    print("  - POST /api/customers")
    print("="*50 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
