from app.utils.cloud import CloudInput, GCSStore, location_fields

KEY_FIELD = {"field": "service_account_path", "label": "Service Account Key File", "type": "string", "default": "",
             "placeholder": "Leave empty to use your Google sign-in on this computer"}


class GCSInputNode(CloudInput):
    STORE = GCSStore
    MANIFEST = {
        "id": "gcs_in", "name": "GCS Input", "category": "cloud", "icon": "CloudDownload", "inputs": [],
        "description": "Read files from Google Cloud Storage.",
        "ui_schema": location_fields("Bucket", "folder/sales.csv", True) + [
            KEY_FIELD, {"field": "public", "label": "Public bucket, no sign-in", "type": "boolean", "default": False, "advanced": True}],
    }
