"""IRIS database connection and globals helper layer.

Uses iris.createIRIS() for native global access (not gref).
Implements connection-per-request pattern with automatic reconnection
to prevent stale connections after long idle periods.
"""
import iris
import threading
import time
import logging
from config import Config

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_connection = None
_iris_native = None
_last_used = 0
_MAX_IDLE_SECONDS = 300  # Reconnect if idle > 5 minutes


def _is_connection_alive():
    """Check if the current connection is still alive."""
    global _iris_native
    if _iris_native is None:
        return False
    try:
        # Simple ping: try to read a non-existent global
        _iris_native.get("__ping__")
        return True
    except Exception:
        return False


def _reset_connection():
    """Reset connection state to force reconnection."""
    global _connection, _iris_native, _last_used
    _iris_native = None
    if _connection is not None:
        try:
            _connection.close()
        except Exception:
            pass
        _connection = None
    _last_used = 0


def _ensure_connection():
    """Ensure we have a valid connection, reconnecting if needed."""
    global _connection, _iris_native, _last_used
    
    now = time.time()
    
    # If connection exists and was used recently, assume it's good
    if _iris_native is not None and (now - _last_used) < _MAX_IDLE_SECONDS:
        _last_used = now
        return
    
    # If connection exists but idle too long, verify it's alive
    if _iris_native is not None:
        if _is_connection_alive():
            _last_used = now
            return
        else:
            logger.warning("IRIS connection stale after idle period, reconnecting...")
            _reset_connection()
    
    # Create new connection
    try:
        _connection = iris.connect(
            hostname=Config.IRIS_HOST,
            port=Config.IRIS_PORT,
            namespace=Config.IRIS_NAMESPACE,
            username=Config.IRIS_USERNAME,
            password=Config.IRIS_PASSWORD,
        )
        _iris_native = iris.createIRIS(_connection)
        _last_used = now
        logger.info("IRIS connection established successfully")
    except Exception as e:
        logger.error(f"Failed to connect to IRIS: {e}")
        _reset_connection()
        raise


def get_connection():
    """Return a reusable IRIS connection (lazy singleton with health check)."""
    with _lock:
        _ensure_connection()
        return _connection


def get_iris_native():
    """Return IRIS native API object for global access."""
    with _lock:
        _ensure_connection()
        return _iris_native


def close_connection():
    with _lock:
        _reset_connection()


def _safe_call(func, *args, **kwargs):
    """Execute a function with automatic reconnection on failure."""
    try:
        return func(*args, **kwargs)
    except (RuntimeError, Exception) as e:
        err_msg = str(e)
        if any(s in err_msg for s in ["COMMUNICATION LINK", "shared memory", "connection reset", "connection refused"]):
            logger.warning(f"IRIS connection error: {err_msg}. Reconnecting...")
            with _lock:
                _reset_connection()
                _ensure_connection()
            # Retry once
            return func(*args, **kwargs)
        raise


def execute_sql(query: str, params: tuple = ()):
    """Execute a SQL query and return all rows."""
    def _exec():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows
    return _safe_call(_exec)


def execute_sql_one(query: str, params: tuple = ()):
    """Execute a SQL query and return the first row."""
    def _exec():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        cursor.close()
        return row
    return _safe_call(_exec)


def execute_sql_modify(query: str, params: tuple = ()):
    """Execute INSERT/UPDATE/DELETE and commit."""
    def _exec():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        cursor.close()
    return _safe_call(_exec)


# ---------------------------------------------------------------------------
# Globals helpers – using iris.createIRIS() native API
# ---------------------------------------------------------------------------

def gset(global_name: str, subscripts: tuple, value):
    """Set a value in a global: ^global_name(subscripts...) = value"""
    def _exec():
        native = get_iris_native()
        native.set(value, global_name, *subscripts)
    _safe_call(_exec)


def gget(global_name: str, subscripts: tuple):
    """Get a value from a global."""
    def _exec():
        native = get_iris_native()
        try:
            val = native.get(global_name, *subscripts)
            return val
        except Exception:
            return None
    return _safe_call(_exec)


def gkill(global_name: str, subscripts: tuple):
    """Kill (delete) a node in a global."""
    def _exec():
        native = get_iris_native()
        native.kill(global_name, *subscripts)
    _safe_call(_exec)


def giter(global_name: str, prefix: tuple = ()):
    """Iterate over first-level subscripts under prefix in a global."""
    native = get_iris_native()
    key = ""
    while True:
        try:
            key = native.nextSubscript(False, global_name, *prefix, key)
        except (RuntimeError, Exception) as e:
            err_msg = str(e)
            if any(s in err_msg for s in ["COMMUNICATION LINK", "shared memory", "connection"]):
                logger.warning(f"IRIS connection lost during iteration: {err_msg}. Reconnecting...")
                with _lock:
                    _reset_connection()
                    _ensure_connection()
                native = get_iris_native()
                # Retry from current position
                try:
                    key = native.nextSubscript(False, global_name, *prefix, key)
                except Exception:
                    break
            else:
                raise
        if key is None or key == "":
            break
        yield key


def next_id(global_name: str) -> int:
    """Generate a simple auto-increment ID using ^global_name("__seq")."""
    def _exec():
        native = get_iris_native()
        return native.increment(1, global_name, "__seq")
    return _safe_call(_exec)
