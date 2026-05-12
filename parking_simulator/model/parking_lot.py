from model.parking_slot import ParkingSlot

class ParkingLot:
    def __init__(self, total_slots: int):
        """
        Initializes the entire lot by creating a list of Slot objects.
        """
        self.total_slots = total_slots
        # List comprehension to create all our slots at once
        self.slots = [ParkingSlot(i) for i in range(total_slots)]

    def find_free_slot(self) -> ParkingSlot:
        """
        Scans all slots and returns the first available one.
        Returns None if the lot is full.
        """
        for slot in self.slots:
            if slot.is_free():
                return slot
        return None

    def get_occupied_slots(self) -> list:
        """
        Returns a list of all slots that currently have a car.
        """
        return [slot for slot in self.slots if not slot.is_free()]

    def get_occupancy_status(self) -> dict:
        """
        Provides a summary of the lot's current state.
        """
        occupied_count = len(self.get_occupied_slots())
        return {
            "total": self.total_slots,
            "occupied": occupied_count,
            "free": self.total_slots - occupied_count
        }