import os
import logging
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
from datetime import datetime
from zoneinfo import ZoneInfo
from database import get_db_connection, get_db_cursor

# --- Configuration ---
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [API] - %(levelname)s - %(message)s')

app = Flask(__name__)
CORS(app)

# --- Routes ---
@app.route('/api/health')
def health_check():
    return jsonify({"status": "healthy"}), 200

@app.route('/api/status')
def get_status():
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    try:
        with get_db_cursor(conn) as cur:
            cur.execute("SELECT * FROM settings WHERE id = 1;")
            settings = cur.fetchone()
            return jsonify(settings), 200
    except Exception as e:
        logging.error(f"API Error fetching status: {e}")
        return jsonify({"error": "Failed to fetch status"}), 500
    finally:
        conn.close()

@app.route('/api/settings/update', methods=['POST'])
def update_settings():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    try:
        with get_db_cursor(conn) as cur:
            if 'is_enabled' in data:
                # Reset disabled_until if manually toggled
                query = "UPDATE settings SET is_enabled = %s, disabled_until = NULL WHERE id = 1;"
                if data['is_enabled'] is False and 'disabled_until' in data:
                    # Logic handled in next block, just skip here or handle complex case
                    pass 
                else:
                    cur.execute(query, (data['is_enabled'],))

            if 'disabled_until' in data and data['disabled_until']:
                naive_dt = datetime.fromisoformat(data['disabled_until'])
                aware_et_dt = naive_dt.replace(tzinfo=ZoneInfo("America/New_York"))
                cur.execute(
                    "UPDATE settings SET is_enabled = FALSE, disabled_until = %s WHERE id = 1;",
                    (aware_et_dt,)
                )

            if 'phone_mac_address' in data:
                cur.execute("UPDATE settings SET phone_mac_address = %s WHERE id = 1;", (data['phone_mac_address'],))

            conn.commit()
            return jsonify({"success": True, "message": "Settings updated"}), 200
    except Exception as e:
        conn.rollback()
        logging.error(f"API Error updating settings: {e}")
        return jsonify({"error": "Failed to update settings"}), 500
    finally:
        conn.close()

@app.route('/api/scan/trigger', methods=['POST'])
def trigger_scan():
    try:
        trigger_path = '/app/trigger/scan_now'
        with open(trigger_path, 'w') as f:
            pass 
        logging.info("Manual scan triggered via API.")
        return jsonify({"success": True}), 200
    except Exception as e:
        logging.error(f"API Error triggering scan: {e}")
        return jsonify({"error": "Failed to trigger scan"}), 500

@app.route('/api/ping', methods=['POST'])
def ping_ip():
    data = request.get_json()
    ip = data.get('ip_address')
    if not ip:
        return jsonify({"error": "IP required"}), 400

    try:
        trigger_path = '/app/trigger/ping_now'
        with open(trigger_path, 'w') as f:
            f.write(ip)
        return jsonify({"success": True, "message": f"Ping queued for {ip}"}), 200
    except Exception as e:
        logging.error(f"API Error triggering ping: {e}")
        return jsonify({"error": "Failed to trigger ping"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)