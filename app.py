
#!/usr/bin/env python3
"""
AI-Powered Code Review Assistant
Flask application that receives GitHub webhooks and provides AI-powered code reviews.
"""

import logging
import traceback
from flask import Flask, request, jsonify, render_template
from github_webhook import webhook_handler
from config import config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create Flask application
app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY

def validate_config():
    """Validate configuration before handling any requests"""
    try:
        config.validate_required_config()
        logger.info("Configuration validation successful")
    except EnvironmentError as e:
        logger.error(f"Configuration error: {str(e)}")
        raise

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for deployment monitoring"""
    try:
        # Basic health check - ensure the app is running
        return jsonify({
            "status": "healthy",
            "message": "AI Code Review Assistant is running",
            "version": "1.0.0"
        }), 200
    
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 500

@app.route('/webhook', methods=['POST'])
def handle_github_webhook():
    """
    Handle incoming GitHub webhook events.
    This is the main endpoint that processes PR events.
    """
    try:
        logger.info(f"Received webhook: {request.method} {request.path}")
        logger.info(f"Headers: {dict(request.headers)}")
        logger.info(f"Content-Type: {request.content_type}")
        logger.info(f"Content-Length: {request.content_length}")
        
        # Process the webhook
        response_data, status_code = webhook_handler.handle_webhook()
        
        # Log the processing result
        if status_code == 200:
            logger.info(f"Webhook processed successfully: {response_data.get('message', 'No message')}")
        else:
            logger.warning(f"Webhook processing failed with status {status_code}: {response_data}")
        
        return jsonify(response_data), status_code
    
    except Exception as e:
        logger.error(f"Unexpected error in webhook handler: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        
        return jsonify({
            "error": "Internal server error",
            "message": "An unexpected error occurred while processing the webhook"
        }), 500

@app.route('/', methods=['GET'])
def index():
    """Root endpoint with basic information"""
    return jsonify({
        "name": "AI Code Review Assistant",
        "description": "Automated code review using AI and GitHub webhooks",
        "version": "1.0.0",
        "endpoints": {
            "webhook": "/webhook (POST) - GitHub webhook endpoint",
            "health": "/health (GET) - Health check endpoint",
            "dashboard": "/dashboard (GET) - Review dashboard"
        },
        "status": "running"
    }), 200

@app.route('/dashboard', methods=['GET'])
def dashboard():
    """Serve the review dashboard"""
    try:
        return render_template('dashboard.html')
    except Exception as e:
        logger.error(f"Error serving dashboard: {str(e)}")
        return jsonify({
            "error": "Dashboard unavailable",
            "message": "Unable to load the dashboard at this time"
        }), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        "error": "Not found",
        "message": "The requested endpoint does not exist"
    }), 404

@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors (method not allowed)"""
    return jsonify({
        "error": "Method not allowed",
        "message": f"Method {request.method} is not allowed for this endpoint"
    }), 405

@app.errorhandler(500)
def internal_server_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({
        "error": "Internal server error",
        "message": "An unexpected error occurred"
    }), 500

if __name__ == '__main__':
    try:
        # Validate configuration on startup
        validate_config()
        
        logger.info("Starting AI Code Review Assistant...")
        logger.info(f"Debug mode: {config.DEBUG}")
        logger.info(f"Listening on {config.HOST}:{config.PORT}")
        
        # Start the Flask application
        app.run(
            host=config.HOST,
            port=config.PORT,
            debug=config.DEBUG,
            threaded=True
        )
    
    except Exception as e:
        logger.error(f"Failed to start application: {str(e)}")
        exit(1)