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


def verify_public_demo(site, share_path):
    print("Checking the public Web health endpoint.", flush=True)
    if request(f"{site}/health").get("status") != "ok":
        raise RuntimeError("The deployed Web service failed its health check.")

    print("Checking the public place catalog.", flush=True)
    places = request(f"{site}/api/places")["places"]
    if not any(place["id"] == "bookstore" for place in places):
        raise RuntimeError("The public place catalog is missing the demo bookstore.")
    print(f"The public catalog contains {len(places)} places.", flush=True)

    print("Checking public route generation.", flush=True)
    route = request(
        f"{site}/api/itineraries/generate",
        payload={"time_limit_minutes": 90, "budget_cents": 1500, "preferred_categories": ["books", "coffee"]},
    )["itinerary"]
    if not 3 <= len(route["stops"]) <= 4:
        raise RuntimeError("The deployed services did not generate a complete route.")

    print("Checking the previously saved walk through the public API.", flush=True)
    saved = request(f"{site}/api{share_path}")["itinerary"]
    if not any(stop["place"]["id"] == "bookstore" for stop in saved["stops"]):
        raise RuntimeError("The existing demo share is missing the expected bookstore stop.")

    print("Checking the public page for the previously saved walk.", flush=True)
    with urlopen(f"{site}{share_path}", timeout=15) as response:
        if response.status != 200 or b"Your saved itinerary" not in response.read():
            raise RuntimeError("The existing demo share did not render its saved itinerary.")
    print("All public demo checks passed.", flush=True)


def main():
    project = os.environ["NORTHFLANK_PROJECT_ID"]
    token = os.environ["NORTHFLANK_API_TOKEN"]
    sha = os.environ["RELEASE_SHA"]
    namespace = os.environ["DOCKERHUB_NAMESPACE"]
    site = os.environ["NORTHFLANK_SITE_URL"].rstrip("/")
    share_path = os.environ["NORTHFLANK_SMOKE_SHARE_PATH"]
    if not re.fullmatch(r"[a-z0-9-]+", project) or not token or not namespace:
        raise ValueError("Set NORTHFLANK_PROJECT_ID, NORTHFLANK_API_TOKEN, and the Docker Hub namespace.")
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or urlsplit(site).scheme != "https":
        raise ValueError("A full release SHA and an HTTPS NORTHFLANK_SITE_URL are required.")
    if not re.fullmatch(r"/itineraries/[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", share_path):
        raise ValueError("Set NORTHFLANK_SMOKE_SHARE_PATH to a saved /itineraries/<uuid> path.")

    for service in ("soymilk-planner", "soymilk-web"):
        rollout(project, service, f"{namespace}/{service}:{sha}", token)

    verify_public_demo(site, share_path)


if __name__ == "__main__":
    main()
