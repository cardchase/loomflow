# Tool reference

Loomflow has 69 tools. This page is made from the code by `backend/scripts/make_reference.py`, so change the tools rather than this file.

## In and out

### File Input

Read CSV, Excel, Parquet, JSON, XML, PDF, Word or text files. A wildcard such as sales_*.csv reads several at once.

**Settings**

- File
- File Type. Choose from: auto, csv, excel, parquet, json, jsonl, arrow, avro, xml, pdf, text, word.
- Sheet: Use * to read every sheet.
- Delimiter. Choose from: Detect automatically, Comma, Tab, Semicolon, Pipe.
- Text Encoding. Choose from: Detect automatically, UTF-8, Windows-1252 (Western), Latin-1, UTF-16.
- First row holds column names
- Rows to skip at the top
- Read From PDF. Choose from: Tables, Text, line by line.
- Read the file here (off: pass its path on to Gemini AI)
- Add a column with the file name
- Column Types

### Text Input

Type or paste a small table, for example cells copied from Excel.

**Settings**

- Data
- Delimiter. Choose from: Detect automatically, Tab, Comma, Semicolon, Pipe.
- First row holds column names

### DB-In

Read the result of an SQL query from PostgreSQL, MySQL, SQL Server, Oracle, SQLite or Access.

**Settings**

- Connect With. Choose from: Host, user and password, Connection string.
- Connection String
- Database. Choose from: PostgreSQL, MySQL, Microsoft SQL Server, SQLite (Local File), Oracle, Microsoft Access (Local File).
- Host, or File Path for SQLite
- Port
- Database Name
- User
- Password: Passwords are saved in the workflow file. Write env:MY_DB_PASSWORD to read it from an environment variable instead.
- SQL Query

### Folder Input

List the files in a folder. Connect it to Dynamic Input to read them all.

**Settings**

- Folder Path
- File Pattern: Separate several with commas, such as *.csv, *.xlsx
- Exclude
- Include subfolders

### Dynamic Input

Read every file listed in a column and stack them into one table.

**Settings**

- Column With File Paths
- File Type. Choose from: Auto-detect, CSV, Excel, JSON, JSONL, Parquet, Text.
- If Columns Differ Between Files. Choose from: Keep every column, Keep only shared columns, Match the reference file, Stop with an error.
- Reference File: Leave empty to use the first file.
- Skip files that can't be read

### Browse

Look at the data, a chart or a report at this point in the flow.

### File Output

Save data as CSV, Excel, Parquet, JSON, Avro, Arrow or HTML. Charts and reports are saved as a web page.

**Settings**

- Write to disk when the workflow runs
- File Name or Path: A name on its own is saved in backend/outputs.
- Format. Choose from: csv, excel, parquet, json, jsonl, arrow, avro, html.
- If the File Exists. Choose from: Replace it, Add rows to it.
- Sheet Name

### DB-Out

Write data to a table in PostgreSQL, MySQL, SQL Server, Oracle or SQLite.

**Settings**

- Connect With. Choose from: Host, user and password, Connection string.
- Connection String
- Database. Choose from: PostgreSQL, MySQL, Microsoft SQL Server, SQLite (Local File), Oracle.
- Host, or File Path for SQLite
- Port
- Database Name
- User
- Password: Passwords are saved in the workflow file. Write env:MY_DB_PASSWORD to read it from an environment variable instead.
- Table
- How to Write. Choose from: Add rows (creates the table if needed), Create a new table, stop if it exists, Replace all rows, keep the table, Drop the table and create it again, Update matching rows only, Update matching rows, add new ones.
- Key Columns: The columns that identify a row.

## Preparation

### Filter

Split rows in two: T gets the rows that match, F gets the rest.

**Outputs**

- T: True
- F: False

### Select

Pick, reorder and rename columns, and change their types.

**Settings**

- Columns
- Also keep new columns that appear later

### Formula

Add or change columns with expressions. Each formula can use the ones above it.

**Settings**

- Formulas

**How to write a formula**

- Columns go in square brackets: [Price] * [Quantity]
- Text goes in quotes: "Paris"
- Choose between values: IF [Age] >= 18 THEN "Adult" ELSEIF [Age] >= 13 THEN "Teen" ELSE "Child" ENDIF
- Combine conditions with AND, OR and NOT, and compare with =, !=, >, >=, < and <=.
- Join text with +: [First] + " " + [Last]
- Look for missing values with IsNull([Email]) or IsEmpty([Email]).

