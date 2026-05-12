import random
from datetime import datetime, timedelta
from model.car import Car
from database.database_manager import DatabaseManager

class SimulationController:
    def __init__(self, parking_lot, db_manager: DatabaseManager):
        self.parking_lot = parking_lot
        self.db = db_manager # The link to our SQLite database
        self.current_time = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        self.is_running = False
        self.car_counter = 0
        self.hourly_rate = 5.0 # We can change this later if we want
        # Toggle random arrivals (disable to test MQTT-only input)
        self.enable_random_arrivals = False
        # Event spikes: (start_minute, end_minute, boost_probability)
        # Example: lunch rush + evening rush
        self.event_spikes = [
            (12 * 60, 13 * 60, 0.20),
            (17 * 60, 18 * 60, 0.25),
        ]

    def start_simulation(self):
        self.is_running = True
        print(f"Simulation Started. Rate: £{self.hourly_rate}/hr")

    def step(self):
        """Advances simulation and syncs with Database."""
        if not self.is_running:
            return

        self.current_time += timedelta(minutes=1)
        
        # 1. Process Departures & Record Fees
        self._handle_departures()

        # 2. Process New Arrivals & Record to DB
        self._handle_arrivals()

    def _handle_departures(self):
        for slot in self.parking_lot.get_occupied_slots():
            # Safety guard in case slot state got out of sync
            if slot.car is None:
                continue
            # Check if simulation time has reached or passed departure time
            if self.current_time >= slot.car.departure_time:
                # Capture car_id for the print statement before removing it
                leaving_car_id = slot.car.car_id 
                
                # 1. Update Database
                # FIX: We only unpack 'fee' because log_departure returns a single float
                fee = self.db.log_departure(slot.slot_id, self.current_time, self.hourly_rate)
                
                # Since we aren't tracking a real wallet in the DB yet, 
                # let's assume a starting balance of £1000 for the print output
                dummy_balance = 1000.0 - fee
                
                # 2. Console Feedback
                print(f"[{self.current_time.strftime('%H:%M')}] {leaving_car_id} left Slot {slot.slot_id}.")
                print(f"      > Fee: £{fee} | Estimated Remaining: £{dummy_balance}")
                print(f"DEBUG: Data written to history for {leaving_car_id}")
                
                # 3. Clear the Model
                slot.remove_car()

    def _handle_arrivals(self):
        if self.enable_random_arrivals and random.random() < self._arrival_probability(self.current_time):
            slot = self.parking_lot.find_free_slot()
            if slot:
                self.car_counter += 1
                duration = self._sample_duration_minutes()
                
                new_car = Car(f"CAR-{self.car_counter}", self.current_time, duration)
                slot.park_car(new_car)
                
                # Save arrival to active_sessions in the database
                self.db.log_arrival(slot.slot_id, new_car.car_id, self.current_time)
                
                print(f"[{self.current_time.strftime('%H:%M')}] {new_car.car_id} parked in Slot {slot.slot_id} (Stay: {duration}m)")
    def pause_simulation(self):
        self.is_running = False

    def resume_simulation(self):
        self.is_running = True

    def _arrival_probability(self, current_time: datetime) -> float:
        """Time-of-day demand curve + event spikes."""
        hour = current_time.hour
        minute_of_day = hour * 60 + current_time.minute

        # Base demand curve by hour (simple, explainable piecewise model)
        if 7 <= hour < 10:
            base = 0.45  # morning peak
        elif 10 <= hour < 12:
            base = 0.30
        elif 12 <= hour < 14:
            base = 0.40  # lunch activity
        elif 14 <= hour < 16:
            base = 0.25
        elif 16 <= hour < 18:
            base = 0.35  # after-work
        elif 18 <= hour < 22:
            base = 0.20
        else:
            base = 0.10  # late/early low demand

        # Apply event spikes (additive boosts)
        boost = 0.0
        for start_min, end_min, spike in self.event_spikes:
            if start_min <= minute_of_day < end_min:
                boost += spike

        # Clamp to a safe probability range
        return max(0.0, min(base + boost, 0.95))

    def _sample_duration_minutes(self) -> int:
        """
        Skewed duration distribution:
        - 60% short stays (30-60 min)
        - 30% medium stays (60-120 min)
        - 10% long stays (120-240 min)
        """
        r = random.random()
        if r < 0.60:
            return random.randint(30, 60)
        if r < 0.90:
            return random.randint(60, 120)
        return random.randint(120, 240)

    def get_current_arrival_probability(self) -> float:
        """Expose the current per-minute arrival probability for UI."""
        return self._arrival_probability(self.current_time)

    def fast_forward(self, minutes: int):
        """Advance the simulation by N minutes quickly."""
        if minutes <= 0:
            return
        was_running = self.is_running
        self.is_running = True
        for _ in range(minutes):
            self.step()
        self.is_running = was_running

    def reset_simulation(self):
        """Reset simulation time and clear all slots."""
        self.current_time = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        self.car_counter = 0
        for slot in self.parking_lot.slots:
            slot.remove_car()
