import os
import logging
import re
import subprocess
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
from database import get_db_connection, get_db_cursor

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [SCANNER] - %(levelname)s - %(message)s')

# Constants
# Note: This path is specific to WSL
WINDOWS_ARP_CMD = ['/mnt/c/Windows/System32/cmd.exe', '/c', 'arp -a']
SCAN_INTERVAL = 15 * 60  # 15 minutes

def check_windows_arp_table(target_mac):
    """
    Executes Windows ARP command from WSL to find the IP associated with a MAC.
    """
    if not target_mac:
        return False, None, "No MAC Configured"
        
    target_clean = target_mac.replace(':', '-').lower()
    try:
        proc = subprocess.run(WINDOWS_ARP_CMD, capture_output=True, text=True, check=True)
        raw_output = proc.stdout.lower()
        
        # Regex to find IP before the MAC
        match = re.search(f"(\\d+\\.\\d+\\.\\d+\\.\\d+)\\s+{re.escape(target_clean)}", raw_output)
        
        if match:
            return True, match.group(1), raw_output
        return False, None, raw_output
    except Exception as e:
        return False, None, str(e)

def ping_ip_address(ip_address):
    """
    Pings an IP from within the Linux container to warm up the ARP cache.
    """
    if not ip_address: return
    try:
        subprocess.run(['ping', '-c', '1', '-W', '2', ip_address], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        logging.info(f"Ping sent to {ip_address}")
    except Exception as e:
        logging.error(f"Ping failed: {e}")

def perform_scan(conn):
    try:
        with get_db_cursor(conn) as cur:
            cur.execute("SELECT is_enabled, phone_mac_address FROM settings WHERE id = 1;")
            setting = cur.fetchone()
            
            if not setting or not setting['is_enabled']:
                return

            mac_found, ip_addr, debug_output = check_windows_arp_table(setting['phone_mac_address'])
            
            if mac_found:
                # Verify reachability
                ping_ip_address(ip_addr)
                logging.info(f"Phone found at {ip_addr}")
                
                # Reset alerts and update last seen
                cur.execute("""
                    UPDATE settings 
                    SET last_seen = %s, last_scan_result = NULL, alert_1_sent_at = NULL, alert_2_sent_at = NULL 
                    WHERE id = 1;
                """, (datetime.now(timezone.utc),))
            else:
                logging.warning("Phone not found in ARP table.")
                cur.execute("UPDATE settings SET last_scan_result = %s WHERE id = 1;", (debug_output,))
            
            conn.commit()
    except Exception as e:
        logging.error(f"Scan error: {e}")
        conn.rollback()

def check_auto_enable(conn):
    """Checks if the 'disabled_until' timer has expired."""
    try:
        with get_db_cursor(conn) as cur:
            cur.execute("SELECT disabled_until FROM settings WHERE id = 1 AND is_enabled = FALSE;")
            row = cur.fetchone()
            if row and row['disabled_until'] and datetime.now(timezone.utc) > row['disabled_until']:
                logging.info("Auto-enabling service.")
                cur.execute("UPDATE settings SET is_enabled = TRUE, disabled_until = NULL WHERE id = 1;")
                conn.commit()
    except Exception as e:
        conn.rollback()

if __name__ == '__main__':
    logging.info("--- Scanner Service Started ---")
    
    # Paths for triggers
    trigger_dir = os.path.join(os.path.dirname(__file__), '..', 'trigger')
    scan_trigger = os.path.join(trigger_dir, 'scan_now')
    ping_trigger = os.path.join(trigger_dir, 'ping_now')

    last_scan = 0

    while True:
        conn = get_db_connection()
        if conn:
            # 1. Check Auto Enable
            check_auto_enable(conn)
            
            # 2. Check Ping Trigger
            if os.path.exists(ping_trigger):
                with open(ping_trigger, 'r') as f:
                    ping_ip_address(f.read().strip())
                try: os.remove(ping_trigger)
                except: pass

            # 3. Check Scan Triggers (Manual or Timer)
            manual_trigger = os.path.exists(scan_trigger)
            if manual_trigger:
                try: os.remove(scan_trigger)
                except: pass
            
            if manual_trigger or (time.time() - last_scan > SCAN_INTERVAL):
                perform_scan(conn)
                last_scan = time.time()
                
            conn.close()
        
        time.sleep(2)