"""
WebSocket API endpoint for real-time seat updates.
Task 7.5: Implement WebSocket endpoint
Requirements: 10.1-10.5, 22.1-22.6
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.deps import get_auth_service
from app.services.auth_service import AuthService
from app.services.websocket_manager import ConnectionManager

router = APIRouter(prefix="/ws", tags=["websocket"])

bearer_scheme = HTTPBearer(auto_error=False)


def get_websocket_manager(request: Request) -> ConnectionManager:
    """Get the WebSocket manager from app state."""
    return request.app.state.websocket_manager


@router.websocket("/shows/{show_id}")
async def websocket_endpoint(
    show_id: str,
    websocket: WebSocket,
    auth_service: AuthService = Depends(get_auth_service),
):
    """
    WebSocket endpoint for real-time seat updates for a show.
    
    Requirements: 10.1-10.5, 22.1-22.6
    
    Authentication:
    - Optional JWT token via query parameter: ?token=<jwt>
    - Unauthenticated connections allowed for viewing
    
    Message Types:
    - ping: Client heartbeat (responds with pong)
    - pong: Response to server ping
    - subscribe: Subscribe to show updates (automatic on connect)
    - unsubscribe: Unsubscribe from updates (automatic on disconnect)
    
    Broadcast Message Types:
    - seat_update: Single seat status change
    - bulk_update: Multiple seat status changes (e.g., lock expiry)
    """
    # Get WebSocket manager from app state
    manager: ConnectionManager = websocket.app.state.websocket_manager
    
    # Try to authenticate the user
    user_id = None
    try:
        # Get token from query params
        token = websocket.query_params.get("token")
        if token:
            user = auth_service.get_current_user(token)
            user_id = user.id
    except Exception:
        # Allow unauthenticated connections for viewing
        pass

    # Connect to the show group
    await manager.connect(show_id, websocket, user_id)
    
    try:
        # Send welcome message
        await manager.send_personal_message(
            {
                "type": "connected",
                "show_id": show_id,
                "authenticated": user_id is not None,
            },
            websocket
        )
        
        # Listen for messages
        while True:
            data = await websocket.receive_json()
            
            # Handle ping/pong for heartbeat
            if data.get("type") == "ping":
                await manager.send_personal_message({"type": "pong"}, websocket)
                
            elif data.get("type") == "pong":
                # Update last ping timestamp
                manager.update_last_ping(show_id, websocket)
            
            # Note: Seat updates are broadcast by the service layer, not by clients
            # Clients should not send seat_update messages directly
    
    except WebSocketDisconnect:
        manager.disconnect(show_id, websocket)
    except Exception as e:
        # Log error and disconnect
        manager.disconnect(show_id, websocket)
        raise
