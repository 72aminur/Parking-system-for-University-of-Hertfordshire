from database.database_manager import DatabaseManager
from model.parking_lot import ParkingLot
from model.car import Car
from datetime import datetime

class UserController:
    def __init__(self, parking_lot: ParkingLot, db_manager: DatabaseManager):
        self.parking_lot = parking_lot
        self.db = db_manager

    def park_car_manually(self, slot_id, car_id, duration_mins, current_sim_time):
        """Now uses the simulation clock instead of the real clock."""
        slot = self.parking_lot.slots[slot_id]
        if slot.is_free():
            # IMPORTANT: Use current_sim_time, NOT datetime.now()
            new_car = Car(car_id, current_sim_time, duration_mins)
            slot.park_car(new_car)
            
            self.db.log_arrival(slot_id, car_id, current_sim_time)
            return True, f"Car {car_id} parked until {new_car.departure_time.strftime('%H:%M')}"
        return False, "Slot occupied!"

    def release_car_manually(self, slot_id: int):
        """Forces a car to leave and calculates the bill immediately."""
        slot = self.parking_lot.slots[slot_id]
        if not slot.is_free():
            departure_time = datetime.now()
            # Calculate fee and update DB
            fee, balance = self.db.log_departure(slot_id, departure_time)
            
            car_id = slot.car.car_id
            slot.remove_car()
            return True, f"Car {car_id} released. Fee: £{fee}. Remaining Balance: £{balance}"
        return False, "Slot is already empty!"

    def get_slot_info(self, slot_id: int):
        """Fetches details of what is happening in a specific slot."""
        slot = self.parking_lot.slots[slot_id]
        if slot.is_free():
            return {"status": "Available"}
        else:
            return {
                "status": "Occupied",
                "car_id": slot.car.car_id,
                "arrival": slot.car.arrival_time.strftime('%H:%M'),
                "departure": slot.car.departure_time.strftime('%H:%M')
            }