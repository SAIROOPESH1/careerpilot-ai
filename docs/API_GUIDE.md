# REST guide

Use http://127.0.0.1:8000/docs for interactive request schemas. Register with email and password, log in with the same JSON and use the access_token as a Bearer token. Swagger Authorize takes the token alone. Session expiry or logout returns 401. Validation returns 422, missing or foreign records 404, conflicts 409 and throttling 429.

Upload a multipart file named file. POST /workflows returns 202 and an id. Poll GET /workflows/{key}. For review, post the chosen job id in selection to /approvals/{key} or send null to decline. Finish each interview question before resuming a workflow. Application dates use YYYY-MM-DD. List applications with offset and limit up to 250.

Method | Route | Authentication | Operation
---|---|---|---
POST | `/auth/register` | Public | Register
POST | `/auth/login` | Public | Login
POST | `/auth/logout` | Bearer | Logout
GET | `/health` | Public | Health
GET | `/profile` | Bearer | Profile
PUT | `/profile` | Bearer | Edit
DELETE | `/account` | Bearer | Account
POST | `/documents` | Bearer | Upload
GET | `/documents` | Bearer | Documents
DELETE | `/documents/{key}` | Bearer | Delete Document
GET | `/resumes` | Bearer | Resumes
POST | `/resumes/{key}/analysis` | Bearer | Analysis
POST | `/jobs` | Bearer | Create
GET | `/jobs` | Bearer | Listings
POST | `/jobs/demo` | Bearer | Demo
POST | `/jobs/{key}/save` | Bearer | Save
POST | `/jobs/{key}/track` | Bearer | Track
POST | `/match` | Bearer | Match
POST | `/gaps` | Bearer | Gap
GET | `/plans` | Bearer | Plans
POST | `/plans` | Bearer | New Plan
PUT | `/tasks/{key}` | Bearer | Toggle
GET | `/interviews` | Bearer | History
POST | `/interviews` | Bearer | Practice
POST | `/questions/{key}/answer` | Bearer | Respond
GET | `/applications` | Bearer | Applications
POST | `/applications` | Bearer | New Application
PUT | `/applications/{key}` | Bearer | Update
DELETE | `/applications/{key}` | Bearer | Discard
POST | `/applications/{key}/draft` | Bearer | Followup
GET | `/workflows` | Bearer | Workflow List
POST | `/workflows` | Bearer | Start
GET | `/workflows/{key}` | Bearer | Status
POST | `/approvals/{key}` | Bearer | Review
POST | `/workflows/{key}/resume` | Bearer | Resume
GET | `/messages` | Bearer | Messages
GET | `/notifications` | Bearer | Notifications
GET | `/dashboard` | Bearer | Dashboard
