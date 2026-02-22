"""WebSocket Manager for real-time execution progress updates.

Provides real-time push notifications for:
- Execution step progress
- Batch execution updates
- Import task progress
"""
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Set, Any, Optional
from flask import request
from flask_socketio import SocketIO, emit, join_room, leave_room

# Beijing timezone
BEIJING_TZ = timezone(timedelta(hours=8))


def beijing_now() -> datetime:
    """Get current time in Beijing timezone."""
    return datetime.now(BEIJING_TZ)


class WebSocketManager:
    """WebSocket connection manager for real-time updates."""

    def __init__(self, socketio: SocketIO = None):
        self.socketio = socketio
        # Store active connections by execution ID
        self.execution_rooms: Dict[str, Set[str]] = {}
        # Store active connections by batch run ID
        self.batch_rooms: Dict[str, Set[str]] = {}
        # Store active connections by import task ID
        self.import_rooms: Dict[str, Set[str]] = {}

    def init_app(self, socketio: SocketIO):
        """Initialize with SocketIO instance."""
        self.socketio = socketio

    def join_execution(self, execution_id: str, sid: str = None):
        """Join an execution room to receive updates."""
        room = f"execution_{execution_id}"
        if sid:
            join_room(room, sid=sid)
        else:
            join_room(room)
        if execution_id not in self.execution_rooms:
            self.execution_rooms[execution_id] = set()
        self.execution_rooms[execution_id].add(sid or request.sid)
        print(f"[WS] Client joined execution room: {execution_id}")

    def leave_execution(self, execution_id: str, sid: str = None):
        """Leave an execution room."""
        room = f"execution_{execution_id}"
        if sid:
            leave_room(room, sid=sid)
        else:
            leave_room(room)
        if execution_id in self.execution_rooms:
            self.execution_rooms[execution_id].discard(sid or request.sid)
            if not self.execution_rooms[execution_id]:
                del self.execution_rooms[execution_id]
        print(f"[WS] Client left execution room: {execution_id}")

    def join_batch(self, batch_id: str, sid: str = None):
        """Join a batch run room to receive updates."""
        room = f"batch_{batch_id}"
        if sid:
            join_room(room, sid=sid)
        else:
            join_room(room)
        if batch_id not in self.batch_rooms:
            self.batch_rooms[batch_id] = set()
        self.batch_rooms[batch_id].add(sid or request.sid)
        print(f"[WS] Client joined batch room: {batch_id}")

    def leave_batch(self, batch_id: str, sid: str = None):
        """Leave a batch run room."""
        room = f"batch_{batch_id}"
        if sid:
            leave_room(room, sid=sid)
        else:
            leave_room(room)
        if batch_id in self.batch_rooms:
            self.batch_rooms[batch_id].discard(sid or request.sid)
            if not self.batch_rooms[batch_id]:
                del self.batch_rooms[batch_id]
        print(f"[WS] Client left batch room: {batch_id}")

    def join_import(self, task_id: str, sid: str = None):
        """Join an import task room to receive updates."""
        room = f"import_{task_id}"
        if sid:
            join_room(room, sid=sid)
        else:
            join_room(room)
        if task_id not in self.import_rooms:
            self.import_rooms[task_id] = set()
        self.import_rooms[task_id].add(sid or request.sid)
        print(f"[WS] Client joined import room: {task_id}")

    def leave_import(self, task_id: str, sid: str = None):
        """Leave an import task room."""
        room = f"import_{task_id}"
        if sid:
            leave_room(room, sid=sid)
        else:
            leave_room(room)
        if task_id in self.import_rooms:
            self.import_rooms[task_id].discard(sid or request.sid)
            if not self.import_rooms[task_id]:
                del self.import_rooms[task_id]
        print(f"[WS] Client left import room: {task_id}")

    # ========== Execution Progress Updates ==========

    def emit_execution_update(self, execution_id: str, data: Dict[str, Any]):
        """Broadcast execution progress update to all subscribers."""
        if not self.socketio:
            return
        room = f"execution_{execution_id}"
        message = {
            "type": "execution_update",
            "execution_id": execution_id,
            "data": data,
            "timestamp": beijing_now().isoformat()
        }
        self.socketio.emit("execution_update", message, room=room)
        print(f"[WS] Emitted execution update: {execution_id} - {data.get('status', 'unknown')}")

    def emit_step_update(self, execution_id: str, step_data: Dict[str, Any]):
        """Broadcast step progress update."""
        if not self.socketio:
            return
        room = f"execution_{execution_id}"
        message = {
            "type": "step_update",
            "execution_id": execution_id,
            "data": step_data,
            "timestamp": beijing_now().isoformat()
        }
        self.socketio.emit("step_update", message, room=room)
        print(f"[WS] Emitted step update: {execution_id} - Step {step_data.get('step_index', '?')}")

    # ========== Batch Run Updates ==========

    def emit_batch_update(self, batch_id: str, data: Dict[str, Any]):
        """Broadcast batch execution progress update."""
        if not self.socketio:
            return
        room = f"batch_{batch_id}"
        message = {
            "type": "batch_update",
            "batch_id": batch_id,
            "data": data,
            "timestamp": beijing_now().isoformat()
        }
        self.socketio.emit("batch_update", message, room=room)
        print(f"[WS] Emitted batch update: {batch_id} - {data.get('status', 'unknown')}")

    def emit_batch_item_update(self, batch_id: str, item_data: Dict[str, Any]):
        """Broadcast individual batch item progress."""
        if not self.socketio:
            return
        room = f"batch_{batch_id}"
        message = {
            "type": "batch_item_update",
            "batch_id": batch_id,
            "data": item_data,
            "timestamp": beijing_now().isoformat()
        }
        self.socketio.emit("batch_item_update", message, room=room)

    def emit_batch_list_update(self, data: Dict[str, Any]):
        """Broadcast batch list update to all connected clients."""
        if not self.socketio:
            return
        message = {
            "type": "batch_list_update",
            "data": data,
            "timestamp": beijing_now().isoformat()
        }
        self.socketio.emit("batch_list_update", message)

    # ========== Import Task Updates ==========

    def emit_import_update(self, task_id: str, data: Dict[str, Any]):
        """Broadcast import task progress update."""
        if not self.socketio:
            return
        room = f"import_{task_id}"
        message = {
            "type": "import_update",
            "task_id": task_id,
            "data": data,
            "timestamp": beijing_now().isoformat()
        }
        self.socketio.emit("import_update", message, room=room)
        print(f"[WS] Emitted import update: {task_id} - {data.get('status', 'unknown')}")

    # ========== Utility Methods ==========

    def get_connection_count(self) -> Dict[str, int]:
        """Get current connection counts."""
        return {
            "execution_rooms": len(self.execution_rooms),
            "batch_rooms": len(self.batch_rooms),
            "import_rooms": len(self.import_rooms),
        }


