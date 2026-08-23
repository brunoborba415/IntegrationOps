'''Shared API response contracts.'''

from typing import Generic, TypeVar

from pydantic import BaseModel, Field


ResponseItem = TypeVar('ResponseItem')


class Page(BaseModel, Generic[ResponseItem]):
    '''Offset-based page returned by collection endpoints.'''

    items: list[ResponseItem]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)

