#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset DOCKER_HOST
case "$(docker context inspect --format '{{.Endpoints.docker.Host}}' "$(docker context show)")" in
  unix://*|npipe://*) ;;
  *) echo "Use a local Docker daemon." >&2; exit 2 ;;
esac
tmp=$(mktemp -d)
name="idp-smoke-$(python3 -c 'import secrets; print(secrets.token_hex(6))')"
cleanup() {
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker image rm "$name:local" >/dev/null 2>&1 || true
  rm -rf "$tmp"
}
trap cleanup EXIT
python3 idp.py 'preview a python api named sample-api for dev' --out "$tmp/preview"
docker build -t "$name:local" "$tmp/preview"
docker run -d --name "$name" --read-only --cap-drop ALL --security-opt no-new-privileges \
  --memory 64m --cpus 0.2 -p 127.0.0.1::8080 "$name:local" >/dev/null
endpoint=$(docker port "$name" 8080/tcp)
[[ "$endpoint" =~ ^127\.0\.0\.1:[0-9]+$ ]]
for i in {1..20}; do
  if [[ "$(curl -fsS --max-time 2 "http://$endpoint/readyz" 2>/dev/null)" == ready ]]; then
    echo "Generated Docker service returned ready on loopback."
    exit 0
  fi
  sleep 1
done
exit 1
