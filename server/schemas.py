from pydantic import BaseModel, EmailStr
from typing import Optional, List


# -------------------------------
# STUDENT SCHEMAS
# -------------------------------
class StudentBase(BaseModel):
    name: str
    parent_name: str
    register_no: str
    student_class: str
    email: Optional[EmailStr] = None  # Optional email for reminders


class StudentCreate(StudentBase):
    password: str


class StudentUpdate(BaseModel):
    name: Optional[str] = None
    parent_name: Optional[str] = None
    register_no: Optional[str] = None
    student_class: Optional[str] = None
    password: Optional[str] = None
    email: Optional[EmailStr] = None  # Optional email for reminders


class ParentBase(BaseModel):
    parent_name: str
    phone_number: str
    email: EmailStr


class ParentCreate(ParentBase):
    password: str


class ParentUpdate(BaseModel):
    parent_name: Optional[str] = None
    phone_number: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

# -------------------------------
# TOKEN SCHEMA
# -------------------------------
class Token(BaseModel):
    access_token: str
    token_type: str
class SummaryBase(BaseModel):
    student_register_no: str
    image_name: str
    description: Optional[str] = None


class SummaryCreate(SummaryBase):
    image_data: bytes  # actual image bytes stored in DB


class SummaryResponse(SummaryBase):
    
    id: int

    class Config:
        orm_mode = True


# -------------------------------
# QUIZ FROM SUMMARY SCHEMAS
# -------------------------------
class QuizQuestion(BaseModel):
    question: str
    options: List[str]
    answer: str
    source_sentence: Optional[str] = None


class QuizFromSummaryRequest(BaseModel):
    summary_text: Optional[str] = None
    summary_id: Optional[int] = None
    num_questions: int = 5


class QuizFromSummaryResponse(BaseModel):
    success: bool
    summary_id: Optional[int] = None
    questions: List[QuizQuestion]
    message: Optional[str] = None


# -------------------------------
# QUIZ ATTEMPT SCHEMAS
# -------------------------------
class QuizAttemptCreate(BaseModel):
    student_register_no: str
    summary_id: Optional[int] = None
    correct_answers: int
    total_questions: int


class QuizAttemptResponse(BaseModel):
    id: int
    student_register_no: str
    summary_id: Optional[int] = None
    correct_answers: int
    total_questions: int
    score: int
    created_at: str

    class Config:
        orm_mode = True
class StudyPlanCreate(BaseModel):
    student_register_no: str
    subject: str
    priority: int
    study_date: str
    study_time: str

class StudyPlanResponse(BaseModel):
    id: int
    student_register_no: str
    subject: str
    priority: int
    study_date: str
    study_time: str
    created_at: str

    class Config:
        orm_mode = True

# -------------------------------
# STUDY TASKS (manual tasks)
# -------------------------------
class StudyTaskCreate(BaseModel):
    student_register_no: str
    subject: str
    topic: str
    hours: float
    study_date: str  # YYYY-MM-DD
    study_time: str  # HH:MM


class StudyTaskResponse(BaseModel):
    id: int
    student_register_no: str
    subject: str
    topic: str
    hours: float
    study_date: str
    study_time: str
    completed: int = 0
    created_at: str

    class Config:
        orm_mode = True

# -------------------------------
# AI-GENERATED STUDY PLAN SCHEMAS
# -------------------------------
class StudyPlanGenerationRequest(BaseModel):
    student_register_no: str
    subject: str
    goal: str  # Learning goal/objective
    available_time: str  # e.g., "2 hours per day", "10 hours per week"
    background_knowledge: str  # Current knowledge level/background

class DailyTask(BaseModel):
    day: int
    date: str
    tasks: list[str]
    youtube_search_query: str
    learning_objective: str
    bloom_taxonomy_level: str  # Remember, Understand, Apply, Analyze, Evaluate, Create

class WeeklyGoal(BaseModel):
    week: int
    goal_description: str
    learning_outcomes: list[str]
    assessment_method: str

class GeneratedStudyPlan(BaseModel):
    subject: str
    goal: str
    duration_weeks: int
    weekly_goals: list[WeeklyGoal]
    daily_tasks: list[DailyTask]
    metacognitive_strategies: list[str]
    study_tips: list[str]

