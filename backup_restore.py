"""Export all IRIS globals to JSON file for backup/restore."""
import iris
import json
import os
import sys
from datetime import datetime
from config import Config

GLOBALS_TO_EXPORT = [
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
    "Order",
    "OrderIdx",
    "Rating",
    "RatingIdx",
    "AuditMedia",
]


def _iter_global_recursive(native, global_name, prefix=()):
    """Recursively iterate all nodes in a global."""
    key = ""
    while True:
        try:
            key = native.nextSubscript(False, global_name, *prefix, key)
        except Exception:
            break
        if key is None or key == "":
            break
        full_key = prefix + (key,)
        # Get value at this node
        try:
            val = native.get(global_name, *full_key)
            if val is not None:
                yield (full_key, val)
        except Exception:
            pass
        # Recurse into children
        yield from _iter_global_recursive(native, global_name, full_key)


def export_db(output_path=None):
    """Export all globals to a JSON file."""
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join("backup", f"iris_backup_{timestamp}.json")
    
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    
    print(f"Connecting to IRIS ({Config.IRIS_HOST}:{Config.IRIS_PORT}/{Config.IRIS_NAMESPACE})...")
    conn = iris.connect(
        hostname=Config.IRIS_HOST,
        port=Config.IRIS_PORT,
        namespace=Config.IRIS_NAMESPACE,
        username=Config.IRIS_USERNAME,
        password=Config.IRIS_PASSWORD,
    )
    native = iris.createIRIS(conn)
    
    backup = {
        "version": "1.0",
        "timestamp": datetime.now().isoformat(),
        "namespace": Config.IRIS_NAMESPACE,
        "globals": {}
    }
    
    total_nodes = 0
    for gname in GLOBALS_TO_EXPORT:
        print(f"  Exporting ^{gname}...", end=" ")
        nodes = {}
        count = 0
        for key_tuple, value in _iter_global_recursive(native, gname):
            # Convert tuple to string key for JSON
            str_key = "|".join(str(k) for k in key_tuple)
            nodes[str_key] = value
            count += 1
        backup["globals"][gname] = nodes
        print(f"{count} nodes")
        total_nodes += count
    
    conn.close()
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(backup, f, ensure_ascii=False, indent=2)
    
    file_size = os.path.getsize(output_path) / 1024
    print(f"\nExported {total_nodes} total nodes to: {output_path}")
    print(f"File size: {file_size:.1f} KB")
    return output_path


def import_db(input_path):
    """Import globals from a JSON backup file."""
    if not os.path.exists(input_path):
        print(f"Error: File not found: {input_path}")
        return False
    
    print(f"Loading backup from: {input_path}")
    with open(input_path, "r", encoding="utf-8") as f:
        backup = json.load(f)
    
    print(f"Backup version: {backup.get('version')}")
    print(f"Backup timestamp: {backup.get('timestamp')}")
    print(f"Namespace: {backup.get('namespace')}")
    
    print(f"\nConnecting to IRIS ({Config.IRIS_HOST}:{Config.IRIS_PORT}/{Config.IRIS_NAMESPACE})...")
    conn = iris.connect(
        hostname=Config.IRIS_HOST,
        port=Config.IRIS_PORT,
        namespace=Config.IRIS_NAMESPACE,
        username=Config.IRIS_USERNAME,
        password=Config.IRIS_PASSWORD,
    )
    native = iris.createIRIS(conn)
    
    total_nodes = 0
    for gname, nodes in backup.get("globals", {}).items():
        print(f"  Importing ^{gname}...", end=" ")
        count = 0
        for str_key, value in nodes.items():
            key_parts = str_key.split("|")
            native.set(value, gname, *key_parts)
            count += 1
        print(f"{count} nodes")
        total_nodes += count
    
    conn.close()
    print(f"\nImported {total_nodes} total nodes successfully.")
    return True


def usage():
    print("Usage:")
    print("  python backup_restore.py export [output_file.json]")
    print("  python backup_restore.py import <input_file.json>")
    print()
    print("Examples:")
    print("  python backup_restore.py export")
    print("  python backup_restore.py export backup/my_backup.json")
    print("  python backup_restore.py import backup/iris_backup_20260525.json")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        usage()
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "export":
        output = sys.argv[2] if len(sys.argv) > 2 else None
        export_db(output)
    elif command == "import":
        if len(sys.argv) < 3:
            print("Error: Please specify input file path")
            usage()
            sys.exit(1)
        import_db(sys.argv[2])
    else:
        print(f"Unknown command: {command}")
        usage()
        sys.exit(1)
