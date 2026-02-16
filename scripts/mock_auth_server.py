#!/usr/bin/env python3
"""
Mock Authentication Server for Testing
This simulates your auth server to help test the pharmacy API
"""
from flask import Flask, request, jsonify
import jwt
import datetime
import uuid

app = Flask(__name__)

# Mock user data
MOCK_USERS = {
    '0fbb62ef-946d-4645-ba29-ad17751a92b0': {
        'id': '0fbb62ef-946d-4645-ba29-ad17751a92b0',
        'email': 'staff@pharm.com',
        'username': 'staff',
        'role': 'patient',
        'is_verified': False,
        'is_kyc_verified': False,
        'scopes': ['payment', 'telehealth']
    }
}

# Dynamic users for testing
DYNAMIC_USERS = {}

# Secret key for JWT (in production, this should be secure)
SECRET_KEY = "mock_secret_key_for_testing_only"

def create_token(user_id):
    """Create a JWT token for the user"""
    payload = {
        'user_id': user_id,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24),
        'iat': datetime.datetime.utcnow()
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

def verify_token(token):
    """Verify and decode a JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

@app.route('/auth/login', methods=['POST'])
def login():
    """Mock login endpoint"""
    data = request.get_json()
    email = data.get('email')
    
    # Find user by email in static users
    user = None
    for user_id, user_data in MOCK_USERS.items():
        if user_data['email'] == email:
            user = user_data
            break
    
    # If not found in static users, check dynamic users
    if not user:
        for user_id, user_data in DYNAMIC_USERS.items():
            if user_data['email'] == email:
                user = user_data
                break
    
    # If still not found, create a new dynamic user
    if not user:
        user_id = str(uuid.uuid4())
        user = {
            'id': user_id,
            'email': email,
            'username': email.split('@')[0],
            'role': 'patient',
            'is_verified': False,
            'is_kyc_verified': False,
            'scopes': ['payment', 'telehealth']
        }
        DYNAMIC_USERS[user_id] = user
    
    token = create_token(user['id'])
    return jsonify({
        'access_token': token,
        'token_type': 'Bearer',
        'expires_in': 86400,
        'user': user
    })

@app.route('/auth/userinfo', methods=['GET'])
def userinfo():
    """Mock userinfo endpoint (what your pharmacy API calls)"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'error': 'Invalid authorization header'}), 401
    
    token = auth_header.split(' ')[1]
    payload = verify_token(token)
    
    if not payload:
        return jsonify({'error': 'Invalid or expired token'}), 401
    
    user_id = payload.get('user_id')
    user = MOCK_USERS.get(user_id) or DYNAMIC_USERS.get(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify(user)

@app.route('/auth/verify', methods=['POST'])
def verify():
    """Mock token verification endpoint"""
    data = request.get_json()
    token = data.get('token')
    
    if not token:
        return jsonify({'error': 'Token required'}), 400
    
    payload = verify_token(token)
    if not payload:
        return jsonify({'error': 'Invalid or expired token'}), 401
    
    return jsonify({'valid': True, 'user_id': payload.get('user_id')})

@app.route('/auth/refresh', methods=['POST'])
def refresh():
    """Mock token refresh endpoint"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'error': 'Invalid authorization header'}), 401
    
    token = auth_header.split(' ')[1]
    payload = verify_token(token)
    
    if not payload:
        return jsonify({'error': 'Invalid or expired token'}), 401
    
    user_id = payload.get('user_id')
    new_token = create_token(user_id)
    
    return jsonify({
        'access_token': new_token,
        'token_type': 'Bearer',
        'expires_in': 86400
    })

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'mock-auth-server'})

if __name__ == '__main__':
    print("Mock Authentication Server")
    print("=" * 40)
    print("This server simulates your auth server for testing")
    print("Available endpoints:")
    print("- POST /auth/login - Login with email")
    print("- GET  /auth/userinfo - Get user info (requires Bearer token)")
    print("- POST /auth/verify - Verify token")
    print("- POST /auth/refresh - Refresh token")
    print("- GET  /health - Health check")
    print()
    print("Test user:")
    print("- Email: staff@pharm.com")
    print("- ID: 0fbb62ef-946d-4645-ba29-ad17751a92b0")
    print()
    print("Starting server on http://localhost:5001")
    print("Press Ctrl+C to stop")
    print()
    
    app.run(host='0.0.0.0', port=5001, debug=True) 