### Sort

Order rows by one or more columns.

### Unique

Separate the first row of each kind (U) from its duplicates (D).

**Outputs**

- U: Unique
- D: Duplicates

**Settings**

- Columns That Must Be Unique: Leave empty to compare whole rows.
- Row to Keep. Choose from: The first, The last, Any, None: drop every repeated value.

### Cleanse

Fix the usual mess: blanks, stray spaces, punctuation and mixed case.

**Settings**

- Remove rows that are completely empty
- Remove columns that are completely empty
- Columns to Cleanse
- Text: replace empty values with blank text
- Numbers: replace empty values with 0
- Trim spaces at the start and end
- Turn tabs, line breaks and repeated spaces into one space
- Remove all spaces
- Remove punctuation
- Remove digits
- Remove letters
- Change Case. Choose from: None, Uppercase, Lowercase, Titlecase.

### Fill Missing Values

Replace empty values with the average, the median, the most common value, a neighbour or a value you choose.

**Settings**

- Columns
- Replace Empty Values With. Choose from: The average, The median, The most common value, The value above, The value below, A straight line between neighbours, A value I choose.
- Value
- Also Treat This as Empty
- Work It Out for Each: For example, use the average of the same city.
- Add a column that marks the filled rows

### Record ID

Number the rows.

**Settings**

- Column Name
- Start At
- Restart for Each: Optional. Numbering starts again for each group.
- Place the Column. Choose from: First, Last.

### Sample Records

Keep some of the rows: the first, the last, every Nth or a random set.

**Settings**

- Which Rows. Choose from: First N rows, Last N rows, Skip the first N rows, 1 of every N rows, Each row has a 1 in N chance, First N% of rows, N random rows.
- N =
- Random Seed
- Do This for Each: Optional. Samples every group separately.

### Select Records

Keep rows by their position, such as rows 2 to 50 and everything from 100.

**Settings**

- Rows to Keep: One per line or separated by commas: 3, 10-20, -5 (the first five), 50+ (50 and after).

### Rank

Rank rows from 1, overall or inside each group.

**Settings**

- Rank By
- Rank 1 Goes To. Choose from: The largest, The smallest.
- If Values Are Equal. Choose from: Share a rank, then skip (1, 2, 2, 4), Share a rank, no gaps (1, 2, 2, 3), Use the row order (1, 2, 3, 4), Average (1, 2.5, 2.5, 4).
- Rank Inside Each
- Output Column

### Tile / Bins

Put numbers into groups: equal counts (quartiles, deciles), equal ranges, or your own cut points such as age bands.

**Settings**

- Number Column
- Make. Choose from: Groups with equal numbers of rows, Ranges of equal width, My own cut points.
- How Many
- Cut Points: Each group includes its lower number: 18, 35 gives <18, 18 to <35, 35+.
- Separately for Each
- Output Column

### Auto Field

Find the best type for text columns: numbers, dates, money, percentages or true/false. IDs with leading zeros stay text.

**Settings**

- Columns: Leave empty for all of them.

### Multi-Field Formula

Apply one expression to many columns at once.

**Settings**

- Columns
- Expression: [_CurrentField_] is the value and [_CurrentFieldName_] the name of each column.
- Type. Choose from: Auto, String, Int64, Float64, Boolean, Date, Datetime.
- Keep the originals and add new columns
- Prefix for New Columns

### Multi-Row Formula

Use values from the rows above or below, such as the change since last month: [Sales] - [Row-1:Sales].

**Settings**

- Output Column
- Expression: [Row-1:Column] is the row above and [Row+1:Column] the row below.
- Type. Choose from: Auto, String, Int64, Float64, Boolean, Date, Datetime.
- Start Again for Each
- Before the First and After the Last Row, Use. Choose from: Nothing (null), 0 or blank text.

### Generate Rows

Make a list of numbers or dates, such as a calendar table. With an input, the list is repeated for every row.

**Inputs**

- Input (optional)

**Settings**

