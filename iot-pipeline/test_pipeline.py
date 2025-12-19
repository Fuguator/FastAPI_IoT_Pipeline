#!/usr/bin/env python3
import subprocess
import time
import json
import sys
import paho.mqtt.client as mqtt
import psycopg2
from datetime import datetime

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

class PipelineTester:
    def __init__(self):
        self.mqtt_broker = "localhost"
        self.mqtt_port = 1883
        self.pg_config = {
            "host": "localhost",
            "port": 5433,
            "database": "iot_data",
            "user": "iot_user",
            "password": "iot_password"
        }
        self.results = []
        
    def print_header(self, text):
        print(f"\n{Colors.BLUE}{'='*60}{Colors.END}")
        print(f"{Colors.BLUE}{text:^60}{Colors.END}")
        print(f"{Colors.BLUE}{'='*60}{Colors.END}\n")
        
    def print_test(self, name, status, message=""):
        symbol = "✓" if status else "✗"
        color = Colors.GREEN if status else Colors.RED
        print(f"{color}{symbol}{Colors.END} {name}")
        if message:
            print(f"  {message}")
        self.results.append((name, status))
        
    def run_command(self, command):
        """Execute shell command"""
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return False, "", "Command timeout"
        except Exception as e:
            return False, "", str(e)
    
    def test_docker_containers(self):
        """Test 1: Check Docker containers"""
        self.print_header("Test 1: Docker Containers")
        
        success, stdout, _ = self.run_command("docker compose ps")
        if success:
            containers = ["mosquitto", "postgres", "telegraf", "grafana"]
            all_running = all(container in stdout for container in containers)
            self.print_test(
                "Docker containers status",
                all_running,
                "All containers are running" if all_running else "Some containers are not running"
            )
        else:
            self.print_test("Docker containers status", False, "Failed to check containers")
    
    def test_mqtt_broker(self):
        """Test 2: Check MQTT broker"""
        self.print_header("Test 2: MQTT Broker")
        
        try:
            received_message = []
            
            def on_message(client, userdata, msg):
                received_message.append(msg.payload.decode())
            
            def on_connect(client, userdata, flags, rc, properties=None):
                if rc == 0:
                    client.subscribe("test/connection")
            
            # Создаем клиента для получения
            subscriber = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="test_subscriber")
            subscriber.on_connect = on_connect
            subscriber.on_message = on_message
            subscriber.connect(self.mqtt_broker, self.mqtt_port, 60)
            subscriber.loop_start()
            
            time.sleep(1)
            
            # Создаем клиента для отправки
            publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="test_publisher")
            publisher.connect(self.mqtt_broker, self.mqtt_port, 60)
            test_message = json.dumps({"test": "connection", "timestamp": int(time.time())})
            publisher.publish("test/connection", test_message)
            
            time.sleep(2)
            
            subscriber.loop_stop()
            subscriber.disconnect()
            publisher.disconnect()
            
            success = len(received_message) > 0
            self.print_test(
                "MQTT publish/subscribe",
                success,
                "Messages can be published and received" if success else "Failed to publish/receive messages"
            )
            
        except Exception as e:
            self.print_test("MQTT broker connection", False, f"Error: {str(e)}")
    
    def test_postgresql(self):
        """Test 3: Check PostgreSQL"""
        self.print_header("Test 3: PostgreSQL Database")
        
        try:
            conn = psycopg2.connect(**self.pg_config)
            cur = conn.cursor()
            
            # Check connection
            self.print_test("PostgreSQL connection", True, "Connected successfully")
            
            # Check table
            cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'sensor_data')")
            table_exists = cur.fetchone()[0]
            self.print_test(
                "sensor_data table exists",
                table_exists,
                "Table is created" if table_exists else "Table not found"
            )
            
            # Check number of records
            cur.execute("SELECT COUNT(*) FROM sensor_data")
            count = cur.fetchone()[0]
            self.print_test(
                "Data in database",
                count > 0,
                f"{count} records found" if count > 0 else "No data yet"
            )
            
            # Check last records
            if count > 0:
                cur.execute("SELECT device_id, timestamp, temperature, humidity FROM sensor_data ORDER BY timestamp DESC LIMIT 5")
                rows = cur.fetchall()
                print(f"\n  {Colors.YELLOW}Last 5 records:{Colors.END}")
                for row in rows:
                    print(f"    Device: {row[0]}, Time: {row[1]}, Temp: {row[2]}°C, Humidity: {row[3]}%")
            
            cur.close()
            conn.close()
            
        except Exception as e:
            self.print_test("PostgreSQL connection", False, f"Error: {str(e)}")
    
    def test_telegraf(self):
        """Test 4: Check Telegraf"""
        self.print_header("Test 4: Telegraf Service")
        
        success, stdout, stderr = self.run_command("docker compose logs --tail=20 telegraf")
        
        if success:
            has_errors = "error" in stdout.lower() or "error" in stderr.lower()
            self.print_test(
                "Telegraf logs",
                not has_errors,
                "No errors in logs" if not has_errors else "Errors found in logs"
            )
        else:
            self.print_test("Telegraf logs", False, "Failed to fetch logs")
    
    def test_data_flow(self):
        """Test 5: Check data flow (MQTT -> Telegraf -> PostgreSQL)"""
        self.print_header("Test 5: End-to-End Data Flow")
        
        try:
            # Connect to PostgreSQL
            conn = psycopg2.connect(**self.pg_config)
            cur = conn.cursor()
            
            # Get current number of records
            cur.execute("SELECT COUNT(*) FROM sensor_data")
            initial_count = cur.fetchone()[0]
            
            # Отправляем тестовое сообщение через MQTT
            test_data = {
                "device_id": "TEST_DEVICE",
                "timestamp": int(time.time()),
                "temperature": 25.5,
                "humidity": 60.0,
                "pressure": 1013.0,
                "light": 750.0,
                "motion": False
            }
            
            publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="test_data_flow")
            publisher.connect(self.mqtt_broker, self.mqtt_port, 60)
            publisher.publish("sensor/data", json.dumps(test_data))
            publisher.disconnect()
            
            print(f"  {Colors.YELLOW}Sent test message, waiting for processing...{Colors.END}")
            
            # Wait for processing (Telegraf usually processes every 10 seconds)
            time.sleep(15)
            
            # Check new records
            cur.execute("SELECT COUNT(*) FROM sensor_data")
            final_count = cur.fetchone()[0]
            
            data_received = final_count > initial_count
            self.print_test(
                "Data flow (MQTT → Telegraf → PostgreSQL)",
                data_received,
                f"Data received: {final_count - initial_count} new record(s)" if data_received 
                else "No new data received (check Telegraf configuration)"
            )
            
            cur.close()
            conn.close()
            
        except Exception as e:
            self.print_test("Data flow test", False, f"Error: {str(e)}")
    
    def test_grafana(self):
        """Test 6: Check Grafana"""
        self.print_header("Test 6: Grafana Service")
        
        try:
            import urllib.request
            
            # Check Grafana availability
            req = urllib.request.Request("http://localhost:3000")
            with urllib.request.urlopen(req, timeout=5) as response:
                success = response.status == 200
                self.print_test(
                    "Grafana web interface",
                    success,
                    "Accessible at http://localhost:3000" if success else "Not accessible"
                )
        except Exception as e:
            self.print_test("Grafana web interface", False, f"Error: {str(e)}")
    
    def print_summary(self):
        """Print final statistics"""
        self.print_header("Test Summary")
        
        total = len(self.results)
        passed = sum(1 for _, status in self.results if status)
        failed = total - passed
        
        print(f"Total tests: {total}")
        print(f"{Colors.GREEN}Passed: {passed}{Colors.END}")
        print(f"{Colors.RED}Failed: {failed}{Colors.END}")
        
        if failed == 0:
            print(f"\n{Colors.GREEN}All tests passed! ✓{Colors.END}")
        else:
            print(f"\n{Colors.YELLOW}Some tests failed. Check the logs above.{Colors.END}")
        
        print()
    
    def run_all_tests(self):
        """Run all tests"""
        print(f"\n{Colors.BLUE}IoT Pipeline Automated Testing{Colors.END}")
        print(f"{Colors.BLUE}Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.END}")
        
        self.test_docker_containers()
        self.test_mqtt_broker()
        self.test_postgresql()
        self.test_telegraf()
        self.test_data_flow()
        self.test_grafana()
        
        self.print_summary()

def main():
    tester = PipelineTester()
    
    try:
        tester.run_all_tests()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Testing interrupted by user{Colors.END}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}Fatal error: {str(e)}{Colors.END}")
        sys.exit(1)

if __name__ == "__main__":
    main()