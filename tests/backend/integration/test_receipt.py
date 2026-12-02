import pytest
from sqlalchemy import select

from data.entities.receipt import Receipt
from data.entities.user import User
from exceptions.MinioUploadError import MinioUploadError
from tests.backend.conftest import create_test_token, test_user


@pytest.mark.asyncio
async def test_upload_list_download_and_delete_own_receipt(client, db_session, minio_service):
    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}

    upload_response = await client.post(
        "/receipts",
        files={"file": ("receipt.jpg", b"receipt-content", "image/jpeg")},
        headers=headers,
    )
    assert upload_response.status_code == 201
    receipt = await db_session.scalar(select(Receipt).where(Receipt.user_uuid == test_user["uuid"]))
    assert receipt is not None
    assert receipt.original_name == "receipt.jpg"
    minio_service.upload.assert_awaited_once()

    list_response = await client.get("/receipts/init", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json() == {
        "receipts": [{"uuid": receipt.uuid, "name": "receipt.jpg"}],
        "count": 1,
    }

    download_response = await client.get(
        "/receipts/download",
        params={"uuid": receipt.uuid},
        headers=headers,
    )
    assert download_response.status_code == 200
    assert download_response.json() == {"url": "http://minio.test/receipt"}
    minio_service.get_presigned_url.assert_called_once_with(receipt.object_name)

    delete_response = await client.delete(
        "/receipts",
        params={"uuid": receipt.uuid},
        headers=headers,
    )
    assert delete_response.status_code == 204
    assert await db_session.scalar(select(Receipt).where(Receipt.uuid == receipt.uuid)) is None
    minio_service.delete.assert_awaited_once_with(receipt.object_name)


@pytest.mark.asyncio
async def test_another_users_receipt_is_not_accessible(client, db_session, minio_service):
    foreign_user_uuid = "foreign-receipt-user"
    foreign_receipt_uuid = "foreign-receipt"
    db_session.add(
        User(
            uuid=foreign_user_uuid,
            email="foreign.receipt@example.com",
            password="not-used",
        )
    )
    db_session.add(
        Receipt(
            uuid=foreign_receipt_uuid,
            object_name=f"{foreign_user_uuid}/receipt.jpg",
            original_name="receipt.jpg",
            content_type="image/jpeg",
            user_uuid=foreign_user_uuid,
        )
    )
    await db_session.commit()

    token = create_test_token(["user"])
    headers = {"Authorization": f"Bearer {token}"}

    download_response = await client.get(
        "/receipts/download",
        params={"uuid": foreign_receipt_uuid},
        headers=headers,
    )
    delete_response = await client.delete(
        "/receipts",
        params={"uuid": foreign_receipt_uuid},
        headers=headers,
    )

    assert download_response.status_code == 404
    assert delete_response.status_code == 404
    assert await db_session.scalar(select(Receipt).where(Receipt.uuid == foreign_receipt_uuid))
    minio_service.get_presigned_url.assert_not_called()
    minio_service.delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_failed_upload_rolls_back_receipt_metadata(client, db_session, minio_service):
    minio_service.upload.side_effect = MinioUploadError("upload failed")
    token = create_test_token(["user"])

    with pytest.raises(MinioUploadError):
        await client.post(
            "/receipts",
            files={"file": ("failed.jpg", b"data", "image/jpeg")},
            headers={"Authorization": f"Bearer {token}"},
        )

    receipt = await db_session.scalar(
        select(Receipt).where(
            Receipt.user_uuid == test_user["uuid"],
            Receipt.original_name == "failed.jpg",
        )
    )
    assert receipt is None


@pytest.mark.asyncio
async def test_failed_object_delete_keeps_receipt_metadata(client, db_session, minio_service):
    receipt_uuid = "receipt-delete-failure"
    db_session.add(
        Receipt(
            uuid=receipt_uuid,
            object_name=f"{test_user['uuid']}/delete-failure.jpg",
            original_name="delete-failure.jpg",
            content_type="image/jpeg",
            user_uuid=test_user["uuid"],
        )
    )
    await db_session.commit()
    minio_service.delete.side_effect = RuntimeError("delete failed")
    token = create_test_token(["user"])

    with pytest.raises(RuntimeError, match="delete failed"):
        await client.delete(
            "/receipts",
            params={"uuid": receipt_uuid},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert await db_session.scalar(select(Receipt).where(Receipt.uuid == receipt_uuid))
