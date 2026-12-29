from collections.abc import AsyncIterator, Generator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Final

from aiohttp import ClientPayloadError
from botocore.exceptions import BotoCoreError, ClientError

from decks.storages.exceptions import (
    InvalidObjectKeyError,
    ObjectNotFoundError,
    StorageUnavailableError,
)
from decks.storages.interface import FileStorage, check_key
from decks.storages.models import ObjectInfo, StorageBackend

if TYPE_CHECKING:
    from types_aiobotocore_s3 import S3Client

NOT_FOUND_CODES: Final = frozenset({"NoSuchKey", "404", "NotFound"})


class S3Storage(FileStorage):
    """Keep each object in one S3 bucket, under an optional prefix.

    The caller opens and closes the client.
    """

    KEY = StorageBackend.S3

    def __init__(self, client: "S3Client", *, bucket: str, prefix: str = "") -> None:
        self._client = client
        self._bucket = bucket
        self._prefix = f"{prefix.strip('/')}/" if prefix.strip("/") else ""

    async def _read(self, key: str) -> bytes:
        with self._translate_errors(key):
            response = await self._client.get_object(Bucket=self._bucket, Key=self._object_key(key))
            async with response["Body"] as body:
                return await body.read()

    async def _write(self, key: str, data: bytes, content_type: str | None) -> None:
        # One PutObject is atomic.
        with self._translate_errors(key):
            await self._client.put_object(
                Bucket=self._bucket,
                Key=self._object_key(key),
                Body=data,
                ContentType=content_type or "application/octet-stream",
            )

    async def _stat(self, key: str) -> ObjectInfo:
        try:
            with self._translate_errors(key):
                response = await self._client.head_object(
                    Bucket=self._bucket, Key=self._object_key(key)
                )
        except ObjectNotFoundError:
            # The answer to HEAD has no body, so a missing bucket also gives 404.
            await self._require_bucket(key)
            raise
        return ObjectInfo(
            key=key, size=response["ContentLength"], modified_at=response["LastModified"]
        )

    async def _delete(self, key: str) -> None:
        with self._translate_errors(key):
            await self._client.delete_object(Bucket=self._bucket, Key=self._object_key(key))

    async def _list_objects(self, prefix: str) -> AsyncIterator[ObjectInfo]:
        paginator = self._client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=self._bucket, Prefix=self._object_key(prefix))
        with self._translate_errors(prefix):
            async for page in pages:
                for item in page.get("Contents", []):
                    key = item["Key"].removeprefix(self._prefix)
                    # Another tool can put a hidden name or a folder marker in the bucket.
                    try:
                        check_key(key)
                    except InvalidObjectKeyError:
                        continue
                    yield ObjectInfo(key=key, size=item["Size"], modified_at=item["LastModified"])

    async def _require_bucket(self, key: str) -> None:
        try:
            await self._client.head_bucket(Bucket=self._bucket)
        except (ClientError, BotoCoreError) as error:
            raise StorageUnavailableError(self.KEY, key, "bucket not available") from error

    def _object_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    @contextmanager
    def _translate_errors(self, key: str) -> Generator[None]:
        try:
            yield
        except ClientError as error:
            code = error.response.get("Error", {}).get("Code", "")
            if code in NOT_FOUND_CODES:
                raise ObjectNotFoundError(key) from error
            raise StorageUnavailableError(self.KEY, key, code) from error
        # A connection that breaks in the middle of a body gives the error of aiohttp.
        except (BotoCoreError, ClientPayloadError) as error:
            raise StorageUnavailableError(self.KEY, key, type(error).__name__) from error
