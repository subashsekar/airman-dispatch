"""Idempotency middleware for reliable operations."""

import hashlib
import json
from typing import Optional
from datetime import datetime, timedelta
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from src.database import AsyncSessionLocal
from src.models.idempotency import RequestIdempotency


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Middleware to handle idempotent requests."""
    
    async def dispatch(self, request: Request, call_next):
        """Process request with idempotency check."""
        # Only apply to POST/PUT/PATCH
        if request.method not in ("POST", "PUT", "PATCH"):
            return await call_next(request)
        
        # Check for idempotency key header
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return await call_next(request)
        
        # Read request body
        body = await request.body()
        
        # Generate request fingerprint
        fingerprint = self._generate_fingerprint(
            request.method,
            request.url.path,
            body,
            idempotency_key
        )
        
        # Check for existing request
        async with AsyncSessionLocal() as session:
            existing = await self._get_existing_request(session, fingerprint)
            
            if existing:
                if existing.status == "completed":
                    # Return cached response
                    return Response(
                        content=existing.response_body,
                        status_code=existing.response_status,
                        headers={"X-Idempotency-Replay": "true"}
                    )
                elif existing.status == "processing":
                    # Request in progress
                    return Response(
                        content=json.dumps({
                            "error": "Request already in progress",
                            "idempotency_key": idempotency_key
                        }),
                        status_code=409,
                        media_type="application/json"
                    )
            else:
                # Create new idempotency record (or get existing if duplicate)
                existing = await self._create_record(session, fingerprint, idempotency_key)
                if existing:
                    if existing.status == "completed":
                        # Return cached response
                        return Response(
                            content=existing.response_body or "{}",
                            status_code=existing.response_status or 200,
                            headers={"X-Idempotency-Replay": "true"}
                        )
                    elif existing.status == "processing":
                        # Request in progress
                        return Response(
                            content=json.dumps({
                                "error": "Request already in progress",
                                "idempotency_key": idempotency_key
                            }),
                            status_code=409,
                            media_type="application/json"
                        )
        
        # Process request
        try:
            # Reconstruct request with body
            async def receive():
                return {"type": "http.request", "body": body}
            
            request._receive = receive
            response = await call_next(request)
            
            # Store successful response
            response_body = b""
            async for chunk in response.body_iterator:
                response_body += chunk
            
            async with AsyncSessionLocal() as session:
                await self._update_record(
                    session,
                    fingerprint,
                    "completed",
                    response_body.decode(),
                    response.status_code
                )
            
            return Response(
                content=response_body,
                status_code=response.status_code,
                headers=dict(response.headers)
            )
            
        except Exception as e:
            # Store failed response
            async with AsyncSessionLocal() as session:
                await self._update_record(
                    session,
                    fingerprint,
                    "failed",
                    json.dumps({"error": str(e)}),
                    500
                )
            raise
    
    def _generate_fingerprint(
        self,
        method: str,
        path: str,
        body: bytes,
        key: str
    ) -> str:
        """Generate unique fingerprint for request."""
        data = f"{method}:{path}:{body.decode()}:{key}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    async def _get_existing_request(
        self,
        session,
        fingerprint: str
    ) -> Optional[RequestIdempotency]:
        """Get existing idempotency record."""
        from sqlalchemy import select
        
        result = await session.execute(
            select(RequestIdempotency).where(
                RequestIdempotency.request_fingerprint == fingerprint
            )
        )
        return result.scalar_one_or_none()
    
    async def _create_record(
        self,
        session,
        fingerprint: str,
        key: str
    ) -> Optional[RequestIdempotency]:
        """Create new idempotency record or return existing if duplicate."""
        from sqlalchemy import select
        
        # Check if record already exists by request_id
        result = await session.execute(
            select(RequestIdempotency).where(RequestIdempotency.request_id == key)
        )
        existing = result.scalar_one_or_none()
        if existing:
            return existing
        
        # Create new record
        record = RequestIdempotency(
            request_id=key,
            request_fingerprint=fingerprint,
            status="processing",
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        session.add(record)
        await session.commit()
        return None
    
    async def _update_record(
        self,
        session,
        fingerprint: str,
        status: str,
        response_body: str,
        response_status: int
    ) -> None:
        """Update idempotency record with response."""
        from sqlalchemy import update
        
        await session.execute(
            update(RequestIdempotency)
            .where(RequestIdempotency.request_fingerprint == fingerprint)
            .values(
                status=status,
                response_body=response_body,
                response_status=response_status
            )
        )
        await session.commit()
