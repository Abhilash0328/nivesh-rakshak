# Deploying Nivesh Rakshak to Google Cloud Run (Production Hardened)

## 1. Enable APIs & Store Secrets in Secret Manager

```bash
export PROJECT_ID="your-gcp-project-id"
export REGION="asia-southeast1"

gcloud config set project "$PROJECT_ID"

gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  firestore.googleapis.com \
  cloudscheduler.googleapis.com \
  monitoring.googleapis.com

# Store GEMINI_API_KEY and HASH_SALT in Secret Manager (never commit to git)
printf '%s' "YOUR_GEMINI_API_KEY" | gcloud secrets create GEMINI_API_KEY --data-file=-
printf '%s' "$(openssl rand -hex 32)" | gcloud secrets create HASH_SALT --data-file=-
```

## 2. Deploy Standalone Python 3.11 FastAPI Backend (`nivesh-rakshak-api`)

```bash
export BACKEND_SERVICE="nivesh-rakshak-api"
export IMAGE="gcr.io/$PROJECT_ID/$BACKEND_SERVICE:latest"

gcloud builds submit --tag "$IMAGE" --file backend/Dockerfile .

gcloud run deploy "$BACKEND_SERVICE" \
  --image "$IMAGE" \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --port 8080 \
  --memory 1Gi \
  --cpu 1 \
  --min-instances 0 \
  --max-instances 10 \
  --concurrency 40 \
  --timeout 60 \
  --set-env-vars "ENVIRONMENT=production,ENABLE_OPT_IN_PATTERN_GRAPH=true" \
  --set-secrets "GEMINI_API_KEY=GEMINI_API_KEY:latest,HASH_SALT=HASH_SALT:latest"
```

## 3. Deploy Unified Frontend PWA + Gateway (`nivesh-rakshak`)

```bash
export SERVICE="nivesh-rakshak"
BACKEND_URL=$(gcloud run services describe "$BACKEND_SERVICE" --region "$REGION" --format='value(status.url)')

gcloud run deploy "$SERVICE" \
  --source . \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --port 8080 \
  --min-instances 0 \
  --max-instances 10 \
  --set-env-vars "NODE_ENV=production,ENVIRONMENT=production,BACKEND_URL=$BACKEND_URL" \
  --set-secrets "GEMINI_API_KEY=GEMINI_API_KEY:latest"
```

## 4. Daily Reference-Data Refresh Job (Cloud Run Job + Cloud Scheduler)

```bash
gcloud run jobs create nivesh-rakshak-refresh \
  --image "$IMAGE" \
  --region "$REGION" \
  --command "python" \
  --args "-m,backend.jobs.refresh_reference_data,--mode,firestore" \
  --set-env-vars "FIRESTORE_PROJECT_ID=$PROJECT_ID"

gcloud scheduler jobs create http nivesh-rakshak-daily-refresh \
  --location "$REGION" \
  --schedule "0 3 * * *" \
  --uri "https://$REGION-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$PROJECT_ID/jobs/nivesh-rakshak-refresh:run" \
  --http-method POST \
  --oauth-service-account-email "$PROJECT_ID@appspot.gserviceaccount.com"
```

## 5. Uptime Check & Post-Deploy Smoke Test

```bash
SERVICE_URL=$(gcloud run services describe "$BACKEND_SERVICE" --region "$REGION" --format='value(status.url)')
python scripts/smoke_test.py --url "$SERVICE_URL"
```

Configure a Cloud Monitoring Uptime Check targeting `GET $SERVICE_URL/health` every 5 minutes (expect HTTP 200 + `"status":"ok"`).
