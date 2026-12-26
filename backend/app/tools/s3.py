from app.utils.cloud import CloudInput, CloudOutput, S3Store, location_fields


def _credentials(reading: bool) -> list:
    fields = [
        {"field": "access_key", "label": "Access Key ID", "type": "string", "default": "", "placeholder": "Leave empty to use your AWS profile"},
        {"field": "secret_key", "label": "Secret Access Key", "type": "password", "default": "", "help": "Write env:NAME to read it from an environment variable."},
        {"field": "session_token", "label": "Session Token", "type": "password", "default": "", "placeholder": "Only for temporary keys", "advanced": True},
        {"field": "region", "label": "Region", "type": "string", "default": "", "placeholder": "e.g. eu-west-1"},
        {"field": "endpoint_url", "label": "Custom Endpoint", "type": "string", "default": "", "placeholder": "For MinIO, Cloudflare R2, Wasabi...", "advanced": True},
    ]
    return fields + ([{"field": "public", "label": "Public bucket, no sign-in", "type": "boolean", "default": False, "advanced": True}] if reading else [])


class S3InputNode(CloudInput):
    STORE = S3Store
    MANIFEST = {
        "id": "s3_in", "name": "Amazon S3 In", "category": "cloud", "icon": "CloudDownload", "inputs": [],
        "description": "Read files from Amazon S3, or any storage that speaks S3 such as MinIO and Cloudflare R2.",
        "ui_schema": location_fields("Bucket", "folder/sales.csv", True) + _credentials(True),
    }


class S3OutputNode(CloudOutput):
    STORE = S3Store
    MANIFEST = {
        "id": "s3_out", "name": "Amazon S3 Out", "category": "cloud", "icon": "CloudUpload", "outputs": [],
        "description": "Save data to Amazon S3, or any storage that speaks S3 such as MinIO and Cloudflare R2.",
        "ui_schema": location_fields("Bucket", "folder/result.csv", False) + _credentials(False),
    }
