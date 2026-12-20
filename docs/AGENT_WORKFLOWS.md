# Agent workflows

The supervisor runs a typed LangGraph. Explicit workflow names select a route. Assistant questions select a specialist by keywords, then a LangChain search tool receives only the authenticated account scope. Model outputs cannot name or execute tools.

Workflow | Stages | Human control
---|---|---
Resume Intelligence | Resume → matching → skill gap → roadmap → summary | Inspect results and mark tasks
Internship Discovery | Discovery → ranking → review → tracking → summary | Accept one of up to 12 results or decline. Empty lists bypass tracking
Interview Preparation | Resume → matching → interview → evaluation → roadmap → summary | Complete three answers before resume
Career Assistant | Applications, openings, interview, resume or skills → retrieval → response | Select a document category or search all
Career Improvement | Gaps → roadmap → interview → evaluation → recommendations | Finish the interview and resume

## Recovery
Every stage reads the SQL checkpoint, processes one registered action and atomically saves the remaining queue, outputs, elapsed milliseconds and tool event. The application owns checkpointing. It does not depend on LangGraph in-memory persistence. Review and interview are explicit stop states. Approval is a conditional update and the selected id must occur in the ranked list. No action contacts an employer.

The graph recursion limit and MAX_AGENT_STEPS bound dispatch. WORKFLOW_TIMEOUT_SECONDS checks cumulative active time at tool boundaries. This cooperative deadline excludes the user's wait and cannot interrupt an ongoing native call. Provider calls have a separate network timeout. A transient SQL operational error gets one retry. A failed run can resume from the last committed step. A running execution can be resumed after 15 minutes if the process died. Check worker health first. Limit violations require a new run. Only tool events and user-facing outputs are returned.
