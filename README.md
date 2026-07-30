<<<<<<< HEAD
# Campus Shuttle Live Availability System

A coursework demo that answers one question for students: **is the
campus shuttle running right now, and which way is it going?**

## 1. What problem this solves

Students waiting for the campus shuttle have no way to know if it's
currently running, or whether it's heading towards campus or back to the
hostel. This project puts a live status page in front of them, driven by
a real GPS tracker on the shuttle — no manual check-ins, no guessing.

It deliberately does **not** do route planning, ETAs, stop listings,
accounts, or payments. It answers exactly one question, well.

## 2. Architecture

```mermaid
flowchart LR
    GPS["GPS tracker\n(or local simulator)"] -- "MQTT publish" --> IOT["AWS IoT Core"]
    IOT -- "IoT Rule" --> L1["Lambda\nTelemetry Processor"]
    L1 --> DB[("DynamoDB\nShuttleStatus")]

    FE["React dashboard\n(+ Google Maps)"] -- "GET status\nevery 5s" --> APIGW["API Gateway"]
    APIGW --> L2["Lambda\nStatus API"]
    L2 --> DB

    L1 -.logs.-> CW["CloudWatch"]
    L2 -.logs.-> CW
```

See [`docs/architecture.md`](docs/architecture.md) for a plain-language
explanation of every service.

## 3. Why AWS is core to this system

- **AWS IoT Core** is the authenticated device gateway for the GPS
  tracker's MQTT connection — no broker to run ourselves.
- **An IoT Rule** triggers a Lambda the instant telemetry arrives — no
  polling.
- **Lambda** runs the processing and API logic only when needed, so cost
  scales to zero when the shuttle isn't moving.
- **DynamoDB (on-demand)** stores the current status per shuttle with no
  capacity planning.
- **API Gateway** exposes the read endpoint the dashboard polls.
- **CloudWatch** gives structured logs for both functions.

The one piece that is *not* AWS is the live map, which uses the Google
Maps JavaScript API client-side — see section 3a.

### 3a. Why Google Maps

The dashboard shows the shuttle's live position on an actual map. This
uses the **Google Maps JavaScript API**, loaded directly in the browser
with your own Google Maps API key — it has nothing to do with AWS
credentials and is billed separately by Google (Google's free tier
comfortably covers a coursework demo). See the checklist in section 9a.

## 4. Prerequisites

- Node.js 20+ and npm
- Python 3.12+
- AWS account (only needed once you deploy — not for local development)
- AWS CLI and [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) installed
- A Google Maps JavaScript API key (see section 9a)
- Git

## 5. Local setup

```bash
git clone <your-fork-url> campus-shuttle
cd campus-shuttle

# Backend: install each Lambda's dependencies (mainly for local testing)
pip install -r backend/telemetry_processor/requirements.txt
pip install -r backend/status_api/requirements.txt
pip install pytest

# Simulator dependencies
pip install -r simulator/requirements.txt

# Frontend dependencies
cd frontend
npm install
cd ..
```

## 6. Running the frontend

```bash
cd frontend
cp .env.example .env
# edit .env: set VITE_GOOGLE_MAPS_API_KEY to your own key
npm run dev
```

Open the printed local URL (usually `http://localhost:5173`). With
`VITE_API_BASE_URL=http://localhost:8000` (the default), it expects the
local mock API server (next section) to be running.

## 7. Running the local mock simulator (no AWS needed)

This lets you demo the whole thing end-to-end without any AWS account.

**Terminal 1 — mock API server** (serves status to the frontend):

```bash
cd simulator
python mock_api_server.py
```

**Terminal 2 — GPS simulator in mock mode** (writes simulated GPS fixes):

```bash
cd simulator
python gps_simulator.py --mock --mode towards-campus
```

**Terminal 3 — frontend:**

```bash
cd frontend
npm run dev
```

Now open the dashboard — it should show `Available`, `Towards Campus`,
and a live-updating map marker. Stop the simulator (Ctrl+C) and wait two
minutes; the dashboard will flip to `Unavailable` on its own, because
availability is recalculated on every request.

The dev/demo panel at the bottom of the page (shown only when
`VITE_SHOW_DEV_PANEL=true`) can instantly seed any of the three demo
states without waiting.

## 8. Building and deploying AWS infrastructure with SAM

> The assistant that generated this project has **not** deployed
> anything or touched any AWS credentials. Review `template.yaml` and
> the checklist in section 9 before you deploy.

```bash
sam build
sam deploy --guided
```

`sam deploy --guided` will ask for a stack name, region, and the
parameters defined in `template.yaml` (campus/hostel coordinates, CORS
origin, etc.) and save your answers to `samconfig.toml` (already
gitignored) for future deploys.

After deploying, note the `StatusApiUrl` output — that's your
`VITE_API_BASE_URL` for a real deployment.

## 9. Creating AWS IoT device certificates

The simulator (in real, non-mock mode) needs a device identity to
connect to AWS IoT Core:

1. In the AWS Console, go to **IoT Core → Security → Certificates →
   Create certificate** (one-click AWS-generated certificate is fine for
   a demo).