- Make. Choose from: Numbers, Dates.
- Column Name
- From: Dates look like 2026-01-31. [Column] uses a value from the input.
- To
- Step
- Step Unit. Choose from: day, week, month, quarter, year.

### Dynamic Rename

Rename many columns at once: tidy them, use the first row as names, add a prefix or replace text.

**Settings**

- How. Choose from: Tidy names (Total Sales ($) to total_sales), Take names from the first row, Add before the name, Add after the name, Replace text in names, Change to upper case, Change to lower case.
- Columns: Leave empty for all of them.
- Text to Add
- Find
- Replace With

## Join

### Join

Match two tables on one or more columns. J holds the matches, L and R hold the rows without one.

**Inputs**

- L: Left
- R: Right

**Outputs**

- L: Left only
- J: Joined
- R: Right only

**Settings**

- Rows in the J Output. Choose from: Matches only (inner), Matches and all left rows, Matches and all right rows, Everything (full).

### Union

Stack tables on top of each other. Connect as many as you like.

**Inputs**

- Inputs (takes several wires)

**Settings**

- Match Columns. Choose from: By name, By position.

### Append Fields

Add every column of a small table to every row of a big one, such as a grand total or a list of scenarios.

**Inputs**

- T: Target
- S: Source

**Settings**

- Allow a source with more than 16 rows: The result has target rows × source rows, which grows quickly.

### Find Replace

Look values up in a second table, then replace them or add columns from it, like VLOOKUP.

**Inputs**

- F: Data
- R: Lookup table

**Settings**

- Column to Search In
- Value to Find (lookup table)
- Match. Choose from: The whole value, Any part of the text, The start of the text.
- Ignore upper and lower case
- Then. Choose from: Replace the text found, Add columns from the lookup table.
- Replace With (lookup table)
- Columns to Add (lookup table)

## Parse

### Text to Columns

Split a column on a delimiter, into new columns or into rows.

**Settings**

- Column to Split
- Delimiter: \t is a tab and \n is a new line.
- Split Into. Choose from: Columns, Rows.
- Number of Columns
- If There Are More Parts. Choose from: Leave the rest in the last column, Drop them.
- New Column Name
- Trim spaces around each part
- Keep the original column

### Regex

Find, extract or replace text by pattern.

**Settings**

- Column
- What to Do. Choose from: Extract groups into columns, Replace matches, Flag rows that match, Split matches into rows.
- Pattern
- Ignore upper and lower case
- Output Columns
- Replace With: Use ${1} for the first group.
- Output Column

### Date Time

Turn text into real dates, or dates into text in the format you want.

**Settings**

- Column
- Convert. Choose from: String to Date/Time, Date/Time to String.
- Format of the Text. Choose from: Auto-Infer, yyyy-MM-dd, yyyy/MM/dd, dd-MM-yyyy, dd/MM/yyyy, MM/dd/yyyy, MM-dd-yyyy, dd MMM yyyy, MMM dd, yyyy, dddd, dd MMMM yyyy, HH:mm:ss, yyyy-MM-dd HH:mm:ss, dd/MM/yyyy HH:mm:ss, MM/dd/yyyy HH:mm:ss, Custom.
- Custom Format
- New Column Name

### JSON Parse

Turn a column of JSON text into real columns. A list inside the JSON gives one row per item.

**Settings**

- JSON Column
- Path to the Data: Leave empty to use the whole value.
- Give nested values their own columns
- Keep the JSON column

## Transform

### Summarize

Group rows and work out totals, counts, averages and more for each group.

**Settings**

- Summarize Rules

### Pivot

Turn the values of a column into new columns (long to wide, or cross tab).

**Settings**

- Group By: One row per combination of these. Leave empty for a single row.
- New Column Headers
- Values for New Columns
- If Several Values Meet. Choose from: sum, mean, median, count, min, max, first, last, concat.

### Unpivot

Turn columns into rows (wide to long).

**Settings**

- Key Columns to Keep
- Columns to Turn Into Rows: Leave empty for all the others.
- Name for the Header Column
- Name for the Value Column

### Transpose

List every cell as a row with its column name and value. Pick key columns to repeat them on each row.

**Settings**

- Key Columns to Keep: Without a key, each row gets a Record_ID.
- Columns to Transpose: Leave empty for all the others.
- Name for the Header Column
- Name for the Value Column

### Running Total

