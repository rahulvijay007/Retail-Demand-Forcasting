"""S3/MinIO storage client wrapper."""

import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import boto3
import pandas as pd
from botocore.client import Config as BotoConfig
from botocore.exceptions import ClientError

from .config import get_config
from .logger import get_logger

logger = get_logger(__name__)


class S3StorageClient:
    """Wrapper for S3/MinIO storage operations."""

    def __init__(self, bucket: Optional[str] = None):
        """
        Initialize S3 storage client.

        Args:
            bucket: S3 bucket name (defaults to config value)
        """
        config = get_config()
        self.bucket = bucket or config.minio_bucket

        # Configure boto3 for MinIO
        self.client = boto3.client(
            "s3",
            endpoint_url=f"http://{config.minio_endpoint}" if config.local else None,
            aws_access_key_id=config.aws_access_key_id,
            aws_secret_access_key=config.aws_secret_access_key,
            config=BotoConfig(signature_version="s3v4"),
            region_name="us-east-1"
        )

        # Create bucket if it doesn't exist
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist."""
        try:
            self.client.head_bucket(Bucket=self.bucket)
            logger.info(f"Bucket {self.bucket} exists")
        except ClientError:
            try:
                self.client.create_bucket(Bucket=self.bucket)
                logger.info(f"Created bucket {self.bucket}")
            except ClientError as e:
                logger.warning(f"Could not create bucket {self.bucket}: {e}")

    def upload_json(self, data: Union[Dict, List], key: str) -> None:
        """
        Upload JSON data to S3.

        Args:
            data: Dictionary or list to upload
            key: S3 object key
        """
        try:
            json_data = json.dumps(data)
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=json_data.encode("utf-8"),
                ContentType="application/json"
            )
            logger.debug(f"Uploaded JSON to s3://{self.bucket}/{key}")
        except Exception as e:
            logger.error(f"Failed to upload JSON to {key}: {e}")
            raise

    def download_json(self, key: str) -> Union[Dict, List]:
        """
        Download JSON data from S3.

        Args:
            key: S3 object key

        Returns:
            Parsed JSON data
        """
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
            data = json.loads(response["Body"].read().decode("utf-8"))
            logger.debug(f"Downloaded JSON from s3://{self.bucket}/{key}")
            return data
        except Exception as e:
            logger.error(f"Failed to download JSON from {key}: {e}")
            raise

    def upload_parquet(self, df: pd.DataFrame, key: str) -> None:
        """
        Upload DataFrame as Parquet to S3.

        Args:
            df: DataFrame to upload
            key: S3 object key
        """
        try:
            buffer = io.BytesIO()
            df.to_parquet(buffer, engine="pyarrow", index=False)
            buffer.seek(0)

            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=buffer.getvalue(),
                ContentType="application/octet-stream"
            )
            logger.info(f"Uploaded Parquet to s3://{self.bucket}/{key} ({len(df)} rows)")
        except Exception as e:
            logger.error(f"Failed to upload Parquet to {key}: {e}")
            raise

    def download_parquet(self, key: str) -> pd.DataFrame:
        """
        Download Parquet file from S3 as DataFrame.

        Args:
            key: S3 object key

        Returns:
            DataFrame
        """
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
            df = pd.read_parquet(io.BytesIO(response["Body"].read()))
            logger.info(f"Downloaded Parquet from s3://{self.bucket}/{key} ({len(df)} rows)")
            return df
        except Exception as e:
            logger.error(f"Failed to download Parquet from {key}: {e}")
            raise

    def list_objects(self, prefix: str = "") -> List[str]:
        """
        List objects in bucket with given prefix.

        Args:
            prefix: Key prefix to filter objects

        Returns:
            List of object keys
        """
        try:
            response = self.client.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
            if "Contents" not in response:
                return []

            keys = [obj["Key"] for obj in response["Contents"]]
            logger.debug(f"Listed {len(keys)} objects with prefix '{prefix}'")
            return keys
        except Exception as e:
            logger.error(f"Failed to list objects with prefix {prefix}: {e}")
            raise

    def object_exists(self, key: str) -> bool:
        """
        Check if object exists in S3.

        Args:
            key: S3 object key

        Returns:
            True if object exists, False otherwise
        """
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except ClientError:
            return False

    def delete_object(self, key: str) -> None:
        """
        Delete object from S3.

        Args:
            key: S3 object key
        """
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key)
            logger.info(f"Deleted s3://{self.bucket}/{key}")
        except Exception as e:
            logger.error(f"Failed to delete {key}: {e}")
            raise
