# 📊 IoT Sensor Dashboard for Grafana

## Quick Start

1. **Open Grafana in browser:**
   ```
   http://localhost:3000
   ```

2. **Login with credentials:**
   - **Username:** `admin`
   - **Password:** `admin` (will ask to change on first login)

3. **Find dashboard:**
   - Click on "☰" (menu) icon on the left
   - Select "Dashboards"
   - Find **"IoT Sensor Dashboard"**
   - Or use direct link: `http://localhost:3000/d/iot-sensors`

## What's Included in Dashboard

### 📈 Main Charts (Real-time)

1. **🌡️ Temperature**
   - Line chart with history
   - Displays data from all devices
   - Legend with calculations: average, last, max, min
   - Units: °C

2. **💧 Humidity**
   - Line chart of humidity changes
   - Percentage display (0-100%)
   - Color threshold indication

3. **🌪️ Atmospheric Pressure**
   - Pressure change chart
   - Units: hPa (hectopascals)
   - Shows weather trends

4. **💡 Light Level**
   - Light level chart
   - Units: lux
   - Useful for day/night time analysis

5. **🚶 Motion Sensor**
   - Bar chart with motion events
   - Red = motion detected
   - Green = no motion

### 🎯 Current Metrics (Gauge)

Four gauge panels show current values:
- **Temperature** with color thresholds (blue < 15°C, green 15-25°C, yellow 25-30°C, red > 30°C)
- **Humidity** with optimal ranges (40-70% = green)
- **Pressure** with weather change indication
- **Light Level** from darkness to bright light

### 📊 Statistics

1. **Device Statistics**
   - Number of records from each device
   - Bar gauge with gradient
   - Shows activity of each sensor

2. **Average Values**
   - Table with average metrics for each device
   - Temperature color indication
   - Rounded to 1 decimal place

## ⚙️ Dashboard Settings

### Time Range
- **Default:** last hour
- **Change:** use selector in top right corner
- **Options:** 5 minutes, 15 minutes, 1 hour, 6 hours, 12 hours, 24 hours, 7 days

### Auto-refresh
- **Default:** every 5 seconds
- **Available intervals:** 5s, 10s, 30s, 1m, 5m, 15m, 30m, 1h
- **Change:** use dropdown in top right corner

### Data Filtering
- All panels support Grafana time filter
- Can zoom in on chart by selecting area with mouse
- Click "Zoom out" to return

## 🎨 Color Thresholds

### Temperature
- 🔵 Blue: < 15°C (cold)
- 🟢 Green: 15-25°C (comfortable)
- 🟡 Yellow: 25-30°C (warm)
- 🔴 Red: > 30°C (hot)

### Humidity
- 🔴 Red: < 30% or > 80% (uncomfortable)
- 🟡 Yellow: 30-40% or 70-80% (acceptable)
- 🟢 Green: 40-70% (optimal)

### Pressure
- 🔵 Blue: < 980 hPa (low, possible rain)
- 🟢 Green: 980-1030 hPa (normal)
- 🟡 Yellow: > 1030 hPa (high, clear weather)

### Light Level
- 🌑 Dark blue: < 200 lux (dark)
- 🔵 Blue: 200-500 lux (dim light)
- 🟢 Green: 500-800 lux (comfortable lighting)
- 🟡 Yellow: 800-1000 lux (bright light)
- 🟠 Orange: > 1000 lux (very bright)

## 📝 Useful SQL Queries

If you want to create your own panels, use these queries as a base:

### Temperature by time
```sql
SELECT
  timestamp AS time,
  device_id as metric,
  temperature as value
FROM sensor_data
WHERE $__timeFilter(timestamp)
ORDER BY time
```

### Average values per hour
```sql
SELECT
  date_trunc('hour', timestamp) AS time,
  device_id,
  AVG(temperature) as avg_temp,
  AVG(humidity) as avg_humidity
FROM sensor_data
WHERE $__timeFilter(timestamp)
GROUP BY time, device_id
ORDER BY time
```

### Motion events
```sql
SELECT
  timestamp AS time,
  device_id as metric,
  CASE WHEN motion = true THEN 1 ELSE 0 END as value
FROM sensor_data
WHERE $__timeFilter(timestamp)
ORDER BY time
```

### Latest readings
```sql
SELECT 
  device_id,
  temperature,
  humidity,
  pressure,
  light
FROM sensor_data
WHERE timestamp = (
  SELECT MAX(timestamp) 
  FROM sensor_data 
  WHERE $__timeFilter(timestamp)
)
```

## 🔧 Customization

### Adding new panels
1. Click "Add panel" in top menu
2. Select visualization type
3. Write SQL query to PostgreSQL
4. Configure display and colors
5. Save dashboard

### Modifying existing panels
1. Hover over panel
2. Click on title → "Edit"
3. Change query or settings
4. Click "Apply" to save

### Export/Import Dashboard
```bash
# Export (already saved in file)
cat grafana/dashboards/iot-sensors-dashboard.json

# Import via UI:
# Dashboards → New → Import → Upload JSON file
```

## 🚀 Usage Tips

1. **Real-time monitoring:**
   - Leave dashboard open on second monitor
   - Auto-refresh will show changes every 5 seconds

2. **Trend analysis:**
   - Increase time range to 24 hours or 7 days
   - Use legend to analyze min/max values

3. **Device comparison:**
   - Each chart shows all devices in different colors
   - Use legend to enable/disable devices

4. **Finding anomalies:**
   - Red zones on gauge indicate critical values
   - Motion chart shows activity in the room

5. **Performance optimization:**
   - For large amounts of data, reduce auto-refresh rate
   - Use aggregation (hourly averages) for large periods

## 📱 Mobile Access

Dashboard is adapted for mobile devices:
1. Open `http://<your-ip>:3000` on phone
2. Login with same credentials
3. Panels will automatically adjust to screen size

## 🔍 Troubleshooting

**No data on charts:**
```bash
# Check if data exists in PostgreSQL
docker exec iot-pipeline-postgres-1 psql -U iot_user -d iot_data -c "SELECT COUNT(*) FROM sensor_data;"

# Run emulator to generate data
cd esp32-emulator
source venv/bin/activate
python esp32_simulator.py
```

**Dashboard not loading:**
```bash
# Restart Grafana
docker compose restart grafana

# Check logs
docker compose logs grafana
```

**Incorrect PostgreSQL connection:**
```bash
# Check that datasource is configured correctly
# Configuration → Data sources → PostgreSQL
# Host: postgres:5432
# Database: iot_data
# User: iot_user
```

## 📚 Additional Information

- [Grafana Documentation](https://grafana.com/docs/)
- [PostgreSQL Data Source](https://grafana.com/docs/grafana/latest/datasources/postgres/)
- [Panel Visualization Options](https://grafana.com/docs/grafana/latest/panels-visualizations/)

---

**Happy monitoring! 📊✨**
