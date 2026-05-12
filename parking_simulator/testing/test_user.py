import os
import sys
import sqlite3
from datetime import datetime, timedelta

# Ensure project root is on sys.path when running from /testing
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from model.parking_lot import ParkingLot
from database.database_manager import DatabaseManager
from controller.user_controller import UserController


def check(label, condition):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}")
    return condition


class TestDbAdapter:
    """
    Adapter to match UserController's expected DB interface
    without modifying production code.
    """
    def __init__(self, db, hourly_rate=5.0, starting_balance=1000.0):
        self.db = db
        self.hourly_rate = hourly_rate
        self.balance = starting_balance

    def log_arrival(self, slot_id, car_id, arrival_time):
        return self.db.log_arrival(slot_id, car_id, arrival_time)

    def log_departure(self, slot_id, departure_time):
        fee = self.db.log_departure(slot_id, departure_time, self.hourly_rate)
        self.balance = round(self.balance - fee, 2)
        return fee, self.balance


def run_user_flow_test():
    print("=== User Flow Test (Manual Park -> Info -> Release) ===")

    # Use a dedicated test database file to avoid polluting the main DB
    test_db_path = os.path.join(os.path.dirname(__file__), "test_user_flow.db")
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

    base_db = DatabaseManager(db_name=test_db_path)
    db = TestDbAdapter(base_db, hourly_rate=5.0, starting_balance=1000.0)

    lot = ParkingLot(total_slots=3)
    user_ctrl = UserController(lot, db)

    # 1. Manual parking
    sim_time = datetime.now().replace(second=0, microsecond=0) - timedelta(hours=1)
    duration_mins = 90
    success, msg = user_ctrl.park_car_manually(1, "USER-OWNED-01", duration_mins, sim_time)
    print(f"Park Result: {success} | Message: {msg}")
    check("Car parked successfully", success is True)

    # 2. Slot info should show occupied
    info = user_ctrl.get_slot_info(1)
    print(f"Slot 1 Info: {info}")
    check("Slot reports occupied", info.get("status") == "Occupied")
    check("Correct car_id in slot info", info.get("car_id") == "USER-OWNED-01")

    # 3. Attempt to park again in the same slot (should fail)
    success2, msg2 = user_ctrl.park_car_manually(1, "USER-OWNED-02", duration_mins, sim_time)
    print(f"Second Park Result: {success2} | Message: {msg2}")
    check("Second parking attempt blocked", success2 is False)

    # 4. Manual release (uses adapter to calculate fee and balance)
    success3, msg3 = user_ctrl.release_car_manually(1)
    print(f"Release Result: {success3} | Message: {msg3}")
    check("Car released successfully", success3 is True)

    # 5. Slot info should show available
    info_after = user_ctrl.get_slot_info(1)
    print(f"Slot 1 After Release: {info_after}")
    check("Slot reports available", info_after.get("status") == "Available")

    # 6. Verify history written
    with sqlite3.connect(test_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM parking_history WHERE car_id = ?", ("USER-OWNED-01",))
        history_count = cursor.fetchone()[0]
    check("History record created", history_count == 1)

    print("=== User Flow Test Complete ===")


if __name__ == "__main__":
    run_user_flow_test()