class StudyPlanGenerationResponse(BaseModel):
    success: bool
    message: str
    study_plan: GeneratedStudyPlan
    plan_id: Optional[int] = None

# -------------------------------
# STUDY PLAN CRITIQUE SCHEMAS
# -------------------------------
class CritiqueIssue(BaseModel):
    issue_type: str  # e.g., "difficulty", "sequencing", "missing_explanation", "workload", "pacing"
    severity: str  # "low", "medium", "high"
    description: str
    location: str  # e.g., "Week 1, Day 3" or "Daily Task 5"
    recommended_fix: str

class StudyPlanCritiqueRequest(BaseModel):
    plan_id: int  # ID of the generated study plan to critique
    student_register_no: str  # For validation

class StudyPlanCritiqueResponse(BaseModel):
    success: bool
    message: str
    overall_assessment: str  # Overall quality assessment
    issues_found: list[CritiqueIssue]
    learning_theory_violations: list[str]  # Specific theory violations
    recommendations: list[str]  # High-level recommendations
    is_plan_acceptable: bool  # Whether the plan needs revision

# -------------------------------
# IMPROVED STUDY PLAN SCHEMAS
# -------------------------------
class ImprovedStudyPlanRequest(BaseModel):
    plan_id: int  # ID of the original generated study plan
    student_register_no: str  # For validation
    critique_id: Optional[int] = None  # Optional: if critique was saved separately

class ImprovedStudyPlanResponse(BaseModel):
    success: bool
    message: str
    improved_plan: GeneratedStudyPlan  # The revised study plan
    improvements_made: list[str]  # Summary of what was improved
    original_plan_id: int
    improved_plan_id: Optional[int] = None  # ID if saved to database

# -------------------------------
# BACKGROUND KNOWLEDGE EXPLANATION SCHEMAS
# -------------------------------
class BackgroundKnowledgeExplanationRequest(BaseModel):
    knowledge_level: str  # e.g., "Beginner", "Intermediate", "Expert", "Advanced", etc.

class BackgroundKnowledgeExplanationResponse(BaseModel):
    success: bool
    knowledge_level: str
    explanation: str  # Simple, clear explanation of what the level means
    what_it_means: str  # How the system interprets this level

# -------------------------------
# VIDEO VALIDATION SCHEMAS
# -------------------------------
class YouTubeVideoMetadata(BaseModel):
    video_id: str
    title: str
    description: Optional[str] = None
    duration_seconds: int  # Duration in seconds
    view_count: Optional[int] = None
    like_count: Optional[int] = None
    channel_name: Optional[str] = None
    published_at: Optional[str] = None
    thumbnail_url: Optional[str] = None

class VideoValidationRequest(BaseModel):
    video_metadata: YouTubeVideoMetadata
    topic: str  # The topic/subject the video should match
    search_query: str  # The original search query used
    day_context: Optional[str] = None  # Context from study plan (e.g., "Day 3: Introduction to Algebra")
    learning_objective: Optional[str] = None  # What the student should learn from this video

class VideoValidationResponse(BaseModel):
    success: bool
    is_valid: bool  # Overall validation result
    is_relevant: bool  # Is the video relevant to the topic?
    duration_appropriate: bool  # Is the duration reasonable?
    quality_acceptable: bool  # Are views/likes good enough?
    title_matches: bool  # Does the title match the topic?
    overall_assessment: str  # Overall assessment of the video
    relevance_score: int  # Score from 1-10 for relevance
    duration_assessment: str  # Assessment of duration (e.g., "Too short", "Appropriate", "Too long")
    quality_assessment: str  # Assessment of video quality based on engagement
    recommendations: list[str]  # Recommendations (e.g., "Use this video", "Find alternative")
    concerns: list[str]  # Any concerns about the video

# -------------------------------
# ALTERNATIVE VIDEO SELECTION SCHEMAS
# -------------------------------
class AlternativeVideoCandidate(BaseModel):
    video_metadata: YouTubeVideoMetadata
    rank_score: Optional[float] = None  # Will be calculated by AI

class AlternativeVideoSelectionRequest(BaseModel):
    candidate_videos: list[YouTubeVideoMetadata]  # List of candidate videos from YouTube API
    topic: str  # The topic/subject the videos should match
    search_query: str  # The original search query used
    day_context: Optional[str] = None  # Context from study plan
    learning_objective: Optional[str] = None  # What the student should learn
    reason_for_alternatives: Optional[str] = None  # Why alternatives are needed (e.g., "Main video invalid", "Low quality")

