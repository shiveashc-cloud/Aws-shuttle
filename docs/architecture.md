# Architecture

This document explains, in plain language, what each service does in the
Campus Shuttle Live Availability System and why it's there.

## Data flow

```mermaid
flowchart LR
    GPS["GPS tracker\n(or local simulator)"] -- "MQTT publish\nshuttle/shuttle-a/location" --> IOT["AWS IoT Core"]
    IOT -- "IoT Rule triggers" --> L1["AWS Lambda\nTelemetry Processor"]
    L1 -- "write latest status" --> DB[("Amazon DynamoDB\nShuttleStatus table")]

    FE["React dashboard\n(student's browser)"] -- "GET /shuttles/shuttle-a/status\nevery 5 seconds" --> APIGW["Amazon API Gateway\n(HTTP API)"]
    APIGW --> L2["AWS Lambda\nStatus API"]
    L2 -- "read latest status" --> DB

    L1 -.logs.-> CW["Amazon CloudWatch"]
    L2 -.logs.-> CW
```

## Services, one at a time

### AWS IoT Core
The "front door" for the physical device. The GPS tracker (or our
simulator standing in for it) opens a persistent, authenticated MQTT
connection using an X.509 certificate and publishes small JSON messages
to a topic. IoT Core handles the connection management, TLS, and
authentication so we don't have to run our own message broker or expose
an open port to the internet.

### AWS IoT Rule
A standing SQL-like query (`SELECT * FROM 'shuttle/+/location'`) that
watches the topic and, the instant a matching message arrives, invokes a
Lambda function with that message as its input. This is what turns "a
message arrived" into "code runs" — no polling loop anywhere.

### AWS Lambda — Telemetry Processor
A small Python function that runs only when triggered by the IoT Rule.
It checks the incoming GPS fix is valid, looks up where the shuttle was
last seen, works out whether it's now closer to campus or the hostel,
and saves the new "latest status" to the database. Because it's a
Lambda, we pay only for the fraction of a second it actually runs —
nothing between GPS updates.

### AWS Lambda — Status API
A second, separate Python function that runs only when a student's
browser asks for the shuttle's status. It reads the latest saved record
and — importantly — recalculates whether the shuttle counts as
"Available" or "Unavailable" at that exact moment, based on how long ago
the last GPS fix arrived. That's why the dashboard can correctly show
"Unavailable" even if the tracker went silent and never sent another
message to trigger anything.

### Amazon DynamoDB
A simple key-value database, storing exactly one item per shuttle (keyed
by `shuttleId`). We use on-demand billing, so there's no capacity to plan
for and the practical cost for a coursework demo is close to zero. Both
Lambdas talk to the same table — one writes, one reads.

### Amazon API Gateway (HTTP API)
The public HTTPS endpoint the browser actually calls. It receives
`GET /shuttles/{shuttleId}/status`, forwards it to the Status API Lambda,
and returns the Lambda's JSON response to the browser — with CORS
configured so the frontend (running on a different origin) is allowed to
call it.

### Amazon CloudWatch
Where both Lambdas send their logs. Each log line is a single JSON
object (an "event" with structured fields), which makes it easy to
search — for example, filtering for `"event": "telemetry_invalid"` shows
every rejected GPS message and why.

### IAM roles
Each Lambda gets its own auto-generated execution role (via AWS SAM's
`DynamoDBCrudPolicy` / `DynamoDBReadPolicy`), scoped to exactly the
permissions it needs on exactly the `ShuttleStatusTable` — the telemetry
processor can read and write; the status API can only read. Neither
Lambda has any permission it doesn't use.

## Where the map fits in

The dashboard's live map is rendered client-side using the **Google Maps
JavaScript API** — this is not an AWS service. The browser loads Google's
map tiles directly using a Google Maps API key, and plots the shuttle's
last known coordinates (returned by the Status API Lambda) alongside
fixed Campus/Hostel reference markers. AWS's job stops at handing the
browser a `{ latitude, longitude }` pair every 5 seconds; Google Maps'
job is turning that into a visual map. Because the key is used
client-side, it must be restricted (HTTP referrer restriction in the
Google Cloud Console) to your deployed domain before going anywhere near
production.

## Why serverless makes sense here

The shuttle only moves a few hours a day, and only a modest number of
students will check the dashboard. A serverless design means:

- No servers running (and costing money) while the shuttle is parked.
- No capacity planning — DynamoDB on-demand and Lambda both scale
  automatically from zero.
- Managed security — TLS/mTLS device auth is handled by IoT Core, not
  hand-rolled.

For a course project, this also means the infrastructure-as-code
(`template.yaml`) doubles as a clear, inspectable description of the
whole system.
