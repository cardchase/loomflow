from app.tools.gcs_input import KEY_FIELD
from app.utils.cloud import CloudOutput, GCSStore, location_fields


class GCSOutputNode(CloudOutput):
    STORE = GCSStore
    MANIFEST = {
        "id": "gcs_out", "name": "GCS Output", "category": "cloud", "icon": "CloudUpload", "outputs": [],
        "description": "Save data to Google Cloud Storage.",
        "ui_schema": location_fields("Bucket", "folder/result.csv", False) + [KEY_FIELD],
    }
