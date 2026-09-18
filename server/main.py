from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from database import get_db, engine
from models import Base, Student,Parent,Summary,GeneratedStudyPlan, StudyTask, ReminderSent, StudyStreak, QuizAttempt, AIStudyPlan
from schemas import StudentCreate,StudentUpdate
from auth import get_current_user
from typing import List
from auth import hash_password,verify_password
from schemas import ParentCreate
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from google import genai
import time
import os
import base64
import json
import re
import random
import platform
import shutil
from PIL import Image
import io
from dotenv import load_dotenv
import pytesseract
from database import SessionLocal
from fastapi.responses import JSONResponse
from datetime import datetime, timedelta
from models import StudyPlan



from fastapi import FastAPI
from database import engine
from models import Base

app = FastAPI(title="SmartStudy")

# 🔥 CREATE ALL TABLES HERE
Base.metadata.create_all(bind=engine)
# =================================================
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from collections import Counter
from transformers import pipeline


try:
    
    summarizer_pipeline = pipeline("summarization", model="facebook/bart-large-cnn")
except Exception as e:
    print(f"Warning: Could not initialize BART summarizer: {e}")
    summarizer_pipeline = None



try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

# Shared stopwords set for quiz/summarization helpers
STOP_WORDS = set(stopwords.words("english"))

# Load spaCy model (will download if not present)
try:
    # Only import spacy if needed for quiz, or remove if not used elsewhere
    import spacy
    nlp = spacy.load("en_core_web_sm")
except OSError:
    # If model not found, we'll use NLTK-only approach
    nlp = None
    print("Warning: spaCy model 'en_core_web_sm' not found. Using NLTK-only approaches where possible.")
except ImportError:
    nlp = None

from schemas import (
    StudyPlanCreate, 
    StudyPlanResponse, 
    StudyPlanGenerationRequest, 
    StudyPlanGenerationResponse,
    GeneratedStudyPlan as GeneratedStudyPlanSchema,
    StudyPlanCritiqueRequest,
    StudyPlanCritiqueResponse,
    ImprovedStudyPlanRequest,
    ImprovedStudyPlanResponse,
    BackgroundKnowledgeExplanationRequest,
    BackgroundKnowledgeExplanationResponse,
    VideoValidationRequest,
    VideoValidationResponse,
    AlternativeVideoSelectionRequest,
    AlternativeVideoSelectionResponse,
    SelectedAlternativeVideo,
    PartialPlanUpdateRequest,
    PartialPlanUpdateResponse,
    StudyTaskCreate,
    StudyTaskResponse,
    AnalyticsResponse,
    PerformanceMetrics,
    SubjectPerformance,
    WeeklyProgress,
    QuizAttemptAnalytics,
    StreakResponse,
    QuizFromSummaryRequest,
    QuizFromSummaryResponse,
    QuizQuestion,
    QuizAttemptCreate,
    QuizAttemptResponse,
    AIStudyPlanCreate,
    AIStudyPlanResponse,
    QuizFromTopicRequest,
    QuizFromTopicResponse,
)
# Load environment variables from .env file
load_dotenv()


"======================================================"
# app = FastAPI(title="SmartStudy")
"======================================================"
origins = [
    "http://localhost:3000",  # React dev server
    "http://127.0.0.1:3000",  # Sometimes browsers use this
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # You can specify ["http://localhost:3000"] for security
    allow_credentials=True,
    allow_methods=["*"],  # Allows POST, GET, PUT, DELETE, OPTIONS
    allow_headers=["*"],  # Allows all headers like Content-Type, Authorization
)
"=================================================================="
# Create database tables
#Base.metadata.create_all(bind=engine)
"=============================================================="
# -------------------------------
# EMAIL REMINDER SCHEDULER
# -------------------------------
from reminder_scheduler import start_reminder_scheduler

@app.on_event("startup")
async def startup_event():
    """Start the email reminder scheduler on application startup."""
    start_reminder_scheduler()

# -------------------------------
# STUDENT APIs
# -------------------------------



# -------------------------------
# Register Student
# -------------------------------
@app.post("/students/register")
def register_student(student: StudentCreate, db: Session = Depends(get_db)):
    existing = db.query(Student).filter(Student.register_no == student.register_no).first()
    if existing:
        raise HTTPException(status_code=400, detail="Student already exists with this registration number.")

    # ✅ Hash the password before storing
    hashed_pwd = hash_password(student.password)

    new_student = Student(
        name=student.name,
        parent_name=student.parent_name,
        register_no=student.register_no,
        student_class=student.student_class,
        password=hashed_pwd,
        email=student.email  # Optional email for reminders
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return {"message": "Student registered successfully"}
@app.post("/students/login")
def student_login(data: dict, db: Session = Depends(get_db)):
    reg_no = data.get("register_no")
    password = data.get("password")

    student = db.query(Student).filter(Student.register_no == reg_no).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if not verify_password(password, student.password):
        raise HTTPException(status_code=401, detail="Invalid password")

    return {
        "message": "Login successful",
        "student": {
            "register_no": student.register_no,
            "name": student.name,
            "class": student.student_class,
            "parent_name": student.parent_name
        }
    }
# -------------------------------
# Get All Students
# -------------------------------
@app.get("/students", response_model=List[dict])
def get_all_students(db: Session = Depends(get_db), current_user: str = Depends(get_current_user)):
    """Fetch all students (admin/parent access)"""
    students = db.query(Student).all()
    return [
        {
            "register_no": s.register_no,
            "name": s.name,
            "class": s.student_class,
            "parent_name": s.parent_name
        }
        for s in students
    ]

# -------------------------------
# Get Student by Register Number
# -------------------------------
@app.get("/students/{register_no}", response_model=dict)
def get_student(register_no: str, db: Session = Depends(get_db), current_user: str = Depends(get_current_user)):
    """Fetch student by registration number"""
    student = db.query(Student).filter(Student.register_no == register_no).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return {
        "register_no": student.register_no,
        "name": student.name,
        "class": student.student_class,
        "parent_name": student.parent_name
    }

# -------------------------------
# Update Student by Register Number
# -------------------------------
@app.put("/students/{register_no}", response_model=dict)
def update_student(register_no: str, student_data: StudentUpdate, db: Session = Depends(get_db), current_user: str = Depends(get_current_user)):
    """Update student details"""
    student = db.query(Student).filter(Student.register_no == register_no).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    for key, value in student_data.dict(exclude_unset=True).items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)
    return {"message": "Student updated successfully"}

# -------------------------------
# Delete Student by Register Number
# -------------------------------
@app.delete("/students/{register_no}", response_model=dict)
def delete_student(register_no: str, db: Session = Depends(get_db), current_user: str = Depends(get_current_user)):
    """Delete student by registration number"""
    student = db.query(Student).filter(Student.register_no == register_no).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    db.delete(student)
    db.commit()
    return {"message": "Student deleted successfully"}
@app.post("/parents/register")
def register_parent(parent: ParentCreate, db: Session = Depends(get_db)):
    existing = db.query(Parent).filter(Parent.email == parent.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Parent already exists with this email.")

    hashed_pwd = hash_password(parent.password)

    new_parent = Parent(
        parent_name=parent.parent_name,
        phone_number=parent.phone_number,
        email=parent.email,
        password=hashed_pwd
    )

    db.add(new_parent)
    db.commit()
    db.refresh(new_parent)

    return {"message": "Parent registered successfully"}


@app.post("/parents/login")
def parent_login(data: dict, db: Session = Depends(get_db)):
    email = data.get("email")
    password = data.get("password")

    parent = db.query(Parent).filter(Parent.email == email).first()
    if not parent:
        raise HTTPException(status_code=404, detail="Parent not found")

    if not verify_password(password, parent.password):
        raise HTTPException(status_code=401, detail="Invalid password")

    return {
        "message": "Login successful",
        "parent": {
            "parent_name": parent.parent_name,
            "phone_number": parent.phone_number,
            "email": parent.email
        }
    }

# -------------------------------
# PARENT DASHBOARD APIs
# -------------------------------
@app.get("/parents/{parent_name}/children")
def get_parent_children(parent_name: str, db: Session = Depends(get_db)):
    """
    Get all children (students) for a parent.
    """
    students = db.query(Student).filter(Student.parent_name == parent_name).all()
    
    return {
        "success": True,
        "children": [
            {
                "register_no": s.register_no,
                "name": s.name,
                "student_class": s.student_class,
                "email": s.email
            }
            for s in students
        ]
    }

@app.get("/parents/{parent_name}/children/{register_no}/tasks")
def get_child_tasks(parent_name: str, register_no: str, db: Session = Depends(get_db)):
    """
    Get all tasks for a specific child.
    """
    # Verify parent-child relationship
    student = db.query(Student).filter(
        Student.register_no == register_no,
        Student.parent_name == parent_name
    ).first()
    
    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found or access denied."
        )
    
    tasks = db.query(StudyTask).filter(
        StudyTask.student_register_no == register_no
    ).order_by(StudyTask.study_date.desc(), StudyTask.study_time.desc()).all()
    
    return {
        "success": True,
        "student": {
            "register_no": student.register_no,
            "name": student.name,
            "student_class": student.student_class
        },
        "tasks": [
            {
                "id": t.id,
                "subject": t.subject,
                "topic": t.topic,
                "hours": t.hours,
                "study_date": t.study_date,
                "study_time": t.study_time,
                "completed": t.completed,
                "created_at": t.created_at
            }
            for t in tasks
        ]
    }

@app.get("/parents/{parent_name}/children/{register_no}/analytics")
def get_child_analytics(parent_name: str, register_no: str, db: Session = Depends(get_db)):
    """
    Get analytics for a specific child.
    """
    # Verify parent-child relationship
    student = db.query(Student).filter(
        Student.register_no == register_no,
        Student.parent_name == parent_name
    ).first()
    
    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found or access denied."
        )
    
    # Reuse the analytics endpoint logic
    try:
        # Get all tasks
        all_tasks = db.query(StudyTask).filter(
            StudyTask.student_register_no == register_no
        ).all()

        # Calculate performance metrics
        total_tasks = len(all_tasks)
        completed_tasks = len([t for t in all_tasks if t.completed == 1])
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        total_hours = sum([float(t.hours or 0) for t in all_tasks if t.completed == 1])
        
        # Get study dates
        study_dates = set()
        for task in all_tasks:
            if task.completed == 1:
                study_dates.add(task.study_date)
        
        total_study_days = len(study_dates)
        
        # Calculate average hours per day (last 30 days)
        thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        recent_tasks = [t for t in all_tasks if t.study_date >= thirty_days_ago and t.completed == 1]
        recent_hours = sum([float(t.hours or 0) for t in recent_tasks])
        average_hours_per_day = recent_hours / 30 if recent_hours > 0 else 0

        # Get streak
        streak_record = db.query(StudyStreak).filter(
            StudyStreak.student_register_no == register_no
        ).first()
        
        current_streak = streak_record.current_streak if streak_record else 0
        longest_streak = streak_record.longest_streak if streak_record else 0

        # Subject performance (tasks only)
        subject_map = {}
        for task in all_tasks:
            subject = task.subject or "Unknown"
            if subject not in subject_map:
                subject_map[subject] = {"total": 0, "completed": 0, "hours": 0.0}
            
            subject_map[subject]["total"] += 1
            if task.completed == 1:
                subject_map[subject]["completed"] += 1
                subject_map[subject]["hours"] += float(task.hours or 0)

        subject_performance = []
        for subject, data in subject_map.items():
            completion_rate_subj = (data["completed"] / data["total"] * 100) if data["total"] > 0 else 0
            subject_performance.append({
                "subject": subject,
                "total_tasks": data["total"],
                "completed_tasks": data["completed"],
                "completion_rate": round(completion_rate_subj, 2),
                "hours_studied": round(data["hours"], 2)
            })

        # Weekly progress (last 8 weeks) - tasks only
        weekly_progress = []
        for i in range(8):
            week_end = (datetime.now() - timedelta(days=i*7)).strftime("%Y-%m-%d")
            week_start = (datetime.now() - timedelta(days=(i+1)*7)).strftime("%Y-%m-%d")
            
            week_tasks = [t for t in all_tasks if week_start <= t.study_date <= week_end and t.completed == 1]
            week_hours = sum([float(t.hours or 0) for t in week_tasks])
            
            weekly_progress.append({
                "week_start": week_start,
                "week_end": week_end,
                "tasks_completed": len(week_tasks),
                "hours_studied": round(week_hours, 2)
            })

        weekly_progress.reverse()  # Oldest to newest

        # Total quiz attempts
        total_quiz_attempts = db.query(QuizAttempt).filter(QuizAttempt.student_register_no == register_no).count()

        # Quiz analytics
        quiz_attempts_qs = (
            db.query(QuizAttempt)
            .filter(QuizAttempt.student_register_no == register_no)
            .order_by(QuizAttempt.created_at.desc())
            .limit(10)
            .all()
        )

        quiz_attempts_view = [
            {
                "id": qa.id,
                "score": qa.correct_answers,
                "total_questions": qa.total_questions,
                "completed_at": qa.created_at,
                "percentage": qa.score,
            }
            for qa in quiz_attempts_qs
        ]

        recent_quiz_scores = [qa.score for qa in quiz_attempts_qs[:5]]

        return {
            "success": True,
            "student": {
                "register_no": student.register_no,
                "name": student.name,
                "student_class": student.student_class
            },
            "performance": {
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "completion_rate": round(completion_rate, 2),
                "total_hours_studied": round(total_hours, 2),
                "average_hours_per_day": round(average_hours_per_day, 2),
                "current_streak": current_streak,
                "longest_streak": longest_streak,
                "total_study_days": total_study_days,
                "total_quiz_attempts": total_quiz_attempts
            },
            "subject_performance": subject_performance,
            "weekly_progress": weekly_progress,
            "quiz_attempts": quiz_attempts_view,
            "recent_quiz_scores": recent_quiz_scores,
            "total_quiz_attempts": total_quiz_attempts,
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching analytics: {str(e)}"
        )

