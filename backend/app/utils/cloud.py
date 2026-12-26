"""Amazon S3, Azure Blob Storage and Google Cloud Storage behind one small interface."""
import fnmatch
import os
import tempfile
from typing import Any, Dict, List

import polars as pl

from app.paths import clean_path, is_wildcard, safe_filename
from app.tools.base import BaseNode, ConfigurationError
from app.utils.readers import FORMATS, concat_aligned, detect_format, normalise_format, read_file
from app.utils.writers import HTML_COLUMN, match_extension, write_file

WRITE_FORMATS = ["csv", "excel", "parquet", "json", "jsonl", "arrow", "avro", "html"]


class Store:
    """What each cloud has to provide."""
    scheme = ""

    def list(self, prefix: str) -> List[str]:
        raise NotImplementedError

    def fetch(self, key: str, path: str) -> None:
        raise NotImplementedError

    def send(self, path: str, key: str) -> None:
        raise NotImplementedError


class S3Store(Store):
    scheme = "s3"

    def __init__(self, node: BaseNode, bucket: str):
        import boto3
        from botocore.config import Config
        self.bucket = bucket
        key, secret = node.secret("access_key"), node.secret("secret_key")
        if bool(key) != bool(secret):
            raise ConfigurationError("Enter both the access key and the secret key, or neither.")
        endpoint = node.text("endpoint_url")
        config = Config(retries={"max_attempts": 3, "mode": "standard"}, connect_timeout=15,
                        s3={"addressing_style": "path"} if endpoint else None)
        if node.flag("public"):
            from botocore import UNSIGNED
            config = config.merge(Config(signature_version=UNSIGNED))
        self.client = boto3.client("s3", aws_access_key_id=key or None, aws_secret_access_key=secret or None,
                                   aws_session_token=node.secret("session_token") or None,
                                   region_name=node.text("region") or None, endpoint_url=endpoint or None, config=config)

    def list(self, prefix: str) -> List[str]:
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix)
        return [item["Key"] for page in pages for item in page.get("Contents", [])]

    def fetch(self, key: str, path: str) -> None:
        self.client.download_file(self.bucket, key, path)

    def send(self, path: str, key: str) -> None:
        self.client.upload_file(path, self.bucket, key)


class AzureStore(Store):
    scheme = "az"

    def __init__(self, node: BaseNode, bucket: str):
        from azure.storage.blob import BlobServiceClient
        connection, account = node.secret("connection_string"), node.text("account_name")
        if connection:
            service = BlobServiceClient.from_connection_string(connection)
        elif account:
            url = account if "://" in account else f"https://{account}.blob.core.windows.net"
            credential: Any = node.secret("account_key") or node.secret("sas_token").lstrip("?") or None
            service = BlobServiceClient(url, credential=credential)
        else:
            raise ConfigurationError("Enter a connection string, or the storage account name with its key.")
        self.container = service.get_container_client(bucket)

    def list(self, prefix: str) -> List[str]:
        return [b.name for b in self.container.list_blobs(name_starts_with=prefix)]

    def fetch(self, key: str, path: str) -> None:
        with open(path, "wb") as handle:
            self.container.download_blob(key).readinto(handle)

    def send(self, path: str, key: str) -> None:
        with open(path, "rb") as handle:
            self.container.upload_blob(key, handle, overwrite=True)


class GCSStore(Store):
    scheme = "gs"

    def __init__(self, node: BaseNode, bucket: str):
        from google.auth.exceptions import DefaultCredentialsError
        from google.cloud import storage
        key_file = clean_path(node.secret("service_account_path"))
        if key_file:
            if not os.path.isfile(key_file):
                raise ConfigurationError(f"Service account key file not found: {key_file}")
            client = storage.Client.from_service_account_json(key_file)
        elif node.flag("public") or os.environ.get("STORAGE_EMULATOR_HOST"):
            client = storage.Client.create_anonymous_client()
        else:
            try:
                client = storage.Client()
            except (DefaultCredentialsError, EnvironmentError):
                raise ConfigurationError("No Google credentials were found. Enter a service account key file, or run "
                                         "'gcloud auth application-default login' on this computer.")
        self.bucket = client.bucket(bucket)

    def list(self, prefix: str) -> List[str]:
        return [b.name for b in self.bucket.list_blobs(prefix=prefix)]

    def fetch(self, key: str, path: str) -> None:
        self.bucket.blob(key).download_to_filename(path)

    def send(self, path: str, key: str) -> None:
        self.bucket.blob(key).upload_from_filename(path)


