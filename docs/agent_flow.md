# Agent flow
```mermaid
flowchart TD
 A[Calling agent] -->|Confirm or reschedule| B[Detail agent]
 A -->|Cancel, invalid, unanswered, blocked| C[Decision agent]
 B -->|FAQ question| R[FAQ retrieval]
 R --> C
 B --> C
 C -->|Unclear or urgent| H[Human handoff]
 C -->|Other outcomes| L[MongoDB audit]
 H --> L
 C --> P[PostgreSQL schedule]
```