@app.get("/parents/{parent_name}/children/{register_no}/study-plans")
def get_child_study_plans(parent_name: str, register_no: str, db: Session = Depends(get_db)):
    """
    Get all study plans for a specific child.
    """
    # Verify parent-child relationship
    student = db.query(Student).filter(
        Student.register_no == register_no,
        Student.parent_name == parent_name
    ).first()
    
    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found or access denied."
        )
    
    plans = db.query(GeneratedStudyPlan).filter(
        GeneratedStudyPlan.student_register_no == register_no
    ).order_by(GeneratedStudyPlan.created_at.desc()).all()
    
    return {
        "success": True,
        "student": {
            "register_no": student.register_no,
            "name": student.name,
            "student_class": student.student_class
        },
        "study_plans": [
            {
                "id": p.id,
                "subject": p.subject,
                "goal": p.goal,
                "available_time": p.available_time,
                "background_knowledge": p.background_knowledge,
                "created_at": p.created_at
            }
            for p in plans
        ]
    }

# -------------------------------
# IMAGE PROCESSING API
# -------------------------------

# Configure Gemini API (v1beta) - Optional, only for MCQ generation
# Load API key from .env file
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# New SDK does not require global configuration

# -------------------------------
# LOCAL TEXT SUMMARIZATION FUNCTION
# -------------------------------


# ====================================================================



# =======================================================================
import re
import numpy as np
def summarize_text_local(text: str, max_length: int = 700, min_length: int = 200) -> str:
    """
    Generate an abstractive summary using Facebook's BART-large-cnn model.
    """
    if not text or not text.strip():
        return ""
    
    # Pre-cleaning
    text = re.sub(r'\n+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()

    if not summarizer_pipeline:
        # Fallback if Model failed to load
        return text[:1000] + "..."

    try:
        # Truncate text if excessively long to avoid token limit errors
        # BART's limit is 1024 tokens. We'll be conservative with characters.
        # Increased to 5000 to capture more context
        if len(text) > 5000:
            text = text[:5000]
        
        # Adjust max_length dynamically if input is short to prevent repetitive loops
        # Approx 1 token ~= 4 chars. 
        input_token_est = len(text) / 4
        if input_token_est < min_length:
             # If input is very short, don't force a long summary
             adjusted_min = int(input_token_est * 0.5)
             adjusted_max = int(input_token_est * 0.9)
             # Ensure we don't crash with invalid params
             min_length = max(10, adjusted_min)
             max_length = max(min_length + 20, adjusted_max)

        # Generate summary
        result = summarizer_pipeline(text, max_length=max_length, min_length=min_length, do_sample=False)
        return result[0]['summary_text']
    except Exception as e:
        print(f"BART summarization failed: {e}")
        # Fallback
        return text[:1000] + "..."



def build_quiz_from_summary(summary_text: str, num_questions: int = 5) -> List[dict]:
    """
    Generate simple multiple-choice questions from a summary without external APIs.
    Uses spaCy for POS tagging when available, otherwise falls back to NLTK keywords.
    """
    cleaned_text = (summary_text or "").strip()
    if not cleaned_text:
        raise ValueError("Summary text is empty.")

    # Normalize question count
    num_questions = max(3, min(num_questions or 5, 10))

    # Collect sentences and keyword pool
    if nlp:
        doc = nlp(cleaned_text)
        sentence_texts = [s.text.strip() for s in doc.sents if len(s.text.strip()) > 20]
        keyword_candidates = [
            tok.text
            for tok in doc
            if tok.is_alpha
            and not tok.is_stop
            and tok.pos_ in {"NOUN", "PROPN"}
            and len(tok.text) > 3
        ]
    else:
        sentence_texts = [
            s.strip() for s in sent_tokenize(cleaned_text) if len(s.strip()) > 20
        ]
        keyword_candidates = [
            w
            for w in word_tokenize(cleaned_text)
            if w.isalpha() and w.lower() not in STOP_WORDS and len(w) > 3
        ]

    if not sentence_texts:
        raise ValueError("Not enough content to generate questions.")

    keyword_counts = Counter([w.lower() for w in keyword_candidates])
    keyword_pool = [w for w, _ in keyword_counts.most_common()]
    used_keywords = set()
    questions: List[dict] = []

    def pick_keyword(sentence: str) -> str | None:
        if nlp:
            sent_doc = nlp(sentence)
            candidates = [
                tok.text
                for tok in sent_doc
                if tok.is_alpha
                and not tok.is_stop
                and tok.pos_ in {"NOUN", "PROPN"}
                and len(tok.text) > 3
            ]
        else:
            candidates = [
                w
                for w in word_tokenize(sentence)
                if w.isalpha() and w.lower() not in STOP_WORDS and len(w) > 3
            ]
        for cand in candidates:
            if cand.lower() not in used_keywords:
                return cand
        return candidates[0] if candidates else None

    for sentence in sentence_texts:
        if len(questions) >= num_questions:
            break

        keyword = pick_keyword(sentence)
        if not keyword:
            continue

        used_keywords.add(keyword.lower())

        # Build distractors
        distractors = [
            kw for kw in keyword_pool if kw != keyword.lower() and kw not in used_keywords
        ]
        distractors = distractors[:3]
        while len(distractors) < 3:
            filler = f"Option {len(distractors) + 1}"
            if filler.lower() not in used_keywords:
                distractors.append(filler)

        options = [keyword] + distractors
        random.shuffle(options)

        blank_sentence = re.sub(
            rf"(?i)\b{re.escape(keyword)}\b", "_____", sentence, count=1
        )

        questions.append(
            {
                "question": blank_sentence,
                "options": options,
                "answer": keyword,
                "source_sentence": sentence,
            }
        )

    return questions


# =======================================================================


# Configure Tesseract OCR path (if needed on Windows)
# Auto-detect Tesseract path on Windows if not in PATH
import platform
if platform.system() == "Windows":
    import shutil
    tesseract_path = shutil.which("tesseract")
    if not tesseract_path:
        # Try common Windows installation paths
        common_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        ]
        for path in common_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                break
        else:
            # If still not found, set a default path (user can override)
            pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

@app.post("/process-image")
async def process_image(
    file: UploadFile = File(...),
    student_register_no: str = Form(None)
):
    """
    Process uploaded image: Extract text using OCR (Tesseract),
    generate summary using local NLP (spaCy/NLTK), and optionally MCQs using Gemini API.
    
    Args:
        file: Image file to process
        student_register_no: Optional student register number (from form data)
    """
    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    # Use provided student_register_no or default to "unknown"
    register_no = (student_register_no or "unknown").strip()

    db: Session = SessionLocal()

    try:
        # Read image file
        image_data = await file.read()
        image = Image.open(io.BytesIO(image_data))

        # Extract text from image using Tesseract
        try:
            extracted_text = pytesseract.image_to_string(image, lang="eng")
        except Exception as ocr_error:
            error_msg = str(ocr_error)
            if "tesseract" in error_msg.lower() or "not found" in error_msg.lower():
                raise HTTPException(
                    status_code=500,
                    detail="Tesseract OCR not found. Please install Tesseract OCR and ensure it's in your system PATH or configure the path in main.py. See SETUP.md for instructions."
                )
            raise HTTPException(
                status_code=500,
                detail=f"OCR error: {error_msg}"
            )

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No text could be extracted from the image. Please ensure the image contains clear text.",
            )

        # Generate summary using local NLP (spaCy/NLTK) - NO API REQUIRED
        try:
            # Use max_length=700, min_length=200 for extremely detailed summaries
            summary = summarize_text_local(extracted_text, max_length=700, min_length=200)
            if not summary or not summary.strip():
                # Fallback: if summarization fails, use first few sentences
                sentences = sent_tokenize(extracted_text)
                summary = ' '.join(sentences[:min(5, len(sentences))]) if len(sentences) >= 3 else extracted_text[:500]
        except Exception as summary_error:
            print(f"Warning: Local summarization error: {summary_error}")
            import traceback
            print(traceback.format_exc())
            # Fallback to simple truncation with more sentences
            sentences = sent_tokenize(extracted_text)
            summary = ' '.join(sentences[:min(5, len(sentences))]) if len(sentences) >= 3 else extracted_text[:500]

        # MCQ generation removed - use Random Quiz feature instead

        # ✅ Save image and summary in DB
        summary_entry = None
        save_success = False
        
        try:
            # Check if student exists in database
            student_exists = db.query(Student).filter(Student.register_no == register_no).first()
            
            if not student_exists and register_no != "unknown":
                # If student doesn't exist and it's not "unknown", try to use "unknown"
                # But first check if "unknown" student exists
                unknown_student = db.query(Student).filter(Student.register_no == "unknown").first()
                if not unknown_student:
                    # Create a dummy "unknown" student if it doesn't exist
                    try:
                        unknown_student = Student(
                            register_no="unknown",
                            name="Unknown User",
                            parent_name="System",
                            student_class="N/A",
                            password="not_set"
                        )
                        db.add(unknown_student)
                        db.commit()
                        print(f"✅ Created 'unknown' student entry in database")
                    except Exception as create_error:
                        db.rollback()
                        print(f"⚠️ Could not create 'unknown' student: {create_error}")
                
                # Use "unknown" as register_no if original doesn't exist
                if unknown_student:
                    register_no = "unknown"
                    print(f"⚠️ Student {register_no} not found, using 'unknown' instead")
            
            # Now try to save the summary
            summary_entry = Summary(
                student_register_no=register_no,
                image_data=image_data,
                image_name=file.filename or "uploaded_image",
                description=summary,  # storing the generated summary
            )
            db.add(summary_entry)
            db.commit()
            db.refresh(summary_entry)
            save_success = True
            print(f"✅ Successfully saved summary to database with register_no: {register_no}, summary_id: {summary_entry.id}, description_length: {len(summary) if summary else 0}")
            
        except Exception as db_error:
            # If save fails (FK or other), try a fallback under "unknown"
            db.rollback()
            import traceback
            error_trace = traceback.format_exc()
            print(f"⚠️ ERROR: Could not save summary to database.")
            print(f"   Register_no: {register_no}")
            print(f"   Error: {db_error}")
            print(f"   Full traceback: {error_trace}")

            try:
                fallback_reg = "unknown"
                unknown_student = db.query(Student).filter(Student.register_no == fallback_reg).first()
                if not unknown_student:
                    unknown_student = Student(
                        register_no=fallback_reg,
                        name="Unknown User",
                        parent_name="System",
                        student_class="N/A",
                        password="not_set"
                    )
                    db.add(unknown_student)
                    db.commit()
                    db.refresh(unknown_student)

                summary_entry = Summary(
                    student_register_no=fallback_reg,
                    image_data=image_data,
                    image_name=file.filename or "uploaded_image",
                    description=summary,  # storing the generated summary
                )
                db.add(summary_entry)
                db.commit()
                db.refresh(summary_entry)
                save_success = True
                register_no = fallback_reg
                print(f"✅ Fallback save succeeded under 'unknown', summary_id: {summary_entry.id}")
            except Exception as fallback_error:
                db.rollback()
                print(f"⚠️ Fallback save also failed: {fallback_error}")
                print(traceback.format_exc())
                print(f"   The summary was generated successfully but won't be available for quiz generation.")
            # Continue without saving - the API will still return the results

        return JSONResponse(
            {
                "message": "Image processed successfully",
                "summary_id": summary_entry.id if summary_entry else None,
                "saved_to_database": save_success,
                "register_no_used": register_no,
                "extracted_text": extracted_text,
                "summary": summary,
            }
        )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        import traceback
        error_trace = traceback.format_exc()
        print(f"Error processing image: {error_trace}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing image: {str(e)}"
        )

    finally:
        db.close()


