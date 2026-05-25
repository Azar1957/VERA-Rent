"""End-to-end API test script using Flask test client."""
from app import create_app
import json

app = create_app()
client = app.test_client()

def test(method, url, json_data=None, token=None, expected=200):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if method == "GET":
        r = client.get(url, headers=headers)
    elif method == "POST":
        r = client.post(url, data=json.dumps(json_data) if json_data else None, headers=headers)
    elif method == "PUT":
        r = client.put(url, data=json.dumps(json_data) if json_data else None, headers=headers)
    elif method == "DELETE":
        r = client.delete(url, headers=headers)
    status = "OK" if r.status_code == expected else "FAIL"
    print(f"  [{status}] {method} {url} => {r.status_code}")
    if status == "FAIL":
        print(f"       Expected {expected}, body: {r.get_data(as_text=True)[:200]}")
    return r.get_json()

print("=" * 60)
print("VERA-Rent API Integration Test")
print("=" * 60)

# 1. Root
print("\n--- System ---")
test("GET", "/")

# 2. Register owner
print("\n--- Auth ---")
owner = test("POST", "/api/auth/register", {
    "email": "testowner@vera.com", "password": "pass123456", "role": "owner", "company": "TestBuild GmbH"
}, expected=201)
owner_token = owner["token"]

# 3. Register renter
renter = test("POST", "/api/auth/register", {
    "email": "testrenter@vera.com", "password": "pass123456", "role": "renter"
}, expected=201)
renter_token = renter["token"]

# 4. Login
login_result = test("POST", "/api/auth/login", {
    "email": "testowner@vera.com", "password": "pass123456"
})
owner_token = login_result["token"]

# 5. Get profile
test("GET", "/api/auth/me", token=owner_token)

# 6. Create equipment
print("\n--- Equipment ---")
equip = test("POST", "/api/equipment", {
    "title": "Excavator CAT 320", "type": "excavator",
    "daily_rate": 500, "location": "Berlin, Germany",
    "description": "20-ton hydraulic excavator"
}, token=owner_token, expected=201)
equip_id = equip["id"]
print(f"       Created equipment ID: {equip_id}")

equip2 = test("POST", "/api/equipment", {
    "title": "Crane Liebherr LTM 1100", "type": "crane",
    "daily_rate": 1200, "location": "Paris, France"
}, token=owner_token, expected=201)

# 7. List equipment
test("GET", "/api/equipment")
test("GET", "/api/equipment?type=excavator")

# 8. Get equipment detail
test("GET", f"/api/equipment/{equip_id}")

# 9. Create rental order
print("\n--- Orders ---")
order = test("POST", "/api/orders", {
    "equipment_id": equip_id, "start_date": "2026-06-01",
    "end_date": "2026-06-05", "total_price": 2500
}, token=renter_token, expected=201)
order_id = order["id"]
print(f"       Created order ID: {order_id}")

# 10. Owner confirms
test("POST", f"/api/orders/{order_id}/confirm", {"action": "confirm"}, token=owner_token)

# 11. Owner activates (handover)
test("POST", f"/api/orders/{order_id}/activate", token=owner_token)

# 12. Renter returns
test("POST", f"/api/orders/{order_id}/return", token=renter_token)

# 13. Owner completes with rating
test("POST", f"/api/orders/{order_id}/complete", {
    "renter_rating": {"acc": 85, "fin": 90, "perf": 95}
}, token=owner_token)

# 14. Check renter rating
print("\n--- Rating ---")
renter_id = renter["user"]["id"]
test("GET", f"/api/rating/{renter_id}")
test("GET", "/api/rating/me", token=renter_token)

# 15. KYC
print("\n--- KYC ---")
test("POST", "/api/kyc/submit", {
    "document_type": "passport", "document_number": "DE123456", "country": "DE"
}, token=owner_token, expected=201)
test("GET", "/api/kyc/status", token=owner_token)

# 16. Escrow
print("\n--- Escrow ---")
escrow = test("POST", "/api/escrow", {
    "order_id": order_id, "amount": 2500, "owner_id": owner["user"]["id"], "currency": "EUR"
}, token=renter_token, expected=201)

# 17. GenAI semantic search
print("\n--- GenAI ---")
test("GET", "/api/genai/search?q=excavator")

print("\n" + "=" * 60)
print("Test suite complete!")
print("=" * 60)
