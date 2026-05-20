"""Test login with Flask test client."""
from app import create_app

app = create_app('development')

with app.test_client() as client:
    # Test GET login page
    resp = client.get('/login')
    print(f"GET /login: {resp.status_code}")
    
    # Test POST login - try to login without CSRF token first
    resp = client.post('/login', data={'email': 'admin@system.com', 'password': 'admin123'})
    print(f"POST /login (no csrf): {resp.status_code}")
    print(f"Response contains: {resp.data[:200]}")
    
    # Get login page to extract any session/modify cookies
    client.get('/login')
    
    # Try POST again
    resp = client.post('/login', data={'email': 'admin@system.com', 'password': 'admin123'})
    print(f"POST /login (2nd): {resp.status_code}")
    if resp.status_code == 302:
        print(f"Redirect to: {resp.headers.get('Location')}")