@app.post("/generate-quiz-from-summary", response_model=QuizFromSummaryResponse)
async def generate_quiz_from_summary_endpoint(
    request: QuizFromSummaryRequest, db: Session = Depends(get_db)
):
    """
    Create multiple-choice quiz questions from a summary.
    Provide either summary_text directly or a summary_id to load from DB.
    """
    summary_text = (request.summary_text or "").strip()
    summary_id = request.summary_id

    # If summary text not provided but id is, fetch from DB
    if not summary_text and summary_id:
        summary_record = (
            db.query(Summary).filter(Summary.id == summary_id).first()
        )
        if summary_record and summary_record.description:
            summary_text = summary_record.description.strip()

    if not summary_text:
        raise HTTPException(
            status_code=400,
            detail="Provide summary_text or summary_id to generate a quiz.",
        )

    try:
        questions_data = build_quiz_from_summary(
            summary_text, request.num_questions
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Quiz generation failed: {str(e)}"
        )

    questions = [QuizQuestion(**q) for q in questions_data]

    return QuizFromSummaryResponse(
        success=True,
        summary_id=summary_id,
        questions=questions,
        message=f"Generated {len(questions)} quiz questions.",
    )


@app.post("/generate-quiz-from-topic", response_model=QuizFromTopicResponse)
async def generate_quiz_from_topic_endpoint(
    request: QuizFromTopicRequest
):
    """
    Generate a quiz based on a specific subject and topic using Gemini AI.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured.",
        )

    try:
        # Construct prompt
        prompt = f"""
        Act as an expert teacher. Create a multiple-choice quiz for:
        Subject: {request.subject}
        Topic: {request.topic}
        Level: {request.level}
        Number of Questions: {request.num_questions}

        OUTPUT FORMAT (JSON only):
        [
          {{
            "question": "Question text here",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "answer": "Correct Option Text",
            "explanation": "Brief explanation"
          }}
        ]
        
        Ensure options are distinct and the answer is one of the options.
        Return ONLY valid JSON.
        """

        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=prompt
        )
        
        text_response = response.text.strip()
        
        # Clean markdown
        if text_response.startswith("```json"):
            text_response = text_response[7:]
        if text_response.startswith("```"):
            text_response = text_response[3:]
        if text_response.endswith("```"):
            text_response = text_response[:-3]
            
        questions_data = json.loads(text_response.strip())
        
        # Validate structure
        valid_questions = []
        for q in questions_data:
            if "question" in q and "options" in q and "answer" in q:
                valid_questions.append(QuizQuestion(
                    question=q["question"],
                    options=q["options"],
                    answer=q["answer"],
                    source_sentence=q.get("explanation", "")
                ))

        return QuizFromTopicResponse(
            success=True,
            subject=request.subject,
            topic=request.topic,
            questions=valid_questions,
            message=f"Generated {len(valid_questions)} questions."
        )

    except Exception as e:
        print(f"Error generating topic quiz: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/quiz-attempt", response_model=QuizAttemptResponse)
def save_quiz_attempt(payload: QuizAttemptCreate, db: Session = Depends(get_db)):
    """
    Save a student's quiz attempt (score) to the database.
    """
    # Basic validation
    if payload.total_questions <= 0:
        raise HTTPException(status_code=400, detail="total_questions must be greater than 0.")
    if payload.correct_answers < 0 or payload.correct_answers > payload.total_questions:
        raise HTTPException(status_code=400, detail="correct_answers is out of valid range.")

    # Ensure student exists (or use 'unknown')
    register_no = payload.student_register_no.strip() or "unknown"
    student = db.query(Student).filter(Student.register_no == register_no).first()
    if not student:
        # Fallback to "unknown" student if not present
        fallback_reg = "unknown"
        student = db.query(Student).filter(Student.register_no == fallback_reg).first()
        if not student:
            student = Student(
                register_no=fallback_reg,
                name="Unknown User",
                parent_name="System",
                student_class="N/A",
                password="not_set",
            )
            db.add(student)
            db.commit()
            db.refresh(student)
        register_no = fallback_reg

    # Compute percentage score
    score_pct = int(round((payload.correct_answers / payload.total_questions) * 100))

    attempt = QuizAttempt(
        student_register_no=register_no,
        summary_id=payload.summary_id,
        correct_answers=payload.correct_answers,
        total_questions=payload.total_questions,
        score=score_pct,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return QuizAttemptResponse(
        id=attempt.id,
        student_register_no=attempt.student_register_no,
        summary_id=attempt.summary_id,
        correct_answers=attempt.correct_answers,
        total_questions=attempt.total_questions,
        score=attempt.score,
        created_at=attempt.created_at,
    )
@app.post("/study-plan", response_model=StudyPlanResponse)
def create_study_plan(plan: StudyPlanCreate, db: Session = Depends(get_db)):
    new_plan = StudyPlan(
        student_register_no=plan.student_register_no,
        subject=plan.subject,
        priority=plan.priority,
        study_date=plan.study_date,
        study_time=plan.study_time,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    db.add(new_plan)
    db.commit()
    db.refresh(new_plan)
    return new_plan

@app.get("/study-plan/{register_no}", response_model=List[StudyPlanResponse])
def get_study_plan(register_no: str, db: Session = Depends(get_db)):
    plans = db.query(StudyPlan).filter(StudyPlan.student_register_no == register_no).all()
    return plans

# -------------------------------
# AI STUDY PLANNER API
# -------------------------------
@app.post("/ai-study-planner", response_model=AIStudyPlanResponse)
async def generate_ai_study_plan(
    request: AIStudyPlanCreate, 
    db: Session = Depends(get_db)
):
    try:
        # Check student exists
        student = db.query(Student).filter(Student.register_no == request.student_register_no).first()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        # Construct prompt for Gemini
        prompt = f"""
        Act as an expert tutor. Create a detailed study plan for:
        Subject: {request.subject}
        Topic: {request.topic}
        Priority Level: {request.priority}
        Available Time: {request.hours} hours.
        
        The output should be a structured markdown guide.
        Instead of long paragraphs, use bullet points.
        CRITICAL: For every key concept or step, provide a direct YouTube Search URL.
        Format links like this: `[🎥 Watch: Topic Name](https://www.youtube.com/results?search_query=Topic+Name+Tutorial)`
        
        Structure:
        1. **Overview**
        2. **Study Steps & Video Resources** (List specific topics with their video links)
        3. **Key Concepts**
        4. **Practice Idea**
        
        Make it look attractive with emojis and clear links.
        """
        
        # Call Gemini API using new google-genai SDK
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=prompt
        )
        plan_content = response.text if response and response.text else "Could not generate plan."
        
        # Base64 encode to support emojis on legacy MySQL
        encoded_content = base64.b64encode(plan_content.encode('utf-8')).decode('utf-8')

        # Save to DB
        new_plan = AIStudyPlan(
            student_register_no=request.student_register_no,
            subject=request.subject,
            topic=request.topic,
            priority=request.priority,
            hours=request.hours,
            plan_content=encoded_content,
            created_at=datetime.now().strftime("%Y-%m-%d")
        )
        
        db.add(new_plan)
        db.commit()
        db.refresh(new_plan)
        
        # Return with decoded content
        return AIStudyPlanResponse(
            id=new_plan.id,
            student_register_no=new_plan.student_register_no,
            subject=new_plan.subject,
            topic=new_plan.topic,
            priority=new_plan.priority,
            hours=new_plan.hours,
            plan_content=plan_content, # Return original raw text
            created_at=new_plan.created_at
        )

    except Exception as e:
        print(f"Error generating AI plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ai-study-plans/{student_register_no}", response_model=List[AIStudyPlanResponse])
def get_ai_study_plans(student_register_no: str, db: Session = Depends(get_db)):
    plans = db.query(AIStudyPlan).filter(
        AIStudyPlan.student_register_no == student_register_no
    ).order_by(AIStudyPlan.id.desc()).all()
    
    decoded_plans = []
    for p in plans:
        content = p.plan_content
        # Try to decode if it looks like base64
        try:
            # Simple check: if it has spaces, it's likely raw text (since base64 usually doesn't have spaces unless mapped)
            # But let's just try to decode and if it fails use raw
            if " " not in content and len(content) % 4 == 0:
                decoded_bytes = base64.b64decode(content, validate=True)
                content = decoded_bytes.decode('utf-8')
        except Exception:
            # If decode fails, assume it's raw text
            pass
            
        decoded_plans.append(AIStudyPlanResponse(
            id=p.id,
            student_register_no=p.student_register_no,
            subject=p.subject,
            topic=p.topic,
            priority=p.priority,
            hours=p.hours,
            plan_content=content,
            created_at=p.created_at
        ))
    
    return decoded_plans

@app.delete("/ai-study-plans/{plan_id}", status_code=204)
def delete_ai_study_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.query(AIStudyPlan).filter(AIStudyPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Study plan not found")
    
    db.delete(plan)
    db.commit()
    return None

# -------------------------------
# STUDY TASKS (manual tasks)
# -------------------------------
@app.post("/tasks", response_model=StudyTaskResponse)
def create_task(task: StudyTaskCreate, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.register_no == task.student_register_no).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    new_task = StudyTask(
        student_register_no=task.student_register_no,
        subject=task.subject,
        topic=task.topic,
        hours=task.hours,
        study_date=task.study_date,
        study_time=task.study_time,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


@app.get("/tasks/{register_no}", response_model=List[StudyTaskResponse])
def get_tasks(register_no: str, db: Session = Depends(get_db)):
    tasks = (
        db.query(StudyTask)
        .filter(StudyTask.student_register_no == register_no)
        .order_by(StudyTask.study_date.asc(), StudyTask.study_time.asc())
        .all()
    )
    return tasks

@app.put("/tasks/{task_id}/complete")
def mark_task_complete(task_id: int, db: Session = Depends(get_db)):
    """Mark a task as completed"""
    task = db.query(StudyTask).filter(StudyTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task.completed = 1
    db.commit()
    
    # Update streak
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        streak_record = db.query(StudyStreak).filter(
            StudyStreak.student_register_no == task.student_register_no
        ).first()

        if not streak_record:
            streak_record = StudyStreak(
                student_register_no=task.student_register_no,
                current_streak=1,
                longest_streak=1,
                last_study_date=today,
                total_study_days=1,
                updated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            db.add(streak_record)
        else:
            last_date = streak_record.last_study_date
            
            if last_date != today:
                if last_date == yesterday:
                    streak_record.current_streak += 1
                else:
                    streak_record.current_streak = 1
                
                streak_record.last_study_date = today
                streak_record.total_study_days += 1
                
                if streak_record.current_streak > streak_record.longest_streak:
                    streak_record.longest_streak = streak_record.current_streak
                
                streak_record.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        db.commit()
    except Exception as e:
        # Don't fail the task completion if streak update fails
        print(f"Error updating streak: {e}")
    
    db.refresh(task)
    return {"message": "Task marked as completed", "task": task}

@app.put("/tasks/{task_id}/incomplete")
def mark_task_incomplete(task_id: int, db: Session = Depends(get_db)):
    """Mark a task as incomplete"""
    task = db.query(StudyTask).filter(StudyTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task.completed = 0
    db.commit()
    db.refresh(task)
    return {"message": "Task marked as incomplete", "task": task}

# -------------------------------
# AI-GENERATED STUDY PLAN API
# -------------------------------
@app.post("/generate-study-plan", response_model=StudyPlanGenerationResponse)
def generate_study_plan(request: StudyPlanGenerationRequest, db: Session = Depends(get_db)):
    """
    Generate an initial study plan using AI (Gemini) based on educational principles.
    Uses Bloom's Taxonomy and metacognitive theory to create structured learning plans.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        # Create comprehensive prompt using educational principles
        prompt = f"""You are an expert educational consultant creating a personalized study plan. 
Use Bloom's Taxonomy and metacognitive learning strategies to design an effective learning path.

STUDENT INFORMATION:
- Subject: {request.subject}
- Learning Goal: {request.goal}
- Available Time: {request.available_time}
- Background Knowledge: {request.background_knowledge}

EDUCATIONAL FRAMEWORK REQUIREMENTS:

1. BLOOM'S TAXONOMY: Structure learning activities across all six levels:
   - Remember: Recall facts and basic concepts
   - Understand: Explain ideas or concepts
   - Apply: Use information in new situations
   - Analyze: Draw connections among ideas
   - Evaluate: Justify a stand or decision
   - Create: Produce new or original work

2. METACOGNITIVE STRATEGIES: Include self-regulation techniques:
   - Planning: Setting goals and strategies
   - Monitoring: Tracking progress and understanding
   - Evaluating: Reflecting on learning effectiveness
   - Self-questioning: Asking "What do I know?" and "What do I need to learn?"

3. STRUCTURE REQUIREMENTS:
   - Determine appropriate duration (typically 2-8 weeks based on goal complexity)
   - Create weekly goals that build progressively
   - Design daily tasks that are specific, measurable, and achievable
   - Each daily task should include a YouTube search query for supplementary video learning
   - Assign Bloom's Taxonomy level to each daily task
   - Include metacognitive reflection prompts

OUTPUT FORMAT (JSON only, no markdown):
{{
  "subject": "{request.subject}",
  "goal": "{request.goal}",
  "duration_weeks": <number>,
  "weekly_goals": [
    {{
      "week": 1,
      "goal_description": "Clear description of what will be achieved this week",
      "learning_outcomes": ["Outcome 1", "Outcome 2", "Outcome 3"],
      "assessment_method": "How progress will be measured"
    }}
  ],
  "daily_tasks": [
    {{
      "day": 1,
      "date": "YYYY-MM-DD (calculate from today)",
      "tasks": ["Specific task 1", "Specific task 2", "Specific task 3"],
      "youtube_search_query": "Specific search query for relevant educational videos",
      "learning_objective": "What the student will learn today",
      "bloom_taxonomy_level": "Remember/Understand/Apply/Analyze/Evaluate/Create"
    }}
  ],
  "metacognitive_strategies": [
    "Strategy 1: e.g., 'Before each study session, write down what you already know about the topic'",
    "Strategy 2: e.g., 'After completing tasks, reflect on what was easy and what was challenging'",
    "Strategy 3: e.g., 'Use self-questioning: Ask yourself 'Why does this work?' and 'How can I apply this?'"
  ],
  "study_tips": [
    "Practical tip 1",
    "Practical tip 2",
    "Practical tip 3"
  ]
}}

IMPORTANT:
- Make the plan realistic and achievable within the available time
- Ensure daily tasks align with weekly goals
- Progress from lower to higher Bloom's Taxonomy levels over time
- YouTube search queries should be specific and educational (e.g., "Introduction to {request.subject} basics tutorial")
- Include variety in learning activities
- Ensure tasks are age-appropriate and match the background knowledge level

Return ONLY valid JSON, no additional text or markdown formatting."""

        # Generate study plan using Gemini
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=prompt
        )
        plan_text = response.text.strip()

        # Clean markdown formatting if present
        if plan_text.startswith("```json"):
            plan_text = plan_text[7:]
        if plan_text.startswith("```"):
            plan_text = plan_text[3:]
        if plan_text.endswith("```"):
            plan_text = plan_text[:-3]
        plan_text = plan_text.strip()

        # Parse JSON response
        try:
            plan_data = json.loads(plan_text)
        except json.JSONDecodeError:
            # Try to extract JSON from text if parsing fails
            match = re.search(r"\{.*\}", plan_text, re.DOTALL)
            if match:
                plan_data = json.loads(match.group())
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to parse AI response. Please try again."
                )

        # Validate required fields
        required_fields = ["subject", "goal", "duration_weeks", "weekly_goals", "daily_tasks"]
        for field in required_fields:
            if field not in plan_data:
                raise HTTPException(
                    status_code=500,
                    detail=f"AI response missing required field: {field}"
                )

        # Save generated plan to database
        generated_plan = GeneratedStudyPlan(
            student_register_no=request.student_register_no,
            subject=request.subject,
            goal=request.goal,
            available_time=request.available_time,
            background_knowledge=request.background_knowledge,
            plan_data=json.dumps(plan_data),  # Store as JSON string
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            original_plan_id=None  # Initial plan, not an improved version
        )

        db.add(generated_plan)
        db.commit()
        db.refresh(generated_plan)

        # Convert dict to Pydantic model
        study_plan_model = GeneratedStudyPlanSchema(**plan_data)
        
        return StudyPlanGenerationResponse(
            success=True,
            message="Study plan generated successfully",
            study_plan=study_plan_model,
            plan_id=generated_plan.id
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error generating study plan: {str(e)}"
        )

