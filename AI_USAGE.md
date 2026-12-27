# AI Usage Documentation

In accordance with the assignment's AI Usage Policy, this document records how AI tools were used to assist with this project.

## Tools & Models Used
- **Assistant**: Gemini (Google)
- **Purpose**: Scaffolding the FastAPI project structure (`db.py`, `models.py`, `schemas.py`, `auth.py`, `services.py`, `main.py`), drafting Pydantic v2 validation schemas, async SQLAlchemy 2.0 queries, pytest test cases, and documentation templates.

## Key Prompts Used
1. Provided the Assignment 01 Brief (`Corporate Event Management API`) and Grading Rubric PDFs.
2. Requested a complete, runnable FastAPI + PostgreSQL project following the Bookstore API separation-of-concerns structure (`db.py`, `models.py`, `schemas.py`, `services.py`, `main.py`).
3. Requested all mandatory features plus bonus features: pagination, search/filtering, JWT authentication, async SQLAlchemy 2.0, and pytest unit/integration tests.
4. Requested beginner-friendly documentation (`README.md`, `DEMO_VIDEO_SCRIPT.md`, `GITHUB_GUIDE.md`, `FINAL_SUBMISSION_GUIDE.pdf`).

## Configuration & Verification
- Environment variables (PostgreSQL connection URL and JWT secret key) are loaded via `.env` and `python-dotenv`.
- Student responsibility: Review each file, run the application against your local PostgreSQL instance, capture genuine Swagger UI screenshots, push to a public GitHub repository using feature branches, and record the mandatory demo video explaining every component in your own words.
