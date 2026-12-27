"""Deadline coordinator. Each confirmation gets its own transaction and retry boundary."""
import asyncio
from contextlib import asynccontextmanager
import logging

from app.modules.registration.exceptions import RegistrationError
from app.shared.database.transaction import transaction_cursor
from . import repository, service

logger = logging.getLogger(__name__)


def _confirm(operation, student_id, key):
    try:
        operation(student_id, key)
    except RegistrationError as exc:
        if exc.status_code >= 500:
            logger.error("Invalid registration for %s (%s)", key, exc.code)
            return
        # Full or ineligible selections stay Selected. Never promote a failed write.
        logger.debug("Confirmation deferred for %s (%s)", key, exc.code)


def process_deadlines():
    with transaction_cursor() as cursor:
        term = repository.acquire_due_term(cursor)
        if not term:
            return
        if term.courses_due:
            for (student_id,) in repository.pending_students(cursor, term.id):
                _confirm(service.lock_course_requests, student_id, term.id)
        if term.classes_due:
            for student_id, request_id in repository.pending_classes(cursor, term.id):
                _confirm(service.lock_class_request, student_id, request_id)


async def _poll(stop):
    while not stop.is_set():
        try:
            await asyncio.to_thread(process_deadlines)
        except Exception as exc:
            logger.error("Deadline sweep failed (%s). Will retry.", type(exc).__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=10)
        except asyncio.TimeoutError:
            pass


@asynccontextmanager
async def lifespan(app):
    stop = asyncio.Event()
    task = asyncio.create_task(_poll(stop))
    try:
        yield
    finally:
        stop.set()
        await task
