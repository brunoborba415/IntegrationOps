'''Contratos de resposta compartilhados pela API.'''

from typing import Generic, TypeVar

from pydantic import BaseModel, Field


ResponseItem = TypeVar('ResponseItem')


class Page(BaseModel, Generic[ResponseItem]):
    '''Página baseada em offset retornada pelos endpoints de coleção.'''

    items: list[ResponseItem]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