# -------------------------------
# STUDY PLAN CRITIQUE API
# -------------------------------
@app.post("/critique-study-plan", response_model=StudyPlanCritiqueResponse)
def critique_study_plan(request: StudyPlanCritiqueRequest, db: Session = Depends(get_db)):
    """
    Critique a generated study plan using educational learning theories.
    Identifies issues with difficulty, sequencing, explanations, and workload.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        # Fetch the generated plan from database
        generated_plan = db.query(GeneratedStudyPlan).filter(
            GeneratedStudyPlan.id == request.plan_id,
            GeneratedStudyPlan.student_register_no == request.student_register_no
        ).first()

        if not generated_plan:
            raise HTTPException(
                status_code=404,
                detail="Study plan not found or access denied."
            )

        # Parse the plan data
        plan_data = json.loads(generated_plan.plan_data)

        # Create comprehensive critique prompt using learning theories
        critique_prompt = f"""You are an expert educational psychologist reviewing a study plan. 
Use established learning theories to identify problems and provide actionable feedback.

STUDY PLAN TO REVIEW:
Subject: {generated_plan.subject}
Goal: {generated_plan.goal}
Available Time: {generated_plan.available_time}
Background Knowledge: {generated_plan.background_knowledge}

PLAN STRUCTURE:
{json.dumps(plan_data, indent=2)}

LEARNING THEORIES TO APPLY:

1. **Vygotsky's Zone of Proximal Development (ZPD)**
   - Check if tasks are within the student's ZPD (not too easy, not too hard)
   - Identify concepts that are too advanced for the background knowledge level
   - Flag tasks that require prerequisite knowledge not yet covered

2. **Bloom's Taxonomy Sequencing**
   - Verify progression from lower to higher cognitive levels
   - Check if "Create" or "Evaluate" tasks appear before "Remember" or "Understand"
   - Ensure each level builds on previous levels

3. **Cognitive Load Theory**
   - Identify days with excessive workload (too many tasks)
   - Check if information is chunked appropriately
   - Flag days that might cause cognitive overload

4. **Scaffolding Theory**
   - Verify that complex concepts have proper explanations
   - Check if difficult topics are broken down into smaller steps
   - Identify missing intermediate steps between concepts

5. **Spacing Effect (Distributed Practice)**
   - Check if concepts are reviewed at appropriate intervals
   - Verify that learning is distributed rather than massed

6. **Metacognitive Theory**
   - Ensure reflection prompts are included
   - Check if self-assessment opportunities are provided

CRITIQUE REQUIREMENTS:

Analyze the plan and identify specific issues in these categories:

1. **DIFFICULTY ISSUES**: Concepts too difficult for the student's background
2. **SEQUENCING ISSUES**: Topics presented in wrong order (advanced before basics)
3. **MISSING EXPLANATIONS**: Complex concepts without proper scaffolding
4. **WORKLOAD ISSUES**: Days with too many tasks or unrealistic time requirements
5. **PACING ISSUES**: Too fast or too slow progression
6. **LEARNING THEORY VIOLATIONS**: Breaks established educational principles

OUTPUT FORMAT (JSON only, no markdown):
{{
  "overall_assessment": "Brief overall quality assessment (1-2 sentences)",
  "is_plan_acceptable": <true/false>,
  "issues_found": [
    {{
      "issue_type": "difficulty|sequencing|missing_explanation|workload|pacing|theory_violation",
      "severity": "low|medium|high",
      "description": "Clear description of the problem",
      "location": "Specific location (e.g., 'Week 2, Day 3', 'Daily Task 5', 'Weekly Goal 1')",
      "recommended_fix": "Specific actionable recommendation to fix this issue"
    }}
  ],
  "learning_theory_violations": [
    "Specific violation 1: e.g., 'Week 1 introduces advanced concepts before basics (violates Bloom's Taxonomy sequencing)'",
    "Specific violation 2: e.g., 'Day 5 has 8 tasks requiring 4 hours, exceeds available time (violates Cognitive Load Theory)'"
  ],
  "recommendations": [
    "High-level recommendation 1",
    "High-level recommendation 2",
    "High-level recommendation 3"
  ]
}}

IMPORTANT:
- Be specific and actionable in your critique
- Reference the exact location of problems (week/day/task number)
- Provide concrete fixes, not just problems
- Consider the student's background knowledge and available time
- Mark plan as acceptable (is_plan_acceptable: true) only if issues are minor
- If major issues exist, mark as false and provide detailed fixes

