"""Reset IRIS database: kill all application globals in USER namespace."""
import iris
from config import Config

GLOBALS_TO_KILL = [
    "User",
    "UserIdx",
    "Equipment",
    "EquipmentImages",
    "EquipmentNextImageID",
    "EquipmentDesc",
    "EqActive",
    "EqCatPrice",
    "EqYear",
    "EqHours",
    "EqGeohash",
    "EqWordIndex",
    "EqPrice",
    "EqDateCreated",
    "EqPopular",
    "EqPrefix",
    "EqOwnerRating",
    "EqFlag_HasGPS",
    "EqFlag_HasTelematics",
    "EquipmentHistory",
    "EqTextIndex",
    "EqGeoSpatial",
    "Order",
    "OrderIdx",
    "Rating",
    "RatingIdx",
    "AuditMedia",
    "Category",
    "EngineType",
    "AngleType",
    "EqBooking",
]


def reset():
    print("Connecting to IRIS...")
    conn = iris.connect(
        hostname=Config.IRIS_HOST,
        port=Config.IRIS_PORT,
        namespace=Config.IRIS_NAMESPACE,
        username=Config.IRIS_USERNAME,
        password=Config.IRIS_PASSWORD,
    )
    native = iris.createIRIS(conn)

    print(f"Killing {len(GLOBALS_TO_KILL)} globals in namespace {Config.IRIS_NAMESPACE}...")
    for g in GLOBALS_TO_KILL:
        try:
            native.kill(g)
            print(f"  Killed ^{g}")
        except Exception:
            print(f"  ^{g} - not found (skip)")

    conn.close()
    print("\nDatabase reset complete. All application data removed.")
    print("Run 'python seed_showcase.py' to reload test data.")


if __name__ == "__main__":
    reset()
