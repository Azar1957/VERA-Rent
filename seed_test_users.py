"""Seed script: creates 20 virtual users with varied rental histories and ratings.

Run: python seed_test_users.py
Requires the backend to be running on localhost:5000.
Uses only stdlib (urllib) - no external dependencies.
"""
import urllib.request
import urllib.error
import json
import random

BASE = "http://localhost:5000/api"


def post(path, data, token=None):
    body = json.dumps(data).encode()
    req = urllib.request.Request(f"{BASE}{path}", data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except:
            return e.code, {}


def get(path, token=None):
    req = urllib.request.Request(f"{BASE}{path}")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except:
            return e.code, {}


USERS = [
    {"email": "alice@test.com", "role": "renter", "company": "AliceBau GmbH", "profile": "excellent"},
    {"email": "bob@test.com", "role": "renter", "company": "BobRent", "profile": "excellent"},
    {"email": "carol@test.com", "role": "renter", "company": "CarolTech", "profile": "good"},
    {"email": "dave@test.com", "role": "renter", "company": "DaveBuild", "profile": "good"},
    {"email": "eva@test.com", "role": "renter", "company": "EvaConstruct", "profile": "good"},
    {"email": "frank@test.com", "role": "renter", "company": "FrankMaschinen", "profile": "average"},
    {"email": "greta@test.com", "role": "renter", "company": "GretaRent", "profile": "average"},
    {"email": "hans@test.com", "role": "renter", "company": "HansBagger", "profile": "average"},
    {"email": "irene@test.com", "role": "renter", "company": "IreneLogistik", "profile": "average"},
    {"email": "jan@test.com", "role": "renter", "company": "JanEquip", "profile": "below_average"},
    {"email": "katja@test.com", "role": "renter", "company": "KatjaBau", "profile": "below_average"},
    {"email": "lars@test.com", "role": "renter", "company": "LarsRent", "profile": "below_average"},
    {"email": "maria@test.com", "role": "renter", "company": "MariaConstruct", "profile": "poor"},
    {"email": "nico@test.com", "role": "renter", "company": "NicoMaschinen", "profile": "poor"},
    {"email": "olga@test.com", "role": "renter", "company": "OlgaTech", "profile": "poor"},
    {"email": "peter@test.com", "role": "renter", "company": "PeterBau", "profile": "new_user"},
    {"email": "quinn@test.com", "role": "renter", "company": "QuinnRent", "profile": "new_user"},
    {"email": "rosa@test.com", "role": "renter", "company": "RosaEquip", "profile": "improving"},
    {"email": "stefan@test.com", "role": "renter", "company": "StefanBuild", "profile": "declining"},
    {"email": "tina@test.com", "role": "renter", "company": "TinaLogistik", "profile": "volatile"},
]

OWNER = {"email": "owner_seed@test.com", "role": "owner", "company": "SeedOwner GmbH"}

PROFILES = {
    "excellent": {"rentals": 30, "cv_score": (90, 100), "owner_score": (90, 100), "damage_penalty": (0, 0), "days_overdue_payment": (0, 0), "return_overdue_days": (0, 0), "geo_violations": (0, 0), "contract_violations": (0, 0)},
    "good": {"rentals": 20, "cv_score": (75, 95), "owner_score": (70, 90), "damage_penalty": (0, 0), "days_overdue_payment": (0, 0), "return_overdue_days": (0, 0), "geo_violations": (0, 0), "contract_violations": (0, 0)},
    "average": {"rentals": 15, "cv_score": (60, 85), "owner_score": (55, 80), "damage_penalty": (0, 0), "days_overdue_payment": (0, 1), "return_overdue_days": (0, 1), "geo_violations": (0, 0), "contract_violations": (0, 0)},
    "below_average": {"rentals": 10, "cv_score": (40, 70), "owner_score": (40, 65), "damage_penalty": (0, 40), "days_overdue_payment": (1, 3), "return_overdue_days": (0, 2), "geo_violations": (0, 1), "contract_violations": (0, 0)},
    "poor": {"rentals": 8, "cv_score": (20, 50), "owner_score": (20, 45), "damage_penalty": (40, 80), "days_overdue_payment": (2, 5), "return_overdue_days": (1, 4), "geo_violations": (0, 2), "contract_violations": (0, 1)},
    "new_user": {"rentals": 2, "cv_score": (70, 90), "owner_score": (70, 85), "damage_penalty": (0, 0), "days_overdue_payment": (0, 0), "return_overdue_days": (0, 0), "geo_violations": (0, 0), "contract_violations": (0, 0)},
    "improving": {"rentals": 15, "cv_score": (50, 95), "owner_score": (50, 90), "damage_penalty": (0, 40), "days_overdue_payment": (0, 2), "return_overdue_days": (0, 1), "geo_violations": (0, 0), "contract_violations": (0, 0), "trend": "improving"},
    "declining": {"rentals": 15, "cv_score": (30, 90), "owner_score": (30, 85), "damage_penalty": (0, 80), "days_overdue_payment": (0, 4), "return_overdue_days": (0, 3), "geo_violations": (0, 1), "contract_violations": (0, 1), "trend": "declining"},
    "volatile": {"rentals": 12, "cv_score": (20, 100), "owner_score": (20, 100), "damage_penalty": (0, 80), "days_overdue_payment": (0, 4), "return_overdue_days": (0, 3), "geo_violations": (0, 2), "contract_violations": (0, 1)},
}


def rand_val(spec):
    if isinstance(spec, tuple):
        return random.randint(spec[0], spec[1])
    return spec


def register(user_data):
    code, data = post("/auth/register", {
        "email": user_data["email"], "password": "test123",
        "role": user_data["role"], "company": user_data.get("company", ""),
    })
    if code == 201:
        return data.get("token")
    code2, data2 = post("/auth/login", {"email": user_data["email"], "password": "test123"})
    if code2 == 200:
        return data2.get("token")
    return None


def main():
    print("=== Seeding 20 test users with rating histories ===\n")

    owner_token = register(OWNER)
    if not owner_token:
        print("ERROR: Could not register/login owner")
        return
    print(f"+ Owner registered: {OWNER['email']}")

    # Create equipment
    code, eq_data = post("/equipment", {"title": "Seed Excavator", "type": "excavator", "daily_rate": 300, "location": "Berlin"}, owner_token)

    results = []

    for user_data in USERS:
        token = register(user_data)
        if not token:
            print(f"x Failed: {user_data['email']}")
            continue

        code, rating_data = get("/rating/me", token)
        user_id = rating_data.get("user_id")

        profile_name = user_data["profile"]
        profile_cfg = PROFILES[profile_name]
        num_rentals = profile_cfg["rentals"]
        trend = profile_cfg.get("trend")

        for i in range(num_rentals):
            order_id = random.randint(1000, 99999)

            if trend == "improving":
                progress = i / max(num_rentals - 1, 1)
                cv = random.randint(int(50 + 40 * progress), int(60 + 40 * progress))
                owner_sc = random.randint(int(50 + 35 * progress), int(60 + 35 * progress))
                damage = random.randint(0, max(0, int(40 * (1 - progress))))
                overdue_pay = random.randint(0, max(0, int(3 * (1 - progress))))
                overdue_ret = random.randint(0, max(0, int(2 * (1 - progress))))
            elif trend == "declining":
                progress = i / max(num_rentals - 1, 1)
                cv = random.randint(max(20, int(90 - 50 * progress)), max(25, int(95 - 50 * progress)))
                owner_sc = random.randint(max(20, int(85 - 45 * progress)), max(25, int(90 - 45 * progress)))
                damage = random.randint(0, int(80 * progress))
                overdue_pay = random.randint(0, int(4 * progress))
                overdue_ret = random.randint(0, int(3 * progress))
            else:
                cv = rand_val(profile_cfg["cv_score"])
                owner_sc = rand_val(profile_cfg["owner_score"])
                damage = rand_val(profile_cfg["damage_penalty"])
                overdue_pay = rand_val(profile_cfg["days_overdue_payment"])
                overdue_ret = rand_val(profile_cfg["return_overdue_days"])

            geo = rand_val(profile_cfg["geo_violations"])
            contract = rand_val(profile_cfg["contract_violations"])

            post(f"/rating/{user_id}/submit", {
                "order_id": order_id,
                "cv_score": float(cv),
                "owner_score": float(owner_sc),
                "damage_penalty": float(damage),
                "days_overdue_payment": overdue_pay,
                "has_debt": False,
                "return_overdue_days": overdue_ret,
                "geo_violations": geo,
                "contract_violations": contract,
            }, owner_token)

        # Get final rating
        code, final = get(f"/rating/{user_id}")
        score = final.get("overall_score", final.get("final_score", 0))
        components = final.get("components", {})

        results.append({
            "email": user_data["email"],
            "profile": profile_name,
            "score": round(score, 1) if score else 0,
            "acc": round(components.get("accuracy", final.get("acc", 0)), 1),
            "fin": round(components.get("financial", final.get("fin", 0)), 1),
            "perf": round(components.get("performance", final.get("perf", 0)), 1),
            "k": round(final.get("stability_factor", 0.5), 3),
            "rentals": final.get("num_rentals", 0),
        })
        print(f"+ {user_data['email']:25s} | {profile_name:14s} | Score: {score:6.1f} | Rentals: {num_rentals}")

    # Print summary
    print("\n" + "=" * 90)
    print(f"{'Email':25s} | {'Profile':14s} | {'Score':>6s} | {'Acc':>5s} | {'Fin':>5s} | {'Perf':>5s} | {'K':>5s} | {'N':>3s}")
    print("-" * 90)
    for r in sorted(results, key=lambda x: -x["score"]):
        print(f"{r['email']:25s} | {r['profile']:14s} | {r['score']:6.1f} | {r['acc']:5.1f} | {r['fin']:5.1f} | {r['perf']:5.1f} | {r['k']:5.3f} | {r['rentals']:3d}")
    print("=" * 90)

    with open("frontend/public/seed_ratings.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n+ Results saved to frontend/public/seed_ratings.json")


if __name__ == "__main__":
    main()
