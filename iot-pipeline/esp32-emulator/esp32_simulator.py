#!/usr/bin/env python3
"""
ESP32 IoT Sensor Simulator
Emulates an ESP32 device sending sensor data via MQTT
"""

import json
import time
import random
import signal
import sys
from datetime import datetime
import paho.mqtt.client as mqtt

class ESP32Simulator:
    def __init__(self, device_id, broker_host="localhost", broker_port=1883, topic="sensor/data"):
        self.device_id = device_id
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.topic = topic
        self.client = None
        self.running = False
        
        # Sensor base values for realistic simulation
        self.temp_base = 22.0
        self.humidity_base = 50.0
        self.pressure_base = 1013.25
        self.light_base = 500.0
        
    def on_connect(self, client, userdata, flags, rc):
        """Callback when connected to MQTT broker"""
        if rc == 0:
            print(f"[{self.device_id}] Connected to MQTT Broker at {self.broker_host}:{self.broker_port}")
        else:
            print(f"[{self.device_id}] Failed to connect, return code {rc}")
    
    def on_publish(self, client, userdata, mid):
        """Callback when message is published"""
        pass
    
    def on_disconnect(self, client, userdata, rc):
        """Callback when disconnected from MQTT broker"""
        print(f"[{self.device_id}] Disconnected from MQTT Broker")
    
    def generate_sensor_data(self):
        """Generate realistic sensor data"""
        # Temperature: 20-25°C with small variations
        temperature = self.temp_base + random.uniform(-2.5, 2.5)
        
        # Humidity: 40-60% with variations
        humidity = self.humidity_base + random.uniform(-10, 10)
        
        # Pressure: 1000-1020 hPa
        pressure = self.pressure_base + random.uniform(-10, 10)
        
        # Light: 0-1000 lux (simulate day/night cycles)
        hour = datetime.now().hour
        if 6 <= hour <= 18:  # Daytime
            light = random.uniform(400, 1000)
        else:  # Nighttime
            light = random.uniform(0, 100)
        
        # Motion: random boolean (10% chance of motion)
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
        """Publish data to MQTT broker"""
        try:
            payload = json.dumps(data)
            result = self.client.publish(self.topic, payload, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"[{self.device_id}] Published: T={data['temperature']}°C, "
                      f"H={data['humidity']}%, P={data['pressure']}hPa, "
                      f"L={data['light']}lux, M={data['motion']}")
            else:
                print(f"[{self.device_id}] Failed to publish data")
        except Exception as e:
            print(f"[{self.device_id}] Error publishing data: {e}")
    
    def connect(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=f"esp32_{self.device_id}")
            self.client.on_connect = self.on_connect
            self.client.on_publish = self.on_publish
            self.client.on_disconnect = self.on_disconnect
            
            print(f"[{self.device_id}] Connecting to MQTT Broker at {self.broker_host}:{self.broker_port}...")
            self.client.connect(self.broker_host, self.broker_port, 60)
            self.client.loop_start()
            
            # Wait for connection
            time.sleep(2)
            
        except Exception as e:
            print(f"[{self.device_id}] Error connecting to MQTT broker: {e}")
            sys.exit(1)
    
    def disconnect(self):
        """Disconnect from MQTT broker"""
        self.running = False
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            print(f"[{self.device_id}] Disconnected")
    
    def run(self, interval=10):
        """Run the simulator"""
        self.running = True
        print(f"[{self.device_id}] Starting simulator (publishing every {interval}s)")
        
        try:
            while self.running:
                data = self.generate_sensor_data()
                self.publish_data(data)
                time.sleep(interval)
        except KeyboardInterrupt:
            print(f"\n[{self.device_id}] Interrupted by user")
        finally:
            self.disconnect()

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\nShutting down...")
    sys.exit(0)

def main():
    # Register signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Configuration
    DEVICE_ID = "ESP32_001"
    BROKER_HOST = "localhost"
    BROKER_PORT = 1883
    TOPIC = "sensor/data"
    PUBLISH_INTERVAL = 10  # seconds
    
    # Allow command-line arguments
    if len(sys.argv) > 1:
        DEVICE_ID = sys.argv[1]
    if len(sys.argv) > 2:
        BROKER_HOST = sys.argv[2]
    
    # Create and run simulator
    simulator = ESP32Simulator(
        device_id=DEVICE_ID,
        broker_host=BROKER_HOST,
        broker_port=BROKER_PORT,
        topic=TOPIC
    )
    
    simulator.connect()
    simulator.run(interval=PUBLISH_INTERVAL)

if __name__ == "__main__":
    main()