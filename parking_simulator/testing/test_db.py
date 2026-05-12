from database.database_manager import DatabaseManager
from datetime import datetime, timedelta
import os
import sqlite3


def check(label, condition):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}")
    return condition


def run_database_flow_test():
    print("=== Database Flow Test (Arrivals -> Departures -> History) ===")

    # Use a dedicated test database file to avoid polluting the main DB
    test_db_path = os.path.join(os.path.dirname(__file__), "test_db_flow.db")
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

    db = DatabaseManager(db_name=test_db_path)

    # 1. Log arrival
    start = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    db.log_arrival(0, "CAR-TEST-DB", start)

    # Verify active_sessions
    with sqlite3.connect(test_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT slot_id, car_id, arrival_time FROM active_sessions WHERE slot_id = 0")
        row = cursor.fetchone()
    check("Arrival recorded in active_sessions", row is not None and row[1] == "CAR-TEST-DB")

    # 2. Log departure (2 hours later)
    end = start + timedelta(hours=2)
    hourly_rate = 5.0
    fee = db.log_departure(0, end, hourly_rate)
    expected_fee = round(2.0 * hourly_rate, 2)
    check("Fee calculated correctly", fee == expected_fee)

    # Verify active_sessions cleared and parking_history written
    with sqlite3.connect(test_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM active_sessions WHERE slot_id = 0")
        active_count = cursor.fetchone()[0]
        cursor.execute(
            """
            SELECT car_id, arrival_time, departure_time, fee_paid, arrival_hour
            FROM parking_history
            WHERE car_id = ?
            """,
            ("CAR-TEST-DB",)
        )
        history_row = cursor.fetchone()

    check("Active session removed after departure", active_count == 0)
    check("History row created", history_row is not None)
    check("History fee matches", history_row is not None and history_row[3] == expected_fee)
    check("Arrival hour captured", history_row is not None and history_row[4] == start.hour)

    print("=== Database Flow Test Complete ===")


if __name__ == "__main__":
    run_database_flow_test()
