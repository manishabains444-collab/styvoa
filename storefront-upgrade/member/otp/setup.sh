#!/usr/bin/env bash
# Run as the Styvoa owner in Cloud Shell. No other project is modified.
set -euo pipefail
owner="$(gcloud config get-value account)"
[[ "$owner" == *@* && "$owner" != *gserviceaccount.com ]] || exit 1
signer=styvoa-email-login@styvoa.iam.gserviceaccount.com
echo "Styvoa email login setup for $owner on project styvoa."
echo 'Creates a dedicated signer with no project roles and lets this owner sign only as that account.'
read -rp 'Type SETUP to proceed: ' answer
[[ "$answer" == SETUP ]] || exit 1
gcloud services enable iamcredentials.googleapis.com --project styvoa
if ! gcloud iam service-accounts describe "$signer" --project styvoa >/dev/null 2>&1; then
  gcloud iam service-accounts create styvoa-email-login --display-name='Styvoa customer email login' --project styvoa
fi
gcloud iam service-accounts add-iam-policy-binding "$signer" --project styvoa \
  --member="user:$owner" --role=roles/iam.serviceAccountTokenCreator --condition=None >/dev/null
echo 'Standard Google Cloud project number for Apps Script:'
gcloud projects describe styvoa --format='value(projectNumber)'
echo 'Copy the next secret privately to OTP_SECRET. Do not share this output or a screenshot.'
openssl rand -hex 32
