"""One place for database connections: addresses, drivers, safe reads and safe writes."""
import os
import re
import uuid
from typing import Any, Callable, Dict, List, Optional

import polars as pl
import sqlalchemy as sa
from sqlalchemy.engine import URL, make_url

from app.paths import DATA_DIR, clean_path, resolve_input
from app.tools.base import BaseNode, ConfigurationError, SecurityError
from app.utils.dtypes import flatten_nested

Log = Callable[[str], None]

# Pure Python or bundled drivers, so nothing but pip is needed.
DRIVERS = {"postgresql": "postgresql+psycopg2", "postgres": "postgresql+psycopg2", "mysql": "mysql+pymysql", "mariadb": "mysql+pymysql",
           "mssql": "mssql+pymssql", "sqlserver": "mssql+pymssql", "oracle": "oracle+oracledb", "sqlite": "sqlite"}
DIALECTS = {"PostgreSQL": "postgresql", "MySQL": "mysql", "Microsoft SQL Server": "mssql", "SQLite (Local File)": "sqlite",
            "Oracle": "oracle", "Microsoft Access (Local File)": "access"}
SQLITE_ENDINGS = (".db", ".sqlite", ".sqlite3", ".db3")

BUILDER, RAW = "Credentials Builder", "Raw Connection String"
_builder = {"connection_mode": [BUILDER]}
_server = {**_builder, "db_dialect": ["PostgreSQL", "MySQL", "Microsoft SQL Server", "Oracle"]}


def connection_fields(dialects: List[str]) -> List[Dict[str, Any]]:
    """Settings shared by the database tools."""
    return [
        {"field": "connection_mode", "label": "Connect With", "type": "select", "default": BUILDER,
         "options": [{"label": "Host, user and password", "value": BUILDER}, {"label": "Connection string", "value": RAW}]},
        {"field": "db_uri", "label": "Connection String", "type": "string", "default": "", "show_if": {"connection_mode": [RAW]},
         "placeholder": "postgresql://user:pass@host:5432/db", "monospace": True, "sensitive": True},
        {"field": "db_dialect", "label": "Database", "type": "select", "options": dialects, "default": "PostgreSQL", "show_if": _builder},
        {"field": "db_host", "label": "Host, or File Path for SQLite", "type": "string", "default": "", "placeholder": "localhost", "show_if": _builder},
        {"field": "db_port", "label": "Port", "type": "string", "default": "", "placeholder": "Leave empty for the usual port", "show_if": _server},
        {"field": "db_name", "label": "Database Name", "type": "string", "default": "", "show_if": _server},
        {"field": "db_user", "label": "User", "type": "string", "default": "", "show_if": _server},
        {"field": "db_password", "label": "Password", "type": "password", "default": "", "show_if": _server,
         "help": "Passwords are saved in the workflow file. Write env:MY_DB_PASSWORD to read it from an environment variable instead."},
    ]


def build_url(node: BaseNode, reading: bool) -> Any:
    """A SQLAlchemy URL from the tool's settings, or ('access', path)."""
    if node.text("connection_mode", RAW) == BUILDER:
        dialect = DIALECTS.get(node.text("db_dialect", "PostgreSQL"), "postgresql")
        host = node.text("db_host")
        if not host:
            raise ConfigurationError("Enter the host, or the file path for SQLite.")
        if dialect == "access":
            return "access", resolve_input(host)
        if dialect == "sqlite":
            return _sqlite_url(host, reading)
        port = node.text("db_port")
        if port and not port.isdigit():
            raise ConfigurationError(f"'{port}' is not a port number.")
        name = node.text("db_name")
        # URL.create escapes characters such as @ and / in passwords.
        return _finish(URL.create(DRIVERS[dialect], node.text("db_user") or None, node.secret("db_password") or None, host,
                                  int(port) if port else None,
                                  None if dialect == "oracle" else name or None,
                                  {"service_name": name} if dialect == "oracle" and name else {}))

    raw = node.secret("db_uri")
    if not raw:
        raise ConfigurationError("Enter the connection string.")
    low = raw.lower()
    if low.startswith("access:") or low.endswith((".mdb", ".accdb")):
        return "access", resolve_input(re.sub(r"(?i)^access:/{0,3}", "", raw))
    if "://" not in raw:
        if low.endswith(SQLITE_ENDINGS):
            return _sqlite_url(raw, reading)
        raise ConfigurationError("A connection string looks like postgresql://user:password@host:5432/database.")
    if low.startswith("sqlite"):
        return _sqlite_url(re.sub(r"(?i)^sqlite(\+\w+)?:/{2,3}", "", raw), reading)
    try:
        url = make_url(raw)
    except Exception:
        raise ConfigurationError("The connection string can't be read. If the password has characters such as @ or /, use host, user and password instead.")
    backend = url.drivername.split("+")[0]
    if backend not in DRIVERS:
        raise ConfigurationError(f"Databases of type '{backend}' are not supported. Use PostgreSQL, MySQL, SQL Server, Oracle or SQLite.")
    if url.drivername in DRIVERS:
        url = url.set(drivername=DRIVERS[backend])
    return _finish(url)


