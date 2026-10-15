import sqlite3
import os
from typing import Any

from helper import ErrorCode, EventScore


def _connect_to_database(path: str) -> tuple[int, str, sqlite3.Connection | None]:
    """
    Establish a connection from the given path and enable session settings.
    
    Args:
        path: The path to the SQLite database file

    Return:
        A tuple containing (ErrorCode, error_message, connection)
        ErrorCode: databaseConnectError, success
        Foreign key is enabled in this connection session
    """

    conn = None
    try:
        conn = sqlite3.connect(path, check_same_thread=False)
    except Exception as e:
        if conn:
            conn.close()
        return ErrorCode.databaseConnectError, repr(e), None

    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    error_code, error_messsage = sql_commit(conn)
    if error_code != ErrorCode.success:
        return error_code, error_messsage, None

    return ErrorCode.success, "", conn


def sql_execute(conn: sqlite3.Connection, sql_statement: str, cursor: sqlite3.Cursor | None = None,
                params: tuple[Any, ...] | list[Any] = ()) -> tuple[int, str, sqlite3.Cursor | None]:
    """
    Execute the given SQL command by the given connection or cursor

    Args:
        conn: The connection to the SQLite database
        sql_statement: The SQL statement to run, with "?" placeholders where values belong
        cursor: The cursor to the connection
        params: The values bound to the "?" placeholders of sql_statement. Values must always be
            passed here instead of being formatted into sql_statement itself

    Return:
        A tuple containing (ErrorCode, error_message, cursor)
        ErrorCode: sqlExecuteError, success
    """

    try:
        if cursor is None:
            cursor = conn.cursor()
        cursor.execute(sql_statement, params)
    except Exception as e:
        return ErrorCode.sqlExecuteError, repr(e), None
    
    return ErrorCode.success, "", cursor


def sql_fetching(cursor: sqlite3.Cursor) -> tuple[int, str, list[Any] | None]:
    """
    Fetch the output of the cursor

    Args:
        cursor: The cursor to the connection

    Return:
        A tuple containing (ErrorCode, error_message, rows)
        ErrorCode: sqlFetchingError, success
        rows: The output of cursor.fetchall()
    """

    try:
        rows = cursor.fetchall()
    except Exception as e:
        return ErrorCode.sqlFetchingError, repr(e), None
    
    return ErrorCode.success, "", rows


def sql_commit(conn: sqlite3.Connection) -> tuple[int, str]:
    """
    Apply commit to the connection

    Args:
        conn: The connection to the SQLite database

    Return:
        A tuple containing (ErrorCode, error_message)
        ErrorCode: sqlCommitError, success
    """
    try:
        conn.commit()
    except Exception as e:
        return ErrorCode.sqlCommitError, repr(e)
    
    return ErrorCode.success, ""


def create_database_file(path: str) -> tuple[int, str]:
    """
    Initialize a new SQLite database in the given path

    Args:
        path: The path of the new SQLite database file

    Return:
        A tuple containing (ErrorCode, error_message)
        ErrorCode: fileAlreadyExist, databaseConnectError, sqlExecuteError, sqlCommitError, success
    """

    if os.path.exists(path):
        return ErrorCode.fileAlreadyExist, ""

    error_code, error_message, conn = _connect_to_database(path)
    if conn is None:
        if os.path.exists(path):
            os.remove(path)
        return error_code, error_message
    
    error_code, error_message = _create_database_file(path, conn)
    if conn:
        conn.close()

    if error_code != ErrorCode.success:
        if os.path.exists(path):
            os.remove(path)

    return error_code, error_message


def _create_database_file(path: str, conn: sqlite3.Connection) -> tuple[int, str]:
    error_code, error_message, cursor = sql_execute(conn, 
        """
        CREATE TABLE IF NOT EXISTS app_metadata (
        field Text Primary Key,
        data Text NOT NULL
        ) STRICT;
        """)
    if cursor is None:
        return error_code, error_message
    
    error_code, error_message, cursor = sql_execute(conn, 
        """
        INSERT INTO app_metadata (field, data) VALUES 
        ("project_name", "Sportday Management System"), 
        ("app", "Sportday Management System");
        """)
    if cursor is None:
        return error_code, error_message
    
    error_code, error_message, cursor = sql_execute(conn, 
        """
        CREATE TABLE IF NOT EXISTS student (
        student_id TEXT PRIMARY KEY,
        name TEXT,
        form INTEGER,
        class TEXT,
        gender TEXT CHECK(gender IN ('M', 'F')),
        house TEXT
        ) STRICT;
        """)
    if cursor is None:
        return error_code, error_message
    
    error_code, error_message, cursor = sql_execute(conn, 
        """
        CREATE TABLE IF NOT EXISTS event_default_score (
        field TEXT PRIMARY KEY,
        score INTEGER NOT NULL
        ) STRICT;
        """)
    if cursor is None:
        return error_code, error_message
    
    """
    The scores every project starts with, the ranking places are created by the user and are
    therefore not part of a new database
    """
    for field, score in EventScore.DEFAULT.items():
        error_code, error_message, cursor = sql_execute(conn, 
            """
            INSERT INTO event_default_score (field, score) VALUES (?, ?);
            """, params=(field, score))
        if cursor is None:
            return error_code, error_message
    
    error_code, error_message = sql_commit(conn)
    if error_code != ErrorCode.success:
        return error_code, error_message
    
    return 0, ""


def read_database_file(path: str) -> tuple[int, str, sqlite3.Connection | None]:
    """
    Read a SQLite database from the given path

    Args:
        path: The path of the SQLite database

    Return:
        A tuple containing (ErrorCode, error_message, connection)
        ErrorCode: fileNotExist, databaseConnectError, sqlExecuteError, sqlFetchingError, invalidFile, success
    """
    if not os.path.exists(path):
        return ErrorCode.fileNotExist, "", None
    
    error_code, error_message, conn = _connect_to_database(path)
    if conn is None:
        return error_code, error_message, None
    
    error_code, error_message = _read_database_file(path, conn)
    if error_code != ErrorCode.success:
        if conn:
            conn.close()
        return error_code, error_message, None
    
    return ErrorCode.success, "", conn


def _read_database_file(path: str, conn: sqlite3.Connection) -> tuple[int, str]:
    error_code, error_message, cursor = sql_execute(conn, 
        """
        SELECT data FROM app_metadata WHERE field = 'app';
        """)
    if cursor is None:
        return error_code, error_message
    
    error_code, error_message, rows = sql_fetching(cursor)
    if rows is None:
        return error_code, error_message
    
    if len(rows) != 1:
        return ErrorCode.invalidFile, ""
    
    elif len(rows[0]) != 1:
        return ErrorCode.invalidFile, ""
    
    elif rows[0][0] != "Sportday Management System":
        return ErrorCode.invalidFile, ""
    
    return ErrorCode.success, ""
