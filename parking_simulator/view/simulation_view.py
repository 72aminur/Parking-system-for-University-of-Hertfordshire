import customtkinter as ctk
import tkintermapview
import tkinter as tk


class SimulationView(ctk.CTkFrame):
    def __init__(self, master, sim_ctrl, user_ctrl, on_back):
        super().__init__(master)

        self.sim_ctrl = sim_ctrl
        self.user_ctrl = user_ctrl
        self.on_back = on_back

        self.slot_markers = []
        self.car_markers = []
        self._update_job = None
        self.sim_step_ms = 1000

        # 1. Header Info
        self.time_label = ctk.CTkLabel(self, text="Time: 08:00", font=("Arial", 22, "bold"))
        self.time_label.pack(pady=(10, 2))

        # Live status bar
        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.pack(pady=(0, 8))

        self.occupancy_label = ctk.CTkLabel(self.status_frame, text="Occupancy: 0/0", font=("Arial", 12))
        self.occupancy_label.pack(side="left", padx=8)

        self.demand_label = ctk.CTkLabel(self.status_frame, text="Demand: Low", font=("Arial", 12))
        self.demand_label.pack(side="left", padx=8)

        self.pred_label = ctk.CTkLabel(self.status_frame, text="Expected Next Hour: 0", font=("Arial", 12))
        self.pred_label.pack(side="left", padx=8)

        # 2. Map Widget
        self.map_widget = tkintermapview.TkinterMapView(self, corner_radius=15)
        self.map_widget.pack(padx=20, pady=10, fill="both", expand=True)
        self.map_mode = "road"

        # Set location + zoom
        self.map_widget.set_position(51.7544893327738, -0.24408394395921632)
        self.map_widget.set_zoom(20)

        # Google standard (roadmap) tiles with max_zoom
        self._apply_map_tiles()

        # Make mouse wheel zoom work by focusing map on hover
        self.map_widget.bind("<Enter>", lambda e: self.map_widget.focus_set())

        # Dot icons (keep references)
        dot_size = 20
        self.dot_green = tk.PhotoImage(width=dot_size, height=dot_size)
        self.dot_green.put("#2fa572", to=(0, 0, dot_size - 1, dot_size - 1))

        self.dot_red = tk.PhotoImage(width=dot_size, height=dot_size)
        self.dot_red.put("#ae3c3c", to=(0, 0, dot_size - 1, dot_size - 1))

        # Car icon + transparent icon (keep references)
        car_size = 40
        self.car_icon = tk.PhotoImage(width=car_size, height=car_size)
        # Simple pixel-art car: body + roof + wheels
        self.car_icon.put("#2b2b2b", to=(4, 12, 19, 16))   # body
        self.car_icon.put("#2b2b2b", to=(7, 9, 16, 12))    # roof
        self.car_icon.put("#111111", to=(6, 16, 9, 19))    # left wheel
        self.car_icon.put("#111111", to=(14, 16, 17, 19))  # right wheel

        self.transparent_icon = tk.PhotoImage(width=car_size, height=car_size)

        # 3. Create markers
        self._create_map_slots()

        # 4. Footer Controls
        self.controls_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.controls_frame.pack(pady=10)

        self.back_btn = ctk.CTkButton(
            self.controls_frame,
            text="Back to Menu",
            command=self.on_back,
            fg_color="#ae3c3c"
        )
        self.back_btn.pack(side="left", padx=10)

        # Map view toggle
        self.map_toggle_btn = ctk.CTkButton(
            self.controls_frame,
            text="Map: Road",
            command=self._toggle_map_view,
            fg_color="#2f6f9f"
        )
        self.map_toggle_btn.pack(side="left", padx=10)

        # Random arrivals toggle
        self.toggle_arrivals_btn = ctk.CTkButton(
            self.controls_frame,
            text="Random Arrivals: OFF",
            command=self._toggle_random_arrivals,
            fg_color="#4a4a4a"
        )
        self.toggle_arrivals_btn.pack(side="left", padx=10)

        # Fast-forward controls
        self.ff_30_btn = ctk.CTkButton(
            self.controls_frame,
            text="Fast Forward 30m",
            command=lambda: self._fast_forward(30),
            fg_color="#3a7ebf"
        )
        self.ff_30_btn.pack(side="left", padx=10)

        self.ff_120_btn = ctk.CTkButton(
            self.controls_frame,
            text="Fast Forward 2h",
            command=lambda: self._fast_forward(120),
            fg_color="#3a7ebf"
        )
        self.ff_120_btn.pack(side="left", padx=10)

        # Map legend
        self.legend_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.legend_frame.pack(pady=(0, 8))
        ctk.CTkLabel(self.legend_frame, text="Legend:", font=("Arial", 12, "bold")).pack(side="left", padx=6)
        ctk.CTkLabel(self.legend_frame, text="Green = Free", font=("Arial", 12), text_color="#2fa572").pack(side="left", padx=6)
        ctk.CTkLabel(self.legend_frame, text="Red = Occupied", font=("Arial", 12), text_color="#ae3c3c").pack(side="left", padx=6)

        # 5. Start update loop
        self.update_ui()

    def _create_map_slots(self):
        """Places markers exactly on your specific coordinates."""
        locations = [
            (51.75447086793127, -0.24416165517324415),
            (51.7543663956539, -0.24433513173289254),
            (51.75453306526577, -0.24431943250129795),
            (51.75483141691254, -0.24413575143562175),
            (51.754770677731, -0.24368361344231615),
            (51.75449564969371, -0.2436985277118224),
            (51.754203910398736, -0.24411418135029286),
            (51.75463011772574, -0.24391877837529502),
            (51.754726196565656, -0.2440510654538559),
            (51.7547661101859, -0.2434508372974176)
        ]

        for i, pos in enumerate(locations):
            marker = self.map_widget.set_marker(
                pos[0], pos[1],
                text="",
                icon=self.dot_green,
                command=lambda m, idx=i: self.on_marker_click(idx)
            )
            self.slot_markers.append(marker)

            car_marker = self.map_widget.set_marker(
                pos[0], pos[1],
                text="",
                icon=self.transparent_icon
            )
            self.car_markers.append(car_marker)

    def update_ui(self, advance_sim=True, schedule_next=True):
        """Syncs the map markers with the simulation."""
        try:
            if not self.winfo_exists():
                return
        except:
            return

        if advance_sim:
            self.sim_ctrl.step()

        # Update Clock
        self.time_label.configure(
            text=f"Simulation Time: {self.sim_ctrl.current_time.strftime('%H:%M')}"
        )
        # Update Status Bar
        occ = self.sim_ctrl.parking_lot.get_occupancy_status()
        self.occupancy_label.configure(text=f"Occupancy: {occ['occupied']}/{occ['total']}")

        prob = self.sim_ctrl.get_current_arrival_probability()
        if prob >= 0.40:
            demand = "High"
        elif prob >= 0.25:
            demand = "Medium"
        else:
            demand = "Low"
        self.demand_label.configure(text=f"Demand: {demand}")

        expected_next_hour = int(round(prob * 60))
        self.pred_label.configure(text=f"Expected Next Hour: {expected_next_hour}")

        # Update Markers
        for i, slot in enumerate(self.sim_ctrl.parking_lot.slots):
            if i >= len(self.slot_markers):
                break

            marker = self.slot_markers[i]
            car_marker = self.car_markers[i]

            if slot.is_free():
                marker.change_icon(self.dot_green)
                marker.text = f"Slot {i}" 
                car_marker.change_icon(self.transparent_icon)
            else:
                marker.change_icon(self.dot_red)
                marker.text = f"{slot.car.car_id}"
                car_marker.change_icon(self.car_icon)

            marker.draw()
            car_marker.draw()

        # --- THE MISSING PART ---
        # This tells the simulation to "tick" again in 1 second
        if schedule_next and self.sim_ctrl.is_running and self._update_job is None:
            self._update_job = self.after(self.sim_step_ms, self._scheduled_update)

    def on_marker_click(self, slot_id):
        """Handle clicking the marker on the map."""
        info = self.user_ctrl.get_slot_info(slot_id)

        if info["status"] == "Available":
            self.sim_ctrl.pause_simulation()

            id_dialog = ctk.CTkInputDialog(
                text=f"Enter Car ID:",
                title="Driver's Entry"
            )
            car_id = id_dialog.get_input()

            if car_id:
                dur_dialog = ctk.CTkInputDialog(
                    text="How many minutes?",
                    title="Duration"
                )
                duration_str = dur_dialog.get_input()

                try:
                    duration_mins = int(duration_str)
                    success, msg = self.user_ctrl.park_car_manually(
                        slot_id,
                        car_id,
                        duration_mins,
                        self.sim_ctrl.current_time
                    )
                    if success:
                        print(
                            f"[{self.sim_ctrl.current_time.strftime('%H:%M')}] "
                            f"{car_id} parked in Slot {slot_id} (Stay: {duration_mins}m)"
                        )
                except:
                    print("Error: Invalid duration entered.")

            self.sim_ctrl.resume_simulation()
            self.update_ui(advance_sim=False, schedule_next=False)
        else:
            print(f"Slot {slot_id} is occupied. Choose a green slot.")

    def _fast_forward(self, minutes: int):
        self.sim_ctrl.pause_simulation()
        self.sim_ctrl.fast_forward(minutes)
        self.sim_ctrl.resume_simulation()
        self.update_ui(advance_sim=False, schedule_next=False)

    def _scheduled_update(self):
        self._update_job = None
        self.update_ui(advance_sim=False)

    def _toggle_random_arrivals(self):
        self.sim_ctrl.enable_random_arrivals = not self.sim_ctrl.enable_random_arrivals
        state = "ON" if self.sim_ctrl.enable_random_arrivals else "OFF"
        self.toggle_arrivals_btn.configure(text=f"Random Arrivals: {state}")

    def _apply_map_tiles(self):
        if self.map_mode == "road":
            self.map_widget.set_tile_server(
                "https://mt0.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}&s=Ga",
                max_zoom=22
            )
        else:
            self.map_widget.set_tile_server(
                "https://mt0.google.com/vt/lyrs=s&hl=en&x={x}&y={y}&z={z}&s=Ga",
                max_zoom=22
            )

    def _toggle_map_view(self):
        self.map_mode = "sat" if self.map_mode == "road" else "road"
        self._apply_map_tiles()
        label = "Satellite" if self.map_mode == "sat" else "Road"
        self.map_toggle_btn.configure(text=f"Map: {label}")
