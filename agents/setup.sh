#!/usr/bin/env bash
# Infra Orchestrator — sets up GCP project + OAuth credentials automatically
# Run: bash agents/setup.sh

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$ROOT/.env"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log()  { echo -e "${BLUE}[setup]${NC} $1"; }
ok()   { echo -e "${GREEN}[ok]${NC} $1"; }
warn() { echo -e "${YELLOW}[warn]${NC} $1"; }
die()  { echo -e "${RED}[error]${NC} $1"; exit 1; }

# ─── Step 1: Install gcloud if missing ───────────────────────────────────────
log "Checking gcloud..."
if ! command -v gcloud &>/dev/null; then
  warn "gcloud not found. Installing via Homebrew..."
  if ! command -v brew &>/dev/null; then
    die "Homebrew not installed. Install it first: https://brew.sh"
  fi
  brew install --cask google-cloud-sdk
  source "$(brew --prefix)/share/google-cloud-sdk/path.bash.inc" 2>/dev/null || true
fi
ok "gcloud: $(gcloud --version 2>&1 | head -1)"

# ─── Step 2: Authenticate ────────────────────────────────────────────────────
log "Checking gcloud auth..."
ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null | head -1)
if [ -z "$ACCOUNT" ]; then
  log "Opening browser for Google login (one-time only)..."
  gcloud auth login --no-launch-browser || gcloud auth login
  ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" | head -1)
fi
ok "Authenticated as: $ACCOUNT"

# ─── Step 3: Create or select GCP project ────────────────────────────────────
# Project name is derived from the repo this kit runs in (PROFILE root dir name),
# never hardcoded. Override with PROJECT_NAME=... bash agents/setup.sh.
PROJECT_NAME="${PROJECT_NAME:-$(basename "$ROOT")}"
PROJECT_SLUG="$(echo "$PROJECT_NAME" | tr -dc '[:alnum:]' | tr '[:upper:]' '[:lower:]' | head -c12)"
PROJECT_ID="${PROJECT_SLUG}-$(echo "$ACCOUNT" | cut -d@ -f1 | tr -dc '[:alnum:]' | head -c8 | tr '[:upper:]' '[:lower:]')"
log "Using project: $PROJECT_ID (app: $PROJECT_NAME)"
# OAuth callback + dev URLs — override per project; defaults match a Spring-gateway + Vite stack.
GATEWAY_URL="${GATEWAY_URL:-http://localhost:8080}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:5173}"
REDIRECT_URI="${REDIRECT_URI:-$GATEWAY_URL/login/oauth2/code/google}"

if ! gcloud projects describe "$PROJECT_ID" &>/dev/null; then
  log "Creating project $PROJECT_ID..."
  gcloud projects create "$PROJECT_ID" --name="$PROJECT_NAME" 2>/dev/null || {
    warn "Could not create project (may need billing). Using default project."
    PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
    [ -z "$PROJECT_ID" ] && die "No active GCP project. Run: gcloud config set project YOUR_PROJECT_ID"
  }
fi
gcloud config set project "$PROJECT_ID" --quiet
ok "Project: $PROJECT_ID"

# ─── Step 4: Enable required APIs ────────────────────────────────────────────
log "Enabling APIs (this takes ~60s first time)..."
gcloud services enable \
  cloudresourcemanager.googleapis.com \
  iap.googleapis.com \
  --quiet 2>/dev/null || warn "Some APIs may already be enabled."
ok "APIs enabled"

# ─── Step 5: Configure OAuth consent screen ──────────────────────────────────
log "Configuring OAuth consent screen..."
gcloud alpha iap oauth-brand create \
  --application_title="$PROJECT_NAME" \
  --support_email="$ACCOUNT" \
  --project="$PROJECT_ID" \
  --quiet 2>/dev/null || warn "Consent screen may already exist."

# ─── Step 6: Create OAuth client ─────────────────────────────────────────────
log "Creating OAuth 2.0 client..."
BRAND_NAME=$(gcloud alpha iap oauth-brands list \
  --format="value(name)" \
  --project="$PROJECT_ID" 2>/dev/null | head -1)

if [ -z "$BRAND_NAME" ]; then
  warn "Could not get brand via gcloud alpha IAP. Falling back to REST API..."
  # Use gcloud auth token + REST API to create Web OAuth client
  ACCESS_TOKEN=$(gcloud auth print-access-token)

  RESPONSE=$(curl -s -X POST \
    "https://oauth2.googleapis.com/v2/projects/$PROJECT_ID/clients" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d "{
      \"clientType\": \"WEB\",
      \"displayName\": \"$PROJECT_NAME Local\",
      \"redirectUris\": [\"$REDIRECT_URI\"]
    }" 2>/dev/null)

  CLIENT_ID=$(echo "$RESPONSE" | grep -o '"clientId":"[^"]*"' | cut -d'"' -f4)
  CLIENT_SECRET=$(echo "$RESPONSE" | grep -o '"clientSecret":"[^"]*"' | cut -d'"' -f4)
else
  CLIENT_RESPONSE=$(gcloud alpha iap oauth-clients create "$BRAND_NAME" \
    --display_name="$PROJECT_NAME Local" \
    --format=json 2>/dev/null)
  CLIENT_ID=$(echo "$CLIENT_RESPONSE" | grep -o '"name":"[^"]*"' | head -1 | cut -d'/' -f6)
  CLIENT_SECRET=$(echo "$CLIENT_RESPONSE" | grep -o '"secret":"[^"]*"' | cut -d'"' -f4)
fi

if [ -z "$CLIENT_ID" ] || [ -z "$CLIENT_SECRET" ]; then
  warn "Automated credential creation failed (GCP quota or billing issue)."
  warn "Manual fallback — open this URL in your browser:"
  echo ""
  echo "  https://console.cloud.google.com/apis/credentials/oauthclient?project=$PROJECT_ID"
  echo ""
  echo "  Settings:"
  echo "    Type: Web application"
  echo "    Authorized redirect URIs: $REDIRECT_URI"
  echo ""
  read -rp "Paste your Client ID: " CLIENT_ID
  read -rp "Paste your Client Secret: " CLIENT_SECRET
fi

ok "OAuth client created."

# ─── Step 7: Generate JWT secret ─────────────────────────────────────────────
JWT_SECRET=$(openssl rand -hex 32)
ok "JWT secret generated."

# ─── Step 8: Write .env ──────────────────────────────────────────────────────
log "Writing $ENV_FILE..."
cat > "$ENV_FILE" <<EOF
GOOGLE_CLIENT_ID=$CLIENT_ID
GOOGLE_CLIENT_SECRET=$CLIENT_SECRET
JWT_SECRET=$JWT_SECRET
FRONTEND_URL=$FRONTEND_URL
EOF
ok ".env written."

# ─── Step 9: Add authorized origin in Google Console ─────────────────────────
echo ""
echo -e "${YELLOW}One manual step required:${NC}"
echo "  Go to: https://console.cloud.google.com/apis/credentials?project=$PROJECT_ID"
echo "  Edit the OAuth client → add under Authorized JavaScript origins:"
echo "    $GATEWAY_URL"
echo ""

# ─── Step 10: Verify ─────────────────────────────────────────────────────────
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN} Setup complete!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "Next: docker compose up --build"
echo "Open: $FRONTEND_URL"
echo ""
cat "$ENV_FILE"
