#!/usr/bin/env python3
"""
ESP32 IoT Sensor Simulator with GUI
Emulates multiple ESP32 devices with a simple GUI interface
"""

import json
import time
import random
import threading
from datetime import datetime
import paho.mqtt.client as mqtt
import tkinter as tk
from tkinter import ttk, scrolledtext

class ESP32SimulatorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("ESP32 IoT Simulator")
        self.root.geometry("800x600")
        
        self.simulators = {}
        self.running = False
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configuration frame
        config_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        config_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(config_frame, text="MQTT Broker:").grid(row=0, column=0, sticky=tk.W)
        self.broker_entry = ttk.Entry(config_frame, width=30)
        self.broker_entry.insert(0, "localhost")
        self.broker_entry.grid(row=0, column=1, padx=5)
        
        ttk.Label(config_frame, text="Port:").grid(row=0, column=2, sticky=tk.W)
        self.port_entry = ttk.Entry(config_frame, width=10)
        self.port_entry.insert(0, "1883")
        self.port_entry.grid(row=0, column=3, padx=5)
        
        ttk.Label(config_frame, text="Interval (s):").grid(row=1, column=0, sticky=tk.W)
        self.interval_entry = ttk.Entry(config_frame, width=10)
        self.interval_entry.insert(0, "10")
        self.interval_entry.grid(row=1, column=1, padx=5, sticky=tk.W)
        
        # Devices frame
        devices_frame = ttk.LabelFrame(main_frame, text="Devices", padding="10")
        devices_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        ttk.Label(devices_frame, text="Device ID:").grid(row=0, column=0, sticky=tk.W)
        self.device_entry = ttk.Entry(devices_frame, width=20)
        self.device_entry.insert(0, "ESP32_001")
        self.device_entry.grid(row=0, column=1, padx=5)
        
        self.add_button = ttk.Button(devices_frame, text="Add Device", command=self.add_device)
        self.add_button.grid(row=0, column=2, padx=5)
        
        # Devices list
        self.devices_list = tk.Listbox(devices_frame, height=8)
        self.devices_list.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        self.remove_button = ttk.Button(devices_frame, text="Remove Device", command=self.remove_device)
        self.remove_button.grid(row=2, column=0, columnspan=3, pady=5)
        
        # Control frame
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        self.start_button = ttk.Button(control_frame, text="Start All", command=self.start_simulation)
        self.start_button.grid(row=0, column=0, padx=5)
        
        self.stop_button = ttk.Button(control_frame, text="Stop All", command=self.stop_simulation, state=tk.DISABLED)
        self.stop_button.grid(row=0, column=1, padx=5)
        
        # Log frame
        log_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="10")
        log_frame.grid(row=1, column=1, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, width=50, height=25, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
    def log_message(self, message):
        self.log_text.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
    def add_device(self):
        device_id = self.device_entry.get().strip()
        if device_id and device_id not in self.simulators:
            self.devices_list.insert(tk.END, device_id)
            self.log_message(f"Device {device_id} added")
            # Auto-increment device ID
            try:
                base, num = device_id.rsplit('_', 1)
                next_id = f"{base}_{int(num)+1:03d}"
                self.device_entry.delete(0, tk.END)
                self.device_entry.insert(0, next_id)
            except:
                pass
        else:
            self.log_message(f"Device {device_id} already exists or invalid")
            
    def remove_device(self):
        selection = self.devices_list.curselection()
        if selection:
            device_id = self.devices_list.get(selection[0])
            self.devices_list.delete(selection[0])
            if device_id in self.simulators:
                self.simulators[device_id].disconnect()
                del self.simulators[device_id]
            self.log_message(f"Device {device_id} removed")
            
    def start_simulation(self):
        if self.devices_list.size() == 0:
            self.log_message("No devices to start")
            return
            
        broker = self.broker_entry.get()
        port = int(self.port_entry.get())
        interval = int(self.interval_entry.get())
        
        self.running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.status_var.set("Running")
        
        for i in range(self.devices_list.size()):
            device_id = self.devices_list.get(i)
            simulator = ESP32Simulator(device_id, broker, port, self.log_message)
            simulator.connect()
            self.simulators[device_id] = simulator
            
            # Start simulation in separate thread
            thread = threading.Thread(target=simulator.run, args=(interval,), daemon=True)
            thread.start()
            
        self.log_message(f"Started {len(self.simulators)} device(s)")
        
    def stop_simulation(self):
        self.running = False
        for simulator in self.simulators.values():
            simulator.disconnect()
        self.simulators.clear()
        
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.status_var.set("Stopped")
        self.log_message("All devices stopped")

class ESP32Simulator:
    def __init__(self, device_id, broker_host, broker_port, log_callback):
        self.device_id = device_id
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.log_callback = log_callback
        self.client = None
        self.running = False
        self.topic = "sensor/data"
        
        # Sensor base values
        self.temp_base = 22.0
        self.humidity_base = 50.0
        self.pressure_base = 1013.25
        self.light_base = 500.0
        
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.log_callback(f"{self.device_id}: Connected to MQTT")
        else:
            self.log_callback(f"{self.device_id}: Connection failed (RC: {rc})")
    
    def generate_sensor_data(self):
        temperature = self.temp_base + random.uniform(-2.5, 2.5)
        humidity = self.humidity_base + random.uniform(-10, 10)
        pressure = self.pressure_base + random.uniform(-10, 10)
        
        hour = datetime.now().hour
        if 6 <= hour <= 18:
            light = random.uniform(400, 1000)
        else:
            light = random.uniform(0, 100)
        
        motion = random.random() < 0.1
        
        return {
            "device_id": self.device_id,
            "timestamp": int(time.time()),
            "temperature": round(temperature, 2),
            "humidity": round(humidity, 2),
            "pressure": round(pressure, 2),
            "light": round(light, 2),
            "motion": motion
        }
    
    def publish_data(self, data):
        try:
            payload = json.dumps(data)
            result = self.client.publish(self.topic, payload, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                self.log_callback(f"{self.device_id}: T={data['temperature']}°C H={data['humidity']}%")
        except Exception as e:
            self.log_callback(f"{self.device_id}: Error - {e}")
    
    def connect(self):
        try:
            self.client = mqtt.Client(client_id=f"esp32_{self.device_id}")
            self.client.on_connect = self.on_connect
            self.client.connect(self.broker_host, self.broker_port, 60)
            self.client.loop_start()
            time.sleep(1)
        except Exception as e:
            self.log_callback(f"{self.device_id}: Connection error - {e}")
    
    def disconnect(self):
        self.running = False
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
    
    def run(self, interval):
        self.running = True
        while self.running:
            data = self.generate_sensor_data()
            self.publish_data(data)
            time.sleep(interval)

def main():
    root = tk.Tk()
    app = ESP32SimulatorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()