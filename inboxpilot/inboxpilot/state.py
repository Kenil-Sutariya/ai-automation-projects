from __future__ import annotations

from .schemas import ProcessingStatus

ALLOWED_TRANSITIONS = {
    ProcessingStatus.RECEIVED: {ProcessingStatus.PROCESSING},
    ProcessingStatus.PROCESSING: {
        ProcessingStatus.PENDING_APPROVAL,
        ProcessingStatus.FAILED,
    },
    ProcessingStatus.PENDING_APPROVAL: {
        ProcessingStatus.APPROVED,
        ProcessingStatus.REJECTED,
        ProcessingStatus.ESCALATED,
    },
    ProcessingStatus.APPROVED: {
        ProcessingStatus.SENT,
        ProcessingStatus.DELIVERY_UNKNOWN,
    },
    ProcessingStatus.REJECTED: set(),
    ProcessingStatus.ESCALATED: set(),
    ProcessingStatus.SENT: set(),
    ProcessingStatus.FAILED: {ProcessingStatus.PROCESSING, ProcessingStatus.ESCALATED},
    ProcessingStatus.DELIVERY_UNKNOWN: {ProcessingStatus.ESCALATED},
}


def can_transition(current: ProcessingStatus, target: ProcessingStatus) -> bool:
    return target in ALLOWED_TRANSITIONS[current]


def ensure_transition(current: ProcessingStatus, target: ProcessingStatus) -> None:
    if not can_transition(current, target):
        raise ValueError(f"invalid state transition: {current} -> {target}")