Return ONLY valid JSON, no additional text or markdown formatting."""

        # Generate critique using Gemini
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=critique_prompt
        )
        critique_text = response.text.strip()

        # Clean markdown formatting if present
        if critique_text.startswith("```json"):
            critique_text = critique_text[7:]
        if critique_text.startswith("```"):
            critique_text = critique_text[3:]
        if critique_text.endswith("```"):
            critique_text = critique_text[:-3]
        critique_text = critique_text.strip()

        # Parse JSON response
        try:
            critique_data = json.loads(critique_text)
        except json.JSONDecodeError:
            # Try to extract JSON from text if parsing fails
            match = re.search(r"\{.*\}", critique_text, re.DOTALL)
            if match:
                critique_data = json.loads(match.group())
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to parse AI critique response. Please try again."
                )

        # Validate required fields
        required_fields = ["overall_assessment", "is_plan_acceptable", "issues_found", "learning_theory_violations", "recommendations"]
        for field in required_fields:
            if field not in critique_data:
                raise HTTPException(
                    status_code=500,
                    detail=f"AI critique response missing required field: {field}"
                )

        # Convert to response model
        from schemas import CritiqueIssue
        issues = [CritiqueIssue(**issue) for issue in critique_data["issues_found"]]

        return StudyPlanCritiqueResponse(
            success=True,
            message="Study plan critique completed successfully",
            overall_assessment=critique_data["overall_assessment"],
            issues_found=issues,
            learning_theory_violations=critique_data["learning_theory_violations"],
            recommendations=critique_data["recommendations"],
            is_plan_acceptable=critique_data["is_plan_acceptable"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error critiquing study plan: {str(e)}"
        )

# -------------------------------
# IMPROVED STUDY PLAN API
# -------------------------------
@app.post("/improve-study-plan", response_model=ImprovedStudyPlanResponse)
def improve_study_plan(request: ImprovedStudyPlanRequest, db: Session = Depends(get_db)):
    """
    Generate an improved version of a study plan based on critique feedback.
    Fixes all identified issues, reorganizes topics, improves objectives, and strengthens structure.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        # Fetch the original generated plan from database
        original_plan = db.query(GeneratedStudyPlan).filter(
            GeneratedStudyPlan.id == request.plan_id,
            GeneratedStudyPlan.student_register_no == request.student_register_no
        ).first()

        if not original_plan:
            raise HTTPException(
                status_code=404,
                detail="Original study plan not found or access denied."
            )

        # Parse the original plan data
        original_plan_data = json.loads(original_plan.plan_data)

        # First, generate a critique of the original plan (or use existing if provided)
        # For now, we'll generate it fresh to ensure we have the latest critique
        critique_request = StudyPlanCritiqueRequest(
            plan_id=request.plan_id,
            student_register_no=request.student_register_no
        )
        
        # Generate critique (reuse the critique logic)
        critique_prompt = f"""You are an expert educational psychologist reviewing a study plan. 
Use established learning theories to identify problems and provide actionable feedback.

STUDY PLAN TO REVIEW:
Subject: {original_plan.subject}
Goal: {original_plan.goal}
Available Time: {original_plan.available_time}
Background Knowledge: {original_plan.background_knowledge}

PLAN STRUCTURE:
{json.dumps(original_plan_data, indent=2)}

LEARNING THEORIES TO APPLY:

1. **Vygotsky's Zone of Proximal Development (ZPD)**
2. **Bloom's Taxonomy Sequencing**
3. **Cognitive Load Theory**
4. **Scaffolding Theory**
5. **Spacing Effect (Distributed Practice)**
6. **Metacognitive Theory**

Analyze and identify issues in: difficulty, sequencing, missing explanations, workload, pacing, and theory violations.

OUTPUT FORMAT (JSON only):
{{
  "overall_assessment": "Brief assessment",
  "is_plan_acceptable": false,
  "issues_found": [
    {{
      "issue_type": "difficulty|sequencing|missing_explanation|workload|pacing|theory_violation",
      "severity": "low|medium|high",
      "description": "Problem description",
      "location": "Specific location",
      "recommended_fix": "Actionable fix"
    }}
  ],
  "learning_theory_violations": ["Violation 1", "Violation 2"],
  "recommendations": ["Recommendation 1", "Recommendation 2"]
}}

Return ONLY valid JSON."""

        model = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        critique_response = model.models.generate_content(
            model="gemini-2.5-flash",
            contents=critique_prompt
        )
        critique_text = critique_response.text.strip()

        # Clean markdown formatting
        if critique_text.startswith("```json"):
            critique_text = critique_text[7:]
        if critique_text.startswith("```"):
            critique_text = critique_text[3:]
        if critique_text.endswith("```"):
            critique_text = critique_text[:-3]
        critique_text = critique_text.strip()

        # Parse critique
        try:
            critique_data = json.loads(critique_text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", critique_text, re.DOTALL)
            if match:
                critique_data = json.loads(match.group())
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to parse critique. Please try again."
                )

        # Now create the improved plan prompt
        improve_prompt = f"""You are an expert educational consultant creating an IMPROVED version of a study plan.
You have been given the original plan and a detailed critique. Your task is to create a better version that addresses ALL issues.

ORIGINAL PLAN INFORMATION:
Subject: {original_plan.subject}
Goal: {original_plan.goal}
Available Time: {original_plan.available_time}
Background Knowledge: {original_plan.background_knowledge}

ORIGINAL PLAN STRUCTURE:
{json.dumps(original_plan_data, indent=2)}

CRITIQUE AND ISSUES FOUND:
Overall Assessment: {critique_data.get('overall_assessment', 'N/A')}
Plan Acceptable: {critique_data.get('is_plan_acceptable', False)}

Issues Identified:
{json.dumps(critique_data.get('issues_found', []), indent=2)}

Learning Theory Violations:
{json.dumps(critique_data.get('learning_theory_violations', []), indent=2)}

Recommendations:
{json.dumps(critique_data.get('recommendations', []), indent=2)}

YOUR TASK - CREATE AN IMPROVED PLAN:

1. **FIX ALL IDENTIFIED ISSUES**
   - Address every issue in the critique
   - Implement all recommended fixes
   - Resolve all learning theory violations

2. **REORGANIZE TOPICS IF NEEDED**
   - Ensure proper sequencing (basics before advanced)
   - Follow Bloom's Taxonomy progression (Remember → Understand → Apply → Analyze → Evaluate → Create)
   - Group related concepts together

3. **IMPROVE LEARNING OBJECTIVES**
   - Make objectives more specific and measurable
   - Ensure objectives align with the student's goal
   - Add clear learning outcomes for each week

4. **STRENGTHEN EXPLANATIONS AND STRUCTURE**
   - Add scaffolding for complex concepts
   - Break down difficult topics into smaller steps
   - Include clear explanations for each task
   - Add intermediate steps where needed

5. **ENSURE PROPER WEEK-TO-WEEK CONNECTIONS**
   - Each week should build on the previous week
   - Include review and reinforcement activities
   - Ensure smooth transitions between topics
   - Maintain continuity in learning progression

6. **OPTIMIZE WORKLOAD AND PACING**
   - Distribute tasks evenly across days
   - Ensure daily workload matches available time
   - Avoid cognitive overload
   - Include appropriate breaks and review days

7. **ENHANCE METACOGNITIVE ELEMENTS**
   - Add reflection prompts
   - Include self-assessment opportunities
   - Provide strategies for monitoring progress

OUTPUT FORMAT (JSON only, no markdown):
{{
  "subject": "{original_plan.subject}",
  "goal": "{original_plan.goal}",
  "duration_weeks": <number>,
  "weekly_goals": [
    {{
      "week": 1,
      "goal_description": "Clear, improved description",
      "learning_outcomes": ["Outcome 1", "Outcome 2"],
      "assessment_method": "How progress will be measured"
    }}
  ],
  "daily_tasks": [
    {{
      "day": 1,
      "date": "YYYY-MM-DD",
      "tasks": ["Improved task 1", "Improved task 2"],
      "youtube_search_query": "Relevant search query",
      "learning_objective": "Clear learning objective",
      "bloom_taxonomy_level": "Remember/Understand/Apply/Analyze/Evaluate/Create"
    }}
  ],
  "metacognitive_strategies": [
    "Strategy 1",
    "Strategy 2"
  ],
  "study_tips": [
    "Tip 1",
    "Tip 2"
  ]
}}

IMPORTANT REQUIREMENTS:
- The improved plan must address EVERY issue mentioned in the critique
- Maintain the same subject and goal, but improve everything else
- Ensure proper sequencing and progression
- Make sure each week connects logically to the next
- All tasks should be realistic and achievable
- YouTube search queries should be specific and educational
- The plan should be significantly better than the original

Return ONLY valid JSON, no additional text or markdown formatting."""

        # Generate improved plan
        improve_response = model.models.generate_content(
            model="gemini-2.5-flash", 
            contents=improve_prompt
        )
        improved_text = improve_response.text.strip()

        # Clean markdown formatting
        if improved_text.startswith("```json"):
            improved_text = improved_text[7:]
        if improved_text.startswith("```"):
            improved_text = improved_text[3:]
        if improved_text.endswith("```"):
            improved_text = improved_text[:-3]
        improved_text = improved_text.strip()

        # Parse improved plan
        try:
            improved_plan_data = json.loads(improved_text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", improved_text, re.DOTALL)
            if match:
                improved_plan_data = json.loads(match.group())
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to parse improved plan response. Please try again."
                )

        # Validate required fields
        required_fields = ["subject", "goal", "duration_weeks", "weekly_goals", "daily_tasks"]
        for field in required_fields:
            if field not in improved_plan_data:
                raise HTTPException(
                    status_code=500,
                    detail=f"Improved plan response missing required field: {field}"
                )

        # Generate summary of improvements made
        improvements_made = []
        if critique_data.get("issues_found"):
            improvements_made.append(f"Fixed {len(critique_data['issues_found'])} identified issues")
        if critique_data.get("learning_theory_violations"):
            improvements_made.append(f"Resolved {len(critique_data['learning_theory_violations'])} learning theory violations")
        improvements_made.append("Reorganized topics for better sequencing")
        improvements_made.append("Strengthened explanations and scaffolding")
        improvements_made.append("Improved week-to-week connections")
        improvements_made.append("Optimized workload distribution")

        # Save improved plan to database
        improved_plan = GeneratedStudyPlan(
            student_register_no=request.student_register_no,
            subject=original_plan.subject,
            goal=original_plan.goal,
            available_time=original_plan.available_time,
            background_knowledge=original_plan.background_knowledge,
            plan_data=json.dumps(improved_plan_data),
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            original_plan_id=request.plan_id  # Link to original plan
        )

        db.add(improved_plan)
        db.commit()
        db.refresh(improved_plan)

        # Convert to Pydantic model
        improved_plan_model = GeneratedStudyPlanSchema(**improved_plan_data)

        return ImprovedStudyPlanResponse(
            success=True,
            message="Improved study plan generated successfully",
            improved_plan=improved_plan_model,
            improvements_made=improvements_made,
            original_plan_id=request.plan_id,
            improved_plan_id=improved_plan.id
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error improving study plan: {str(e)}"
        )

# -------------------------------
# BACKGROUND KNOWLEDGE EXPLANATION API
# -------------------------------
@app.post("/explain-background-knowledge", response_model=BackgroundKnowledgeExplanationResponse)
def explain_background_knowledge(request: BackgroundKnowledgeExplanationRequest):
    """
    Provide a simple, clear explanation of what a background knowledge level means.
    Used in the UI when users click the information icon.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        # Create a simple explanation prompt
        explanation_prompt = f"""You are a helpful educational assistant explaining background knowledge levels to students.

A user wants to understand what "{request.knowledge_level}" means as a background knowledge level.

Provide a clear, simple explanation that:
1. Explains what this knowledge level means in plain language
2. Describes what the system expects from someone at this level
3. Helps the user understand how this will affect their study plan
4. Uses friendly, accessible language (no jargon)

Keep it concise (2-3 sentences for the explanation, 1-2 sentences for what it means).

OUTPUT FORMAT (JSON only, no markdown):
{{
  "explanation": "A clear, simple explanation of what {request.knowledge_level} means (2-3 sentences)",
  "what_it_means": "How the system interprets this level when creating study plans (1-2 sentences)"
}}

IMPORTANT:
- Write in simple, friendly language
- Be encouraging and helpful
- Make it easy to understand
- Focus on how it helps create better study plans

