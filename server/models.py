from sqlalchemy import Column, String, Integer, LargeBinary, ForeignKey, Text, Float, Boolean
from database import Base


class Student(Base):
    __tablename__ = "Students"

    register_no = Column(String(50), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    parent_name = Column(String(100), nullable=False)
    student_class = Column(String(50), nullable=False)
    password = Column(String(255), nullable=False)
    email = Column(String(150), nullable=True)


class Parent(Base):
    __tablename__ = "Parents"

    parent_name = Column(String(100), primary_key=True, index=True)
    phone_number = Column(String(20), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password = Column(String(255), nullable=False)


class Summary(Base):
    __tablename__ = "Summary"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False)
    # Use LONGBLOB for MySQL to support large images (up to 4GB)
    from sqlalchemy.dialects.mysql import LONGBLOB
    image_data = Column(LONGBLOB, nullable=False)
    image_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)


class StudyPlan(Base):
    __tablename__ = "StudyPlan"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False)
    subject = Column(String(100), nullable=False)
    priority = Column(Integer, nullable=False)
    study_date = Column(String(20), nullable=False)   # YYYY-MM-DD
    study_time = Column(String(20), nullable=False)   # HH:MM
    created_at = Column(String(30), nullable=False)


class StudyTask(Base):
    __tablename__ = "StudyTask"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False)
    subject = Column(String(100), nullable=False)
    topic = Column(String(150), nullable=False)
    hours = Column(Float, nullable=False)
    study_date = Column(String(20), nullable=False)
    study_time = Column(String(20), nullable=False)
    completed = Column(Integer, default=0, nullable=False)
    created_at = Column(String(30), nullable=False)


class GeneratedStudyPlan(Base):
    __tablename__ = "GeneratedStudyPlan"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False)
    subject = Column(String(100), nullable=False)
    goal = Column(Text, nullable=False)
    available_time = Column(String(50), nullable=False)
    background_knowledge = Column(Text, nullable=False)
    plan_data = Column(Text, nullable=False)
    created_at = Column(String(30), nullable=False)
    original_plan_id = Column(Integer, nullable=True)


class ReminderSent(Base):
    __tablename__ = "ReminderSent"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    task_id = Column(Integer, nullable=False)
    task_type = Column(String(50), nullable=False)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False)
    reminder_datetime = Column(String(30), nullable=False)
    session_datetime = Column(String(30), nullable=False)
    sent = Column(Boolean, default=True, nullable=False)


class StudyStreak(Base):
    __tablename__ = "StudyStreak"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False, unique=True)
    current_streak = Column(Integer, default=0, nullable=False)
    longest_streak = Column(Integer, default=0, nullable=False)
    last_study_date = Column(String(20), nullable=True)
    total_study_days = Column(Integer, default=0, nullable=False)
    updated_at = Column(String(30), nullable=False)


class QuizAttempt(Base):
    __tablename__ = "QuizAttempt"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False)
    summary_id = Column(Integer, ForeignKey("Summary.id"), nullable=True)
    correct_answers = Column(Integer, nullable=False)
    total_questions = Column(Integer, nullable=False)
    score = Column(Integer, nullable=False)  # percentage 0–100
    created_at = Column(String(30), nullable=False)


class AIStudyPlan(Base):
    __tablename__ = "AIStudyPlan"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_register_no = Column(String(50), ForeignKey("Students.register_no"), nullable=False)
    subject = Column(String(100), nullable=False)
    topic = Column(String(150), nullable=False)
    priority = Column(String(50), nullable=False)
    hours = Column(Float, nullable=False)
    from sqlalchemy.dialects.mysql import LONGTEXT
    plan_content = Column(LONGTEXT, nullable=False)
    created_at = Column(String(30), nullable=False)
