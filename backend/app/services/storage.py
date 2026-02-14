import uuid
from urllib.parse import urlparse
import time

import boto3
from botocore.client import Config

from ..config import settings


def s3_client():
    return boto3.client(
        's3',
        endpoint_url=settings.S3_ENDPOINT,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        config=Config(signature_version='s3v4'),
        region_name='auto',
    )


def ensure_bucket_exists():
    client = s3_client()
    existing = [b['Name'] for b in client.list_buckets().get('Buckets', [])]
    if settings.S3_BUCKET not in existing:
        client.create_bucket(Bucket=settings.S3_BUCKET)


def presign_upload(content_type: str):
    key = f'uploads/{uuid.uuid4()}'
    client = s3_client()
    upload_url = client.generate_presigned_url(
        'put_object',
        Params={'Bucket': settings.S3_BUCKET, 'Key': key, 'ContentType': content_type},
        ExpiresIn=900,
    )
    file_url = f"{settings.S3_ENDPOINT}/{settings.S3_BUCKET}/{key}"
    return {'upload_url': upload_url, 'file_url': file_url}


def presign_get(object_url: str, expires=3600):
    parsed = urlparse(object_url)
    parts = parsed.path.strip('/').split('/', 1)
    if len(parts) != 2:
        return object_url
    bucket, key = parts
    client = s3_client()
    return client.generate_presigned_url('get_object', Params={'Bucket': bucket, 'Key': key}, ExpiresIn=expires)


def upload_bytes(key: str, body: bytes, content_type='image/png') -> str:
    client = s3_client()
    client.put_object(Bucket=settings.S3_BUCKET, Key=key, Body=body, ContentType=content_type)
    return f"{settings.S3_ENDPOINT}/{settings.S3_BUCKET}/{key}"


def parse_bucket_key(object_url: str):
    parsed = urlparse(object_url or '')
    parts = parsed.path.strip('/').split('/', 1)
    if len(parts) != 2:
        return None, None
    return parts[0], parts[1]


def delete_object_url(object_url: str):
    bucket, key = parse_bucket_key(object_url)
    if not bucket or not key:
        return False
    client = s3_client()
    client.delete_object(Bucket=bucket, Key=key)
    return True


def delete_object_url_with_retry(object_url: str, retries=3, delay_seconds=1):
    for _ in range(retries):
        try:
            ok = delete_object_url(object_url)
            if ok:
                return True
        except Exception:
            time.sleep(delay_seconds)
    return False