Add up as you go down the rows. Also moving averages and share of the total.

**Settings**

- Number Columns
- Work Out. Choose from: Running total, Moving average, Percent of total, Change from the row above, Percent change from the row above.
- Rows in the Average
- Start Again for Each

### Count Records

Give the number of rows, including 0 when there are none.

### Weighted Average

An average where some rows count more, such as grades by credits or prices by quantity.

**Settings**

- Value
- Weight
- For Each
- Output Column

## Data quality

### Validate Data

Check rows against your rules. Good rows go to P, bad rows go to F with the reason, and S counts the problems.

**Outputs**

- P: Passed
- F: Failed
- S: Summary

**Settings**

- Rules
- Stop the workflow if a row fails: Use this to keep bad data out of a database or report.

### Find Outliers

Spot values far from the rest, such as typing errors or unusual payments. O holds them, N holds the normal rows.

**Outputs**

- N: Normal
- O: Outliers

**Settings**

- Number Columns
- Method. Choose from: Outside the box plot whiskers (IQR), Far from the average (z-score), Far from the median (robust z-score).
- Limit
- Compare Inside Each

### Fuzzy Match

Match names that are spelled differently, such as 'Acme Ltd' and 'ACME Limited', between two tables or inside one.

**Inputs**

- A: Data
- B: Compare with (optional)

**Outputs**

- M: Matches
- N: No match

**Settings**

- Column to Match
- Column to Compare With: Leave the second input empty to find likely duplicates inside one table.
- Lowest Score to Accept (0 to 100)
- Compare. Choose from: Words in any order, Letter by letter.
- Only the best match for each row

### Mask Personal Data

Hide names, emails, phone numbers and other personal data before sharing.

**Settings**

- Columns
- How. Choose from: Hide all but the last 4 characters, Keep the first letter and email domain, Replace with a code, same value gives same code, Replace with ***, Round dates to the year, numbers to tens, Remove the columns.
- Secret for the Codes: Needed, because without a secret, codes for emails and phone numbers can be guessed. Use the same secret to join masked tables.

## Statistics

### Field Info

List the columns: name, type, gaps and an example value.

### Data Profiler

Check data quality: gaps, distinct values, range, average and the most common value of each column.

### Frequency Table

Count how often each value appears, with percentages.

**Settings**

- Columns: Each column gets its own list.
- Values to Show per Column

### Correlation

Measure how number columns move together, from -1 to 1, and whether that could be chance.

**Outputs**

- P: Pairs
- M: Matrix

**Settings**

- Number Columns: Leave empty for all of them.
- Method. Choose from: Pearson (straight-line link), Spearman (any steady rise or fall).

### Hypothesis Test

Check whether a difference is real or could be chance. The result is written in plain words.

**Settings**

- Question. Choose from: Is the average different between two groups? (Welch t-test), Is the average different between several groups? (ANOVA), Did it change between two columns? (paired t-test), Is the average different from a number? (one-sample t-test), Two groups, data not bell-shaped (Mann-Whitney), Are two categories linked? (chi-square), Is the data bell-shaped? (Shapiro-Wilk).
- Number Column
- Second Number Column
- Group Column
- Second Category Column
- Compare With
- Confidence. Choose from: 90%, 95%, 99%.

## Data science

### Split Train / Test

Divide rows at random: E to build a model, V to check it and H to hold back.

**Outputs**

- E: Train
- V: Test
- H: Holdout

**Settings**

- Train %
- Test %: Anything left over goes to H.
- Keep the Same Mix Of: Optional. For example, the same share of Yes and No in each part.
- Random Seed: The same seed gives the same split.

### Predict

Learn from past rows to predict a number (price, sales) or a category (will they leave?). Accuracy is measured on rows the model never saw.

**Inputs**

- L: Rows to learn from
- N: New rows to predict (optional)

**Outputs**

- P: Predictions
- A: Accuracy
- I: What matters most

**Settings**

- Column to Predict
- Columns to Learn From: Leave empty to use all of them. Leave out ids, and anything only known afterwards.
- Predict. Choose from: Decide for me, A number, A category.
- Model. Choose from: Random forest (good all-rounder), Gradient boosting (often most accurate), Linear / logistic regression (easiest to explain), Decision tree.
- Rows Kept for the Accuracy Test (%)
- Random Seed

