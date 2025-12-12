"""
Test Grep Backend API endpoints
"""

import requests
import json
from pprint import pprint

BASE_URL = "http://localhost:8000"

print("=" * 60)
print("🧪 Testing Grep Backend")
print("=" * 60)

# Test 1: Health Check
print("\n1️⃣ Health Check...")
response = requests.get(f"{BASE_URL}/health")
print(f"Status: {response.status_code}")
pprint(response.json())

# Test 2: Create Organization (if not already created)
print("\n2️⃣ Creating Test Organization...")
try:
    response = requests.post(
        f"{BASE_URL}/v1/organizations/",
        json={
            "name": "E2E Test Org",
            "plan": "free"
        }
    )
    if response.status_code == 201:
        data = response.json()
        print(f"✅ Organization created!")
        print(f"   ID: {data['organization']['id']}")
        print(f"   API Key: {data['api_key']['key']}")
        
        # Save API key for next tests
        api_key = data['api_key']['key']
        with open(".test_api_key", "w") as f:
            f.write(api_key)
        print(f"   📝 API key saved to .test_api_key")
    else:
        print(f"⚠️  Organization may already exist: {response.status_code}")
        # Try to use existing key
        try:
            with open(".test_api_key", "r") as f:
                api_key = f.read().strip()
            print(f"   Using existing API key: {api_key[:30]}...")
        except:
            print("   ❌ No saved API key found. Please create org manually.")
            api_key = input("   Enter your API key: ").strip()
            with open(".test_api_key", "w") as f:
                f.write(api_key)
except Exception as e:
    print(f"❌ Error: {e}")
    exit(1)

# Test 3: Validate API Key (via usage endpoint)
print("\n3️⃣ Validating API Key...")
try:
    response = requests.get(
        f"{BASE_URL}/v1/traces/usage",
        headers={"Authorization": f"Bearer {api_key}"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print("✅ API Key is valid!")
        pprint(response.json())
    else:
        print(f"❌ API Key validation failed: {response.text}")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("✅ Backend tests complete!")
print("=" * 60)
