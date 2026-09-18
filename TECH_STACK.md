# SmartStudy AI - Technology Stack


## Frontend Technologies

### Core Framework
- **React** (v19.2.0) - JavaScript library for building user interfaces
- **React DOM** (v19.2.0) - React renderer for the web
- **React Router DOM** (v7.9.5) - Client-side routing for React applications

### UI Libraries & Styling
- **Bootstrap** (v5.3.8) - CSS framework for responsive design
- **React Bootstrap** (v2.10.10) - Bootstrap components built with React
- **Bootstrap Icons** (v1.13.1) - Icon library
- **React Icons** (v5.5.0) - Popular icons library for React
- **Animate.css** (v4.1.1) - CSS animation library

### HTTP Client
- **Axios** (v1.13.2) - Promise-based HTTP client for API requests

### Development Tools
- **React Scripts** (v5.0.1) - Create React App build tools
- **Web Vitals** (v2.1.4) - Web performance metrics




## Backend Technologies

### Web Framework
- **FastAPI** (v0.104.1) - Modern, fast Python web framework for building APIs
- **Uvicorn** (v0.24.0) - ASGI server for running FastAPI applications

### Database & ORM
- **SQLAlchemy** (v2.0.23) - Python SQL toolkit and Object-Relational Mapping (ORM)
- **SQLite** - Lightweight, file-based database (built-in with Python)

### Authentication & Security
- **Python-JOSE** (v3.3.0) - JSON Web Token (JWT) implementation
  - Includes cryptography extensions for secure token handling
- **Passlib** (v1.7.4) - Password hashing library
  - Uses bcrypt for secure password hashing

### Data Validation
- **Pydantic** (v2.5.0) - Data validation using Python type annotations
  - Includes email validation support

### File Handling
- **Python-multipart** (v0.0.6) - Library for handling multipart/form-data (file uploads)
- **Pillow** (v10.1.0) - Python Imaging Library (PIL) for image processing
- **Pytesseract** (v0.3.10) - Python wrapper for Tesseract OCR engine

### AI/ML Integration
- **Google Generative AI** (v0.3.2) - Google's Gemini AI API client
  - **Gemini 2.5 Flash** model (v1beta API)
  - Used for:
    - Content summarization
    - MCQ question generation
- **Tesseract OCR** (via pytesseract v0.3.10) - Open-source OCR engine
  - Used for:
    - Text extraction from images (no pretrained vision model)


## Tesseract 
is an open source OCR or optical character recognition engine and command line program. OCR is a technology that allows for the recognition of text characters within a digital image. With the latest version of Tesseract, there is a greater focus on line recognition, however it still supports the legacy Tesseract OCR engine which recognizes character patterns.

Tesseract can recognize over 100 languages out-of-the-box, and can be trained to recognize other languages. It supports various output formats, including plain text, HTML, PDF and more. It also has unicode (UTF-8) support.



## AI/ML Services

### Google Gemini AI
- **Service**: Google Generative AI (Gemini)
- **Model**: Gemini 2.5 Flash
- **API Version**: v1beta
- **Use Cases**:
  1. **Summarization**: Generate concise summaries of extracted content
  2. **Question Generation**: Create multiple-choice questions (MCQs) based on summaries

### Tesseract OCR
- **Service**: Open-source OCR engine
- **Python Wrapper**: Pytesseract
- **Use Cases**:
  1. **Text Extraction**: Extract text from uploaded textbook images (no pretrained vision model)





## Key Features & Technologies

### Authentication System
- JWT (JSON Web Tokens) for secure authentication
- Bcrypt for password hashing
- Role-based access (Student/Parent)

### File Upload System
- Multipart form data handling
- Image processing with Pillow
- Base64 encoding for client-side storage

### API Architecture
- RESTful API design
- CORS (Cross-Origin Resource Sharing) enabled
- Async/await for asynchronous operations
- Dependency injection for database sessions

### Frontend Architecture
- Component-based architecture
- State management with React Hooks
- Client-side routing
- Local storage for temporary data

## Security Features

1. **Password Hashing**: Bcrypt with salt
2. **JWT Tokens**: Secure token-based authentication
3. **CORS Protection**: Configurable cross-origin resource sharing
4. **Input Validation**: Pydantic schemas for data validation
5. **SQL Injection Protection**: SQLAlchemy ORM prevents SQL injection
6. **File Type Validation**: Image file validation on upload

---

## Architecture Pattern

### Backend
- **MVC-like Pattern**: Models, Views (API endpoints), Controllers (route handlers)
- **Dependency Injection**: FastAPI's dependency injection system
- **ORM Pattern**: SQLAlchemy for database operations

### Frontend
- **Component-Based Architecture**: React components
- **Single Page Application (SPA)**: React Router for navigation
- **RESTful API Consumption**: Axios for API calls

---






