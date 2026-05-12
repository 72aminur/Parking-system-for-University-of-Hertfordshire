import customtkinter as ctk
import tkinter as tk
import json
import threading
import queue
import random
import re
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
        self.mqtt_queue = queue.Queue()

        self.root = ctk.CTk()
        self.root.title("Parking Management System")
        self.root.geometry("700x600")
        
        self.current_frame = None
        self._start_mqtt_listener()
        self._process_mqtt_events()
        self._start_simulation_ticker()
        self.show_landing_page()

    def clear_screen(self):
        if self.current_frame is not None:
            self.current_frame.destroy()

    def show_landing_page(self):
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
            slot.remove_car()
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
        # Simple login check
        login_dialog = ctk.CTkInputDialog(text="Admin Username:", title="Login")
        username = login_dialog.get_input()
        if not username:
            return

        pass_dialog = ctk.CTkInputDialog(text="Admin Password:", title="Login")
        password = pass_dialog.get_input()
        if not password:
            return

        user = self.db.validate_user(username, password)
        if not user:
            print("Login failed: Invalid credentials.")
            return

        print("UI Action: Opening Management Dashboard...")
        self.clear_screen()
    
        self.current_frame = ManagementView(
            self.root, 
            self.mgmt_ctrl,
            self.sim_ctrl,
            on_back=self.show_landing_page,
            on_reset=self._reset_all_data
        )
        self.current_frame.pack(fill="both", expand=True)

    def run(self):
        self.root.mainloop()

    def _start_simulation_ticker(self):
        """Advance simulation time globally (even when not on the sim screen)."""
        if self.sim_ctrl.is_running:
            self.sim_ctrl.step()
        self.root.after(1000, self._start_simulation_ticker)

    def _reset_all_data(self):
        """Clears DB data and resets the in-memory simulation state."""
        self.sim_ctrl.pause_simulation()
        self.mgmt_ctrl.reset_data()
        self.sim_ctrl.reset_simulation()

    def _start_mqtt_listener(self):
        """
        Starts an MQTT listener in a background thread (public broker).
        Payload format example:
          Topic: parking/slot/0
          Payload: {"status":"occupied","car_id":"CAR-101","duration_mins":45}
        """
        try:
            import paho.mqtt.client as mqtt
        except Exception:
            print("MQTT disabled: install 'paho-mqtt' to enable IoT integration.")
            return

        broker = "test.mosquitto.org"
        topic = "parking/slot/+"

        def on_message(client, userdata, msg):
            raw_payload = (msg.payload.decode(errors="ignore") or "").strip()
            payload_obj = self._parse_mqtt_payload(raw_payload)

            slot_id = self._extract_slot_id(msg.topic, payload_obj)
            if slot_id is None:
                print(f"MQTT: Invalid slot id. Topic='{msg.topic}' Payload='{raw_payload}'")
                return

            status = self._normalize_mqtt_status(payload_obj)
            car_id = self._extract_mqtt_car_id(payload_obj)
            duration = self._extract_mqtt_duration(payload_obj)
            self.mqtt_queue.put({
                "slot_id": slot_id,
                "status": status,
                "car_id": car_id,
                "duration_mins": duration,
                "raw_payload": raw_payload,
                "topic": msg.topic
            })

        def mqtt_thread():
            client = mqtt.Client()
            client.on_message = on_message
            client.connect_timeout = 10
            while True:
                try:
                    client.connect(broker, 1883, 60)
                    client.subscribe(topic)
                    client.loop_forever()
                except Exception as e:
                    print(f"MQTT: Connection failed ({e}). Retrying in 5s...")
                    try:
                        client.disconnect()
                    except Exception:
                        pass
                    import time
                    time.sleep(5)

        t = threading.Thread(target=mqtt_thread, daemon=True)
        t.start()
        print(f"MQTT listener started on {broker} ({topic})")

    def _process_mqtt_events(self):
        """Process queued MQTT events on the Tk main thread."""
        while not self.mqtt_queue.empty():
            event = self.mqtt_queue.get()
            slot_id = event.get("slot_id")
            status = event.get("status")
            car_id = event.get("car_id") or f"IOT-{random.randint(100, 999)}"
            duration = event.get("duration_mins")
            raw_payload = event.get("raw_payload")
            topic = event.get("topic")

            # Basic bounds check
            if slot_id is None or slot_id < 0 or slot_id >= len(self.lot.slots):
                print(f"MQTT: Ignoring invalid slot_id {slot_id}")
                continue

            slot = self.lot.slots[slot_id]

            if status == "occupied":
                if slot.is_free():
                    # Use a very large duration so MQTT "free" controls departure time
                    self.user_ctrl.park_car_manually(
                        slot_id,
                        car_id,
                        99999,
                        self.sim_ctrl.current_time
                    )
                    print(f"[MQTT] {car_id} parked in Slot {slot_id}")
                else:
                    print(f"[MQTT] Slot {slot_id} already occupied.")
            elif status == "free":
                if not slot.is_free():
                    arrival_time = slot.car.arrival_time if slot.car else None
                    stay_mins = None
                    if arrival_time:
                        stay_mins = int((self.sim_ctrl.current_time - arrival_time).total_seconds() / 60)
                    fee = self.sim_ctrl.db.log_departure(
                        slot_id,
                        self.sim_ctrl.current_time,
                        self.sim_ctrl.hourly_rate
                    )
                    slot.remove_car()
                    if stay_mins is not None:
                        print(f"[MQTT] Slot {slot_id} freed. Stay: {stay_mins}m | Fee: £{fee}")
                    else:
                        print(f"[MQTT] Slot {slot_id} freed. Fee: £{fee}")
            else:
                print(
                    "MQTT: Unknown status. Expected occupied/free."
                    f" Topic='{topic}' Payload='{raw_payload}' ParsedStatus='{status}'"
                )

            # If simulation UI is open, refresh it
            if isinstance(self.current_frame, SimulationView):
                self.current_frame.update_ui(advance_sim=False, schedule_next=False)

        self.root.after(200, self._process_mqtt_events)

    def _parse_mqtt_payload(self, raw_payload: str):
        """
        Accept JSON payloads and simple scalar payloads.
        Examples accepted:
          {"status":"occupied","car_id":"CAR-1"}
          occupied
          1
          true
        """
        if not raw_payload:
            return {}
        try:
            return json.loads(raw_payload)
        except Exception:
            return {"status": raw_payload}

    def _extract_slot_id(self, topic: str, payload_obj):
        """Extract slot id from topic first, then from payload keys."""
        slot_id = None
        try:
            slot_id = int(topic.split("/")[-1])
        except Exception:
            m = re.search(r"(\d+)$", topic or "")
            if m:
                slot_id = int(m.group(1))

        if slot_id is not None:
            return slot_id

        if isinstance(payload_obj, dict):
            for key in ("slot_id", "slot", "id"):
                value = payload_obj.get(key)
                if value is None:
                    continue
                try:
                    return int(value)
                except Exception:
                    continue
        return None

    def _normalize_mqtt_status(self, payload_obj):
        """Normalize many payload styles into 'occupied' or 'free'."""
        value = None
        if isinstance(payload_obj, dict):
            for key in ("status", "state", "action", "value"):
                if key in payload_obj:
                    value = payload_obj.get(key)
                    break
        else:
            value = payload_obj

        if isinstance(value, bool):
            return "occupied" if value else "free"
        if isinstance(value, (int, float)):
            return "occupied" if int(value) == 1 else "free" if int(value) == 0 else None
        if isinstance(value, str):
            v = value.strip().lower()
            if v in {"occupied", "occupy", "park", "full", "on", "1", "true", "pressed"}:
                return "occupied"
            if v in {"free", "vacant", "empty", "off", "0", "false", "released"}:
                return "free"
        return None

    def _extract_mqtt_car_id(self, payload_obj):
        if isinstance(payload_obj, dict):
            for key in ("car_id", "carId", "plate", "license_plate"):
                value = payload_obj.get(key)
                if value:
                    return str(value)
        return None

    def _extract_mqtt_duration(self, payload_obj):
        if isinstance(payload_obj, dict):
            for key in ("duration_mins", "duration", "minutes", "stay_mins"):
                value = payload_obj.get(key)
                if value is None:
                    continue
                try:
                    return int(value)
                except Exception:
                    continue
        return None

if __name__ == "__main__":
    app = ParkingApp()
    app.run()
