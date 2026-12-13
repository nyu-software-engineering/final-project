"""MongoDB connection management for Monkey Mayhem."""

import os

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .errors import DatabaseConfigurationError, DataStoreError

CONNECTION_TIMEOUT_MS = 5000


def _get_required_env(name: str) -> str:
    """Retrieve a required environment variable."""
    value = os.getenv(name)

    if value is None or not value.strip():
        raise DatabaseConfigurationError(
            f"Missing required environment variable: {name}"
        )

    return value


def _get_port() -> int:
    """Retrieve and validate the MongoDB port."""
    try:
        port = int(_get_required_env("MONGO_PORT"))
    except ValueError as error:
        raise DatabaseConfigurationError("MONGO_PORT must be an integer.") from error

    if not 1 <= port <= 65535:
        raise DatabaseConfigurationError("MONGO_PORT must be between 1 and 65535.")

    return port


def create_client() -> MongoClient:
    """Create and verify an authenticated MongoDB client."""
    load_dotenv()

    host = _get_required_env("MONGO_HOST")
    port = _get_port()
    database_name = _get_required_env("MONGO_DB_NAME")
    username = _get_required_env("MONGO_USERNAME")
    password = _get_required_env("MONGO_PASSWORD")

    client = None

    try:
        client = MongoClient(
            host=host,
            port=port,
            username=username,
            password=password,
            authSource=database_name,
            serverSelectionTimeoutMS=CONNECTION_TIMEOUT_MS,
            connectTimeoutMS=CONNECTION_TIMEOUT_MS,
            socketTimeoutMS=CONNECTION_TIMEOUT_MS,
        )

        client.admin.command("ping")

        return client

    except PyMongoError as error:
        if client is not None:
            client.close()

        raise DataStoreError("Unable to connect to MongoDB.") from error


def get_database(client: MongoClient) -> Database:
    """Return the configured application database."""
    database_name = _get_required_env("MONGO_DB_NAME")
    return client[database_name]


def close_client(client: MongoClient) -> None:
    """Close the MongoDB client and release its resources."""
    client.close()
