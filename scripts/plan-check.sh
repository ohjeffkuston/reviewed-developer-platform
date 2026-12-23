#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 idp.py 'preview a python api named sample-api for dev' --out "$tmp/preview"
export TF_IN_AUTOMATION=1 CHECKPOINT_DISABLE=1 TF_CLI_CONFIG_FILE=/dev/null
unset TF_CLI_ARGS TF_CLI_ARGS_init TF_CLI_ARGS_plan TF_CLI_ARGS_show TF_CLI_ARGS_validate TF_DATA_DIR TF_WORKSPACE
terraform -chdir="$tmp/preview" init -no-color -input=false -backend=false
terraform -chdir="$tmp/preview" validate -no-color
terraform -chdir="$tmp/preview" plan -no-color -input=false -refresh=false -out="$tmp/review.tfplan"
terraform -chdir="$tmp/preview" show -json "$tmp/review.tfplan" | python3 -c '
import json,sys
report=json.load(sys.stdin)
changes=[(r["address"], r["change"]["actions"]) for r in report["resource_changes"]]
if changes != [("terraform_data.review", ["create"])]:
    sys.exit("Unexpected resource in review plan")
print("Verified: only built-in Terraform review metadata would be created; nothing applied.")
'
