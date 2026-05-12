import customtkinter as ctk
from database.database_manager import DatabaseManager
from model.parking_lot import ParkingLot
from controller.simulation_controller import SimulationController
from controller.management_controller import ManagementController
from controller.user_controller import UserController
from view.landing_view import LandingView
from view.simulation_view import SimulationView
from view.management_view import ManagementView

class ParkingApp:
    def __init__(self):
        self.db = DatabaseManager()
        self.lot = ParkingLot(total_slots=10)
        self.sim_ctrl = SimulationController(self.lot, self.db)
        self.mgmt_ctrl = ManagementController(self.db)
        self.user_ctrl = UserController(self.lot, self.db)

        self.root = ctk.CTk()
        self.root.title("Parking Management System")
        self.root.geometry("700x600")
        
        self.current_frame = None
        self.show_landing_page()

    def clear_screen(self):
        if self.current_frame is not None:
            self.current_frame.destroy()

    def show_landing_page(self):
        # Stop simulation logic before switching
        if hasattr(self, 'sim_ctrl'):
            self.sim_ctrl.pause_simulation()
            
        self.clear_screen()
        self.current_frame = LandingView(
            self.root, 
            on_start_sim=self.show_simulation_page,
            on_open_mgmt=self.handle_open_mgmt
        )
        self.current_frame.pack(fill="both", expand=True)

    def show_simulation_page(self):
        self.clear_screen()
        for slot in self.lot.slots:
            slot.car = None
        self.sim_ctrl.start_simulation()
        self.current_frame = SimulationView(
            self.root, 
            self.sim_ctrl, 
            self.user_ctrl,
            on_back=self.show_landing_page
        )
        self.current_frame.pack(fill="both", expand=True)

    # REMOVE THE DUPLICATE VERSION BELOW THIS
    def handle_open_mgmt(self):
        """Switches the frame to the Management Dashboard."""
        print("UI Action: Opening Management Dashboard...")
        self.clear_screen()
    
        self.current_frame = ManagementView(
            self.root, 
            self.mgmt_ctrl, 
            on_back=self.show_landing_page
        )
        self.current_frame.pack(fill="both", expand=True)

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = ParkingApp()
    app.run()