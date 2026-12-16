"""Check the MongoDB deadline adapter independently of a running server."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier, Lock
from unittest import TestCase, skipUnless
from unittest.mock import Mock
from uuid import uuid4

from bson import BSON
from bson.codec_options import CodecOptions
from pymongo import ReadPreference, ReturnDocument
from pymongo.errors import AutoReconnect, DuplicateKeyError
from pymongo.write_concern import WriteConcern

from backend import db
from backend.deadline_store import TURN_DEADLINES, MongoDeadlineStore
from backend.game_engine import PlayerGame
from backend.game_sessions import create_session

NOW = datetime(2026, 12, 15, 10, 30, 0, 123456, timezone.utc)
STORED = NOW.replace(microsecond=123000)


class DeadlineStoreTests(TestCase):
    """Use a shared collection double with real BSON timestamp conversion."""

    def setUp(self):
        self.documents = {}
        self.lock = Lock()
        self.collection = Mock(
            write_concern=WriteConcern(w="majority"), codec_options=CodecOptions()
        )
        self.primary = self.collection.with_options.return_value
        self.primary.find_one.side_effect = lambda query: self.documents.get(
            query["_id"]
        )
        self.primary.find_one_and_update.side_effect = self._upsert
        self.store = MongoDeadlineStore(self.collection)

    def _upsert(self, query, update, *, upsert, return_document):
        self.assertTrue(upsert)
        self.assertEqual(return_document, ReturnDocument.AFTER)
        self.assertEqual(set(update), {"$setOnInsert"})
        options = self.collection.with_options.call_args.kwargs["codec_options"]
        document = BSON.encode(update["$setOnInsert"]).decode(codec_options=options)
        with self.lock:
            return self.documents.setdefault(query["_id"], document)

    def test_missing_then_repeated_and_restarted(self):
        """Independent instances see the same original millisecond deadline."""
        self.assertIsNone(self.store.get("one"))
        local = NOW.astimezone(timezone(timedelta(hours=5)))
        result = self.store.get_or_create("one", local)
        self.assertEqual(result, STORED)
        self.assertIs(result.tzinfo, timezone.utc)
        self.primary.find_one_and_update.assert_called_once_with(
            {"_id": "one"},
            {"$setOnInsert": {"deadline": NOW}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        restarted = MongoDeadlineStore(self.collection)
        self.assertEqual(restarted.get("one"), STORED)
        later = NOW + timedelta(seconds=30)
        self.assertEqual(restarted.get_or_create("one", later), STORED)
        self.assertEqual(
            restarted.get_or_create("two", later), STORED + timedelta(seconds=30)
        )

    def test_engine_reopens_across_requests(self):
        """A new PlayerGame and store cannot extend the first round."""
        repository = Mock()
        state = create_session("player")
        repository.get_session.return_value = state

        def open_at(now):
            game = PlayerGame(
                state.session_id,
                state.user_id,
                repository,
                MongoDeadlineStore(self.collection),
                clock=lambda: now,
            )
            return game.open_round(1)

        first = open_at(NOW)
        self.assertEqual(open_at(NOW + timedelta(seconds=5)), first)
        self.assertEqual(self.store.get(first.turn_id), first.deadline)

    def test_concurrent_open(self):
        """Race different proposals against a simulated atomic collection."""
        workers = 8
        start = Barrier(workers, timeout=5)
        proposals = [STORED + timedelta(seconds=i) for i in range(workers)]

        def open_turn(proposal):
            store = MongoDeadlineStore(self.collection)
            start.wait()
            return store.get_or_create("race", proposal)

        with ThreadPoolExecutor(workers) as pool:
            results = list(pool.map(open_turn, proposals))
        self.assertIn(results[0], proposals)
        self.assertEqual(set(results), {self.store.get("race")})
        self.assertEqual(len(self.documents), 1)

    def test_duplicate_key_reads_winner_from_primary(self):
        """A competing insert wins even when a different deadline was proposed."""
        self.documents["race"] = {"deadline": STORED}
        self.primary.find_one_and_update.side_effect = DuplicateKeyError("race")
        self.assertEqual(
            self.store.get_or_create("race", NOW + timedelta(days=1)), STORED
        )
        self.primary.find_one.assert_called_once_with({"_id": "race"})
        options = self.collection.with_options.call_args.kwargs
        self.assertEqual(options["read_preference"], ReadPreference.PRIMARY)

    def test_unresolved_duplicate(self):
        """Never substitute a proposed deadline when the winner cannot be found."""
        self.primary.find_one_and_update.side_effect = DuplicateKeyError("race")
        with self.assertRaises(DuplicateKeyError):
            self.store.get_or_create("race", NOW)

    def test_storage_failures(self):
        """Pass read, write and race recovery failures to the caller."""
        self.primary.find_one.side_effect = AutoReconnect("read")
        with self.assertRaises(AutoReconnect):
            self.store.get("turn")
        for error in (AutoReconnect("write"), DuplicateKeyError("race")):
            self.primary.find_one_and_update.side_effect = error
            with self.assertRaises(AutoReconnect):
                self.store.get_or_create("turn", NOW)

    def test_missing_or_corrupt_result(self):
        """Bad storage results must not be treated as fresh rounds."""
        self.primary.find_one_and_update.side_effect = None
        for result in (None, {}, {"deadline": "invalid"}):
            self.primary.find_one_and_update.return_value = result
            with self.assertRaises(RuntimeError):
                self.store.get_or_create("turn", NOW)

    def test_invalid_inputs(self):
        """Reject naive proposals and invalid IDs before database access."""
        with self.assertRaises(ValueError):
            self.store.get_or_create("turn", NOW.replace(tzinfo=None))
        for invalid in (" ", {"$ne": "turn"}):
            with self.assertRaises(ValueError):
                self.store.get(invalid)
            with self.assertRaises(ValueError):
                self.store.get_or_create(invalid, NOW)
        self.primary.find_one.assert_not_called()
        self.primary.find_one_and_update.assert_not_called()

    def test_unacknowledged_collection(self):
        """The adapter must be able to confirm the stored result."""
        self.collection.write_concern = WriteConcern(w=0)
        with self.assertRaises(ValueError):
            MongoDeadlineStore(self.collection)


@skipUnless(os.getenv("RUN_DEADLINE_MONGO") == "1", "Local MongoDB opt-in")
class LiveDeadlineTests(TestCase):
    """Exercise real MongoDB in a unique local database with no project data."""

    def test_race_and_reconnect(self):
        """Concurrent upserts and a new client must observe the same deadline."""
        settings = {
            "MONGO_URI": db.DEFAULT_URI,
            "MONGO_DB_NAME": f"deadline_test_{uuid4().hex}",
        }
        client, database = db.connect(settings)
        with client:
            self.assertTrue(db.ping(client))
            collection = database.create_collection(TURN_DEADLINES)
            try:
                start = Barrier(8, timeout=10)

                def compete(index):
                    store = MongoDeadlineStore(collection)
                    start.wait()
                    return store.get_or_create("race", NOW + timedelta(seconds=index))

                with ThreadPoolExecutor(8) as pool:
                    results = list(pool.map(compete, range(8)))
                self.assertEqual(len(set(results)), 1)
                self.assertIn(
                    results[0], [STORED + timedelta(seconds=i) for i in range(8)]
                )
                self.assertEqual(collection.count_documents({}), 1)
                fresh, reopened = db.connect(settings)
                with fresh:
                    store = MongoDeadlineStore(reopened[TURN_DEADLINES])
                    self.assertEqual(store.get("race"), results[0])
            finally:
                client.drop_database(settings["MONGO_DB_NAME"])
