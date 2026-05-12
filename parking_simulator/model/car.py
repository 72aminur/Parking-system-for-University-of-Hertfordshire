from datetime import datetime, timedelta

class Car:
    def __init__(self, car_id: str, arrival_time: datetime, parking_duration_minutes: int):
        """
        Initializes a car using real clock time.
        """
        self.car_id = car_id
        self.arrival_time = arrival_time
        self.duration_minutes = parking_duration_minutes
        
        # Calculate departure using a timedelta
        self.departure_time = arrival_time + timedelta(minutes=parking_duration_minutes)

    def get_remaining_time_string(self, current_time: datetime) -> str:
        """
        Returns a formatted string like '01h 15m' or 'Time Expired'.
        """
        diff = self.departure_time - current_time
        total_seconds = diff.total_seconds()

        if total_seconds <= 0:
            return "00h 00m"

        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        return f"{hours:02d}h {minutes:02d}m"

    def __str__(self):
        return f"Car {self.car_id} (Departs at {self.departure_time.strftime('%H:%M:%S')})"