### Measure Accuracy

Compare a column of predictions or forecasts with what really happened.

**Outputs**

- A: Accuracy
- C: Actual against predicted

**Settings**

- What Happened
- What Was Predicted
- The Values Are. Choose from: Decide for me, Numbers, Categories.

### Find Groups

Sort similar rows into groups, such as types of customer, without telling it what to look for (k-means).

**Outputs**

- G: Rows with groups
- S: What each group is like

**Settings**

- Compare Rows By: Number columns. They are scaled, so large numbers don't drown out small ones.
- Number of Groups
- Random Seed

### Forecast

Predict future values from past ones, with a likely range. Tested on the most recent periods, so you can see how far off it was.

**Outputs**

- F: History and forecast
- A: Accuracy

**Settings**

- Date Column
- Value to Forecast
- Work In. Choose from: Days, Weeks, Months, Quarters, Years.
- Several Rows in One Period. Choose from: Add them up, Average them, Use the last.
- Periods With No Rows. Choose from: Fill in between neighbours, Count as 0.
- Periods Ahead

## Reporting

### Chart

Draw an interactive chart. Hover for values, and save it as an image or a web page.

**Settings**

- Chart. Choose from: Bars, Horizontal bars, Line, Area, Scatter, Histogram, Box plot, Violin, Donut, Heat map, Treemap, Funnel, Waterfall, Sankey (flows), 3D scatter.
- X Axis or Category
- Y Axis or Value: Leave empty to count rows.
- Colour Value or Z Axis
- Combine Rows With the Same Category. Choose from: Total, Average, Count rows, Smallest, Largest, Don't combine.
- Colour By
- Groups. Choose from: Side by side, Stacked.
- Order. Choose from: As in the data, Largest first, Smallest first.
- Show Only the Top
- Add a trend line
- Title

### Report Builder

Turn text or Markdown into a styled page, or lay a table out as a report.

**Settings**

- Text Column: Leave empty to print the table itself.
- Report Title
- Formatting. Choose from: Markdown as it is, Tidy up with Gemini (cloud), Tidy up with a model on this computer.
- Gemini API Key
- Model. Choose from: Qwen2.5-1.5B-Instruct (Recommended), Qwen2.5-0.5B-Instruct (Ultra-fast), Llama-3.2-1B-Instruct.
- Run On. Choose from: Auto (GPU if available), NVIDIA GPU (CUDA), CPU Only.
- Graphics Memory Limit. Choose from: Max Available, 2GB, 4GB, 6GB, 8GB, 12GB, 16GB, 24GB.
- Precision. Choose from: FP16 (Fast/Low VRAM), FP32 (High VRAM).
- Theme. Choose from: Light (Elegant), Dark (Sleek).

## Cloud

### Amazon S3 In

Read files from Amazon S3, or any storage that speaks S3 such as MinIO and Cloudflare R2.

**Settings**

- Bucket
- File Path: Use * to read several files, such as sales/2026-*.csv
- File Format. Choose from: auto, csv, excel, parquet, json, jsonl, arrow, avro, xml, pdf, text, word.
- Sheet
- Delimiter. Choose from: Detect automatically, Comma, Tab, Semicolon, Pipe.
- Access Key ID
- Secret Access Key: Write env:NAME to read it from an environment variable.
- Session Token
- Region
- Custom Endpoint
- Public bucket, no sign-in

### Amazon S3 Out

Save data to Amazon S3, or any storage that speaks S3 such as MinIO and Cloudflare R2.

**Settings**

- Bucket
- File Path
- File Format. Choose from: csv, excel, parquet, json, jsonl, arrow, avro, html.
- Access Key ID
- Secret Access Key: Write env:NAME to read it from an environment variable.
- Session Token
- Region
- Custom Endpoint

### Azure Blob In

Read files from Azure Blob Storage or Data Lake.

**Settings**

- Container
- File Path: Use * to read several files, such as sales/2026-*.csv
- File Format. Choose from: auto, csv, excel, parquet, json, jsonl, arrow, avro, xml, pdf, text, word.
- Sheet
- Delimiter. Choose from: Detect automatically, Comma, Tab, Semicolon, Pipe.
- Connection String: In the Azure portal: Storage account, Access keys. Write env:NAME to read it from an environment variable.
- Or: Account Name
- Account Key
- SAS Token

