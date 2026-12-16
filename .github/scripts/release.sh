#!/usr/bin/env bash
# Only the main-branch release jobs receive production credentials.
set -euo pipefail
invalid() {
  echo "::error::Invalid release setting $1"
  exit 1
}
service=$1
[[ $service == frontend || $service == backend ]] || invalid service
for key in IMAGE DOCKERHUB_USERNAME DOCKERHUB_TOKEN DO_HOST DO_PORT DO_USER DO_SSH_KEY DO_KNOWN_HOSTS DO_PROJECT_DIR; do
  if [[ -z ${!key:-} ]]; then
    echo "::error::Missing release setting $key"
    exit 1
  fi
done
# SSH joins remote arguments into a shell command. Accept only simple paths and Docker Hub names.
[[ $IMAGE =~ ^[a-z0-9][a-z0-9_-]*/[a-z0-9][a-z0-9._-]*$ ]] || invalid IMAGE
[[ $DO_PROJECT_DIR =~ ^/[a-zA-Z0-9_./-]+$ ]] || invalid DO_PROJECT_DIR
[[ $DO_HOST =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ && $DO_USER =~ ^[a-zA-Z0-9_][a-zA-Z0-9_-]*$ ]] || invalid DO_HOST/DO_USER
[[ $DO_PORT =~ ^[0-9]{1,5}$ ]] || invalid DO_PORT
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export DOCKER_CONFIG="$work/docker"
mkdir "$DOCKER_CONFIG"
printf '%s\n' "$DO_SSH_KEY" > "$work/key"
printf '%s\n' "$DO_KNOWN_HOSTS" > "$work/hosts"
printf '%s' "$DOCKERHUB_TOKEN" | docker login --username "$DOCKERHUB_USERNAME" --password-stdin
unset DOCKERHUB_TOKEN DO_SSH_KEY DO_KNOWN_HOSTS

docker buildx build --file "$service/Dockerfile" --tag "$IMAGE:$GITHUB_SHA" \
  --metadata-file "$work/build.json" --push "$service"
digest=$(jq -er '."containerimage.digest"' "$work/build.json")
[[ $digest =~ ^sha256:[a-f0-9]{64}$ ]] || invalid digest
# Never roll a service back by rerunning a superseded workflow.
head=$(gh api "repos/$GITHUB_REPOSITORY/git/ref/heads/main" --jq .object.sha)
if [[ $head != "$GITHUB_SHA" ]]; then
  echo 'A newer main commit exists. Skipping deployment.'
  exit 0
fi

ssh -T -p "$DO_PORT" -i "$work/key" -o IdentitiesOnly=yes -o BatchMode=yes \
  -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$work/hosts" \
  -o ConnectTimeout=15 "$DO_USER@$DO_HOST" \
  bash -seu -- "$DO_PROJECT_DIR" "$service" "$IMAGE@$digest" <<'REMOTE'
set -o pipefail
cd "$1/deploy"
service=$2
image=$3
test -f compose.yaml && test -f mongo.yaml || exit 1
# Serialize both workflows on the same directory without replacing pending jobs.
exec 9<.
flock -w 300 9
docker pull "$image"
# Supply only the selected image through stdin. Leave host configuration intact.
printf 'services:\n  %s:\n    image: "%s"\n' "$service" "$image" |
  docker compose -p digital-descent -f compose.yaml -f mongo.yaml -f - \
    up -d --no-build --pull never --no-deps --wait --wait-timeout 120 "$service"
REMOTE
