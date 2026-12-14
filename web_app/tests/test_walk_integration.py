"""Integration tests for planning, updating and sharing city walks."""

import json
import unittest
from unittest.mock import Mock, patch

from markupsafe import escape
from mongomock import MongoClient

from route_planner.app import app as planner_app
from web_app.app import create_app


class WalkIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.database = MongoClient().soymilk

        self.config = {
            "TESTING": True,
            "SECRET_KEY": "integration-test-only",
            "PLANNER_URL": "http://planner:5001",
        }

        self.app = create_app(self.config, self.database)
        self.client = self.app.test_client()
        self.planner = planner_app.test_client()

        result = self.app.test_cli_runner().invoke(
            args=["import-places"]
        )

        self.assertEqual(result.exit_code, 0, result.output)

        self.generate_url = "/api/itineraries/generate"
        self.save_url = "/api/itineraries"

        self.options = {
            "time_limit_minutes": 90,
            "budget_cents": 1500,
            "preferred_categories": ["books", "coffee"],
        }

        planner_patch = patch(
            "web_app.planner_client.requests.post",
            side_effect=self.send_to_planner,
        )

        self.planner_request = planner_patch.start()
        self.addCleanup(planner_patch.stop)

    def send_to_planner(self, url, **kwargs):
        """Send the web request through the actual planner API."""
        self.assertEqual(url, "http://planner:5001/plan")

        payload = kwargs["json"]

        result = self.planner.post(
            "/plan",
            json=payload,
        )

        response = Mock()
        response.status_code = result.status_code
        response.json.return_value = result.get_json()

        return response

    def generate(self, **changes):
        """Generate a walk with optional changes."""
        options = {**self.options, **changes}

        response = self.client.post(
            self.generate_url,
            json=options,
        )

        return response

    def save(self, token):
        return self.client.post(
            self.save_url,
            json={"save_token": token},
        )

    def get_ids(self, itinerary):
        return [
            stop["place"]["id"]
            for stop in itinerary["stops"]
        ]

    def assert_route_totals(self, itinerary):
        stops = itinerary["stops"]

        walking = sum(
            stop["walk_minutes"] for stop in stops
        )

        visiting = sum(
            stop["place"]["visit_minutes"]
            for stop in stops
        )

        cost = sum(
            stop["place"]["cost_cents"]
            for stop in stops
        )

        self.assertEqual(
            itinerary["total_minutes"],
            walking + visiting,
        )

        self.assertEqual(
            itinerary["total_cost_cents"],
            cost,
        )

    def test_catalog_is_available_before_planning(self):
        response = self.client.get("/api/places")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertGreaterEqual(len(data["places"]), 3)
        self.assertIn("books", data["categories"])
        self.assertIn("coffee", data["categories"])

        self.planner_request.assert_not_called()

    def test_generate_walk_through_both_services(self):
        response = self.generate()

        self.assertEqual(response.status_code, 200)

        data = response.get_json()
        itinerary = data["itinerary"]

        self.assertIn("save_token", data)
        self.assertIn(len(itinerary["stops"]), (3, 4))
        self.assertLessEqual(itinerary["total_minutes"], 90)
        self.assertLessEqual(itinerary["total_cost_cents"], 1500)

        self.assert_route_totals(itinerary)

        self.planner_request.assert_called_once()

    def test_generated_stops_match_catalog(self):
        catalog = self.client.get("/api/places").get_json()

        places = {
            place["id"]: place
            for place in catalog["places"]
        }

        response = self.generate()
        self.assertEqual(response.status_code, 200)

        itinerary = response.get_json()["itinerary"]

        for stop in itinerary["stops"]:
            place = stop["place"]

            self.assertIn(place["id"], places)
            self.assertEqual(place, places[place["id"]])

    def test_regenerate_with_lower_budget(self):
        first = self.generate()

        second = self.generate(
            budget_cents=500,
            locked_place_id="bookstore",
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)

        original = first.get_json()["itinerary"]
        updated = second.get_json()["itinerary"]

        self.assertIn("bookstore", self.get_ids(original))
        self.assertIn("bookstore", self.get_ids(updated))

        self.assertLessEqual(
            updated["total_cost_cents"], 500
        )

        self.assertLess(
            updated["total_cost_cents"],
            original["total_cost_cents"],
        )

        self.assertNotEqual(
            set(self.get_ids(original)),
            set(self.get_ids(updated)),
        )

        self.assert_route_totals(updated)

    def test_free_walk_through_web_api(self):
        response = self.generate(
            budget_cents=0,
            preferred_categories=["park", "outdoors"],
        )

        self.assertEqual(response.status_code, 200)

        itinerary = response.get_json()["itinerary"]

        self.assertEqual(itinerary["total_cost_cents"], 0)

        for stop in itinerary["stops"]:
            self.assertEqual(
                stop["place"]["cost_cents"], 0
            )

    def test_impossible_walk_returns_no_token(self):
        response = self.generate(
            time_limit_minutes=1,
            budget_cents=0,
        )

        self.assertEqual(response.status_code, 422)

        data = response.get_json()

        self.assertIn("error", data)
        self.assertNotIn("save_token", data)
        self.assertNotIn("itinerary", data)

    def test_required_cafe_over_budget(self):
        response = self.generate(
            budget_cents=0,
            locked_place_id="cafe",
        )

        self.assertEqual(response.status_code, 422)
        self.assertIn(
            "required stop",
            response.get_json()["error"],
        )

    def test_unknown_place_stops_before_planner(self):
        response = self.generate(
            locked_place_id="missing-place",
        )

        self.assertEqual(response.status_code, 400)
        self.planner_request.assert_not_called()

    def test_generate_and_save_walk(self):
        generated = self.generate()

        self.assertEqual(generated.status_code, 200)

        token = generated.get_json()["save_token"]
        saved = self.save(token)

        self.assertEqual(saved.status_code, 201)
        self.assertIn("share_path", saved.get_json())

        self.assertEqual(
            self.database.itineraries.count_documents({}),
            1,
        )

    def test_reopen_saved_walk_in_another_client(self):
        generated = self.generate().get_json()

        saved = self.save(generated["save_token"])
        self.assertEqual(saved.status_code, 201)

        path = saved.get_json()["share_path"]

        other_app = create_app(self.config, self.database)
        other_client = other_app.test_client()

        response = other_client.get("/api" + path)

        self.assertEqual(response.status_code, 200)

        reopened = response.get_json()["itinerary"]

        self.assertEqual(
            reopened,
            generated["itinerary"],
        )

    def test_shared_page_displays_generated_stops(self):
        generated = self.generate().get_json()

        saved = self.save(generated["save_token"])
        path = saved.get_json()["share_path"]

        page = self.client.get(path)

        self.assertEqual(page.status_code, 200)
        self.assertIn('id="walk-map"', page.text)
        self.assertNotIn('class="must-visit"', page.text)

        for stop in generated["itinerary"]["stops"]:
            name = stop["place"]["name"]

            self.assertIn(str(escape(name)), page.text)

    def test_shared_map_keeps_stop_order_and_required_place_without_the_catalog(self):
        generated = self.generate(budget_cents=500, locked_place_id="bookstore").get_json()
        itinerary = generated["itinerary"]
        self.assertEqual(itinerary["locked_place_id"], "bookstore")
        saved = self.save(generated["save_token"]).get_json()
        self.database.place_catalogs.delete_many({})

        page = self.client.get(saved["share_path"])
        self.assertEqual(page.status_code, 200)
        self.assertIn("data-start='[40.7308, -73.9973]'", page.text)
        self.assertIn("/static/walk-map.js", page.text)
        markers = page.text.split("<li data-coordinates=")[1:]
        self.assertEqual(len(markers), len(itinerary["stops"]))
        for marker, stop in zip(markers, itinerary["stops"]):
            place = stop["place"]
            self.assertIn(json.dumps(place["coordinates"]), marker)
            self.assertEqual('class="must-visit"' in marker, place["id"] == "bookstore")

    def test_saving_same_walk_twice(self):
        generated = self.generate().get_json()

        token = generated["save_token"]

        first = self.save(token)
        second = self.save(token)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)

        self.assertEqual(
            first.get_json()["share_path"],
            second.get_json()["share_path"],
        )

        self.assertEqual(
            self.database.itineraries.count_documents({}),
            1,
        )

    def test_original_saved_walk_survives_replanning(self):
        original = self.generate().get_json()

        saved = self.save(original["save_token"])
        path = saved.get_json()["share_path"]

        updated = self.generate(
            budget_cents=500,
            locked_place_id="bookstore",
        )

        self.assertEqual(updated.status_code, 200)

        reopened = self.client.get("/api" + path)

        self.assertEqual(
            reopened.get_json()["itinerary"],
            original["itinerary"],
        )

    def test_full_presentation_scenario(self):
        first = self.generate()

        self.assertEqual(first.status_code, 200)

        original = first.get_json()["itinerary"]

        self.assertIn("bookstore", self.get_ids(original))

        second = self.generate(
            time_limit_minutes=90,
            budget_cents=500,
            locked_place_id="bookstore",
        )

        self.assertEqual(second.status_code, 200)

        updated = second.get_json()

        self.assertIn(
            "bookstore",
            self.get_ids(updated["itinerary"]),
        )

        self.assertLessEqual(
            updated["itinerary"]["total_cost_cents"],
            500,
        )

        saved = self.save(updated["save_token"])

        self.assertEqual(saved.status_code, 201)

        path = saved.get_json()["share_path"]

        new_client = self.app.test_client()

        reopened = new_client.get("/api" + path)

        self.assertEqual(reopened.status_code, 200)

        self.assertEqual(
            reopened.get_json()["itinerary"],
            updated["itinerary"],
        )

        page = new_client.get(path)

        self.assertEqual(page.status_code, 200)

        self.assertEqual(
            self.planner_request.call_count, 2
        )


if __name__ == "__main__":
    unittest.main()
