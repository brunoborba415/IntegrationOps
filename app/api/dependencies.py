'''Dependências FastAPI compartilhadas pelas rotas.'''

import logging
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import SessionLocal


LOGGER = logging.getLogger('integrationops.api')


def get_database_session() -> Iterator[Session]:
    '''Fornece uma sessão e converte falhas do banco em HTTP 503.'''
    with SessionLocal() as session:
        try:
            yield session
        except SQLAlchemyError as exc:
            session.rollback()
            LOGGER.exception('Falha no banco de dados durante requisição da API')
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail='Banco de dados temporariamente indisponível.',
            ) from exc


SessionDependency = Annotated[Session, Depends(get_database_session)]
