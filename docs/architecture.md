# System Architecture (Mermaid)

## Component View
```mermaid
graph TD
  subgraph Client
    Web[Web App (React)]
    Mobile[Mobile (React Native)]
    Desktop[Desktop (Electron)]
  end

  subgraph Edge
    CDN[CDN/WAF]
  end

  subgraph Core
    GW[API Gateway (FastAPI)]
    RT[Realtime (Socket.IO)]
    ASM[Assessment Service (FastAPI)]
    AGT[Agent Orchestrator]
    SIM[Scenario Engine]
    CNT[Content Service]
    UMS[User & Auth Service]
  end

  subgraph Data
    PG[(PostgreSQL)]
    REDIS[(Redis)]
    VEC[(Vector DB - Qdrant)]
    OBJ[(Object Storage - S3)]
    DWH[(Warehouse - BigQuery/Snowflake)]
    MLFL[MLflow]
  end

  Web -->|WebRTC/Web| RT
  Mobile --> RT
  Desktop --> RT
  Web -->|REST/gRPC| GW
  Mobile -->|REST/gRPC| GW
  GW --> ASM
  GW --> AGT
  GW --> CNT
  AGT --> SIM
  ASM --> PG
  ASM --> VEC
  GW --> PG
  RT --> REDIS
  AGT --> MLFL
  SIM --> OBJ
  GW --> REDIS
  ASM --> DWH
```

## Sequence: Interview Session
```mermaid
sequenceDiagram
  participant U as User
  participant Web as Web App
  participant RT as Realtime
  participant GW as Gateway
  participant AGT as Agent Orchestrator
  participant ASM as Assessment
  participant VEC as Vector DB

  U->>Web: Join session
  Web->>RT: Connect via WebRTC/WS
  Web->>GW: Start interview (role, level, company)
  GW->>AGT: Initialize agents (Interviewer, Judge, Coach)
  AGT->>VEC: Retrieve context (role/company styles)
  AGT-->>Web: First question
  Web-->>RT: Stream audio/code/whiteboard events
  RT-->>ASM: Transcripts + signals (batched)
  ASM-->>GW: Scores + insights
  AGT-->>Web: Adaptive follow-ups
  Web->>GW: Submit solution/diagram
  GW->>ASM: Final scoring
  ASM-->>GW: Results
  GW-->>Web: Summary report & recommendations
```
