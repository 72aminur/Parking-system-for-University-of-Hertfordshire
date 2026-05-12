import sqlite3
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_name="parking_system.db"):
        self.db_name = db_name
        self._create_tables()
        self._ensure_default_admin()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def _create_tables(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # TABLE 1: Who is in the lot right now
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS active_sessions (
                    slot_id INTEGER PRIMARY KEY,
                    car_id TEXT,
                    arrival_time TEXT
                )
            """)
            # TABLE 2: The "History" file (Coming and Going data)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS parking_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    car_id TEXT,
                    arrival_time TEXT,
                    departure_time TEXT,
                    fee_paid REAL,
                    arrival_hour INTEGER
                )
            """)
            # TABLE 3: Basic users table (for simple login)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    role TEXT
                )
            """)
            # TABLE 4: Metrics snapshots for evaluation
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS metrics_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    snapshot_time TEXT,
                    total_revenue REAL,
                    avg_stay_minutes REAL,
                    active_count INTEGER
                )
            """)
            conn.commit()

    def _ensure_default_admin(self):
        """Create a default admin user if none exist."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            count = cursor.fetchone()[0]
            if count == 0:
                cursor.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    ("admin", "admin123", "admin")
                )
                conn.commit()

    def log_arrival(self, slot_id, car_id, arrival_time):
        """Records a car entering a slot."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO active_sessions (slot_id, car_id, arrival_time) VALUES (?, ?, ?)",
                (slot_id, car_id, arrival_time.strftime('%Y-%m-%d %H:%M:%S'))
            )
            conn.commit()

    def log_departure(self, slot_id, departure_time, hourly_rate):
        """Moves data from 'active' to 'history' and calculates the fee."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # 1. Get arrival data from active table
            cursor.execute("SELECT car_id, arrival_time FROM active_sessions WHERE slot_id = ?", (slot_id,))
            row = cursor.fetchone()
            
            if row:
                car_id, arrival_str = row
                arrival_time = datetime.strptime(arrival_str, '%Y-%m-%d %H:%M:%S')
                
                # 2. Calculate Fee
                duration = (departure_time - arrival_time).total_seconds() / 3600
                fee = round(max(duration, 0.5) * hourly_rate, 2)
                
                # 3. Save to HISTORY (This is your 'Coming/Going' data)
                cursor.execute("""
                    INSERT INTO parking_history (car_id, arrival_time, departure_time, fee_paid, arrival_hour)
                    VALUES (?, ?, ?, ?, ?)
                """, (car_id, arrival_str, departure_time.strftime('%Y-%m-%d %H:%M:%S'), fee, arrival_time.hour))
                
                # 4. Remove from active
                cursor.execute("DELETE FROM active_sessions WHERE slot_id = ?", (slot_id,))
                conn.commit()
                return fee
            return 0.0

    def validate_user(self, username: str, password: str):
        """Returns user row if credentials match, else None."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT username, role FROM users WHERE username = ? AND password = ?",
                (username, password)
            )
            return cursor.fetchone()

    def save_snapshot(self, snapshot_time, total_revenue, avg_stay_minutes, active_count):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO metrics_snapshots (snapshot_time, total_revenue, avg_stay_minutes, active_count)
                VALUES (?, ?, ?, ?)
                """,
                (snapshot_time, total_revenue, avg_stay_minutes, active_count)
            )
            conn.commit()

    def get_last_snapshot(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT snapshot_time, total_revenue, avg_stay_minutes, active_count
                FROM metrics_snapshots
                ORDER BY id DESC
                LIMIT 1
                """
            )
            return cursor.fetchone()

    def reset_parking_data(self):
        """Clears parking activity data but keeps users."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM active_sessions")
            cursor.execute("DELETE FROM parking_history")
            cursor.execute("DELETE FROM metrics_snapshots")
            conn.commit()
