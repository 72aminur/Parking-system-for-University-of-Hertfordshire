import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class ManagementView(ctk.CTkFrame):
    def __init__(self, master, mgmt_ctrl, sim_ctrl, on_back, on_reset):
        super().__init__(master)
        self.mgmt_ctrl = mgmt_ctrl
        self.sim_ctrl = sim_ctrl
        self.on_back = on_back
        self.on_reset = on_reset

        self.grid_columnconfigure(0, weight=1)

        # 1. Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, pady=10, padx=20, sticky="ew")
        
        self.title_label = ctk.CTkLabel(header_frame, text="Management Dashboard", font=ctk.CTkFont(size=22, weight="bold"))
        self.title_label.pack(side="left", padx=10)

        self.time_label = ctk.CTkLabel(header_frame, text="Sim Time: --:--", font=ctk.CTkFont(size=12))
        self.time_label.pack(side="left", padx=10)
        
        self.refresh_btn = ctk.CTkButton(header_frame, text="🔄 Refresh", width=80, command=self.refresh_all)
        self.refresh_btn.pack(side="right", padx=5)
        
        self.snapshot_btn = ctk.CTkButton(header_frame, text="Save Snapshot", width=120, command=self.save_snapshot)
        self.snapshot_btn.pack(side="right", padx=5)

        self.export_btn = ctk.CTkButton(header_frame, text="Export CSV", width=100, command=self.export_history_csv)
        self.export_btn.pack(side="right", padx=5)

        self.reset_btn = ctk.CTkButton(header_frame, text="Reset Data", width=100, command=self.reset_data, fg_color="#ae3c3c")
        self.reset_btn.pack(side="right", padx=5)

        # 2. Stats Cards (Revenue, Avg Stay, and LIVE Occupancy)
        self.stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.stats_frame.grid(row=1, column=0, pady=5)
        
        # Revenue
        self.rev_card = self._create_stat_card("Total Revenue", "#2fa572")
        self.rev_val = ctk.CTkLabel(self.rev_card, text="£0.00", font=("Arial", 18, "bold"), text_color="#2fa572")
        self.rev_val.pack(pady=(20, 10))

        # Avg Stay
        self.stay_card = self._create_stat_card("Avg Stay", "white")
        self.stay_val = ctk.CTkLabel(self.stay_card, text="0 min", font=("Arial", 18, "bold"))
        self.stay_val.pack(pady=(20, 10))

        # NEW: Live Occupancy Counter
        self.active_card = self._create_stat_card("Cars in Lot Now", "#3a7ebf")
        self.active_val = ctk.CTkLabel(self.active_card, text="0", font=("Arial", 18, "bold"), text_color="#3a7ebf")
        self.active_val.pack(pady=(20, 10))
        
        # NEW: Predicted Arrivals (Next Hour)
        self.pred_card = self._create_stat_card("Predicted Arrivals (Next Hr)", "#f2a900")
        self.pred_val = ctk.CTkLabel(self.pred_card, text="0", font=("Arial", 18, "bold"), text_color="#f2a900")
        self.pred_val.pack(pady=(20, 10))

        # 3. Chart Section
        self.graph_frame = ctk.CTkFrame(self, fg_color="transparent", height=180)
        self.graph_frame.grid(row=2, column=0, pady=5, padx=20, sticky="nsew")
        
        # 4. Logs Section
        # We use a Tabview to separate "Live" from "History"
        self.tabs = ctk.CTkTabview(self, height=150)
        self.tabs.grid(row=3, column=0, padx=20, pady=5, sticky="ew")
        self.tabs.add("Live Occupancy")
        self.tabs.add("Transaction History")
        self.tabs.add("Snapshots")
        
        self.live_box = ctk.CTkTextbox(self.tabs.tab("Live Occupancy"), font=("Courier New", 12))
        self.live_box.pack(fill="both", expand=True)
        
        self.history_box = ctk.CTkTextbox(self.tabs.tab("Transaction History"), font=("Courier New", 12))
        self.history_box.pack(fill="both", expand=True)
        
        self.snap_box = ctk.CTkTextbox(self.tabs.tab("Snapshots"), font=("Courier New", 12))
        self.snap_box.pack(fill="both", expand=True)

        # 5. Back Button
        self.back_button = ctk.CTkButton(self, text="Back to Main Menu", command=self.on_back, fg_color="gray")
        self.back_button.grid(row=4, column=0, pady=10)

        self.refresh_all()
        self.auto_refresh()

    def _create_stat_card(self, title, color):
        card = ctk.CTkFrame(self.stats_frame, width=150, height=70, border_width=2)
        card.pack(side="left", padx=5)
        ctk.CTkLabel(card, text=title, font=("Arial", 10)).place(relx=0.5, rely=0.15, anchor="center")
        return card

    def auto_refresh(self):
        try:
            if not self.winfo_exists(): return
            self.refresh_all()
            self.after(5000, self.auto_refresh)
        except: pass

    def refresh_all(self):
        # Update Stats
        self.rev_val.configure(text=f"£{self.mgmt_ctrl.get_total_revenue()}")
        self.stay_val.configure(text=f"{self.mgmt_ctrl.get_average_stay_duration()} min")
        self.pred_val.configure(text=f"{self.mgmt_ctrl.get_predicted_arrivals_next_hour()}")
        if self.sim_ctrl:
            self.time_label.configure(text=f"Sim Time: {self.sim_ctrl.current_time.strftime('%H:%M')}")
        
        # 1. Update LIVE Tab (Cars currently parked)
        self.live_box.delete("0.0", "end")
        # Note: You'll need to add get_active_sessions() to your ManagementController
        active_cars = self.mgmt_ctrl.get_active_sessions() 
        self.active_val.configure(text=f"{len(active_cars)}")
        
        if not active_cars:
            self.live_box.insert("0.0", "Parking Lot is currently empty.")
        else:
            self.live_box.insert("end", f"{'CAR ID':<15} | {'ARRIVAL TIME':<20}\n" + "-"*40 + "\n")
            for car_id, arrival in active_cars:
                self.live_box.insert("end", f"{car_id:<15} | {arrival:<20}\n")

        # 2. Update HISTORY Tab (Cars that have left)
        self.history_box.delete("0.0", "end")
        history = self.mgmt_ctrl.get_recent_history(limit=5)
        if not history:
            self.history_box.insert("0.0", "No finished trips yet.")
        else:
            self.history_box.insert("end", f"{'CAR ID':<12} | {'FEE':<10} | {'DEPARTURE':<15}\n" + "-"*40 + "\n")
            for car_id, arr, dep, fee in history:
                self.history_box.insert("end", f"{car_id:<12} | £{fee:<8} | {dep.split(' ')[1]}\n")

        self.create_chart()
        self.refresh_snapshots()

    def create_chart(self):
        for widget in self.graph_frame.winfo_children(): widget.destroy()
        data = self.mgmt_ctrl.get_busy_hours_data()
        fig, ax = plt.subplots(figsize=(5, 1.8), dpi=100)
        fig.patch.set_facecolor('#2b2b2b')
        ax.set_facecolor('#2b2b2b')
        ax.bar(list(data.keys()), list(data.values()), color='#3a7ebf')
        ax.set_title("Arrival Patterns", color='white', fontsize=9)
        ax.tick_params(labelsize=7, colors='white')
        canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    def save_snapshot(self):
        self.mgmt_ctrl.save_metrics_snapshot()
        self.refresh_snapshots()

    def refresh_snapshots(self):
        self.snap_box.delete("0.0", "end")
        last = self.mgmt_ctrl.get_last_snapshot()
        if not last:
            self.snap_box.insert("0.0", "No snapshots saved yet.")
            return
        snap_time, revenue, avg_stay, active_count = last
        self.snap_box.insert(
            "0.0",
            f"LAST SNAPSHOT\n"
            f"Time: {snap_time}\n"
            f"Revenue: £{revenue}\n"
            f"Avg Stay: {avg_stay} min\n"
            f"Active Cars: {active_count}\n"
        )

    def export_history_csv(self):
        # Export to a simple CSV file in the project folder
        path = "parking_history_export.csv"
        with self.mgmt_ctrl.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT car_id, arrival_time, departure_time, fee_paid FROM parking_history ORDER BY departure_time DESC"
            )
            rows = cursor.fetchall()

        with open(path, "w", newline="") as f:
            f.write("car_id,arrival_time,departure_time,fee_paid\n")
            for car_id, arr, dep, fee in rows:
                f.write(f"{car_id},{arr},{dep},{fee}\n")

        self.history_box.insert("end", f"\nExported history to {path}\n")

    def reset_data(self):
        self.on_reset()
        self.refresh_all()
