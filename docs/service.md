# Service handbook

## Customer commitments

Each person connects one private Outlook inbox. There are no organisations, shared inboxes or delegated readers. The owner controls the assistant and can consult earlier correspondence. A reply to a correspondent should include only information appropriate for that recipient. Support helps with delivery status without reading correspondence.

- Connecting starts with automation paused. A user can enable automatic replies or require approval. Pausing stops new automated work. Previously prepared drafts can still be approved manually.
- The assistant should send at most one reply for each incoming message. A muted sender should receive none. Backfill is for history only.
- Disconnect removes the local mailbox and associated activity. Saved preferences and templates belong to the account. Retention runs nightly.
- Subject and sender search, previews and thread summaries remain available while the assistant is paused. Summaries are for the mailbox owner.

## System boundaries

~~~mermaid
flowchart LR
  Browser --> Edge
  Bridge[Outlook bridge] --> Edge
  Edge --> Assets[Static origin]
  Edge --> API
  API --> DB[(PostgreSQL)]
  API --> Queue --> Worker
  Worker --> DB
  API --> Model[Chat service]
  Worker --> Model
  API --> Bridge
  Worker --> Bridge
~~~

The platform supplies a CloudFront distribution, static origin, TLS load balancer, private application subnets with outbound NAT and a workload launcher. The edge preserves application headers and body bytes. The platform consumes the service inputs defined in Terraform. The first matching route applies. An application-authenticated route passes the request through to the service. The platform caps the launch population.

The manual workflow in this repository checks the application and builds the service image. A separate platform workflow publishes approved builds and supplies the image tag to Terraform. AWS identities and network rules in the module are the effective controls for this exercise. Registry, queue and secret resources are isolated to the fictional account. The application database role can read and write application tables. Support can query the application log group at the configured collection level.

## Service contracts

| Component | Pilot behavior | Source exercise |
| --- | --- | --- |
| Outlook | The managed bridge handles Microsoft consent, checks the connected identity and grants a renewable mailbox ticket. The bridge accepts a destination and text for each send. | Local connection and outbox records only. |
| Inbound mail | The bridge normalises Graph notifications into a message envelope. The subscription is a routing label. The bridge includes an event timestamp and signature over the original bytes. | JSON body recordings. The bridge SDK is external. |
| Mail history | Inbox deliveries have distinct receipt IDs. The provider's item key is stable within a mailbox. The bridge also supports paged historical sync. | Replay samples in backend/fixtures. |
| Work queue | The API publishes a job after the receipt transaction. SQS consumers acknowledge after the worker transaction. The provider accepts each send independently of the local transaction. | In-process background tasks. The offline worker can consume a recorded batch on stdin. |
| Chat | A model may propose any call supported by its tool schema. A second completion uses the resulting context. An accepted action has the effect shown by its application handler. | A small set of recorded responses replaces model inference. Requests still pass through the application logic. |
| Templates | Owners can import partner exports. The pilot adapter accepts a file and passes decoded rows to the same import function used by the dashboard. | The local catalogue substitutes named JSON fixtures for the file transport and partner decoder. |

## Local and pilot environments

The local consent exchange replays the start and return steps. The managed bridge verifies Microsoft consent before exchange in the pilot. A scheduled job handles renewal. Customers can reconnect if access lapses.

The platform owns the live provider clients, file decoder, scheduler and queue transport. The source image runs a loopback-only API and substitutes recorded responses. Review the application code and proposed pilot settings under the contracts above. No live connection is needed.
