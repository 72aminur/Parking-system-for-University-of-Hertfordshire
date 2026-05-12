from model.car import Car

class ParkingSlot:
    def __init__(self, slot_id: int):
        """
        Initializes a permanent parking space with a unique ID.
        """
        self.slot_id = slot_id
        self.is_occupied = False
        self.car = None  # This will store a Car object or None if empty

    def park_car(self, car: Car) -> None:
        """
        Places a car into this slot and marks it as occupied.
        """
        self.car = car
        self.is_occupied = True

    def remove_car(self) -> None:
        """
        Clears the slot by removing the car and marking it as free.
        """
        self.car = None
        self.is_occupied = False

    def is_free(self) -> bool:
        """
        Checks if the slot is available.
        """
        return not self.is_occupied

    def __str__(self):
        status = f"Occupied by {self.car.car_id}" if self.is_occupied else "Free"
        return f"Slot {self.slot_id}: {status}"