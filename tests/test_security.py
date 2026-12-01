from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import AsyncMock
import jwt
import pytest
from fastapi import HTTPException
from app.config import settings
from app.models import User
from app.security import hash_password, verify_password, create_access_token, current_user, require_roles


def test_password_hash_roundtrip():
    encoded=hash_password('Password123!')
    assert encoded!='Password123!' and verify_password('Password123!',encoded)
    assert not verify_password('wrong',encoded)

@pytest.mark.parametrize('case',['malformed','expired','missing_sub','bad_uuid','unknown','inactive','valid'])
async def test_current_user(case):
    user=User(id=uuid4(),email='test@example.com',role='user',is_active=case!='inactive')
    db=AsyncMock(); db.get.return_value=None if case=='unknown' else user
    claims={'sub':str(user.id),'exp':datetime.now(timezone.utc)+timedelta(minutes=5)}
    if case=='expired': claims['exp']=datetime.now(timezone.utc)-timedelta(minutes=5)
    if case=='missing_sub': claims.pop('sub')
    if case=='bad_uuid': claims['sub']='invalid'
    token=jwt.encode(claims,settings.jwt_secret,algorithm=settings.jwt_algorithm)
    if case=='malformed': token='bad'
    if case=='valid':
        assert await current_user(create_access_token(user),db) is user
    else:
        with pytest.raises(HTTPException) as e: await current_user(token,db)
        assert e.value.status_code==401

@pytest.mark.parametrize('role',['admin','user'])
async def test_roles(role):
    user=User(role=role)
    dependency=require_roles('admin')
    if role=='admin': assert await dependency(user) is user
    else:
        with pytest.raises(HTTPException) as e: await dependency(user)
        assert e.value.status_code==403
