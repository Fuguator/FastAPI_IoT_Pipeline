-- Create sensor_data table
CREATE TABLE IF NOT EXISTS sensor_data (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    device_id VARCHAR(50) NOT NULL,
    temperature DOUBLE PRECISION,
    humidity DOUBLE PRECISION,
    pressure DOUBLE PRECISION,
    light DOUBLE PRECISION,
    motion BOOLEAN,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX idx_sensor_data_timestamp ON sensor_data(timestamp DESC);
CREATE INDEX idx_sensor_data_device_id ON sensor_data(device_id);
CREATE INDEX idx_sensor_data_device_timestamp ON sensor_data(device_id, timestamp DESC);

-- Create a view for latest readings
CREATE OR REPLACE VIEW latest_sensor_readings AS
SELECT DISTINCT ON (device_id)
    device_id,
    timestamp,
    temperature,
    humidity,
    pressure,
    light,
    motion
FROM sensor_data
ORDER BY device_id, timestamp DESC;

-- Create a function to clean old data (optional)
CREATE OR REPLACE FUNCTION clean_old_data(days_to_keep INTEGER)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM sensor_data
    WHERE timestamp < NOW() - INTERVAL '1 day' * days_to_keep;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Grant permissions
GRANT ALL PRIVILEGES ON TABLE sensor_data TO iot_user;
GRANT ALL PRIVILEGES ON SEQUENCE sensor_data_id_seq TO iot_user;
GRANT SELECT ON latest_sensor_readings TO iot_user;