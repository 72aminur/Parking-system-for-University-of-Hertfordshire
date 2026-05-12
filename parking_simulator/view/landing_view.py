import customtkinter as ctk

class LandingView(ctk.CTkFrame): # Inheriting from Frame instead of CTk
    def __init__(self, master, on_start_sim, on_open_mgmt):
        super().__init__(master)

        # Configure the grid to center everything
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0, 1, 2, 3), weight=1)
        
        # 1. Title Label
        self.label = ctk.CTkLabel(
            self, 
            text="Parking Management System", 
            font=ctk.CTkFont(size=26, weight="bold")
        )
        self.label.grid(row=0, column=0, padx=20, pady=(40, 20))

        # 2. Simulation Button
        self.sim_button = ctk.CTkButton(
            self, 
            text="Enter Simulation Mode", 
            command=on_start_sim,
            width=250, 
            height=50,
            font=ctk.CTkFont(size=15)
        )
        self.sim_button.grid(row=1, column=0, padx=20, pady=10)

        # 3. Management Button (Fixed Visibility)
        self.mgmt_button = ctk.CTkButton(
            self, 
            text="Open Management Dashboard", 
            command=on_open_mgmt,
            width=250, 
            height=50,
            font=ctk.CTkFont(size=15),
                 # Ensures text is visible on dark bg
                # Darker blue when hovering
        )
        
        self.mgmt_button.grid(row=2, column=0, padx=20, pady=10)

        # 4. Footer info
        self.footer = ctk.CTkLabel(
            self, 
            text="v1.2 | SQLite Backend Connected | £1000 User Wallets", 
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.footer.grid(row=3, column=0, pady=40)