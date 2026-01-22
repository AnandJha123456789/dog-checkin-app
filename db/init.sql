-- The 'settings' table will hold the core configuration of the application.
-- We will only ever have one row in this table.
CREATE TABLE settings (
    id INT PRIMARY KEY,
    phone_mac_address VARCHAR(17) NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    disabled_until TIMESTAMPTZ, -- The 'TZ' stands for Timezone, which is good practice
    last_seen TIMESTAMPTZ,
    alert_1_sent_at TIMESTAMPTZ, -- Tracks when the 24-hour alert was sent
    alert_2_sent_at TIMESTAMPTZ,  -- Tracks when the 36-hour alert was sent
    last_scan_result TEXT
);

-- Insert a single default row. We will always update this row, never create new ones.
-- We use '00:00:00:00:00:00' as a safe, invalid default MAC address.
INSERT INTO settings (id, phone_mac_address) VALUES (1, 'D2:01:E8:FF:EA:9F');

-- The 'contacts' table will store the list of trusted people to alert.
CREATE TABLE contacts (
    id SERIAL PRIMARY KEY, -- SERIAL automatically increments for each new contact
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100),
    phone_number VARCHAR(20)
);

-- Example contact insertion. Uncomment and modify as needed.
-- INSERT INTO contacts (name, email) VALUES ('Trusted Friend', 'friend@example.com');
INSERT INTO contacts (name, email) VALUES ('Family Member', 'anand02jha@gmail.com');