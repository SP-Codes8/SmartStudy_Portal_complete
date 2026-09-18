"""
Background scheduler for sending email reminders 15 minutes before study sessions.
"""
import schedule
import time
import threading
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database import SessionLocal
from models import StudyTask, StudyPlan, Student, Parent, ReminderSent
from email_service import send_reminder_email
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_student_email(db: Session, student_register_no: str) -> str:
    """
    Get email address for a student.
    First tries student email, then falls back to parent email.
    """
    student = db.query(Student).filter(Student.register_no == student_register_no).first()
    if not student:
        return None
    
    # Try student email first
    if student.email:
        return student.email
    
    # Fall back to parent email
    parent = db.query(Parent).filter(Parent.parent_name == student.parent_name).first()
    if parent and parent.email:
        return parent.email
    
    return None

def check_and_send_reminders():
    """
    Check for upcoming study sessions and send reminders.
    Runs every minute to check for sessions starting in 15 minutes.
    """
    db: Session = SessionLocal()
    try:
        now = datetime.now()
        reminder_time = now + timedelta(minutes=15)
        
        # Format for comparison (YYYY-MM-DD HH:MM)
        reminder_date = reminder_time.strftime("%Y-%m-%d")
        reminder_time_str = reminder_time.strftime("%H:%M")
        
        # Check StudyTask sessions
        upcoming_tasks = db.query(StudyTask).filter(
            StudyTask.study_date == reminder_date,
            StudyTask.study_time == reminder_time_str,
            StudyTask.completed == 0  # Only for incomplete tasks
        ).all()
        
        for task in upcoming_tasks:
            # Check if reminder already sent
            session_datetime = f"{task.study_date} {task.study_time}:00"
            existing_reminder = db.query(ReminderSent).filter(
                ReminderSent.task_id == task.id,
                ReminderSent.task_type == "StudyTask",
                ReminderSent.session_datetime == session_datetime,
                ReminderSent.sent == True
            ).first()
            
            if existing_reminder:
                continue  # Already sent
            
            # Get student email
            student_email = get_student_email(db, task.student_register_no)
            if not student_email:
                logger.warning(f"No email found for student {task.student_register_no}")
                continue
            
            # Get student name
            student = db.query(Student).filter(Student.register_no == task.student_register_no).first()
            student_name = student.name if student else "Student"
            
            # Send reminder
            success = send_reminder_email(
                to_email=student_email,
                student_name=student_name,
                subject=task.subject,
                topic=task.topic,
                study_date=task.study_date,
                study_time=task.study_time,
                hours=task.hours
            )
            
            if success:
                # Record that reminder was sent
                reminder_record = ReminderSent(
                    task_id=task.id,
                    task_type="StudyTask",
                    student_register_no=task.student_register_no,
                    reminder_datetime=now.strftime("%Y-%m-%d %H:%M:%S"),
                    session_datetime=session_datetime,
                    sent=True
                )
                db.add(reminder_record)
                db.commit()
                logger.info(f"Reminder sent for StudyTask {task.id} to {student_email}")
        
        # Check StudyPlan sessions
        upcoming_plans = db.query(StudyPlan).filter(
            StudyPlan.study_date == reminder_date,
            StudyPlan.study_time == reminder_time_str
        ).all()
        
        for plan in upcoming_plans:
            # Check if reminder already sent
            session_datetime = f"{plan.study_date} {plan.study_time}:00"
            existing_reminder = db.query(ReminderSent).filter(
                ReminderSent.task_id == plan.id,
                ReminderSent.task_type == "StudyPlan",
                ReminderSent.session_datetime == session_datetime,
                ReminderSent.sent == True
            ).first()
            
            if existing_reminder:
                continue  # Already sent
            
            # Get student email
            student_email = get_student_email(db, plan.student_register_no)
            if not student_email:
                logger.warning(f"No email found for student {plan.student_register_no}")
                continue
            
            # Get student name
            student = db.query(Student).filter(Student.register_no == plan.student_register_no).first()
            student_name = student.name if student else "Student"
            
            # Send reminder
            success = send_reminder_email(
                to_email=student_email,
                student_name=student_name,
                subject=plan.subject,
                topic=plan.subject,  # Use subject as topic for StudyPlan
                study_date=plan.study_date,
                study_time=plan.study_time,
                hours=None
            )
            
            if success:
                # Record that reminder was sent
                reminder_record = ReminderSent(
                    task_id=plan.id,
                    task_type="StudyPlan",
                    student_register_no=plan.student_register_no,
                    reminder_datetime=now.strftime("%Y-%m-%d %H:%M:%S"),
                    session_datetime=session_datetime,
                    sent=True
                )
                db.add(reminder_record)
                db.commit()
                logger.info(f"Reminder sent for StudyPlan {plan.id} to {student_email}")
    
    except Exception as e:
        logger.error(f"Error in check_and_send_reminders: {str(e)}")
        db.rollback()
    finally:
        db.close()

def run_scheduler():
    """
    Run the scheduler in a background thread.
    Checks every minute for upcoming sessions.
    """
    # Schedule to run every minute
    schedule.every(1).minutes.do(check_and_send_reminders)
    
    logger.info("📧 Email reminder scheduler started. Checking for upcoming sessions every minute...")
    
    while True:
        schedule.run_pending()
        time.sleep(1)

def start_reminder_scheduler():
    """
    Start the reminder scheduler in a background thread.
    """
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    logger.info("✅ Reminder scheduler thread started")