### Azure Blob Out

Save data to Azure Blob Storage or Data Lake.

**Settings**

- Container
- File Path
- File Format. Choose from: csv, excel, parquet, json, jsonl, arrow, avro, html.
- Connection String: In the Azure portal: Storage account, Access keys. Write env:NAME to read it from an environment variable.
- Or: Account Name
- Account Key
- SAS Token

### GCS Input

Read files from Google Cloud Storage.

**Settings**

- Bucket
- File Path: Use * to read several files, such as sales/2026-*.csv
- File Format. Choose from: auto, csv, excel, parquet, json, jsonl, arrow, avro, xml, pdf, text, word.
- Sheet
- Delimiter. Choose from: Detect automatically, Comma, Tab, Semicolon, Pipe.
- Service Account Key File
- Public bucket, no sign-in

### GCS Output

Save data to Google Cloud Storage.

**Settings**

- Bucket
- File Path
- File Format. Choose from: csv, excel, parquet, json, jsonl, arrow, avro, html.
- Service Account Key File

### Google Sheets In

Read a tab of a Google Sheet. Sheets open to anyone with the link need no sign-in.

**Settings**

- Sheet Address or ID
- Tab
- First row holds column names

### Google Sheets Out

Write data to a tab of a Google Sheet. A missing tab is created.

**Settings**

- Sheet Address or ID
- Tab
- How to Write. Choose from: Replace the tab's contents, Add rows at the end.

## AI

### Gemini AI

Ask Google's Gemini about every row: classify, summarise, translate or extract. File paths to images and PDFs are sent as files.

**Settings**

- Column
- Prompt: {Input} is the chosen column. {AnyColumn} works too.
- Save Answers As
- Model. Choose from: Gemini Flash (newest), Gemini 3.5 Flash, Gemini 3.1 Flash-Lite (cheapest).
- API Key
- Let it search the web
- Allow more than 500 rows: Each row is one request, which may cost money.

### Image Ingest

Turn pictures into text: describe them, read their text or pull out tables. Takes one image or a list of paths.

**Inputs**

- Image paths (optional)

**Settings**

- Image: Not needed when a list of image paths is connected.
- Model. Choose from: Gemini (cloud, no GPU needed), Qwen2-VL 2B (Fast / 4GB VRAM), Qwen2-VL 7B (High Quality / 8GB+ VRAM).
- Gemini API Key
- Question or Instruction
- Run On. Choose from: Auto (GPU if available), NVIDIA GPU (CUDA), CPU Only.
- Graphics Memory Limit. Choose from: Max Available, 2GB, 4GB, 6GB, 8GB, 12GB, 16GB, 24GB.
- Precision. Choose from: FP16 (Fast/Low VRAM), FP32 (High VRAM).

### LLM Chunker

Pack several rows of text into one, so an AI tool needs fewer calls.

**Settings**

- Rows per Chunk
- Columns to Combine
- Put Between Rows. Choose from: New line, Blank line, Comma, Pipe.

## Developer

### Web API

Get data from a web address or REST API. With an input, it makes one request per row.

**Inputs**

- Input (optional)

**Settings**

- Address: With an input, {Column} is replaced by the row's value.
- Method. Choose from: GET, POST, PUT, PATCH, DELETE.
- Sign In With. Choose from: Nothing, Bearer token, User and password.
- User
- Token or Password: Write env:NAME to read it from an environment variable.
- Headers: One per line, as Name: value.
- Body
- Read the Answer As. Choose from: Detect automatically, JSON, CSV, XML, Plain text.
- Path to the List in the JSON
- Path to the Next Page Address
- Most Pages to Read

### Python Code

Run your own Python on the data. The script runs in a separate process with your permissions.

**Inputs**

- Input (optional)

**Settings**

- Python Script
- Stop After (seconds)

## Functions for formulas

Use these in Formula, Filter, Multi-Row Formula, Multi-Field Formula and Validate Data.

### Text

