import uuid

from fastapi import UploadFile
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from data.entities.receipt import Receipt
from exceptions.ResourceNotFoundError import ResourceNotFoundError
from models.receipts.init import Init
from models.receipts.one import Receipt as ReceiptDto
from models.receipts.list import ListReceipts

LIMIT = 10


async def init(session: AsyncSession, user_uuid: str) -> Init:
    stmt = await session.execute(select(Receipt).where(Receipt.user_uuid == user_uuid))
    res = stmt.scalars().all()
    return Init(
        receipts=[ReceiptDto(uuid=r.uuid, name=r.original_name) for r in res[:LIMIT]],
        count=len(res),
    )


async def get_receipts(session: AsyncSession, user_uuid: str, page: int) -> ListReceipts:
    stmt = await session.execute(
        select(Receipt).where(Receipt.user_uuid == user_uuid).limit(LIMIT).offset(page * LIMIT)
    )
    return ListReceipts(receipts=[ReceiptDto(uuid=r.uuid, name=r.original_name) for r in stmt.scalars().all()])


async def get_file_info(session: AsyncSession, file_uuid: str, user_uuid: str) -> Receipt:
    stmt = await session.execute(select(Receipt).filter_by(uuid=file_uuid, user_uuid=user_uuid))
    file = stmt.scalar_one_or_none()
    if file is None:
        raise ResourceNotFoundError("This receipt does not exist")
    return file


async def add_receipt(session: AsyncSession, user_uuid: str, file: UploadFile):
    object_name = f"{user_uuid}/{uuid.uuid4()}_{file.filename}"

    session.add(
        Receipt(
            object_name=object_name,
            original_name=file.filename,
            content_type=file.content_type,
            user_uuid=user_uuid,
        )
    )

    return object_name


async def delete_receipt(session: AsyncSession, file_uuid: str, user_uuid: str) -> str:
    stmt = await session.execute(select(Receipt).filter_by(uuid=file_uuid, user_uuid=user_uuid))
    file = stmt.scalar_one_or_none()
    if not file:
        raise ResourceNotFoundError("This receipt does not exist")

    await session.execute(
        delete(Receipt).where(
            Receipt.uuid == file_uuid,
            Receipt.user_uuid == user_uuid,
        )
    )

    return file.object_name
