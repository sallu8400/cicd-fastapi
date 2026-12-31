#!/bin/sh
# Deploy the new version. If it fails, go back to the old version (rollback).
# Jenkins gives us: COMPOSE_PROJECT_NAME, IMAGE_TAG, DB_PASSWORD, WEB_PORT
set -eu

# Which version is running now? (empty on the first deploy)
OLD_ID=$(docker compose ps -aq api)
OLD_TAG=""
if [ -n "$OLD_ID" ]; then
  OLD_TAG=$(docker inspect -f '{{.Config.Image}}' "$OLD_ID" | sed 's/.*://')
fi
echo "Old version: ${OLD_TAG:-none} | New version: $IMAGE_TAG"

# --wait = wait until all containers are "healthy"
if docker compose up -d --no-build --wait --wait-timeout 120 &&
   docker compose exec -T web wget -qO- http://127.0.0.1/api/health | grep -q "\"version\":\"$IMAGE_TAG\""; then
  echo "DEPLOY OK: $IMAGE_TAG is live"
else
  echo "DEPLOY FAILED. API logs:"
  docker compose logs --tail 40 api || true
  if [ -n "$OLD_TAG" ]; then
    echo "Rolling back to $OLD_TAG"
    IMAGE_TAG="$OLD_TAG" docker compose up -d --no-build --wait --wait-timeout 120
    echo "ROLLBACK OK: $OLD_TAG is live"
  fi
  exit 1 # the old version is safe, but the build must still be red
fi

# Save disk space: keep only the last 5 images of this branch
BRANCH=${IMAGE_TAG%-*}
for name in shop-api shop-web; do
  docker images "$name" --format '{{.Tag}}' | grep -E "^$BRANCH-[0-9]+$" | sort -t- -k2 -rn | tail -n +6 |
    while read -r tag; do docker rmi "$name:$tag" || true; done
done
