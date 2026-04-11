#!/bin/bash
# SmartHire AI — GCP CI/CD Setup Script
# Run this once from Google Cloud Shell: https://shell.cloud.google.com
# It wires GitHub → Cloud Build → Cloud Run for automatic deploys on every push to master.

set -euo pipefail

# ── Config ────────────────────────────────────────────────────
PROJECT_ID="h2sprojects"
REGION="asia-southeast1"
SERVICE="smarthire-ai"
REPO="smarthire"
SERVICE_ACCOUNT="smarthire-ai@h2sprojects.iam.gserviceaccount.com"
GITHUB_OWNER="WAOmaster"
GITHUB_REPO="smart-hire-ai"
BRANCH="master"

# ── Set project ───────────────────────────────────────────────
echo ">>> Setting project to $PROJECT_ID"
gcloud config set project "$PROJECT_ID"

# ── Enable required APIs ──────────────────────────────────────
echo ">>> Enabling APIs..."
gcloud services enable \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  --project="$PROJECT_ID"

# ── Artifact Registry repo ────────────────────────────────────
echo ">>> Creating Artifact Registry repo: $REPO"
gcloud artifacts repositories create "$REPO" \
  --repository-format=docker \
  --location="$REGION" \
  --description="SmartHire AI Docker images" \
  --project="$PROJECT_ID" 2>/dev/null || echo "  (repo already exists, skipping)"

# ── IAM: Cloud Build service account permissions ──────────────
CLOUDBUILD_SA="$(gcloud projects describe $PROJECT_ID \
  --format='value(projectNumber)')@cloudbuild.gserviceaccount.com"

echo ">>> Granting Cloud Build SA ($CLOUDBUILD_SA) required roles..."

for ROLE in \
  "roles/run.admin" \
  "roles/iam.serviceAccountUser" \
  "roles/artifactregistry.writer" \
  "roles/secretmanager.secretAccessor"; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:$CLOUDBUILD_SA" \
    --role="$ROLE" \
    --condition=None \
    --quiet
done

# ── Secret Manager: create secrets (fill values separately) ───
echo ">>> Creating Secret Manager secrets (you must set values after)..."

for SECRET in smarthire-api-key smarthire-client-id smarthire-client-secret; do
  gcloud secrets create "$SECRET" \
    --replication-policy="automatic" \
    --project="$PROJECT_ID" 2>/dev/null || echo "  ($SECRET already exists, skipping)"
done

echo ""
echo "⚠️  ACTION REQUIRED — add secret values:"
echo "   gcloud secrets versions add smarthire-api-key    --data-file=<(echo -n 'YOUR_GEMINI_API_KEY')"
echo "   gcloud secrets versions add smarthire-client-id  --data-file=<(echo -n 'YOUR_OAUTH_CLIENT_ID')"
echo "   gcloud secrets versions add smarthire-client-secret --data-file=<(echo -n 'YOUR_OAUTH_SECRET')"
echo ""

# ── Grant app service account access to secrets ───────────────
echo ">>> Granting app service account secret access..."
for SECRET in smarthire-api-key smarthire-client-id smarthire-client-secret; do
  gcloud secrets add-iam-policy-binding "$SECRET" \
    --member="serviceAccount:$SERVICE_ACCOUNT" \
    --role="roles/secretmanager.secretAccessor" \
    --project="$PROJECT_ID" \
    --quiet 2>/dev/null || true
done

# ── Cloud Build trigger (GitHub 2nd-gen connection) ───────────
# NOTE: GitHub connection must be created once via the console UI before this works.
# Console URL: https://console.cloud.google.com/cloud-build/repositories/2nd-gen?project=h2sprojects
# Click "Create host connection" → GitHub → authorize → then re-run this script.

echo ">>> Creating Cloud Build trigger for $GITHUB_OWNER/$GITHUB_REPO @ $BRANCH"
gcloud builds triggers create github \
  --name="smarthire-master-deploy" \
  --repository="projects/$PROJECT_ID/locations/$REGION/connections/github-$GITHUB_OWNER/repositories/$GITHUB_REPO" \
  --branch-pattern="^$BRANCH$" \
  --build-config="cloudbuild.yaml" \
  --region="$REGION" \
  --project="$PROJECT_ID" 2>/dev/null && echo "  Trigger created!" || \
  echo "  Trigger creation skipped (may already exist or GitHub connection not yet set up — see NOTE above)"

# ── Done ──────────────────────────────────────────────────────
echo ""
echo "✅ Setup complete. Summary:"
echo "   Project        : $PROJECT_ID"
echo "   Artifact Repo  : $REGION-docker.pkg.dev/$PROJECT_ID/$REPO"
echo "   Cloud Run      : $SERVICE ($REGION)"
echo "   Service Account: $SERVICE_ACCOUNT"
echo "   Trigger        : push to $BRANCH → build → deploy"
echo ""
echo "Next steps:"
echo "  1. Add secret values (commands above)"
echo "  2. If GitHub connection is new: visit the Console URL in the NOTE above"
echo "  3. Push to master — Cloud Build will auto-deploy to Cloud Run"
echo "  4. View builds: https://console.cloud.google.com/cloud-build/builds?project=$PROJECT_ID"
echo "  5. View service: https://console.cloud.google.com/run/detail/$REGION/$SERVICE?project=$PROJECT_ID"
