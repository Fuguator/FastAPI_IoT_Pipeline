#!/usr/bin/env python3
"""
Telegraf execd output plugin for PostgreSQL
Reads metrics from stdin and writes to PostgreSQL
"""

import sys
import json
import psycopg2
from datetime import datetime

# Database connection parameters
DB_CONFIG = {
    "host": "postgres",
    "port": 5432,
    "database": "iot_data",
    "user": "iot_user",
    "password": "iot_password"
}

def connect_db():
    """Create database connection"""
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"Database connection error: {e}", file=sys.stderr)
        return None

def insert_metric(conn, metric):
    """Insert a single metric into the database"""
    try:
        # Extract data from metric
        timestamp = datetime.fromtimestamp(metric.get("timestamp", 0))
        tags = metric.get("tags", {})
        fields = metric.get("fields", {})
        
        device_id = tags.get("device_id")
        temperature = fields.get("temperature")
        humidity = fields.get("humidity")
        pressure = fields.get("pressure")
        light = fields.get("light")
        motion = fields.get("motion", False)
        
        # Insert into database
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO sensor_data (timestamp, device_id, temperature, humidity, pressure, light, motion)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (timestamp, device_id, temperature, humidity, pressure, light, motion))
        conn.commit()
        cur.close()
        return True
    except Exception as e:
        print(f"Insert error: {e}", file=sys.stderr)
        conn.rollback()
        return False

def main():
    """Main processing loop"""
    conn = connect_db()
    if not conn:
        sys.exit(1)
    
    try:
        # Read metrics from stdin (one JSON object per line)
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
                
            try:
                metric = json.loads(line)
                insert_metric(conn, metric)
            except json.JSONDecodeError as e:
                print(f"JSON decode error: {e}", file=sys.stderr)
                continue
    except KeyboardInterrupt:
        pass
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
