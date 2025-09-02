import httpx
import asyncio
import json
import uuid

# --- CONFIGURATION ---
# Make sure these are the same as in your main app
API_TOKEN = "$2a$10$GPMtNGque.nysN7puqv//OrKA8qZwTOYd/kl/UdH7ekQ3oC1/F5s."
API_BASE_URL = "https://api-admin-staging.opla-crm.com/api"
HEADERS = {"Authorization": f"Bearer {API_TOKEN}"}

# --- TEST FUNCTIONS ---

async def test_create_account():
    """Attempts to create a new company account."""
    print("--- 1. Testing Create Account ---")
    
    # IMPORTANT: Change this ID for each test run to ensure it's unique
    unique_id = f"ACC-TEST-{uuid.uuid4().hex[:6]}"
    
    payload = {
        "name": f"Test Company {unique_id}",
        "external_id": unique_id,
        "email": "test.company@example.com",
        "phone": {
            "phone": "5551234567",
            "call_code": "+1",
            "country_code": "US",
            "country_name": "United States"
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{API_BASE_URL}/public/accounts", headers=HEADERS, json=payload)
            response.raise_for_status()  # This will raise an error for 4xx or 5xx responses
            
            print("✅ SUCCESS: Account created.")
            print("Server Response:", json.dumps(response.json(), indent=2))
            return response.json()
            
    except httpx.HTTPStatusError as e:
        print(f"❌ FAILURE: Received status code {e.response.status_code}")
        print("Server Response:", e.response.text)
        return None
    except Exception as e:
        print(f"❌ FAILURE: An unexpected error occurred: {e}")
        return None


async def test_create_opportunity(account_external_id: str):
    """Attempts to create a new opportunity linked to an account."""
    print("\n--- 2. Testing Create Opportunity ---")
    
    if not account_external_id:
        print("SKIPPING: Cannot run test without a valid account_external_id.")
        return

    # IMPORTANT: Change this ID for each test run
    unique_id = f"OPP-TEST-{uuid.uuid4().hex[:6]}"

    payload = {
      "name": f"New Deal {unique_id}",
      "account_external_id": account_external_id,
      "external_id": unique_id
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{API_BASE_URL}/public/opportunities", headers=HEADERS, json=payload)
            response.raise_for_status()
            
            print("✅ SUCCESS: Opportunity created.")
            print("Server Response:", json.dumps(response.json(), indent=2))
            
    except httpx.HTTPStatusError as e:
        print(f"❌ FAILURE: Received status code {e.response.status_code}")
        print("Server Response:", e.response.text)
    except Exception as e:
        print(f"❌ FAILURE: An unexpected error occurred: {e}")


async def test_create_contact(account_external_id: str):
    """Attempts to create a new contact linked to an account."""
    print("\n--- 3. Testing Create Contact ---")

    if not account_external_id:
        print("SKIPPING: Cannot run test without a valid account_external_id.")
        return

    # IMPORTANT: Change this ID for each test run
    unique_id = f"CONTACT-TEST-{uuid.uuid4().hex[:6]}"

    payload = {
        "external_id": unique_id,
        "first_name": "Test",
        "last_name": "Contact",
        "account_external_id": account_external_id,
        "email": f"test.contact.{uuid.uuid4().hex[:4]}@example.com",
        "phone_work": {
            "phone": "5559876543",
            "call_code": "+1",
            "country_code": "US",
            "country_name": "United States"
        }
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{API_BASE_URL}/public/contacts", headers=HEADERS, json=payload)
            response.raise_for_status()
            
            print("✅ SUCCESS: Contact created.")
            print("Server Response:", json.dumps(response.json(), indent=2))

    except httpx.HTTPStatusError as e:
        print(f"❌ FAILURE: Received status code {e.response.status_code}")
        print("Server Response:", e.response.text)
    except Exception as e:
        print(f"❌ FAILURE: An unexpected error occurred: {e}")


# --- MAIN EXECUTION ---
async def main():
    print("--- Starting OplaCRM API Direct Test Script ---")
    
    # First, try to create an account. We need its ID for the other tests.
    account_data = await test_create_account()
    
    if account_data and account_data.get("external_id"):
        # If account creation was successful, use its ID for the next tests.
        new_account_id = account_data["external_id"]
        print(f"\n--- Using new Account ID '{new_account_id}' for subsequent tests ---")
        await test_create_opportunity(account_external_id=new_account_id)
        await test_create_contact(account_external_id=new_account_id)
    else:
        print("\n--- Account creation failed. Skipping tests that depend on it. ---")
        # As a fallback, try running with a known-good ID
        print("\n--- Retrying with a known fallback ID 'C100006' for BIDV ---")
        await test_create_opportunity(account_external_id="C100006")
        await test_create_contact(account_external_id="C100006")

    print("\n--- API Test Script Finished ---")

if __name__ == "__main__":
    asyncio.run(main())