def explain(exc: Exception, where: str) -> str:
    code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        code = response.get("ResponseMetadata", {}).get("HTTPStatusCode") or response.get("Error", {}).get("Code")
    if str(code) in ("403", "401", "AccessDenied") or "AccessDenied" in str(exc) or type(exc).__name__ in ("NoCredentialsError", "ClientAuthenticationError"):
        return f"Access to {where} was refused. Check the credentials and their permissions."
    if str(code) in ("404", "NoSuchKey", "NoSuchBucket") or "NoSuchBucket" in str(exc):
        return f"{where} was not found. Check the name and the path."
    return str(exc).splitlines()[0]


READ_OPTIONS: List[Dict[str, Any]] = [
    {"field": "excelSheet", "type": "string", "label": "Sheet", "default": "", "show_if": {"file_format": ["excel"]}, "placeholder": "First sheet"},
    {"field": "csvDelimiter", "type": "select", "label": "Delimiter", "default": "auto", "show_if": {"file_format": ["csv"]},
     "options": [{"label": "Detect automatically", "value": "auto"}, {"label": "Comma ,", "value": ","}, {"label": "Tab", "value": "\\t"},
                 {"label": "Semicolon ;", "value": ";"}, {"label": "Pipe |", "value": "|"}]},
]


def split_location(node: BaseNode, scheme: str) -> tuple:
    """Accepts a bucket and path, or a full s3://bucket/path in either box."""
    bucket, key = node.text("bucket"), node.text("path").lstrip("/")
    for prefix in (f"{scheme}://", "https://storage.googleapis.com/"):
        if key.startswith(prefix):
            bucket, _, key = key[len(prefix):].partition("/")
        if bucket.startswith(prefix):
            bucket, _, rest = bucket[len(prefix):].partition("/")
            key = key or rest
    bucket = bucket.strip("/")
    if not bucket or not key:
        raise ConfigurationError("Enter the bucket or container, and the path of the file in it.")
    return bucket, key


class CloudInput(BaseNode):
    STORE: Any = None

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        bucket, key = split_location(self, self.STORE.scheme)
        where = f"{self.STORE.scheme}://{bucket}/{key}"
        try:
            store = self.STORE(self, bucket)
            if is_wildcard(key):
                prefix = key[:min(i for i in (key.find("*"), key.find("?")) if i >= 0)]
                keys = sorted(k for k in store.list(prefix) if fnmatch.fnmatchcase(k, key) and not k.endswith("/"))
                if not keys:
                    raise ConfigurationError(f"No files match {where}")
            else:
                keys = [key]
            frames = []
            with tempfile.TemporaryDirectory() as folder:
                for i, item in enumerate(keys):
                    self.check_cancelled()
                    path = os.path.join(folder, f"{i}_{safe_filename(item)}")
                    store.fetch(item, path)
                    fmt = normalise_format(self.param("file_format", "auto"))
                    df, meta = read_file(path, detect_format(item) if fmt == "auto" else fmt, self.parameters, self.log)
                    self._semantic_metadata.update(meta)
                    self.log(f"Read {item}: {df.height:,} rows.")
                    frames.append(df.with_columns(pl.lit(item).alias("Source_File")) if len(keys) > 1 else df)
            return concat_aligned(frames, self.log)
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(explain(exc, where)) from exc


class CloudOutput(BaseNode):
    STORE: Any = None

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        bucket, key = split_location(self, self.STORE.scheme)
        fmt = "html" if HTML_COLUMN in df.columns else self.text("file_format", "csv").lower()
        key = match_extension(key, fmt)
        where = f"{self.STORE.scheme}://{bucket}/{key}"
        try:
            with tempfile.TemporaryDirectory() as folder:
                path = os.path.join(folder, safe_filename(key))
                write_file(df, path, fmt, log=self.log)
                self.check_cancelled()
                self.STORE(self, bucket).send(path, key)
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError(explain(exc, where)) from exc
        self.log(f"Saved {df.height:,} rows to {where}")
        return df


def location_fields(bucket_label: str, placeholder: str, reading: bool) -> List[Dict[str, Any]]:
    fields = [
        {"field": "bucket", "label": bucket_label, "type": "string", "default": "", "placeholder": "my-data"},
        {"field": "path", "label": "File Path", "type": "string", "default": "", "placeholder": placeholder,
         **({"help": "Use * to read several files, such as sales/2026-*.csv"} if reading else {})},
        {"field": "file_format", "label": "File Format", "type": "select", "options": (["auto"] + FORMATS) if reading else WRITE_FORMATS,
         "default": "auto" if reading else "csv"},
    ]
    return fields + (READ_OPTIONS if reading else [])
