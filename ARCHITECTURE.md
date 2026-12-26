# Architecture
```mermaid
flowchart LR
  C[Clients] -->|REST + JWT| API[Flask API]
  P[Payment mock] -->|signed webhook| API
  API --> DB[(SQLite / Postgres)]
  API -->|location, TTL| R[(Redis)]
  API -->|queue on READY| R
  R --> W[Celery worker]
  W --> DB
  W -->|GEOSEARCH| R
  R -->|pub/sub| API
  API -->|SSE| C
  API -->|tool calling| G[Groq]
```

## Data model
```mermaid
erDiagram
  USERS ||--o{ ORDERS : "customer, restaurant, rider"
  ORDERS ||--o{ OFFERS : has
  USERS ||--o{ OFFERS : receives
  USERS { int id string email string password string role float lat float lng int capacity int load }
  ORDERS { int id int customer_id int restaurant_id int rider_id string status bool paid float total float lat float lng string idem_key string body_hash float created }
  OFFERS { int id int order_id int rider_id string status float expires }
  EVENTS { string id }
```
Unique: (customer_id, idem_key); one pending offer per order. No foreign keys are declared.
Redis: `riders:geo`, `alive:{id}` (60s), `rider_orders:{id}`, channel `order:{id}`.

## Trade-offs
| Choice | Gain | Cost |
|---|---|---|
| One offer at a time | Simple, no rider races | Up to 30s lost per unresponsive rider |
| Conditional updates in the database | Correct across processes | Contention on busy riders |
| Locations only in Redis | Cheap writes | No history; lost if Redis restarts |
| SSE | Simple, one-way fits tracking | One thread per viewer |
| create_all, no migrations | Fast setup | Schema changes are manual |
| Self-rescheduling Celery task | No scheduler service | A lost task stalls that order |
| Client-sent prices | No menu tables | Unsafe for real payments |
| One city-wide geo set | Simple queries | Must be split per city to scale |
