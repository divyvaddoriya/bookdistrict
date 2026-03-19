from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class EventCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str | None = Field(default=None, max_length=1000)
    event_date: datetime


class EventResponse(BaseModel):
    id: str
    host_user_id: str
    title: str
    description: str | None
    event_date: datetime
    created_at: datetime


class MultiplexCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    city: str = Field(min_length=2, max_length=120)


class MultiplexResponse(BaseModel):
    id: str
    owner_user_id: str
    name: str
    city: str
    created_at: datetime


class MovieCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    duration_minutes: int = Field(gt=0)
    language: str = Field(min_length=2, max_length=50)
    description: str | None = Field(default=None, max_length=2000)

class MovieResponse(BaseModel):
    id: str
    title: str
    duration_minutes: int
    language: str
    description: str | None
    created_at: datetime


class ScreenCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    capacity: int = Field(gt=0)

class ScreenResponse(BaseModel):
    id: str
    multiplex_id: str
    name: str
    capacity: int
    created_at: datetime


class ShowCreateRequest(BaseModel):
    movie_id: str
    screen_id: str
    start_time: datetime
    end_time: datetime
    base_price_cents: int = Field(gt=0)

class ShowResponse(BaseModel):
    id: str
    movie_id: str
    screen_id: str
    start_time: datetime
    end_time: datetime
    base_price_cents: int
    created_at: datetime