2. Download all four files: certificate, private key, and the public
   key (you can discard the public key), plus download **Amazon Root
   CA 1** separately from
   [AWS's certificate docs page](https://docs.aws.amazon.com/iot/latest/developerguide/server-authentication.html).
3. Create an IoT policy (**IoT Core → Security → Policies → Create
   policy**) allowing `iot:Connect`, `iot:Publish` on the
   `shuttle/shuttle-a/location` topic, and attach it to the certificate.
4. Attach the certificate to an IoT Thing (**IoT Core → Manage →
   Things → Create thing**) — optional but tidy for a demo.
5. Activate the certificate.
6. Put the three file paths into `simulator/.env` (see next section).

**Never commit these files.** `simulator/certs/` and `*.pem*` are already
excluded via `.gitignore`.

### 9a. Checklist — values you'll need to provide

Since this project can't be deployed without your own AWS account and
Google account, gather these before deploying for real:

- [ ] AWS account ID and region you want to deploy into
- [ ] Actual campus and hostel reference coordinates (defaults are
      placeholders from the original spec)
- [ ] Production CORS origin (your deployed frontend's exact URL) —
      don't leave `CorsAllowedOrigin` as `*` in production
- [ ] A Google Maps JavaScript API key, with an HTTP referrer
      restriction set to your domain(s) before using it outside
      `localhost`
- [ ] An email address for AWS Budget alerts (section 12)
- [ ] Your preferred `Stage` name (`dev`, `demo`, etc.)

## 10. Configuring the simulator safely

```bash
cd simulator
cp .env.example .env
# edit .env with your IoT endpoint + certificate paths
python gps_simulator.py --mode towards-campus
```

All connection details are read only from environment variables / this
`.env` file, which is gitignored. Nothing is hardcoded in source.

## 11. Testing the full telemetry flow (with real AWS)

1. Deploy with `sam deploy --guided` (section 8).
2. Configure `simulator/.env` (section 10).
3. Run `python gps_simulator.py --mode towards-campus`.
4. Watch the terminal print each published message.
5. Check **CloudWatch Logs → `/aws/lambda/campus-shuttle-telemetry-processor-<stage>`**
   for `telemetry_processed` events.
6. Call the status endpoint directly:
   `curl https://<your-api-id>.execute-api.<region>.amazonaws.com/<stage>/shuttles/shuttle-a/status`
7. Point the frontend's `VITE_API_BASE_URL` at that same base URL and
   open the dashboard.

## 12. Demonstrating the three required states

Using either the dev panel (mock mode) or the real simulator:

- **Available, towards campus** — run
  `python gps_simulator.py --mode towards-campus` (or mock `--mock`) and
  let it publish a couple of fixes.
- **Available, towards hostel** — run with `--mode towards-hostel`
  instead.
- **Unavailable after no updates** — stop the simulator (Ctrl+C) or use
  `--pause 130` and wait; after 120 seconds of silence the dashboard
  flips to `Unavailable` on its own next poll (no code path forces it —
  it's purely the request-time age calculation).

## 13. Cost safety

- Set an **AWS Budget alert** (Billing → Budgets → Create budget) at a
  low threshold (e.g. $5) with an email notification before deploying.
- Every AWS resource here is either free-tier eligible or pay-per-use
  with no idle cost (Lambda, on-demand DynamoDB, HTTP API, IoT Core).
- **Delete the stack after your demo**: `sam delete`. This removes the
  Lambdas, API, IoT rule, and DynamoDB table (and its data).
- The Google Maps API key should also be deleted/restricted after the
  demo if you don't plan to keep using it — check
  [Google Cloud Billing](https://console.cloud.google.com/billing) for
  any usage.

## 14. Coursework presentation script (~3 minutes)

1. "Students currently have no way to know if the campus shuttle is
   running or which way it's going — this fixes that with live GPS,
   end-to-end on AWS serverless."
2. Show the architecture diagram (section 2) — "GPS device publishes
   over MQTT to IoT Core, a rule triggers a Lambda, which writes to
   DynamoDB. The dashboard polls a second Lambda through API Gateway
   every 5 seconds."
3. Live demo: start the simulator in `towards-campus` mode, show the
   dashboard update — status word, live map marker moving, pulsing
   indicator.
4. Switch to `towards-hostel` — show the direction and map flip.
5. Stop the simulator, explain: "Availability isn't set by an event —
   it's recalculated every time the API is called, from how long ago
   the last GPS fix arrived. So even total silence correctly shows
   Unavailable." Wait or fast-forward to show it.
6. Close with the IaC: "The whole backend is defined in one
   `template.yaml` — reproducible, deployable with one command, and
   fully torn down with `sam delete`."

## 15. Limitations and future improvements

- Single shuttle only (`shuttle-a`) — the data model supports more, but
  the UI is built for one.
- Direction inference is a simple two-point distance comparison, not a
  real map-matched route — fine for a straight campus↔hostel corridor,
  not for complex road networks.
- No authentication on the status API — acceptable for a read-only
  public demo, not for production.
- The Google Maps marker for the shuttle uses the classic `Marker` API;
  Google's newer `AdvancedMarkerElement` would be a good follow-up.
- No automated CI pipeline — tests are run locally.
- No historical tracking — only the single latest position is stored.

## Project structure

```text
campus-shuttle/
  README.md
  template.yaml
  backend/
    telemetry_processor/
    status_api/
    shared/
  frontend/
  simulator/
  tests/
  docs/
```

## CORS

Locally, the status API and mock API server allow all origins (`*`) for
convenience. Before deploying for real, set the `CorsAllowedOrigin`
parameter in `template.yaml` (or via `sam deploy --guided`) to your
exact deployed frontend origin, e.g. `https://shuttle.example.edu` — not
a wildcard.
=======
# Aws-shuttle
>>>>>>> eddc8b592dc96a64c22838bb4bc2deec3a564d0f
