from database.database_manager import DatabaseManager
from datetime import datetime

class ManagementController:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def get_total_revenue(self) -> float:
        """Calculates total earnings from all time."""
        query = "SELECT SUM(fee_paid) FROM parking_history"
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            result = cursor.fetchone()[0]
            return round(result, 2) if result else 0.0

    def get_busy_hours_data(self) -> dict:
        """
        Combines arrivals from both active sessions and history 
        so the chart shows data the second a car arrives.
        """
        stats = {hour: 0 for hour in range(24)}
        
        # Querying both tables to get a complete picture of arrivals
        query = """
            SELECT arrival_hour, COUNT(*) FROM (
                SELECT arrival_hour FROM parking_history
                UNION ALL
                SELECT strftime('%H', arrival_time) as arrival_hour FROM active_sessions
            ) GROUP BY arrival_hour
        """
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()
            for hour, count in rows:
                if hour is not None:
                    stats[int(hour)] = count
        return stats

    def get_average_stay_duration(self) -> float:
        """Calculates average minutes a car stays in the lot."""
        query = """
            SELECT AVG((strftime('%s', departure_time) - strftime('%s', arrival_time)) / 60.0) 
            FROM parking_history
        """
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            result = cursor.fetchone()[0]
            return round(result, 1) if result else 0.0
    
    def get_recent_history(self, limit=10):
        """Fetches the most recent completed parking sessions."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            query = f"""
                SELECT car_id, arrival_time, departure_time, fee_paid 
                FROM parking_history 
                ORDER BY departure_time DESC 
                LIMIT {limit}
            """
            cursor.execute(query)
            return cursor.fetchall()  

    def get_active_cars_count(self):
        """Counts cars currently parked in the lot."""
        query = "SELECT COUNT(*) FROM active_sessions"
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            return cursor.fetchone()[0]

    # --- THE MISSING METHOD FOR YOUR NEW UI TAB ---
    def get_active_sessions(self):
        """Returns list of cars currently in the lot for the 'Live Occupancy' tab."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            # This allows the UI to show 'CAR1 | 08:30'
            cursor.execute("SELECT car_id, arrival_time FROM active_sessions ORDER BY arrival_time DESC")
            return cursor.fetchall()

    def get_predicted_arrivals_next_hour(self) -> int:
        """
        Simple prediction: average arrivals for the next hour based on history.
        Uses parking_history arrivals grouped by hour.
        """
        next_hour = (datetime.now().hour + 1) % 24
        query = """
            SELECT COUNT(*) FROM parking_history
            WHERE arrival_hour = ?
        """
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (next_hour,))
            count = cursor.fetchone()[0]
            # Use a gentle floor to avoid showing 0 when history is empty
            return int(count) if count else 0

    def save_metrics_snapshot(self):
        total_revenue = self.get_total_revenue()
        avg_stay = self.get_average_stay_duration()
        active_count = self.get_active_cars_count()
        snapshot_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.db.save_snapshot(snapshot_time, total_revenue, avg_stay, active_count)

    def get_last_snapshot(self):
        return self.db.get_last_snapshot()

    def reset_data(self):
        self.db.reset_parking_data()
