"""
Holds each session's SalesGraphState between API calls.

An in-process dict is enough for a single-instance demo. In production,
swap this for Redis (store/retrieve JSON, same get/set/exists interface)
so state survives restarts and works across multiple app instances —
no other module needs to change.
"""
from typing import Dict, Optional

from app.state.graph_state import SalesGraphState, new_state

_sessions: Dict[str, SalesGraphState] = {}


def get_or_create(session_id: str) -> SalesGraphState:
    if session_id not in _sessions:
        _sessions[session_id] = new_state(session_id)
    return _sessions[session_id]


def get(session_id: str) -> Optional[SalesGraphState]:
    return _sessions.get(session_id)


def save(session_id: str, state: SalesGraphState) -> None:
    _sessions[session_id] = state


def all_sessions():
    return _sessions
