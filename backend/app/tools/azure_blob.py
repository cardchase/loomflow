from app.utils.cloud import AzureStore, CloudInput, CloudOutput, location_fields

_CREDENTIALS = [
    {"field": "connection_string", "label": "Connection String", "type": "password", "default": "",
     "help": "In the Azure portal: Storage account, Access keys. Write env:NAME to read it from an environment variable."},
    {"field": "account_name", "label": "Or: Account Name", "type": "string", "default": "", "advanced": True},
    {"field": "account_key", "label": "Account Key", "type": "password", "default": "", "advanced": True},
    {"field": "sas_token", "label": "SAS Token", "type": "password", "default": "", "advanced": True},
]


class AzureBlobInputNode(CloudInput):
    STORE = AzureStore
    MANIFEST = {
        "id": "azure_in", "name": "Azure Blob In", "category": "cloud", "icon": "CloudDownload", "inputs": [],
        "description": "Read files from Azure Blob Storage or Data Lake.",
        "ui_schema": location_fields("Container", "folder/sales.csv", True) + _CREDENTIALS,
    }


class AzureBlobOutputNode(CloudOutput):
    STORE = AzureStore
    MANIFEST = {
        "id": "azure_out", "name": "Azure Blob Out", "category": "cloud", "icon": "CloudUpload", "outputs": [],
        "description": "Save data to Azure Blob Storage or Data Lake.",
        "ui_schema": location_fields("Container", "folder/result.csv", False) + _CREDENTIALS,
    }
