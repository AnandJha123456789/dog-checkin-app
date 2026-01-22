import os
import logging
import smtplib
import time
from datetime import datetime, timezone, timedelta
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# --- Configuration ---
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [ALERTER] - %(levelname)s - %(message)s')

# --- Database Connection ---
def get_db_connection():
    # This function is identical to the one in scanner.py
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST'),
            database=os.getenv('POSTGRES_DB'),
            user=os.getenv('POSTGRES_USER'),
            password=os.getenv('POSTGRES_PASSWORD'),
            port=os.getenv('DB_PORT')
        )
        return conn
    except psycopg2.OperationalError as e:
        logging.error(f"Could not connect to database: {e}")
        return None

# --- Email Sending Logic ---
def send_email(recipient_email, subject, body):
    """Sends an email using credentials from the .env file."""
    try:
        smtp_server = os.getenv('SMTP_SERVER')
        smtp_port = int(os.getenv('SMTP_PORT'))
        smtp_user = os.getenv('SMTP_USERNAME')
        smtp_pass = os.getenv('SMTP_PASSWORD')

        message = f"Subject: {subject}\n\n{body}"

        with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, recipient_email, message)
        logging.info(f"Successfully sent email to {recipient_email}")
        return True
    except Exception as e:
        logging.error(f"Failed to send email to {recipient_email}. Error: {e}")
        return False

# --- Main Alerting Logic ---
def check_for_alerts(conn):
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # Get the current settings
            cur.execute("SELECT * FROM settings WHERE id = 1;")
            settings = cur.fetchone()

            # Don't do anything if the service is disabled or we've never seen the phone
            if not (settings and settings['is_enabled'] and settings['last_seen']):
                return

            now_utc = datetime.now(timezone.utc)
            last_seen = settings['last_seen']

            # --- Check for 24-Hour Alert ---
            if not settings['alert_1_sent_at'] and (now_utc > last_seen + timedelta(hours=24)):
                logging.warning("24-hour threshold exceeded. Sending Alert 1.")
                subject = "Dog Check-in Alert: 24 Hours"
                body = "This is an automated alert. Your phone has not been detected on the home Wi-Fi in over 24 hours. Please respond to confirm you are okay."
                if send_email(os.getenv('MY_EMAIL'), subject, body):
                    cur.execute("UPDATE settings SET alert_1_sent_at = %s WHERE id = 1;", (now_utc,))
                    conn.commit()

            # --- Check for 36-Hour Alert ---
            if not settings['alert_2_sent_at'] and (now_utc > last_seen + timedelta(hours=36)):
                logging.warning("36-hour threshold exceeded. Sending Alert 2 to trusted contacts.")
                # Get trusted contacts from the database
                cur.execute("SELECT * FROM contacts;")
                contacts = cur.fetchall()
                
                email_sent_to_all = True
                for contact in contacts:
                    if contact['email']:
                        subject = "Dog Check-in Alert: Please Check In"
                        body = f"Hello {contact['name']},\n\nThis is an automated alert. The owner has not checked in at home in over 36 hours and is not responding to automated alerts. Please try to contact them.\n\nThank you."
                        if not send_email(contact['email'], subject, body):
                            email_sent_to_all = False
                
                if email_sent_to_all:
                    cur.execute("UPDATE settings SET alert_2_sent_at = %s WHERE id = 1;", (now_utc,))
                    conn.commit()

    except Exception as e:
        logging.error(f"An error occurred during alert check: {e}")
        conn.rollback()

# --- Main Execution Loop ---
if __name__ == '__main__':
    logging.info("--- Alerter Service Starting Up ---")
    while True:
        conn = get_db_connection()
        if conn:
            try:
                check_for_alerts(conn)
            finally:
                conn.close()
        else:
            logging.error("Alerter: Could not get DB connection.")
        
        # Check every 60 seconds
        time.sleep(60)