Return ONLY valid JSON, no additional text or markdown formatting."""

        # Generate explanation using Gemini
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=explanation_prompt
        )
        explanation_text = response.text.strip()

        # Clean markdown formatting if present
        if explanation_text.startswith("```json"):
            explanation_text = explanation_text[7:]
        if explanation_text.startswith("```"):
            explanation_text = explanation_text[3:]
        if explanation_text.endswith("```"):
            explanation_text = explanation_text[:-3]
        explanation_text = explanation_text.strip()

        # Parse JSON response
        try:
            explanation_data = json.loads(explanation_text)
        except json.JSONDecodeError:
            # Try to extract JSON from text if parsing fails
            match = re.search(r"\{.*\}", explanation_text, re.DOTALL)
            if match:
                explanation_data = json.loads(match.group())
            else:
                # Fallback: create a simple explanation
                explanation_data = {
                    "explanation": f"{request.knowledge_level} means you have a {request.knowledge_level.lower()} level of prior knowledge in this subject. This helps us create a study plan that matches your current understanding.",
                    "what_it_means": f"The system will use this level to determine the starting point and pace of your study plan, ensuring the content is appropriate for your background."
                }

        # Validate required fields
        if "explanation" not in explanation_data:
            explanation_data["explanation"] = f"{request.knowledge_level} represents your current level of understanding in this subject."
        if "what_it_means" not in explanation_data:
            explanation_data["what_it_means"] = "The system uses this to create a personalized study plan that matches your knowledge level."

        return BackgroundKnowledgeExplanationResponse(
            success=True,
            knowledge_level=request.knowledge_level,
            explanation=explanation_data["explanation"],
            what_it_means=explanation_data["what_it_means"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating explanation: {str(e)}"
        )

# -------------------------------
# VIDEO VALIDATION API
# -------------------------------
@app.post("/validate-video", response_model=VideoValidationResponse)
def validate_video(request: VideoValidationRequest):
    """
    Validate a YouTube video to check if it's suitable for the study plan.
    Checks relevance, duration, views/likes, and title match.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        # Calculate duration in minutes for easier assessment
        duration_minutes = request.video_metadata.duration_seconds / 60
        
        # Create comprehensive validation prompt
        validation_prompt = f"""You are an educational content validator reviewing a YouTube video for a study plan.

VIDEO METADATA:
Title: {request.video_metadata.title}
Description: {request.video_metadata.description or "Not provided"}
Duration: {duration_minutes:.1f} minutes ({request.video_metadata.duration_seconds} seconds)
Views: {request.video_metadata.view_count or "Not available"}
Likes: {request.video_metadata.like_count or "Not available"}
Channel: {request.video_metadata.channel_name or "Not available"}

STUDY PLAN CONTEXT:
Topic: {request.topic}
Search Query Used: {request.search_query}
Day Context: {request.day_context or "Not specified"}
Learning Objective: {request.learning_objective or "Not specified"}

YOUR TASK - VALIDATE THE VIDEO:

1. **RELEVANCE CHECK**
   - Does the video title and description match the topic?
   - Is the content relevant to the learning objective?
   - Would this video help the student learn about "{request.topic}"?
   - Score relevance from 1-10 (10 = highly relevant, 1 = not relevant)

2. **DURATION CHECK**
   - Is the duration appropriate for educational content?
   - Too short (< 3 minutes): May lack depth
   - Too long (> 60 minutes): May cause attention issues
   - Ideal range: 5-30 minutes for most educational videos
   - Consider: Is the duration reasonable for the complexity of the topic?

3. **QUALITY CHECK (Views/Likes)**
   - Are the view counts and engagement indicators acceptable?
   - Low views (< 1000): May indicate poor quality or outdated content
   - Very high views (> 1M): Usually indicates good quality, but check relevance
   - Likes ratio: If available, check if likes are reasonable relative to views
   - Consider: Newer educational channels may have lower views but good content

4. **TITLE MATCH CHECK**
   - Does the title accurately represent the content?
   - Does it match the search query intent?
   - Is it educational and appropriate?
   - Watch for clickbait titles that don't match content

VALIDATION CRITERIA:
- Video is VALID if:
  * Relevance score >= 7/10
  * Duration is appropriate (3-60 minutes, ideally 5-30)
  * Has reasonable engagement (views > 500 or high-quality channel)
  * Title matches the topic

- Video is INVALID if:
  * Relevance score < 5/10
  * Duration is too short (< 2 minutes) or too long (> 90 minutes)
  * Very low engagement (< 100 views) unless from reputable educational channel
  * Title is misleading or doesn't match content

OUTPUT FORMAT (JSON only, no markdown):
{{
  "is_valid": <true/false>,
  "is_relevant": <true/false>,
  "duration_appropriate": <true/false>,
  "quality_acceptable": <true/false>,
  "title_matches": <true/false>,
  "overall_assessment": "Brief overall assessment (1-2 sentences)",
  "relevance_score": <1-10>,
  "duration_assessment": "Too short|Too long|Appropriate|Ideal",
  "quality_assessment": "Low quality|Moderate quality|Good quality|Excellent quality",
  "recommendations": [
    "Recommendation 1",
    "Recommendation 2"
  ],
  "concerns": [
    "Concern 1 (if any)",
    "Concern 2 (if any)"
  ]
}}

IMPORTANT:
- Be thorough but fair in your assessment
- Consider that educational content may have lower views but still be valuable
- Prioritize relevance over popularity
- Provide specific, actionable recommendations
- If video is invalid, explain why clearly

Return ONLY valid JSON, no additional text or markdown formatting."""

        # Generate validation using Gemini
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=validation_prompt
        )
        validation_text = response.text.strip()

        # Clean markdown formatting if present
        if validation_text.startswith("```json"):
            validation_text = validation_text[7:]
        if validation_text.startswith("```"):
            validation_text = validation_text[3:]
        if validation_text.endswith("```"):
            validation_text = validation_text[:-3]
        validation_text = validation_text.strip()

        # Parse JSON response
        try:
            validation_data = json.loads(validation_text)
        except json.JSONDecodeError:
            # Try to extract JSON from text if parsing fails
            match = re.search(r"\{.*\}", validation_text, re.DOTALL)
            if match:
                validation_data = json.loads(match.group())
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to parse video validation response. Please try again."
                )

        # Validate required fields and set defaults
        required_fields = {
            "is_valid": False,
            "is_relevant": False,
            "duration_appropriate": False,
            "quality_acceptable": False,
            "title_matches": False,
            "overall_assessment": "Video validation completed",
            "relevance_score": 5,
            "duration_assessment": "Unknown",
            "quality_assessment": "Unknown",
            "recommendations": [],
            "concerns": []
        }

        for field, default_value in required_fields.items():
            if field not in validation_data:
                validation_data[field] = default_value

        # Ensure recommendations and concerns are lists
        if not isinstance(validation_data.get("recommendations"), list):
            validation_data["recommendations"] = []
        if not isinstance(validation_data.get("concerns"), list):
            validation_data["concerns"] = []

        return VideoValidationResponse(
            success=True,
            is_valid=validation_data["is_valid"],
            is_relevant=validation_data["is_relevant"],
            duration_appropriate=validation_data["duration_appropriate"],
            quality_acceptable=validation_data["quality_acceptable"],
            title_matches=validation_data["title_matches"],
            overall_assessment=validation_data["overall_assessment"],
            relevance_score=validation_data["relevance_score"],
            duration_assessment=validation_data["duration_assessment"],
            quality_assessment=validation_data["quality_assessment"],
            recommendations=validation_data["recommendations"],
            concerns=validation_data["concerns"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error validating video: {str(e)}"
        )

# -------------------------------
# ALTERNATIVE VIDEO SELECTION API
# -------------------------------
@app.post("/select-alternative-videos", response_model=AlternativeVideoSelectionResponse)
def select_alternative_videos(request: AlternativeVideoSelectionRequest):
    """
    Analyze candidate videos and select the top 10 best alternatives.
    Filters and ranks videos based on relevance, clarity, quality, and educational value.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable.",
        )

    if not request.candidate_videos or len(request.candidate_videos) == 0:
        raise HTTPException(
            status_code=400,
            detail="No candidate videos provided."
        )

    try:
        # Prepare video list for prompt
        videos_list = []
        for idx, video in enumerate(request.candidate_videos, 1):
            duration_minutes = video.duration_seconds / 60 if video.duration_seconds else 0
            videos_list.append({
                "index": idx,
                "video_id": video.video_id,
                "title": video.title,
                "description": video.description or "Not provided",
                "duration_minutes": f"{duration_minutes:.1f}",
                "duration_seconds": video.duration_seconds,
                "views": video.view_count or "Not available",
                "likes": video.like_count or "Not available",
                "channel": video.channel_name or "Not available"
            })

        # Create comprehensive selection prompt
        selection_prompt = f"""You are an educational content curator selecting the best videos from a list of candidates.

STUDY PLAN CONTEXT:
Topic: {request.topic}
Search Query: {request.search_query}
Day Context: {request.day_context or "Not specified"}
Learning Objective: {request.learning_objective or "Not specified"}
Reason for Alternatives: {request.reason_for_alternatives or "Finding best educational videos"}

CANDIDATE VIDEOS TO EVALUATE:
{json.dumps(videos_list, indent=2)}

YOUR TASK - SELECT THE TOP 10 BEST VIDEOS:

Evaluate each video on these criteria:

1. **RELEVANCE** (0-100 points)
   - Does the title/description match the topic?
   - Is it relevant to the learning objective?
   - Would it help the student learn about "{request.topic}"?
   - Higher score = more relevant

2. **CLARITY & EDUCATIONAL QUALITY** (0-100 points)
   - Is the title clear and educational (not clickbait)?
   - Does the description indicate educational content?
   - Is it likely to be well-structured and clear?
   - Higher score = better educational value

3. **QUALITY & ENGAGEMENT** (0-100 points)
   - View counts and engagement metrics
   - Channel reputation (if recognizable educational channel)
   - Recent publication date is a plus
   - Higher score = better quality indicators

4. **DURATION APPROPRIATENESS** (0-100 points)
   - Ideal: 5-30 minutes for most topics
   - Too short (< 3 min): May lack depth
   - Too long (> 60 min): May be overwhelming
   - Higher score = more appropriate duration

5. **OVERALL SCORE** (Weighted average)
   - Relevance: 40% weight
   - Clarity: 30% weight
   - Quality: 20% weight
   - Duration: 10% weight

SELECTION CRITERIA:
- Prioritize educational content over entertainment
- Prefer videos with clear, descriptive titles
- Favor videos from educational channels
- Consider duration appropriateness
- Avoid clickbait or misleading titles
- Prefer videos with reasonable engagement (views > 500, unless from reputable channel)

OUTPUT FORMAT (JSON only, no markdown):
{{
  "selected_videos": [
    {{
      "video_id": "video_id_1",
      "rank": 1,
      "overall_score": 85.5,
      "relevance_score": 90.0,
      "clarity_score": 85.0,
      "quality_score": 80.0,
      "selection_reason": "Highly relevant to topic, clear educational content, good engagement",
      "strengths": ["Excellent relevance", "Clear title", "Good view count"],
      "potential_concerns": []
    }}
  ],
  "selection_criteria": [
    "Relevance to topic and learning objective",
    "Clarity and educational quality",
    "Video quality and engagement metrics",
    "Duration appropriateness"
  ],
  "summary": "Brief summary of selection process (1-2 sentences)"
}}

IMPORTANT REQUIREMENTS:
- Select the TOP 10 videos (or fewer if less than 10 candidates)
- Rank them from best (rank 1) to 10th best (rank 10)
- Calculate scores accurately (0-100 scale)
- Provide specific reasons for each selection
- List key strengths for each video
- Note any potential concerns (if any)
- Be thorough in evaluation - consider all aspects

Return ONLY valid JSON, no additional text or markdown formatting."""

        # Generate selection using Gemini
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=selection_prompt
        )
        selection_text = response.text.strip()

        # Clean markdown formatting if present
        if selection_text.startswith("```json"):
            selection_text = selection_text[7:]
        if selection_text.startswith("```"):
            selection_text = selection_text[3:]
        if selection_text.endswith("```"):
            selection_text = selection_text[:-3]
        selection_text = selection_text.strip()

        # Parse JSON response
        try:
            selection_data = json.loads(selection_text)
        except json.JSONDecodeError:
            # Try to extract JSON from text if parsing fails
            match = re.search(r"\{.*\}", selection_text, re.DOTALL)
            if match:
                selection_data = json.loads(match.group())
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to parse video selection response. Please try again."
                )

        # Validate and process selected videos
        if "selected_videos" not in selection_data:
            raise HTTPException(
                status_code=500,
                detail="AI response missing 'selected_videos' field."
            )

        # Map selected videos back to full metadata
        selected_videos_list = []
        video_metadata_map = {v.video_id: v for v in request.candidate_videos}

        for selected in selection_data["selected_videos"]:
            video_id = selected.get("video_id")
            if video_id not in video_metadata_map:
                continue  # Skip if video not found in original list

            # Ensure all required fields have defaults
            selected_video = SelectedAlternativeVideo(
                video_metadata=video_metadata_map[video_id],
                rank=selected.get("rank", 0),
                overall_score=float(selected.get("overall_score", 0)),
                relevance_score=float(selected.get("relevance_score", 0)),
                clarity_score=float(selected.get("clarity_score", 0)),
                quality_score=float(selected.get("quality_score", 0)),
                selection_reason=selected.get("selection_reason", "Selected as alternative"),
                strengths=selected.get("strengths", []),
                potential_concerns=selected.get("potential_concerns", [])
            )
            selected_videos_list.append(selected_video)

        # Sort by rank to ensure proper ordering
        selected_videos_list.sort(key=lambda x: x.rank)

        # Limit to top 10
        selected_videos_list = selected_videos_list[:10]

        # Ensure selection_criteria and summary exist
        selection_criteria = selection_data.get("selection_criteria", [
            "Relevance to topic",
            "Educational quality",
            "Video engagement",
            "Duration appropriateness"
        ])
        summary = selection_data.get("summary", f"Selected {len(selected_videos_list)} best videos from {len(request.candidate_videos)} candidates.")

        return AlternativeVideoSelectionResponse(
            success=True,
            topic=request.topic,
            total_candidates=len(request.candidate_videos),
            selected_videos=selected_videos_list,
            selection_criteria=selection_criteria,
            summary=summary
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error selecting alternative videos: {str(e)}"
        )

# -------------------------------
# PARTIAL PLAN REGENERATION API
# -------------------------------
@app.post("/update-plan-partial", response_model=PartialPlanUpdateResponse)
def update_plan_partial(request: PartialPlanUpdateRequest, db: Session = Depends(get_db)):
    """
    Partially regenerate a study plan when user edits specific sections.
    Only regenerates affected parts (duration, difficulty, topic, or weekly section).
    Keeps all other parts unchanged.
    """
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        # 1. Try finding in GeneratedStudyPlan (Standard Plan)
        existing_plan = db.query(GeneratedStudyPlan).filter(
            GeneratedStudyPlan.id == request.plan_id,
            GeneratedStudyPlan.student_register_no == request.student_register_no
        ).first()

        plan_type = "generated"
        plan_record = existing_plan

        # 2. If not found, try AIStudyPlan (Quick Plan)
        if not existing_plan:
            existing_plan = db.query(AIStudyPlan).filter(
                AIStudyPlan.id == request.plan_id,
                AIStudyPlan.student_register_no == request.student_register_no
            ).first()
            if existing_plan:
                plan_type = "ai_study"
                plan_record = existing_plan
            else:
                 raise HTTPException(
                    status_code=404,
                    detail="Study plan not found or access denied."
                )

        # Parse the existing plan data
        if plan_type == "generated":
            existing_plan_data = json.loads(plan_record.plan_data)
            subject = plan_record.subject
            goal = plan_record.goal
            available_time = plan_record.available_time
            knowledge = plan_record.background_knowledge
        else:
            # AIStudyPlan stores content in plan_content (usually JSON string now)
            try:
                existing_plan_data = json.loads(plan_record.plan_content)
            except:
                # If it's raw text/markdown, we might not be able to structured edit it easily
                # But let's try to proceed if it looks like JSON
                raise HTTPException(status_code=400, detail="Cannot partially update this plan format.")
            
            subject = plan_record.subject
            goal = plan_record.topic
            available_time = f"{plan_record.hours} hours"
            knowledge = plan_record.priority

        # Validate edit_type
        valid_edit_types = ["duration", "difficulty", "topic", "weekly_section"]
        if request.edit_type not in valid_edit_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid edit_type. Must be one of: {', '.join(valid_edit_types)}"
            )

        # Create prompt based on edit type
        if request.edit_type == "duration":
            # User changed study duration (e.g., from 4 weeks to 6 weeks)
            prompt = f"""You are updating a study plan. The user has changed the study duration.

ORIGINAL PLAN:
Subject: {subject}
Goal: {goal}
Original Duration: {existing_plan_data.get('duration_weeks', 'N/A')} weeks
Available Time: {available_time}
Background Knowledge: {knowledge}

CURRENT PLAN STRUCTURE:
{json.dumps(existing_plan_data, indent=2)}

CHANGE REQUESTED:
New Duration: {request.new_value} weeks

YOUR TASK:
- Adjust the plan to fit the new duration ({request.new_value} weeks)
- If duration increased: Add more weekly goals and daily tasks, maintaining quality
- If duration decreased: Condense content, remove less critical parts, keep essential learning
- Keep the same subject, goal, and learning approach
- Maintain Bloom's Taxonomy progression
- Update weekly_goals and daily_tasks to match new duration
- Keep metacognitive_strategies and study_tips mostly the same (minor adjustments if needed)

OUTPUT: Return the COMPLETE updated plan in the same JSON format, with only duration-related changes."""

        elif request.edit_type == "difficulty":
            # User changed difficulty level (e.g., from "Intermediate" to "Advanced")
            prompt = f"""You are updating a study plan. The user has changed the difficulty level.

ORIGINAL PLAN:
Subject: {subject}
Goal: {goal}
Duration: {existing_plan_data.get('duration_weeks', 'N/A')} weeks
Available Time: {available_time}
Original Background Knowledge: {knowledge}

CURRENT PLAN STRUCTURE:
{json.dumps(existing_plan_data, indent=2)}

CHANGE REQUESTED:
New Difficulty/Background Knowledge Level: {request.new_value}

YOUR TASK:
- Adjust the plan to match the new difficulty level ({request.new_value})
- If difficulty increased: Add more advanced concepts, deeper analysis, higher Bloom's levels
- If difficulty decreased: Simplify concepts, add more foundational content, more scaffolding
- Adjust daily tasks to match new difficulty
- Update learning objectives to reflect new level
- Keep the same subject, goal, and duration
- Maintain weekly structure, but adjust content depth
- Update YouTube search queries if needed to match new difficulty

OUTPUT: Return the COMPLETE updated plan in the same JSON format, with only difficulty-related changes."""

        elif request.edit_type == "topic":
            # User changed the topic/subject
            prompt = f"""You are updating a study plan. The user has changed the topic/subject.

ORIGINAL PLAN:
Original Subject: {subject}
Goal: {goal}
Duration: {existing_plan_data.get('duration_weeks', 'N/A')} weeks
Available Time: {available_time}
Background Knowledge: {knowledge}

CURRENT PLAN STRUCTURE:
{json.dumps(existing_plan_data, indent=2)}

CHANGE REQUESTED:
New Topic/Subject: {request.new_value}

YOUR TASK:
- Change the subject to "{request.new_value}"
- Regenerate weekly goals and daily tasks for the new topic
- Keep the same duration, goal structure, and learning approach
- Maintain Bloom's Taxonomy progression
- Update YouTube search queries to match new topic
- Keep metacognitive_strategies and study_tips (they're topic-agnostic)
- Ensure the plan is appropriate for the background knowledge level

OUTPUT: Return the COMPLETE updated plan in the same JSON format, with topic-related changes."""

        elif request.edit_type == "weekly_section":
            # User edited a specific weekly section
            week_number = request.edit_context.get("week") if request.edit_context else None
            new_weekly_content = request.edit_context.get("new_content") if request.edit_context else None
            
            if not week_number:
                raise HTTPException(
                    status_code=400,
                    detail="For weekly_section edits, edit_context must include 'week' number."
                )

            prompt = f"""You are updating a study plan. The user has edited a specific weekly section.

ORIGINAL PLAN:
Subject: {subject}
Goal: {goal}
Duration: {existing_plan_data.get('duration_weeks', 'N/A')} weeks
Available Time: {available_time}
Background Knowledge: {knowledge}

CURRENT PLAN STRUCTURE:
{json.dumps(existing_plan_data, indent=2)}

CHANGE REQUESTED:
Week {week_number} - User wants to change: {request.new_value}
{f"New weekly content provided: {json.dumps(new_weekly_content, indent=2)}" if new_weekly_content else ""}

YOUR TASK:
- Update ONLY Week {week_number} based on the user's request
- Adjust the weekly goal, learning outcomes, and assessment method for that week
- Update daily tasks for that week to align with the new weekly goal
- Ensure Week {week_number} connects properly with Week {week_number - 1} (if exists) and Week {week_number + 1} (if exists)
- Keep ALL other weeks completely unchanged
- Keep subject, goal, duration, metacognitive_strategies, and study_tips unchanged
- Only modify the specified week and its daily tasks

OUTPUT: Return the COMPLETE plan in the same JSON format, with ONLY Week {week_number} and its daily tasks changed."""

        # Generate updated plan using Gemini
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=prompt
        )
        updated_text = response.text.strip()

        # Clean markdown formatting
        if updated_text.startswith("```json"):
            updated_text = updated_text[7:]
        if updated_text.startswith("```"):
            updated_text = updated_text[3:]
        if updated_text.endswith("```"):
            updated_text = updated_text[:-3]
        updated_text = updated_text.strip()

        # Parse updated plan
        try:
            updated_plan_data = json.loads(updated_text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", updated_text, re.DOTALL)
            if match:
                updated_plan_data = json.loads(match.group())
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to parse updated plan response. Please try again."
                )

        # Validate required fields
        required_fields = ["subject", "goal", "duration_weeks", "weekly_goals", "daily_tasks"]
        for field in required_fields:
            if field not in updated_plan_data:
                raise HTTPException(
                    status_code=500,
                    detail=f"Updated plan missing required field: {field}"
                )

        # Determine what changed
        changes_made = []
        unchanged_sections = []

        if request.edit_type == "duration":
            old_duration = existing_plan_data.get("duration_weeks")
            new_duration = updated_plan_data.get("duration_weeks")
            changes_made.append(f"Duration changed from {old_duration} weeks to {new_duration} weeks")
            changes_made.append("Weekly goals and daily tasks adjusted to match new duration")
            unchanged_sections.append("Subject and goal remain unchanged")
            unchanged_sections.append("Metacognitive strategies and study tips remain unchanged")

        elif request.edit_type == "difficulty":
            changes_made.append(f"Difficulty level adjusted to {request.new_value}")
            changes_made.append("Daily tasks and learning objectives updated for new difficulty")
            unchanged_sections.append("Subject, goal, and duration remain unchanged")
            unchanged_sections.append("Weekly structure maintained")

        elif request.edit_type == "topic":
            old_subject = existing_plan_data.get("subject")
            new_subject = updated_plan_data.get("subject")
            changes_made.append(f"Topic changed from {old_subject} to {new_subject}")
            changes_made.append("Weekly goals and daily tasks regenerated for new topic")
            unchanged_sections.append("Duration and learning approach remain unchanged")
            unchanged_sections.append("Metacognitive strategies remain unchanged")

        elif request.edit_type == "weekly_section":
            week_num = request.edit_context.get("week") if request.edit_context else "?"
            changes_made.append(f"Week {week_num} updated based on user request")
            changes_made.append(f"Daily tasks for Week {week_num} adjusted accordingly")
            unchanged_sections.append("All other weeks remain unchanged")
            unchanged_sections.append("Subject, goal, and overall structure remain unchanged")

        # Save updated plan to database
        if plan_type == "generated":
            updated_plan = GeneratedStudyPlan(
                student_register_no=request.student_register_no,
                subject=updated_plan_data.get("subject", subject),
                goal=updated_plan_data.get("goal", goal),
                available_time=available_time,
                background_knowledge=knowledge,
                plan_data=json.dumps(updated_plan_data),
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                original_plan_id=request.plan_id
            )
        else:
             # AIStudyPlan
             new_hours = 0.0
             try:
                new_hours = float(request.new_value) if request.edit_type == "duration" else float(plan_record.hours)
             except:
                new_hours = float(plan_record.hours)

             updated_plan = AIStudyPlan(
                student_register_no=request.student_register_no,
                subject=updated_plan_data.get("subject", subject),
                topic=updated_plan_data.get("goal", goal),
                priority=knowledge,
                hours=new_hours,
                plan_content=json.dumps(updated_plan_data),
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )

        db.add(updated_plan)
        db.commit()
        db.refresh(updated_plan)

        # Convert to Pydantic model
        updated_plan_model = GeneratedStudyPlanSchema(**updated_plan_data)

        return PartialPlanUpdateResponse(
            success=True,
            message=f"Plan partially updated: {request.edit_type} changed",
            updated_plan=updated_plan_model,
            changes_made=changes_made,
            unchanged_sections=unchanged_sections,
            updated_plan_id=updated_plan.id
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error updating plan partially: {str(e)}"
        )

# -------------------------------
# RANDOM QUIZ API
# -------------------------------
@app.get("/summaries-count/{register_no}")
def get_summaries_count(register_no: str, db: Session = Depends(get_db)):
    """
    Get the count of available summaries for a student.
    """
    # Count summaries for the specific student
    count = db.query(Summary).filter(
        Summary.student_register_no == register_no
    ).count()
    
    # Also count "unknown" summaries (for cases where images were processed before login)
    unknown_count = db.query(Summary).filter(
        Summary.student_register_no == "unknown"
    ).count()
    
    # Get valid summaries (with non-empty descriptions)
    valid_summaries = db.query(Summary).filter(
        Summary.student_register_no == register_no,
        Summary.description.isnot(None),
        Summary.description != ""
    ).count()
    
    valid_unknown = db.query(Summary).filter(
        Summary.student_register_no == "unknown",
        Summary.description.isnot(None),
        Summary.description != ""
    ).count()
    
    total_valid = valid_summaries + valid_unknown
    
    return {
        "student_summaries": count,
        "unknown_summaries": unknown_count,
        "valid_summaries": valid_summaries,
        "valid_unknown": valid_unknown,
        "total_valid": total_valid
    }

@app.get("/summaries/{register_no}")
def get_summaries(register_no: str, db: Session = Depends(get_db)):
    """
    Get all summaries for a student with details to verify they're stored.
    """
    # Get summaries for the specific student
    summaries = db.query(Summary).filter(
        Summary.student_register_no == register_no
    ).order_by(Summary.id.desc()).limit(20).all()
    
    # Also get "unknown" summaries
    unknown_summaries = db.query(Summary).filter(
        Summary.student_register_no == "unknown"
    ).order_by(Summary.id.desc()).limit(20).all()
    
    result = {
        "student_summaries": [
            {
                "id": s.id,
                "student_register_no": s.student_register_no,
                "image_name": s.image_name,
                "has_description": bool(s.description and s.description.strip()),
                "description_length": len(s.description) if s.description else 0,
                "description_preview": (s.description[:100] + "...") if s.description and len(s.description) > 100 else (s.description or "No description")
            }
            for s in summaries
        ],
        "unknown_summaries": [
            {
                "id": s.id,
                "student_register_no": s.student_register_no,
                "image_name": s.image_name,
                "has_description": bool(s.description and s.description.strip()),
                "description_length": len(s.description) if s.description else 0,
                "description_preview": (s.description[:100] + "...") if s.description and len(s.description) > 100 else (s.description or "No description")
            }
            for s in unknown_summaries
        ],
        "total_student": len(summaries),
        "total_unknown": len(unknown_summaries),
        "total": len(summaries) + len(unknown_summaries)
    }
    
    return result

# ------------------------------------------------------------
# DEBUG: Inspect summaries by student (no auth, do not expose in prod)
# ------------------------------------------------------------
@app.get("/debug/summaries")
def debug_summaries(register_no: str = "", db: Session = Depends(get_db)):
    """
    Debug helper to inspect summaries. Not for production use.
    """
    reg = register_no.strip()
    summaries = (
        db.query(Summary)
        .filter(Summary.student_register_no == reg)
        .order_by(Summary.id.desc())
        .limit(20)
        .all()
        if reg
        else []
    )
    unknown = (
        db.query(Summary)
        .filter(Summary.student_register_no == "unknown")
        .order_by(Summary.id.desc())
        .limit(20)
        .all()
    )
    any_summaries = (
        db.query(Summary).order_by(Summary.id.desc()).limit(5).all()
    )

    def to_view(items):
        return [
            {
                "id": s.id,
                "student_register_no": s.student_register_no,
                "image_name": s.image_name,
                "has_description": bool(s.description and s.description.strip()),
                "description_len": len(s.description) if s.description else 0,
                "description_preview": (s.description[:120] + "...") if s.description and len(s.description) > 120 else (s.description or ""),
            }
            for s in items
        ]

    return {
        "student_register_no": reg or None,
        "student_summaries": to_view(summaries),
        "unknown_summaries": to_view(unknown),
        "any_recent": to_view(any_summaries),
    }

# -------------------------------
# ANALYTICS API
# -------------------------------
@app.get("/analytics/{register_no}", response_model=AnalyticsResponse)
def get_analytics(register_no: str, db: Session = Depends(get_db)):
    """
    Get comprehensive analytics for a student.
    """
    try:
        # Get all tasks
        all_tasks = db.query(StudyTask).filter(
            StudyTask.student_register_no == register_no
        ).all()

        # Calculate performance metrics
        total_tasks = len(all_tasks)
        completed_tasks = len([t for t in all_tasks if t.completed == 1])
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        total_hours = sum([float(t.hours or 0) for t in all_tasks if t.completed == 1])
        
        # Get study dates
        study_dates = set()
        for task in all_tasks:
            if task.completed == 1:
                study_dates.add(task.study_date)
        
        total_study_days = len(study_dates)
        
        # Calculate average hours per day (last 30 days)
        thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        recent_tasks = [t for t in all_tasks if t.study_date >= thirty_days_ago and t.completed == 1]
        recent_hours = sum([float(t.hours or 0) for t in recent_tasks])
        average_hours_per_day = recent_hours / 30 if recent_hours > 0 else 0

        # Get streak
        streak_record = db.query(StudyStreak).filter(
            StudyStreak.student_register_no == register_no
        ).first()
        
        current_streak = streak_record.current_streak if streak_record else 0
        longest_streak = streak_record.longest_streak if streak_record else 0

        # Total quiz attempts
        total_quiz_attempts = db.query(QuizAttempt).filter(QuizAttempt.student_register_no == register_no).count()

        performance = PerformanceMetrics(
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            completion_rate=round(completion_rate, 2),
            total_hours_studied=round(total_hours, 2),
            average_hours_per_day=round(average_hours_per_day, 2),
            current_streak=current_streak,
            longest_streak=longest_streak,
            total_study_days=total_study_days,
            total_quiz_attempts=total_quiz_attempts
        )

        # Subject performance (tasks only)
        subject_map = {}
        for task in all_tasks:
            subject = task.subject or "Unknown"
            if subject not in subject_map:
                subject_map[subject] = {"total": 0, "completed": 0, "hours": 0.0}
            
            subject_map[subject]["total"] += 1
            if task.completed == 1:
                subject_map[subject]["completed"] += 1
                subject_map[subject]["hours"] += float(task.hours or 0)

        subject_performance = []
        for subject, data in subject_map.items():
            completion_rate_subj = (data["completed"] / data["total"] * 100) if data["total"] > 0 else 0
            subject_performance.append(SubjectPerformance(
                subject=subject,
                total_tasks=data["total"],
                completed_tasks=data["completed"],
                completion_rate=round(completion_rate_subj, 2),
                hours_studied=round(data["hours"], 2)
            ))

        # Weekly progress (last 8 weeks) - tasks only
        weekly_progress = []
        for i in range(8):
            week_end = (datetime.now() - timedelta(days=i*7)).strftime("%Y-%m-%d")
            week_start = (datetime.now() - timedelta(days=(i+1)*7)).strftime("%Y-%m-%d")
            
            week_tasks = [t for t in all_tasks if week_start <= t.study_date <= week_end and t.completed == 1]
            week_hours = sum([float(t.hours or 0) for t in week_tasks])
            
            weekly_progress.append(WeeklyProgress(
                week_start=week_start,
                week_end=week_end,
                tasks_completed=len(week_tasks),
                hours_studied=round(week_hours, 2)
            ))

        weekly_progress.reverse()  # Oldest to newest

        # Quiz analytics
        quiz_attempts_qs = (
            db.query(QuizAttempt)
            .filter(QuizAttempt.student_register_no == register_no)
            .order_by(QuizAttempt.created_at.desc())
            .limit(10)
            .all()
        )

        quiz_attempts_view = [
            QuizAttemptAnalytics(
                id=qa.id,
                score=qa.correct_answers,
                total_questions=qa.total_questions,
                completed_at=qa.created_at,
                percentage=float(qa.score),
            )
            for qa in quiz_attempts_qs
        ]

        recent_quiz_scores = [int(qa.score) for qa in quiz_attempts_qs[:5]]

        return AnalyticsResponse(
            success=True,
            performance=performance,
            subject_performance=subject_performance,
            weekly_progress=weekly_progress,
            quiz_attempts=quiz_attempts_view,
            recent_quiz_scores=recent_quiz_scores,
            total_quiz_attempts=total_quiz_attempts
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching analytics: {str(e)}"
        )

# -------------------------------
# STREAK TRACKING API
# -------------------------------
@app.get("/streak/{register_no}", response_model=StreakResponse)
def get_streak(register_no: str, db: Session = Depends(get_db)):
    """
    Get current streak information for a student.
    """
    streak_record = db.query(StudyStreak).filter(
        StudyStreak.student_register_no == register_no
    ).first()

    if not streak_record:
        # Create new streak record
        streak_record = StudyStreak(
            student_register_no=register_no,
            current_streak=0,
            longest_streak=0,
            total_study_days=0,
            updated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        db.add(streak_record)
        db.commit()
        db.refresh(streak_record)

    return StreakResponse(
        success=True,
        current_streak=streak_record.current_streak,
        longest_streak=streak_record.longest_streak,
        last_study_date=streak_record.last_study_date,
        total_study_days=streak_record.total_study_days
    )

@app.post("/update-streak/{register_no}", response_model=StreakResponse)
def update_streak(register_no: str, db: Session = Depends(get_db)):
    """
    Update streak when a task is completed.
    Called automatically when a task is marked as complete.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    streak_record = db.query(StudyStreak).filter(
        StudyStreak.student_register_no == register_no
    ).first()

    if not streak_record:
        # Create new streak record
        streak_record = StudyStreak(
            student_register_no=register_no,
            current_streak=1,
            longest_streak=1,
            last_study_date=today,
            total_study_days=1,
            updated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        db.add(streak_record)
    else:
        # Update streak logic
        last_date = streak_record.last_study_date
        
        if last_date == today:
            # Already counted today
            pass
        elif last_date == yesterday:
            # Consecutive day - increment streak
            streak_record.current_streak += 1
            streak_record.last_study_date = today
            streak_record.total_study_days += 1
        else:
            # Streak broken - reset to 1
            streak_record.current_streak = 1
            streak_record.last_study_date = today
            streak_record.total_study_days += 1

        # Update longest streak if needed
        if streak_record.current_streak > streak_record.longest_streak:
            streak_record.longest_streak = streak_record.current_streak

        streak_record.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db.commit()
    db.refresh(streak_record)

    return StreakResponse(
        success=True,
        current_streak=streak_record.current_streak,
        longest_streak=streak_record.longest_streak,
        last_study_date=streak_record.last_study_date,
        total_study_days=streak_record.total_study_days
    )