class SelectedAlternativeVideo(BaseModel):
    video_metadata: YouTubeVideoMetadata
    rank: int  # Ranking position (1 = best)
    overall_score: float  # Overall score from 0-100
    relevance_score: float  # Relevance score from 0-100
    clarity_score: float  # Clarity/educational quality score from 0-100
    quality_score: float  # Quality score based on engagement from 0-100
    selection_reason: str  # Why this video was selected
    strengths: list[str]  # Key strengths of this video
    potential_concerns: list[str]  # Any concerns (if any)

class AlternativeVideoSelectionResponse(BaseModel):
    success: bool
    topic: str
    total_candidates: int  # Total number of candidate videos analyzed
    selected_videos: list[SelectedAlternativeVideo]  # Top 10 (or fewer) selected videos
    selection_criteria: list[str]  # Criteria used for selection
    summary: str  # Brief summary of the selection process

# -------------------------------
# PARTIAL PLAN REGENERATION SCHEMAS
# -------------------------------
class PartialPlanUpdateRequest(BaseModel):
    plan_id: int  # ID of the plan to update
    student_register_no: str  # For validation
    edit_type: str  # "duration", "difficulty", "topic", "weekly_section"
    new_value: str  # New value for the edited field
    edit_context: Optional[dict] = None  # Additional context (e.g., which week for weekly_section edits)
    # For weekly_section: edit_context should include {"week": 1, "new_content": {...}}

class PartialPlanUpdateResponse(BaseModel):
    success: bool
    message: str
    updated_plan: GeneratedStudyPlan  # Updated plan with only affected parts changed
    changes_made: list[str]  # List of what was changed
    unchanged_sections: list[str]  # List of sections that remained unchanged
    updated_plan_id: Optional[int] = None  # ID if saved as new version

# -------------------------------
# ANALYTICS SCHEMAS
# -------------------------------
class PerformanceMetrics(BaseModel):
    total_tasks: int
    completed_tasks: int
    completion_rate: float
    total_hours_studied: float
    average_hours_per_day: float
    current_streak: int
    longest_streak: int
    total_study_days: int
    total_quiz_attempts: int

class SubjectPerformance(BaseModel):
    subject: str
    total_tasks: int
    completed_tasks: int
    completion_rate: float
    hours_studied: float

class WeeklyProgress(BaseModel):
    week_start: str  # YYYY-MM-DD
    week_end: str  # YYYY-MM-DD
    tasks_completed: int
    hours_studied: float

class QuizAttemptAnalytics(BaseModel):
    id: int
    score: int
    total_questions: int
    completed_at: str
    percentage: float

class AnalyticsResponse(BaseModel):
    success: bool
    performance: PerformanceMetrics
    subject_performance: list[SubjectPerformance]
    weekly_progress: list[WeeklyProgress]  # Last 8 weeks
    quiz_attempts: list[QuizAttemptAnalytics] = []
    recent_quiz_scores: list[int] = []
    total_quiz_attempts: int = 0

# -------------------------------
# STREAK SCHEMAS
# -------------------------------
class StreakResponse(BaseModel):
    success: bool
    current_streak: int
    longest_streak: int
    last_study_date: Optional[str] = None
    total_study_days: int


# -------------------------------
# AI STUDY PLANNER (New Feature)
# -------------------------------
class AIStudyPlanCreate(BaseModel):
    student_register_no: str
    subject: str
    topic: str
    priority: str
    hours: float

class AIStudyPlanResponse(BaseModel):
    id: int
    subject: str
    topic: str
    priority: str
    hours: float
    plan_content: str
    created_at: str

    class Config:
        orm_mode = True

# -------------------------------
# QUIZ FROM TOPIC SCHEMAS (New)
# -------------------------------
class QuizFromTopicRequest(BaseModel):
    subject: str
    topic: str
    level: str = "Intermediate"
    num_questions: int = 5

class QuizFromTopicResponse(BaseModel):
    success: bool
    subject: str
    topic: str
    questions: List[QuizQuestion]
    message: Optional[str] = None