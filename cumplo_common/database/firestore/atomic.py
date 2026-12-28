"""Atomic changes to Firestore documents."""

from collections.abc import Callable
from random import uniform
from time import sleep

from google.api_core.exceptions import Aborted, AlreadyExists, FailedPrecondition
from google.cloud.firestore import Client as FirestoreClient
from google.cloud.firestore import DocumentReference

from cumplo_common.models.base_model import BaseModel

MAX_UPDATE_ATTEMPTS = 10
MAX_BACKOFF_SECONDS = 0.2


class ConcurrentUpdateError(Exception):
    """Raised when a document keeps changing while it's being updated."""


def create(document: DocumentReference, model: BaseModel) -> bool:
    """Create a document, and return whether this call was the one that created it."""
    try:
        document.create(model.model_dump())
    except (Aborted, AlreadyExists):
        return False
    return True


def update[Model: BaseModel](
    client: FirestoreClient, document: DocumentReference, model: type[Model], change: Callable[[Model], Model]
) -> Model | None:
    """
    Apply a change to a document, only if nobody else modified it since it was read.

    Args:
        client (FirestoreClient): The client that holds the document
        document (DocumentReference): The document to be updated
        model (type[Model]): The model of its content
        change (Callable[[Model], Model]): Pure function that returns the new state, it may run more than once

    Raises:
        ConcurrentUpdateError: When other workers keep modifying the document

    Returns:
        Model | None: The resulting content, or None if the document doesn't exist

    """
    for _ in range(MAX_UPDATE_ATTEMPTS):
        snapshot = document.get()
        if not (data := snapshot.to_dict()):
            return None

        current = model.model_validate(data)
        updated = change(current)
        if updated == current:
            return current

        try:
            unchanged = client.write_option(last_update_time=snapshot.update_time)
            document.update(updated.model_dump(), option=unchanged)
        except (Aborted, FailedPrecondition):
            sleep(uniform(0, MAX_BACKOFF_SECONDS))  # noqa: S311
        else:
            return updated

    raise ConcurrentUpdateError(f"Document {document.id} changed {MAX_UPDATE_ATTEMPTS} times")
