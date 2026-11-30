import io
from datetime import timedelta

from minio import Minio, S3Error

from exceptions.MinioUploadError import MinioUploadError


class MinioService:
    def __init__(
        self,
        client: Minio,
        bucket_name: str,
        public_client: Minio | None = None,
    ):
        self.client = client
        self.public_client = public_client or client
        self.bucket_name = bucket_name

    def init_bucket(self):
        if not self.client.bucket_exists(self.bucket_name):
            self.client.make_bucket(self.bucket_name)

    async def upload(self, file, name: str) -> None:
        contents = await file.read()

        try:
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=name,
                data=io.BytesIO(contents),
                length=len(contents),
                content_type=file.content_type,
            )
        except S3Error as e:
            raise MinioUploadError(str(e))

    def get_object(self, filename: str):
        try:
            return self.client.get_object(self.bucket_name, filename)
        except S3Error:
            raise FileNotFoundError

    def get_presigned_url(self, filename: str) -> str:
        return self.public_client.presigned_get_object(
            self.bucket_name,
            filename,
            expires=timedelta(minutes=5),
        )

    async def delete(self, filename: str) -> None:
        self.client.remove_object(self.bucket_name, filename)