def _finish(url: URL) -> URL:
    if url.drivername.startswith("mysql") and "charset" not in url.query:
        url = url.update_query_dict({"charset": "utf8mb4"})
    return url


def _sqlite_url(raw: str, reading: bool) -> URL:
    path = clean_path(raw)
    if path == ":memory:":
        raise ConfigurationError("An in-memory database is empty every time. Enter a file path.")
    if not os.path.isabs(path):
        found = resolve_input(path)
        path = found if os.path.exists(found) else os.path.abspath(os.path.join(DATA_DIR, path))
    if reading and not os.path.isfile(path):
        raise ConfigurationError(f"Database file not found: {raw}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return URL.create("sqlite", database=path)


def open_engine(url: URL) -> sa.Engine:
    args: Dict[str, Any] = {}
    if url.drivername.startswith(("postgresql", "mysql")):
        args["connect_timeout"] = 15
    elif url.drivername.startswith("mssql+pymssql"):
        args["login_timeout"] = 15
    options: Dict[str, Any] = {}
    if url.drivername.startswith("mysql"):
        # MySQL's default level can't see a staging table made after the transaction began.
        options["isolation_level"] = "READ COMMITTED"
    engine = sa.create_engine(url, connect_args=args, poolclass=sa.pool.NullPool, **options)
    if url.drivername == "sqlite":
        # Left alone, Python's driver starts no transaction for DROP and CREATE, so a failed write could not be undone.
        @sa.event.listens_for(engine, "connect")
        def _manual(connection: Any, record: Any) -> None:
            connection.isolation_level = None

        @sa.event.listens_for(engine, "begin")
        def _begin(conn: sa.Connection) -> None:
            conn.exec_driver_sql("BEGIN")
    return engine


def friendly(exc: Exception, url: Optional[URL] = None) -> str:
    """The driver's own message, without SQLAlchemy's extras and never with the password."""
    message = str(getattr(exc, "orig", None) or exc).strip()
    if url is not None and url.password:
        message = message.replace(str(url.password), "***")
    return message.split("\n[SQL:")[0].split("\n(Background")[0]


# --------------------------------------------------------------------------- reading

_WRITES = re.compile(r"""\b(?:INSERT\s+INTO|DELETE\s+FROM|UPDATE\s+[\w."`\[\]]+\s+SET|MERGE\s+INTO|REPLACE\s+INTO|TRUNCATE\s+(?:TABLE\s+)?\w
    |DROP\s+\w+|ALTER\s+\w+|CREATE\s+\w+|GRANT\s+\w+|REVOKE\s+\w+|SELECT\s[^;]*?\sINTO\s+(?:OUTFILE|DUMPFILE|[\#\w."`\[\]]+\s+FROM))\b""", re.I | re.X)


def strip_sql(query: str) -> str:
    """The query without comments and without the contents of quotes."""
    pattern = r"""('(?:[^']|'')*')|("(?:[^"]|"")*")|(`[^`]*`)|(--[^\n]*)|(/\*.*?\*/)"""

    def swap(m: re.Match) -> str:
        if m.group(5) and re.match(r"/\*M?!", m.group(5)):
            return " " + re.sub(r"^/\*M?!\d*", "", m.group(5))[:-2] + " "  # MySQL runs what is in these comments.
        return "''" if m.group(1) else '"x"' if m.group(2) else "`x`" if m.group(3) else " "
    return re.sub(pattern, swap, query, flags=re.S)


def check_read_only(query: str) -> str:
    """Returns the query without a final semicolon, or raises if it could change data."""
    bare = strip_sql(query).strip()
    if ";" in bare.rstrip("; \n\t"):
        raise SecurityError("Enter one query at a time. Remove the semicolon in the middle.")
    if not re.match(r"(?i)\(*\s*(SELECT|WITH|SHOW|DESCRIBE|DESC|EXPLAIN|PRAGMA|VALUES|TABLE|CALL|EXEC)\b", bare):
        raise SecurityError("This tool only reads data, so the query must start with SELECT or WITH.")
    hit = _WRITES.search(bare)
    if hit:
        raise SecurityError(f"This tool only reads data, but the query contains '{hit.group(0)}'.")
    return re.sub(r";\s*$", "", query.strip())


def read_query(url: URL, query: str, log: Log = lambda m: None, tick: Callable[[], None] = lambda: None) -> pl.DataFrame:
    engine = open_engine(url)
    try:
        with engine.connect() as conn:
            # Not on Oracle: its read-only transactions refuse a table that was created or changed moments ago (ORA-01466).
            if url.drivername.startswith("postgresql"):
                conn.exec_driver_sql("SET TRANSACTION READ ONLY")
            elif url.drivername.startswith("mysql"):
                conn.exec_driver_sql("SET SESSION TRANSACTION READ ONLY")
            elif url.drivername == "sqlite":
                conn.exec_driver_sql("PRAGMA query_only = ON")
            # Without parameters, % and : in the query are left alone.
            result = conn.execution_options(no_parameters=True).exec_driver_sql(query)
            if not result.returns_rows:
                raise ConfigurationError("The query returned no table.")
            names = _unique(list(result.keys()))
            batches = []
            while True:
                tick()
                rows = result.fetchmany(100_000)
                if not rows:
                    break
                batches.append(rows)
            return _to_frame(names, batches, log)
    finally:
        engine.dispose()


def _unique(names: List[str]) -> List[str]:
    out: List[str] = []
    for name in names:
        new, n = name, 2
        while new in out:
            new, n = f"{name}_{n}", n + 1
        out.append(new)
    return out


def _to_frame(names: List[str], batches: List[list], log: Log) -> pl.DataFrame:
    import decimal
    columns = []
    for i, name in enumerate(names):
        values = [row[i] for batch in batches for row in batch]
        kinds = {type(v) for v in values if v is not None}
        if kinds and kinds <= {decimal.Decimal, int, float} and decimal.Decimal in kinds:
            values = _numbers(values)
        elif len(kinds) > 1 and not kinds <= {int, float}:
            log(f"'{name}' mixes types, so it is read as text.")
            values = [None if v is None else v.decode("utf-8", "replace") if isinstance(v, bytes) else str(v) for v in values]
        elif kinds and next(iter(kinds)).__module__ not in ("builtins", "datetime"):
            values = [None if v is None else str(v) for v in values]  # UUID, ranges, network types
        elif kinds == {memoryview}:
            values = [None if v is None else bytes(v) for v in values]
        if int in kinds and not isinstance(values, pl.Series) and any(v is not None and abs(v) > 2 ** 63 - 1 for v in values if isinstance(v, int)):
            values = [None if v is None else str(v) for v in values]
        columns.append(values.alias(name) if isinstance(values, pl.Series) else pl.Series(name, values, strict=False))
    return pl.DataFrame(columns)


def _numbers(values: list) -> Any:
    """Decimals become ordinary numbers when those hold every digit (15 are always safe). Longer ones stay exact decimals."""
    import decimal
    whole = lambda v: v if isinstance(v, decimal.Decimal) else decimal.Decimal(str(v))
    exact = [whole(v) for v in values if v is not None]
    if all(not v.is_finite() or len(v.normalize().as_tuple().digits) <= 15 for v in exact):
        return [None if v is None else float(v) for v in values]
    scale = max((-v.as_tuple().exponent for v in exact if v.is_finite()), default=0)
    left = max((v.adjusted() + 1 for v in exact if v.is_finite()), default=1)
    if not all(v.is_finite() for v in exact) or scale < 0 or max(left, 0) + scale > 38:
        return [None if v is None else str(v) for v in values]
    return pl.Series([None if v is None else whole(v) for v in values], dtype=pl.Decimal(38, scale))


def read_access(path: str, query: str) -> pl.DataFrame:
    if not os.path.isfile(path):
        raise ConfigurationError(f"Access file not found: {path}")
    try:
        import pyodbc
    except ImportError:
        raise RuntimeError("Reading Access files needs the pyodbc package: pip install pyodbc")
    driver = next((d for d in pyodbc.drivers() if "Access Driver" in d and "accdb" in d), None)
    if not driver:
        raise RuntimeError("The Microsoft Access driver is not installed. On Windows, install the 'Microsoft Access Database Engine 2016 "
                           "Redistributable'. It does not exist for Mac or Linux, so export the table to CSV or Excel there.")
    conn = pyodbc.connect(f"Driver={{{driver}}};DBQ={os.path.abspath(path)};ReadOnly=1;")
    try:
        cursor = conn.cursor().execute(query)
        return _to_frame(_unique([c[0] for c in cursor.description]), [cursor.fetchall()], lambda m: None)
    finally:
        conn.close()


# --------------------------------------------------------------------------- writing

SYSTEM_NAMES = ("pg_", "sqlite_", "information_schema", "mysql", "sys", "performance_schema")


def split_table(raw: str) -> tuple:
    """'sales.orders' -> ('sales', 'orders'). Refuses names that belong to the database itself."""
    parts = [p.strip().strip('"`[]') for p in raw.split(".")]
    if not raw.strip() or len(parts) > 2 or not all(re.fullmatch(r"[^\W\d][\w $-]*", p) for p in parts):
        raise ConfigurationError(f"'{raw}' is not a usable table name. Use letters, digits and underscores, with an optional schema: sales.orders")
    schema, table = (parts[0], parts[1]) if len(parts) == 2 else (None, parts[0])
    for part in parts:
        if any(part.lower() == s.rstrip("_") or (s.endswith("_") and part.lower().startswith(s)) for s in SYSTEM_NAMES):
            raise SecurityError(f"'{raw}' is a system table, so Loomflow won't write to it.")
    return schema, table


CREATE, APPEND = "Create New Table (Fail if exists)", "Append Existing"
REPLACE, CLEAR = "Overwrite Table (Drop)", "Overwrite Data (Delete)"
UPDATE, UPSERT = "Update; Warn on Update Failure", "Update; Insert if New (Upsert)"


def _sql_types(df: pl.DataFrame, dialect: str) -> Dict[str, Any]:
    types: Dict[str, Any] = {}
    for col, dtype in df.schema.items():
        if dtype == pl.Boolean:
            types[col] = sa.Boolean()
        elif dtype in (pl.Int64, pl.UInt32, pl.UInt64, pl.Int128):
            types[col] = sa.BigInteger()
        elif dtype.is_integer():
            types[col] = sa.Integer()
        elif isinstance(dtype, pl.Decimal):
            types[col] = sa.Numeric(dtype.precision or 38, dtype.scale or 0)
        elif dtype.is_float():
            types[col] = _float_type(dialect)
        elif dtype == pl.Date:
            types[col] = sa.Date()
        elif isinstance(dtype, pl.Datetime):
            types[col] = _datetime_type(dialect)
        elif dtype == pl.Time:
            types[col] = sa.Time()
        elif dialect == "mssql":
            types[col] = sa.Unicode(None)
        elif dialect == "oracle":
            longest = df[col].cast(pl.String).str.len_bytes().max() or 0
            types[col] = sa.VARCHAR(4000) if longest <= 4000 else sa.Text()
        else:
            types[col] = sa.Text()
    return types


def _float_type(dialect: str) -> Any:
    if dialect == "oracle":
        from sqlalchemy.dialects.oracle import BINARY_DOUBLE
        return BINARY_DOUBLE()
    return sa.Double() if dialect in ("postgresql", "mysql") else sa.Float(53)


def _datetime_type(dialect: str) -> Any:
    if dialect == "mysql":
        from sqlalchemy.dialects.mysql import DATETIME
        return DATETIME(fsp=6)
    if dialect == "mssql":
        from sqlalchemy.dialects.mssql import DATETIME2
        return DATETIME2()
    return sa.DateTime() if dialect != "oracle" else sa.TIMESTAMP()


def _insert(conn: sa.Connection, table: sa.Table, df: pl.DataFrame, tick: Callable[[], None]) -> None:
    statement = sa.insert(table)
    for chunk in df.iter_slices(10_000):
        tick()
        conn.execute(statement, chunk.to_dicts())


def write_table(url: URL, raw_table: str, df: pl.DataFrame, mode: str, keys: List[str], log: Log,
                tick: Callable[[], None] = lambda: None) -> None:
    """
    A failure leaves the table as it was. PostgreSQL, SQL Server and SQLite do everything in one
    transaction. MySQL and Oracle can't undo DROP and CREATE, so a replacement is filled first and then swapped in.
    """
    schema, table = split_table(raw_table)
    if not df.width:
        raise ConfigurationError("The incoming data has no columns.")
    # Databases have no NaN or infinity.
    df = flatten_nested(df).with_columns([pl.when(pl.col(c).is_finite()).then(pl.col(c)).alias(c) for c, t in df.schema.items() if t.is_float()])
    df = df.with_columns([pl.col(c).cast(pl.Datetime("us")) for c, t in df.schema.items() if isinstance(t, pl.Datetime)])
    engine = open_engine(url)
    dialect = engine.dialect.name
    keeps_ddl = dialect in ("mysql", "oracle")
    leftovers: List[sa.Table] = []

    def fresh(name: str) -> sa.Table:
        types = _sql_types(df, dialect)
        # Older MySQL and MariaDB servers would otherwise refuse text outside Western Europe.
        return sa.Table(name, sa.MetaData(), *[sa.Column(c, types[c]) for c in df.columns], schema=schema, mysql_charset="utf8mb4")

    try:
        with engine.begin() as conn:
            exists = sa.inspect(conn).has_table(table, schema=schema)

            if mode == CREATE and exists:
                raise ConfigurationError(f"The table '{raw_table}' already exists.")
            if mode in (UPDATE, UPSERT):
                if not exists:
                    raise ConfigurationError(f"The table '{raw_table}' does not exist, so there is nothing to update.")
                _merge(conn, engine, schema, table, df, keys, mode, log, tick, leftovers)
                return
            if keeps_ddl and (mode == REPLACE or not exists):
                target = fresh(f"loomflow_new_{uuid.uuid4().hex[:10]}")
                leftovers.append(target)
                target.create(conn)
                if df.height:
                    _insert(conn, target, df, tick)
                conn.commit()
                _swap_in(engine, target, table if exists else None, table)
                leftovers.remove(target)
                log(f"Created the table '{raw_table}'.")
                return
            if mode == REPLACE and exists:
                sa.Table(table, sa.MetaData(), schema=schema).drop(conn)
                exists = False
            if not exists:
                target = fresh(table)
                target.create(conn)
                log(f"Created the table '{raw_table}'.")
            else:
                target = _match(conn, schema, table, df, log)
                if mode == CLEAR:
                    removed = conn.execute(sa.delete(target)).rowcount
                    log(f"Removed {removed:,} old rows.")
                df = df.rename(_column_names(target, df))
            if df.height:
                _insert(conn, target, df, tick)
    finally:
        # Only now has the transaction let go of the staging table. Dropping it earlier would wait forever.
        for stage in leftovers:
            with engine.begin() as side:
                stage.drop(side, checkfirst=True)
        engine.dispose()


def _swap_in(engine: sa.Engine, new: sa.Table, old_name: Optional[str], name: str) -> None:
    """Gives the finished table its real name. The old one is only dropped once the new one is in place."""
    quote = engine.dialect.identifier_preparer
    full = lambda n: quote.format_table(sa.Table(n, sa.MetaData(), schema=new.schema))
    old = f"loomflow_old_{uuid.uuid4().hex[:10]}"

    def rename(conn: sa.Connection, *pairs: tuple) -> None:
        if engine.dialect.name == "mysql":  # All of these at once, so nobody ever sees the table missing.
            conn.exec_driver_sql("RENAME TABLE " + ", ".join(f"{full(a)} TO {full(b)}" for a, b in pairs))
            return
        done: List[tuple] = []
        try:
            for a, b in pairs:
                conn.exec_driver_sql(f"ALTER TABLE {full(a)} RENAME TO {quote.quote(b)}")
                done.insert(0, (b, a))
        except Exception:
            for a, b in done:
                conn.exec_driver_sql(f"ALTER TABLE {full(a)} RENAME TO {quote.quote(b)}")
            raise

    with engine.begin() as conn:
        if old_name is None:
            return rename(conn, (new.name, name))
        rename(conn, (old_name, old), (new.name, name))
        try:
            conn.exec_driver_sql(f"DROP TABLE {full(old)}")
        except Exception:
            rename(conn, (name, new.name), (old, old_name))  # Another table refers to the old one, for example.
            raise


def _column_names(target: sa.Table, df: pl.DataFrame) -> Dict[str, str]:
    """Incoming name -> table name. Case is ignored when there is no exact match."""
    exact = {c.name: c.name for c in target.columns}
    loose = {c.name.lower(): c.name for c in target.columns}
    return {c: exact.get(c) or loose.get(c.lower()) for c in df.columns if exact.get(c) or loose.get(c.lower())}


def _match(conn: sa.Connection, schema: Optional[str], table: str, df: pl.DataFrame, log: Log) -> sa.Table:
    target = sa.Table(table, sa.MetaData(), schema=schema, autoload_with=conn, resolve_fks=False)
    names = _column_names(target, df)
    unknown = [c for c in df.columns if c not in names]
    if unknown:
        raise ConfigurationError(f"The table '{table}' has no column for {', '.join(unknown)}. "
                                 f"Its columns are {', '.join(c.name for c in target.columns)}. Remove or rename columns with a Select tool.")
    left_out = [c.name for c in target.columns if c.name not in names.values()]
    if left_out:
        log(f"These table columns get no value: {', '.join(left_out)}")
    return target


def _merge(conn, engine, schema, table, df: pl.DataFrame, keys: List[str], mode: str, log: Log, tick,
           leftovers: List[sa.Table]) -> None:
    if not keys:
        raise ConfigurationError("Choose the key columns that identify a row.")
    missing = [k for k in keys if k not in df.columns]
    if missing:
        raise ConfigurationError(f"The key {', '.join(missing)} is not in the incoming data.")
    target = _match(conn, schema, table, df, log)
    names = _column_names(target, df)
    df = df.rename(names)
    keys = [names[k] for k in keys]
    if any(df[k].null_count() for k in keys):
        raise ConfigurationError("A key column has empty values, so those rows can't be matched.")
    unique = df.unique(keys, keep="last", maintain_order=True)
    if unique.height < df.height:
        log(f"{df.height - unique.height:,} incoming rows share a key with a later row. The last one was used.")
    if not unique.height:
        return
    others = [c for c in unique.columns if c not in keys]

    stage = sa.Table(f"loomflow_stage_{uuid.uuid4().hex[:10]}", sa.MetaData(),
                     *[sa.Column(c, target.c[c].type) for c in unique.columns], schema=schema,
                     **{k: v for k, v in target.kwargs.items() if "charset" in k or "collate" in k})
    # MySQL and Oracle commit when a table is created, so make the staging table on its own connection there.
    own = engine.dialect.name in ("mysql", "oracle")
    if own:
        with engine.begin() as side:
            stage.create(side)
            leftovers.append(stage)
            _insert(side, stage, unique, tick)
    else:
        stage.create(conn)
        _insert(conn, stage, unique, tick)
    same = sa.and_(*[target.c[k] == stage.c[k] for k in keys])
    matched = conn.execute(sa.select(sa.func.count()).select_from(stage).where(
        sa.exists(sa.select(sa.literal(1)).select_from(target).where(same)))).scalar_one()
    if others and matched:
        if engine.dialect.name in ("postgresql", "sqlite", "mssql", "mysql"):
            conn.execute(sa.update(target).values({target.c[c]: stage.c[c] for c in others}).where(same))
        else:
            values = {target.c[c]: sa.select(stage.c[c]).where(same).scalar_subquery() for c in others}
            conn.execute(sa.update(target).values(values).where(sa.exists(sa.select(sa.literal(1)).select_from(stage).where(same))))
    log(f"Updated {matched:,} rows.")
    new = unique.height - matched
    if mode == UPSERT:
        absent = sa.select(*stage.c).where(~sa.exists(sa.select(sa.literal(1)).select_from(target).where(same).correlate(stage)))
        conn.execute(sa.insert(target).from_select([target.c[c.name] for c in stage.c], absent, include_defaults=False))
        log(f"Added {new:,} new rows.")
    elif new:
        log(f"Warning: {new:,} incoming rows have no match in the table, so they were not written.")
    if not own:
        stage.drop(conn)  # If anything failed above, the rollback removes it instead.
