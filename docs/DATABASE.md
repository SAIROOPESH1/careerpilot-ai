# Database

Use MySQL 8.4 with InnoDB and utf8mb4. Production requires a mysql+pymysql URL or MYSQL_* credentials. A fresh database needs `python -m alembic upgrade head`. Apply migrations once per release and back up before downgrade. Tests rebuild private temporary SQLite tables. All timestamps are UTC.

## Ownership

An account owns its records directly or through a parent foreign key. Child rows use ON DELETE CASCADE. The skills vocabulary is shared. Passwords are hashed and user tokens are invalidated by a version change. Document text lives in SQL. Chroma keeps embeddings and references only.

```mermaid
erDiagram
    skills {
        String name
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users {
        String email
        String password_hash
        Integer version
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    agent_executions {
        String objective
        String status
        String stage
        JSON checkpoint
        Integer duration
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o{ agent_executions : user_id
    applications {
        String company
        String title
        String status
        String rounds
        Date applied
        Date deadline
        Date interview
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o{ applications : user_id
    chat_sessions {
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o{ chat_sessions : user_id
    documents {
        String name
        String kind
        Text body
        Integer indexed
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o{ documents : user_id
    interviews {
        String role
        String level
        String category
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o{ interviews : user_id
    learning_roadmaps {
        String role
        Text advice
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o{ learning_roadmaps : user_id
    notifications {
        String message
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o{ notifications : user_id
    profiles {
        String name
        String role
        String location
        String level
        Integer minutes
        String preferences
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    users ||--o| profiles : user_id
    user_skills {
        Integer skill_id FK
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    skills ||--o{ user_skills : skill_id
    users ||--o{ user_skills : user_id
    agent_execution_events {
        Integer run_id FK
        String agent
        String tool
        Integer duration
        String status
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    agent_executions ||--o{ agent_execution_events : run_id
    application_changes {
        Integer application_id FK
        String status
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    applications ||--o{ application_changes : application_id
    approval_requests {
        Integer run_id FK
        String status
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    agent_executions ||--o{ approval_requests : run_id
    users ||--o{ approval_requests : user_id
    chat_messages {
        Integer chat_id FK
        String author
        Text body
        JSON sources
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    chat_sessions ||--o{ chat_messages : chat_id
    interview_questions {
        Integer interview_id FK
        Text prompt
        JSON rubric
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    interviews ||--o{ interview_questions : interview_id
    jobs {
        String fingerprint
        String title
        String company
        String location
        String experience
        String link
        String source
        Integer document_id FK
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    documents ||--o{ jobs : document_id
    users ||--o{ jobs : user_id
    learning_tasks {
        Integer plan_id FK
        String skill
        Integer day
        String activity
        String resource
        Integer done
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    learning_roadmaps ||--o{ learning_tasks : plan_id
    resumes {
        Integer document_id FK
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    documents ||--o{ resumes : document_id
    users ||--o{ resumes : user_id
    interview_responses {
        Integer question_id FK
        Text body
        JSON feedback
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    interview_questions ||--o| interview_responses : question_id
    job_matches {
        Integer job_id FK
        Integer resume_id FK
        JSON result
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    jobs ||--o{ job_matches : job_id
    resumes ||--o{ job_matches : resume_id
    users ||--o{ job_matches : user_id
    resume_analyses {
        Integer resume_id FK
        JSON report
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    resumes ||--o{ resume_analyses : resume_id
    users ||--o{ resume_analyses : user_id
    saved_jobs {
        Integer job_id FK
        Integer user_id FK
        Integer id PK
        DateTime created_at
        DateTime updated_at
    }
    jobs ||--o{ saved_jobs : job_id
    users ||--o{ saved_jobs : user_id
```
