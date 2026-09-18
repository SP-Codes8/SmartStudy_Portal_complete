"""
Email service for sending study session reminders.
"""
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# Email configuration from environment variables
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USERNAME)
FROM_NAME = os.getenv("FROM_NAME", "SmartStudy Reminder")

def send_reminder_email(
    to_email: str,
    student_name: str,
    subject: str,
    topic: str,
    study_date: str,
    study_time: str,
    hours: Optional[float] = None
) -> bool:
    """
    Send a reminder email 15 minutes before a study session.
    
    Args:
        to_email: Recipient email address
        student_name: Name of the student
        subject: Subject of study (e.g., "Mathematics")
        topic: Topic to study
        study_date: Date of study session (YYYY-MM-DD)
        study_time: Time of study session (HH:MM)
        hours: Optional number of hours for the session
    
    Returns:
        True if email sent successfully, False otherwise
    """
    if not SMTP_USERNAME or not SMTP_PASSWORD:
        print("Warning: SMTP credentials not configured. Email not sent.")
        return False
    
    if not to_email:
        print(f"Warning: No email address for student {student_name}. Email not sent.")
        return False
    
    try:
        # Create message
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"📚 Study Reminder: {subject} in 15 minutes!"
        msg["From"] = f"{FROM_NAME} <{FROM_EMAIL}>"
        msg["To"] = to_email
        
        # Format date and time nicely
        try:
            date_obj = datetime.strptime(study_date, "%Y-%m-%d")
            formatted_date = date_obj.strftime("%B %d, %Y")
        except:
            formatted_date = study_date
        
        # Format time nicely
        try:
            time_obj = datetime.strptime(study_time, "%H:%M")
            formatted_time = time_obj.strftime("%I:%M %p")
        except:
            formatted_time = study_time
        
        # Create email body
        hours_text = f" for {hours} hour{'s' if hours and hours != 1 else ''}" if hours else ""
        
        text_content = f"""
Hello {student_name},

This is a friendly reminder that you have a study session coming up in 15 minutes!

📖 Subject: {subject}
📝 Topic: {topic}
📅 Date: {formatted_date}
⏰ Time: {formatted_time}{hours_text}

Stay focused and have a productive study session!

Best regards,
SmartStudy Team
        """.strip()
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px 10px 0 0;
            text-align: center;
        }}
        .content {{
            background: #f9f9f9;
            padding: 30px;
            border-radius: 0 0 10px 10px;
        }}
        .reminder-box {{
            background: white;
            border-left: 4px solid #667eea;
            padding: 20px;
            margin: 20px 0;
            border-radius: 5px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .info-item {{
            margin: 15px 0;
            padding: 10px;
            background: #f0f0f0;
            border-radius: 5px;
        }}
        .info-label {{
            font-weight: bold;
            color: #667eea;
            display: inline-block;
            min-width: 80px;
        }}
        .footer {{
            text-align: center;
            margin-top: 30px;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📚 Study Session Reminder</h1>
        <p>Your session starts in 15 minutes!</p>
    </div>
    <div class="content">
        <p>Hello <strong>{student_name}</strong>,</p>
        <p>This is a friendly reminder that you have a study session coming up in <strong>15 minutes</strong>!</p>
        
        <div class="reminder-box">
            <div class="info-item">
                <span class="info-label">📖 Subject:</span> {subject}
            </div>
            <div class="info-item">
                <span class="info-label">📝 Topic:</span> {topic}
            </div>
            <div class="info-item">
                <span class="info-label">📅 Date:</span> {formatted_date}
            </div>
            <div class="info-item">
                <span class="info-label">⏰ Time:</span> {formatted_time}{hours_text}
            </div>
        </div>
        
        <p style="text-align: center; font-size: 18px; color: #667eea; margin-top: 30px;">
            <strong>Stay focused and have a productive study session! 💪</strong>
        </p>
    </div>
    <div class="footer">
        <p>This is an automated reminder from SmartStudy</p>
        <p>You'll receive notifications 15 minutes before each study session.</p>
    </div>
</body>
</html>
        """.strip()
        
        # Attach both plain text and HTML versions
        part1 = MIMEText(text_content, "plain")
        part2 = MIMEText(html_content, "html")
        
        msg.attach(part1)
        msg.attach(part2)
        
        # Send email
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
        
        print(f"✅ Reminder email sent successfully to {to_email} for {student_name}")
        return True
        
    except Exception as e:
        print(f"❌ Error sending reminder email to {to_email}: {str(e)}")
        return False