| Function | What it does |
| --- | --- |
| `Contains(text, find, [ignore_case])` | True if the text includes the value |
| `StartsWith(text, find, [ignore_case])` | True if the text starts with the value |
| `EndsWith(text, find, [ignore_case])` | True if the text ends with the value |
| `Uppercase(text)` | ALL CAPITALS |
| `Lowercase(text)` | all small letters |
| `TitleCase(text)` | Capital At Each Word |
| `Length(text)` | Number of characters |
| `Left(text, count)` | First characters |
| `Right(text, count)` | Last characters |
| `Substring(text, start, [count])` | Part of the text. The first character is 0 |
| `FindString(text, find)` | Position of the value, or -1 |
| `Replace(text, find, new)` | Replace every match |
| `ReplaceFirst(text, find, new)` | Replace the first match |
| `Trim(text, [characters])` | Remove spaces around the text |
| `TrimLeft(text, [characters])` | Remove spaces before the text |
| `TrimRight(text, [characters])` | Remove spaces after the text |
| `PadLeft(text, length, character)` | Fill the front to a fixed length |
| `PadRight(text, length, character)` | Fill the end to a fixed length |
| `ReverseString(text)` | Text backwards |
| `GetWord(text, index)` | One word. The first word is 0 |
| `CountWords(text)` | Number of words |
| `Concat(a, b, ...)` | Join values, skipping blanks |
| `ToString(value, [decimals])` | Turn a value into text |

### Numbers

| Function | What it does |
| --- | --- |
| `ToNumber(text)` | Turn text into a number. $ , and % are understood |
| `ToInteger(value)` | Whole number, decimals cut off |
| `Round(number, [decimals])` | Round. Use -2 for hundreds |
| `Ceil(number)` | Round up |
| `Floor(number)` | Round down |
| `Abs(number)` | Drop the minus sign |
| `Sqrt(number)` | Square root |
| `Pow(number, power)` | Raise to a power |
| `Exp(number)` | e to the power |
| `Log(number)` | Natural logarithm |
| `Log10(number)` | Base 10 logarithm |
| `Mod(number, divisor)` | Remainder |
| `Sign(number)` | -1, 0 or 1 |
| `Rand()` | Random number from 0 to 1 |
| `Min(a, b, ...)` | Smallest of the values in this row |
| `Max(a, b, ...)` | Largest of the values in this row |
| `Average(a, b, ...)` | Mean of the values in this row |

### Logic

| Function | What it does |
| --- | --- |
| `IIF(condition, yes, no)` | Short form of IF THEN ELSE |
| `Switch(value, default, case1, result1, ...)` | Pick a result by matching a value |
| `Coalesce(a, b, ...)` | First value that is not null |
| `IsNull(value)` | True if there is no value |
| `IsNotNull(value)` | True if there is a value |
| `IsEmpty(value)` | True if null, blank or only spaces |
| `IsNumber(value)` | True if the text is a number |

### Regex

| Function | What it does |
| --- | --- |
| `Regex_Match(text, pattern)` | True if the pattern is found |
| `Regex_Replace(text, pattern, new)` | Replace each match. Use $1 for a group |
| `Regex_Extract(text, pattern, [group])` | The matching part, or one group of it |
| `Regex_CountMatches(text, pattern)` | How many times the pattern is found |

### Dates

| Function | What it does |
| --- | --- |
| `DateTimeNow()` | Date and time now |
| `DateTimeToday()` | Today's date |
| `DateTimeUTC()` | Date and time now in UTC |
| `DateTimeYear(date)` | Year number |
| `DateTimeQuarter(date)` | 1 to 4 |
| `DateTimeMonth(date)` | 1 to 12 |
| `DateTimeWeek(date)` | ISO week number |
| `DateTimeDay(date)` | Day of the month |
| `DateTimeWeekday(date)` | 1 is Monday, 7 is Sunday |
| `DateTimeHour(date)` | The hour |
| `DateTimeMinute(date)` | The minute |
| `DateTimeSecond(date)` | The second |
| `DateTimeAdd(date, amount, unit)` | Move a date, for example 3, "months" |
| `DateTimeDiff(later, earlier, unit)` | Whole units between two dates |
| `DateTimeTrim(date, unit)` | Start of the month, week, year... |
| `DateTimeFormat(date, format)` | Date as text, for example "%d %b %Y" |
| `DateTimeParse(text, [format])` | Text to a date, for example "%d/%m/%Y" |
| `ToDate(value)` | Text or date and time to a date |
