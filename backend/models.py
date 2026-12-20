from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def string(n=180, default=""):
    return Column(String(n), nullable=False, default=default)


def fk(table, nullable=False):
    return Column(
        Integer,
        ForeignKey(table + ".id", ondelete="CASCADE"),
        nullable=nullable,
        index=True,
    )


def data():
    return Column(JSON, nullable=False, default=dict)


class Base(DeclarativeBase):
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=now, nullable=False)
    updated_at = Column(DateTime, default=now, onupdate=now, nullable=False)


class User(Base):
    __tablename__ = "users"
    email = Column(String(254), unique=True, nullable=False)
    password_hash = string(255)
    version = Column(Integer, default=1, nullable=False)


class Owned(Base):
    __abstract__ = True
    user_id = fk("users")


class Profile(Owned):
    __tablename__ = "profiles"
    __table_args__ = (UniqueConstraint("user_id"),)
    name = string()
    role = string(default="Python Developer")
    location = string()
    level = string(default="Beginner")
    minutes = Column(Integer, default=45)
    preferences = string(500)


class Skill(Base):
    __tablename__ = "skills"
    name = Column(String(80), unique=True, nullable=False)


class UserSkill(Owned):
    __tablename__ = "user_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_id"),)
    skill_id = fk("skills")


class Document(Owned):
    __tablename__ = "documents"
    name = string(255)
    kind = string()
    body = Column(Text, nullable=False)
    indexed = Column(Integer, default=0)


class Resume(Owned):
    __tablename__ = "resumes"
    document_id = fk("documents")


class Analysis(Owned):
    __tablename__ = "resume_analyses"
    resume_id = fk("resumes")
    report = data()


class Job(Owned):
    __tablename__ = "jobs"
    __table_args__ = (UniqueConstraint("user_id", "fingerprint"),)
    fingerprint = string(64)
    title = string()
    company = string()
    location = string()
    experience = string()
    link = string(1000)
    source = string()
    document_id = fk("documents")


class Saved(Owned):
    __tablename__ = "saved_jobs"
    __table_args__ = (UniqueConstraint("user_id", "job_id"),)
    job_id = fk("jobs")


class Match(Owned):
    __tablename__ = "job_matches"
    job_id = fk("jobs")
    resume_id = fk("resumes")
    result = data()


class Application(Owned):
    __tablename__ = "applications"
    company = string()
    title = string()
    status = string()
    rounds = string(500)
    applied = Column(Date)
    deadline = Column(Date)
    interview = Column(Date)


class Change(Base):
    __tablename__ = "application_changes"
    application_id = fk("applications")
    status = string()


class Interview(Owned):
    __tablename__ = "interviews"
    role = string()
    level = string()
    category = string()


class Question(Base):
    __tablename__ = "interview_questions"
    interview_id = fk("interviews")
    prompt = Column(Text)
    rubric = data()


class Answer(Base):
    __tablename__ = "interview_responses"
    __table_args__ = (UniqueConstraint("question_id"),)
    question_id = fk("interview_questions")
    body = Column(Text)
    feedback = data()


class Plan(Owned):
    __tablename__ = "learning_roadmaps"
    role = string()
    advice = Column(Text)


class Task(Base):
    __tablename__ = "learning_tasks"
    plan_id = fk("learning_roadmaps")
    skill = string()
    day = Column(Integer)
    activity = string(500)
    resource = string(500)
    done = Column(Integer, default=0)


class Chat(Owned):
    __tablename__ = "chat_sessions"


class Message(Base):
    __tablename__ = "chat_messages"
    chat_id = fk("chat_sessions")
    author = string()
    body = Column(Text)
    sources = Column(JSON)


class Run(Owned):
    __tablename__ = "agent_executions"
    objective = string()
    status = string()
    stage = string()
    checkpoint = data()
    duration = Column(Integer, default=0)


class Event(Base):
    __tablename__ = "agent_execution_events"
    run_id = fk("agent_executions")
    agent = string()
    tool = string()
    duration = Column(Integer)
    status = string()


class Approval(Owned):
    __tablename__ = "approval_requests"
    run_id = fk("agent_executions")
    status = string(default="pending")


class Notification(Owned):
    __tablename__ = "notifications"
    message = string(500)
