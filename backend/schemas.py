from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, TypeAdapter, field_validator

Name = Annotated[str, Field(min_length=1, max_length=150)]
Level = Literal["Beginner", "Intermediate", "Advanced"]
Category = Literal["Technical", "HR", "Behavioral", "Aptitude", "Programming", "Coding"]
Kind = Literal["Resume", "Guide", "Interview", "Learning", "Job"]
Status = Literal[
    "Interested",
    "Saved",
    "Applied",
    "Online Assessment",
    "Interview Scheduled",
    "Interview Completed",
    "Offer Received",
    "Rejected",
    "Withdrawn",
]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProfileIn(Input):
    name: str = Field("", max_length=150)
    role: Name
    level: Level
    minutes: int = Field(ge=10, le=480)
    location: str = Field("", max_length=150)
    preferences: str = Field("", max_length=500)
    skills: list[Annotated[str, Field(min_length=1, max_length=70)]] = Field(
        default_factory=list, max_length=100
    )


class JobIn(Input):
    title: Name
    company: Name
    description: str = Field(min_length=3, max_length=12000)
    experience: str = Field("", max_length=150)
    location: str = Field("", max_length=150)
    link: str = Field("", max_length=1000)

    @field_validator("link")
    @classmethod
    def valid_link(cls, v):
        if v:
            TypeAdapter(HttpUrl).validate_python(v)
        return v


class Filters(Input):
    title: str = ""
    location: str = ""
    experience: str = ""
    skill: str = ""


class Pair(Input):
    resume_id: int
    job_id: int


class Practice(Input):
    role: Name
    level: Level
    category: Category


class Response(Input):
    body: str = Field(min_length=1, max_length=4000)


class ApplicationIn(Input):
    company: Name
    title: Name
    status: Status
    rounds: str = Field("", max_length=500)
    deadline: date | None = None
    applied: date | None = None
    interview: date | None = None


class Workflow(Input):
    objective: Literal[
        "Resume Intelligence",
        "Internship Discovery",
        "Interview Preparation",
        "Career Assistant",
        "Career Improvement",
    ]
    role: str = Field("", max_length=150)
    resume_id: int | None = None
    job_id: int | None = None
    filters: Filters = Field(default_factory=Filters)
    category: Category = "Technical"
    message: str = Field("", max_length=2000)
    kind: Kind | None = None


class Decision(Input):
    selection: int | None = None
