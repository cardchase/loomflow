# Connectors

This guide covers how to connect to each source. The [tool reference](tool-reference.md) lists every setting.

To keep a password or key out of the workflow, set it as an environment variable and type `env:NAME` in the tool. See [credentials](security.md#credentials).

## Test status

| Connector | Read | Write | Tested against |
| --- | --- | --- | --- |
| Files | Yes | Yes | Real files, in the automated tests |
| SQLite | Yes | Yes | Real databases, in the automated tests |
| PostgreSQL, MySQL, SQL Server, Oracle | Yes | Yes | Real servers in Docker |
| Microsoft Access | Yes | No | Not tested |
| Amazon S3 | Yes | Yes | An emulator, not a live account |
| Azure Blob Storage | Yes | Yes | An emulator, not a live account |
| Google Cloud Storage | Yes | Yes | An emulator, not a live account |
| Google Sheets | Yes | Yes | Simulated replies, not a live account |
| Google Gemini | Yes | n/a | Simulated replies, not a live account |

If a connector does not work with your service, please [open an issue](https://github.com/cardchase/loomflow/issues).

## Files

**File Input** reads CSV, Excel, Parquet, JSON, JSON Lines, Arrow, Avro, XML, PDF, Word and text files, from a path, an upload or a web address. A wildcard such as `sales_*.csv` reads several files at once.

To read files listed in a table, or a whole folder, connect **Folder Input** to **Dynamic Input**.

**File Output** writes CSV, Excel, Parquet, JSON, JSON Lines, Arrow, Avro and HTML. Rows added to an existing CSV file follow its separator and encoding.

Excel has limits that other formats do not. Dates before 1900 and whole numbers of 16 digits or more are saved as text, times lose their time zone, and text is cut off after 32,767 characters. The log says so when dates, time zones or long text are affected.

## Databases

**DB-In** runs a query and **DB-Out** writes a table. Enter the host, user and password, or a connection string such as `postgresql://user:password@host:5432/database`. The drivers for PostgreSQL, MySQL, SQL Server, Oracle and SQLite are included.

DB-In accepts one query at a time and rejects statements that change data. On PostgreSQL, MySQL, Oracle and SQLite, the connection itself is read-only too. The check is a safeguard against mistakes, not a replacement for permissions, so use a database account that can only read.

DB-Out can add rows, create a table, replace the rows, recreate the table, update matching rows, or update matching rows and add new ones. The last two need key columns. A write that fails or is stopped leaves the table as it was. PostgreSQL, SQL Server and SQLite write in one transaction. MySQL and Oracle cannot undo a dropped table, so **Drop the table and create it again** fills a new table there first, and replaces the old one only when every row is in.

**Drop the table and create it again** also removes the indexes, keys and permissions of the old table. Use **Replace all rows, keep the table** to keep them. On MySQL, that option can only be undone for tables that support transactions, which InnoDB tables do.

Decimal columns are read as ordinary numbers when those hold every digit. A column with values of more than 15 digits stays an exact decimal.

Microsoft Access files can be read on Windows with Microsoft's Access Database Engine installed.

## Amazon S3

Enter the bucket and path, or a full address such as `s3://bucket/path/file.csv`. Leave the keys empty to use the AWS profile or role of the computer. A wildcard in the path reads several files.

For MinIO, Cloudflare R2, Wasabi and other compatible storage, enter the address under **More settings > Custom Endpoint**.

## Azure Blob Storage

Enter the container and path, with a connection string from **Storage account > Access keys** in the Azure portal. An account name with an account key or SAS token works too.

## Google Cloud Storage

Enter the bucket and path, with the path of a service account key file. Without a key file, Loomflow uses the credentials that `gcloud auth application-default login` creates on the computer.

## Google Sheets

Sheets that anyone with the link can view can be read without signing in. For other sheets, and to write:

1. In the [Google Cloud console](https://console.cloud.google.com/iam-admin/serviceaccounts), create a service account and download a JSON key. An OAuth client of type "Desktop app" works too.
2. Turn on the Google Sheets API and the Google Drive API for the same project.
3. In Loomflow, select the cloud in the top bar and upload the key file.
4. With a service account, share the sheet with the email address that Loomflow shows.

The sign-in is deleted when Loomflow stops. A schedule that uses a private sheet therefore fails after a restart until you connect again.

## Web APIs

**Web API** calls a REST address and turns the reply into a table. It supports bearer tokens, user name and password, custom headers and paging. With an input connected, it makes one request for each row, and `{Column}` in the address is replaced by the value of that row.

## Google Gemini

Create a key in [Google AI Studio](https://aistudio.google.com/), and set it as `GEMINI_API_KEY` or type it into the tool. The assistant only uses the environment variable.

**Gemini AI** sends one request for each row, which may cost money. It stops above 500 rows unless you allow more. The values used in the prompt are sent to Google, so check this against your organisation's rules before you use it with personal or confidential data.
