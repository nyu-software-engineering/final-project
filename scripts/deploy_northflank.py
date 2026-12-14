import json
import os
import re
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def request(url, *, method=None, payload=None, token=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    with urlopen(Request(url, data=data, headers=headers, method=method), timeout=15) as response:
        return json.load(response)


def rollout(project, service, image, token):
    services = f"https://api.northflank.com/v1/projects/{project}/services"
    target = f"{services}/{service}"
    current = request(target, token=token)["data"]
    deployment = current.get("deployment", {})
    external = deployment.get("external")
    if current["serviceType"] != "deployment" or not external:
        raise RuntimeError(f"{service} is not an image-backed deployment service.")

    if external["imagePath"].removeprefix("docker.io/") != image:
        request(
            f"{services}/deployment/{service}",
            method="PATCH",
            payload={"deployment": {
                "instances": deployment["instances"],
                "external": {"imagePath": f"docker.io/{image}"},
            }},
            token=token,
        )

    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        current = request(target, token=token)["data"]
        status = current["status"].get("deployment", {}).get("status")
        if status == "COMPLETED":
            deployments = request(f"{target}/deployments", token=token)["data"]["deployments"]
            if any(
                release.get("active")
                and release.get("releaseType", "stable") == "stable"
                and release.get("image", {}).get("imagePath", "").removeprefix("docker.io/") == image
                for release in deployments
            ):
                print(f"{service} is running {image}.", flush=True)
                return
        time.sleep(5)

    raise TimeoutError(f"{service} did not finish deploying {image}.")


def main():
    project = os.environ["NORTHFLANK_PROJECT_ID"]
    token = os.environ["NORTHFLANK_API_TOKEN"]
    sha = os.environ["RELEASE_SHA"]
    namespace = os.environ["DOCKERHUB_NAMESPACE"]
    site = os.environ["NORTHFLANK_SITE_URL"].rstrip("/")
    if not re.fullmatch(r"[a-z0-9-]+", project) or not token or not namespace:
        raise ValueError("Set NORTHFLANK_PROJECT_ID, NORTHFLANK_API_TOKEN, and the Docker Hub namespace.")
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or urlsplit(site).scheme != "https":
        raise ValueError("A full release SHA and an HTTPS NORTHFLANK_SITE_URL are required.")

    for service in ("soymilk-planner", "soymilk-web"):
        rollout(project, service, f"{namespace}/{service}:{sha}", token)

    if request(f"{site}/health").get("status") != "ok":
        raise RuntimeError("The deployed Web service failed its health check.")
    route = request(
        f"{site}/api/itineraries/generate",
        payload={"time_limit_minutes": 90, "budget_cents": 1500, "preferred_categories": ["books", "coffee"]},
    )["itinerary"]
    if not 3 <= len(route["stops"]) <= 4:
        raise RuntimeError("The deployed services did not generate a complete route.")
    print("Verified the live health and route endpoints.", flush=True)


if __name__ == "__main__":
    main()
