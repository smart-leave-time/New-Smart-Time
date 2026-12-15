# BA  /  Use case, activity and sequence

**Use case** — The employee chooses one action on an owned draft. Confirmation and editing use an existing suggestion. Manual entry starts without a source.

```mermaid
flowchart LR
 E[Employee]
 subgraph System["PB-03 · My Timesheet"]
 C([Confirm suggestion])
 A([Edit suggestion])
 R([Reject suggestion])
 M([Add manual entry])
 end
 E --- C
 E --- A
 E --- R
 E --- M
```

**Activity** — Deny unauthorized changes. Invalid input returns to the form. A successful action updates the total once.

```mermaid
flowchart TD
 A[Select action] --> B{Own draft?}
 B -->|No| C[Deny write]
 B -->|Yes| D{Reject?}
 D -->|Yes| E[Record rejection]
 D -->|No| F{Valid fields?}
 F -->|No| G[Show errors]
 G --> A
 F -->|Yes| H[Save entry]
 E --> I[Recalculate and commit together]
 H --> I
 I --> J[Display updated week]
```

**Sequence** — Django checks ownership and input before changing storage. The decision and total must succeed or fail together.

```mermaid
sequenceDiagram
 actor E as Employee
 participant P as My Timesheet
 participant D as Django
 participant B as Database
 E->>P: Choose action
 P->>D: Submit action
 D->>B: Read owned draft and relevant rows
 B-->>D: Matching data or none
 alt Denied or invalid
 D-->>P: Return denial or field errors
 else Valid
 D->>B: Save decision and total in one transaction
 B-->>D: Commit successful
 D-->>P: Return updated week
 end
 P-->>E: Show outcome
```
