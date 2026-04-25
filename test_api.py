"""
test_api.py — Integration tests for the Fashion Assistant API.
Run: python test_api.py (requires the server to be running on port 8000)
"""

import sys
import httpx
import json

BASE = "http://localhost:8000"


def test(name, response):
    ok = 200 <= response.status_code < 300
    status = "✓" if ok else "✗"
    print(f"  {status}  {name} [{response.status_code}]")
    if not ok:
        print(f"      {response.text[:200]}")
    return ok


def main():
    client = httpx.Client(base_url=BASE, timeout=15)
    passed = 0
    total = 0

    print("\n═══ Smart Fashion Assistant — API Tests ═══\n")

    # Health
    total += 1
    if test("Health check", client.get("/api/health")):
        passed += 1

    # Wardrobe
    total += 1
    r = client.get("/api/wardrobe/")
    if test("List wardrobe", r):
        passed += 1
        data = r.json()
        print(f"      → {data['total']} items in wardrobe")

    # Add item manually
    total += 1
    r = client.post("/api/wardrobe/add", data={
        "clothing_type": "shirt",
        "color_primary": "red",
        "style": "casual",
        "sub_type": "t-shirt",
        "name": "Test Red Tee",
    })
    if test("Add item manually", r):
        passed += 1
        new_id = r.json()["item"]["id"]

    # Get specific item
    total += 1
    if test("Get item by ID", client.get(f"/api/wardrobe/{new_id}")):
        passed += 1

    # Toggle favorite
    total += 1
    if test("Toggle favorite", client.patch(f"/api/wardrobe/{new_id}/favorite")):
        passed += 1

    # Generate outfits
    total += 1
    r = client.get("/api/outfits/generate?style_mode=casual&max_results=3")
    if test("Generate outfits", r):
        passed += 1
        outfits = r.json()["outfits"]
        print(f"      → {len(outfits)} outfits generated")
        if outfits:
            print(f"      → Top outfit score: {outfits[0]['score']}")

    # Daily outfit
    total += 1
    r = client.get("/api/outfits/daily?occasion=work")
    if test("Daily outfit", r):
        passed += 1

    # Formal outfits
    total += 1
    r = client.get("/api/outfits/generate?style_mode=formal&occasion=work&max_results=3")
    if test("Formal outfits", r):
        passed += 1
        outfits = r.json()["outfits"]
        print(f"      → {len(outfits)} formal outfits")

    # Missing items
    total += 1
    r = client.get("/api/outfits/missing?style_mode=formal")
    if test("Missing items detection", r):
        passed += 1
        missing = r.json()["missing_items"]
        print(f"      → {len(missing)} gaps found")

    # Analytics
    total += 1
    r = client.get("/api/outfits/analytics")
    if test("Wardrobe analytics", r):
        passed += 1
        print(f"      → {json.dumps(r.json().get('by_type', {}))}")

    # Preferences
    total += 1
    if test("Get preferences", client.get("/api/outfits/preferences")):
        passed += 1

    # Set preferences
    total += 1
    if test("Update preferences", client.put("/api/outfits/preferences?default_style_mode=smart_casual&favorite_colors=navy,white,gray")):
        passed += 1

    # Shopping search
    total += 1
    r = client.get("/api/shopping/search?query=navy+blazer&budget_max=150")
    if test("Shopping search", r):
        passed += 1
        results = r.json()["results"]
        print(f"      → {len(results)} products found")

    # Smart shopping suggestions
    total += 1
    r = client.get("/api/shopping/suggestions?style_mode=formal&budget_max=150")
    if test("Smart shopping suggestions", r):
        passed += 1

    # Submit feedback
    total += 1
    if test("Submit outfit feedback", client.post("/api/outfits/feedback?item_ids=1,2,3&feedback=liked&occasion=casual")):
        passed += 1

    # Delete test item
    total += 1
    if test("Delete item", client.delete(f"/api/wardrobe/{new_id}")):
        passed += 1

    print(f"\n{'═' * 45}")
    print(f"  Results: {passed}/{total} passed")
    print(f"{'═' * 45}\n")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
