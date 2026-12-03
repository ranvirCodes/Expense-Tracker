import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

def test_email():
    try:
        smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os.getenv('SMTP_PORT', 587))
        sender_email = os.getenv('EMAIL_SENDER')
        sender_password = os.getenv('EMAIL_PASSWORD')
        test_email = "@gmail.com"  # Send to yourself

        # Create email
        msg = MIMEText("Test email from Expense Tracker! Your email setup is working! 🎉")
        msg['Subject'] = "Test Email - Expense Tracker"
        msg['From'] = sender_email
        msg['To'] = test_email

        # Send
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()

        print("✅ Email sent successfully!")
        return True

    except Exception as e:
        print(f"Failed: {e}")
        return False

if __name__ == "__main__":
    test_email()