# Global WebSocket manager instance
ws_manager = WebSocketManager()


def init_socketio_events(socketio: SocketIO):
    """Initialize Socket.IO event handlers."""
    
    @socketio.on("connect")
    def handle_connect():
        print(f"[WS] Client connected: {request.sid}")
        emit("connected", {"message": "Connected to OmniUI WebSocket"})

    @socketio.on("disconnect")
    def handle_disconnect():
        print(f"[WS] Client disconnected: {request.sid}")
        # Clean up any rooms the client was in
        sid = request.sid
        for execution_id in list(ws_manager.execution_rooms.keys()):
            ws_manager.execution_rooms[execution_id].discard(sid)
        for batch_id in list(ws_manager.batch_rooms.keys()):
            ws_manager.batch_rooms[batch_id].discard(sid)
        for task_id in list(ws_manager.import_rooms.keys()):
            ws_manager.import_rooms[task_id].discard(sid)

    @socketio.on("subscribe_execution")
    def handle_subscribe_execution(data):
        """Subscribe to execution updates."""
        execution_id = data.get("execution_id")
        if execution_id:
            ws_manager.join_execution(execution_id)
            emit("subscribed", {"room": f"execution_{execution_id}"})

    @socketio.on("unsubscribe_execution")
    def handle_unsubscribe_execution(data):
        """Unsubscribe from execution updates."""
        execution_id = data.get("execution_id")
        if execution_id:
            ws_manager.leave_execution(execution_id)

    @socketio.on("subscribe_batch")
    def handle_subscribe_batch(data):
        """Subscribe to batch run updates."""
        batch_id = data.get("batch_id")
        if batch_id:
            ws_manager.join_batch(batch_id)
            emit("subscribed", {"room": f"batch_{batch_id}"})

    @socketio.on("unsubscribe_batch")
    def handle_unsubscribe_batch(data):
        """Unsubscribe from batch run updates."""
        batch_id = data.get("batch_id")
        if batch_id:
            ws_manager.leave_batch(batch_id)

    @socketio.on("subscribe_import")
    def handle_subscribe_import(data):
        """Subscribe to import task updates."""
        task_id = data.get("task_id")
        if task_id:
            ws_manager.join_import(task_id)
            emit("subscribed", {"room": f"import_{task_id}"})

    @socketio.on("unsubscribe_import")
    def handle_unsubscribe_import(data):
        """Unsubscribe from import task updates."""
        task_id = data.get("task_id")
        if task_id:
            ws_manager.leave_import(task_id)


# Convenience functions for use in other modules
def emit_progress(execution_id: str, step_index: int, step_name: str, status: str, 
                  message: str = None, screenshot_url: str = None, error: str = None):
    """Emit step progress update."""
    ws_manager.emit_step_update(execution_id, {
        "step_index": step_index,
        "step_name": step_name,
        "status": status,
        "message": message,
        "screenshot_url": screenshot_url,
        "error": error
    })


def emit_execution_status(execution_id: str, status: str, error: str = None,
                          start_time: str = None, end_time: str = None):
    """Emit execution status update."""
    ws_manager.emit_execution_update(execution_id, {
        "status": status,
        "error": error,
        "start_time": start_time,
        "end_time": end_time
    })


def emit_batch_status(batch_id: str, status: str, total: int, passed: int, failed: int,
                      current_index: int = None, current_case: str = None):
    """Emit batch run status update."""
    ws_manager.emit_batch_update(batch_id, {
        "status": status,
        "total_count": total,
        "passed_count": passed,
        "failed_count": failed,
        "current_index": current_index,
        "current_case": current_case
    })
