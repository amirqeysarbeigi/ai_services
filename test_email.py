#!/usr/bin/env python3
"""
Test script for email functionality
"""

import requests
import json

def test_contact_form():
    """Test the contact form endpoint"""
    url = 'http://localhost:5000/api/contact'
    
    test_data = {
        'name': 'Test User',
        'email': 'test@example.com',
        'message': 'This is a test message from the contact form.'
    }
    
    try:
        print("Testing contact form...")
        response = requests.post(url, json=test_data)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            print("✅ Contact form test PASSED")
        else:
            print("❌ Contact form test FAILED")
            
    except Exception as e:
        print(f"❌ Error testing contact form: {e}")

def test_health_check():
    """Test the health check endpoint"""
    url = 'http://localhost:5000/api/health'
    
    try:
        print("\nTesting health check...")
        response = requests.get(url)
        
        print(f"Status Code: {response.status_code}")
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        
        if data.get('email_service_available'):
            print("✅ Email service is available")
        else:
            print("❌ Email service is NOT available")
            
    except Exception as e:
        print(f"❌ Error testing health check: {e}")

if __name__ == "__main__":
    test_health_check()
    test_contact_form()
