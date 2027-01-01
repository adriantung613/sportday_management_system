from fastapi import FastAPI
from pydantic import BaseModel
import socket
import uvicorn
import threading
import sqlite3
import time
from typing import Any

from database import sql_execute, sql_fetching, sql_commit
from helper import ErrorCode, question_mark_placeholders, EventScore


app: FastAPI = FastAPI()
connection: sqlite3.Connection | None = None
db_lock = threading.Lock()


class VerifyAppNameRequest(BaseModel):
    app: str


class VerifyAppNameResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, invalidClient, sqlExecuteError, sqlFetchingError, invalidFile, successs
    error_message: str = ""


@app.get("/verify_app_name", response_model=VerifyAppNameResponse)
def app_name_verify(request_data: VerifyAppNameRequest) -> VerifyAppNameResponse:
    """
    Check if the incomming app name request is valid
    """
    global connection
    if connection is None:
        return VerifyAppNameResponse(error_code=ErrorCode.databaseConnectError, error_message="")
    
    with db_lock:
        error_code, error_message, cursor = sql_execute(connection,
            """
            SELECT data FROM app_metadata WHERE field = 'app'
            """)
        if cursor is None:
            return VerifyAppNameResponse(error_code=error_code, error_message=error_message)
    
        error_code, error_message, rows = sql_fetching(cursor)
        if rows is None:
            return VerifyAppNameResponse(error_code=error_code, error_message=error_message)
        
        if len(rows) != 1:
            return VerifyAppNameResponse(error_code=ErrorCode.invalidFile, error_message=error_message)
    
        elif len(rows[0]) != 1:
            return VerifyAppNameResponse(error_code=ErrorCode.invalidFile, error_message=error_message)
        
        elif request_data.app != rows[0][0]:
            return VerifyAppNameResponse(error_code=ErrorCode.invalidClient, error_message="")
        
    return VerifyAppNameResponse(error_code=ErrorCode.success, error_message="")


class GetProjectNameResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlFetchingError, invalidFile, successs
    error_message: str = ""
    project_name: str = ""


@app.get("/get_project_name", response_model=GetProjectNameResponse)
def project_name_get() -> GetProjectNameResponse:
    """
    Return the project name of the database
    """
    global connection
    if connection is None:
        return GetProjectNameResponse(error_code=ErrorCode.databaseConnectError, error_message="", project_name="")
    
    with db_lock:
        error_code, error_message, cursor = sql_execute(connection,
            """
            SELECT data FROM app_metadata WHERE field = 'project_name'
            """)
        if cursor is None:
            return GetProjectNameResponse(error_code=error_code, error_message=error_message, project_name="")
    
        error_code, error_message, rows = sql_fetching(cursor)
        if rows is None:
            return GetProjectNameResponse(error_code=error_code, error_message=error_message, project_name="")
        
        if len(rows) != 1:
            return GetProjectNameResponse(error_code=ErrorCode.invalidFile, error_message=error_message, project_name="")
    
        elif len(rows[0]) != 1:
            return GetProjectNameResponse(error_code=ErrorCode.invalidFile, error_message=error_message, project_name="")
        
    return GetProjectNameResponse(error_code=ErrorCode.success, error_message="", project_name=rows[0][0])


class ChangeProjectInfoRequest(BaseModel):
    project_name: str


class ChangeProjectInfoResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlCommitError, invalidFile, successs
    error_message: str = ""


@app.put("/project_info_changes", response_model=ChangeProjectInfoResponse)
def project_info_changes(request_data: ChangeProjectInfoRequest) -> ChangeProjectInfoResponse:
    """
    Put changes on project information stored in app_metadata
    """
    global connection
    if connection is None:
        return ChangeProjectInfoResponse(error_code=ErrorCode.databaseConnectError, error_message="")
    
    with db_lock:
        error_code, error_message, cursor = sql_execute(connection,
            """
            UPDATE app_metadata SET data = ? where field = 'project_name';
            """,
            params=(request_data.project_name,))
        if cursor is None:
            connection.rollback()
            return ChangeProjectInfoResponse(error_code=error_code, error_message=error_message)
        
        error_code, error_message = sql_commit(connection)
        if error_code != ErrorCode.success:
            connection.rollback()
            return ChangeProjectInfoResponse(error_code=error_code, error_message=error_message)
        
    return ChangeProjectInfoResponse(error_code=ErrorCode.success, error_message="")


class GetStudentUniqueFormClassResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlFetchingError, invalidFile, successs
    error_message: str
    form_list: list[int] | None = None
    class_list: list[str] | None = None
    house_list: list[str] | None = None


@app.get("/get_student_unique_form_class", response_model=GetStudentUniqueFormClassResponse)
def student_unique_form_class_get() -> GetStudentUniqueFormClassResponse:
    """
    Return 3 list that contain unique form, class and house respectively
    """
    global connection
    if connection is None:
        return GetStudentUniqueFormClassResponse(error_code=ErrorCode.databaseConnectError, error_message="", form_list=None, class_list=None, house_list=None)
    
    with db_lock:
        error_code, error_message, cursor = sql_execute(connection,
            f"""
            SELECT DISTINCT form FROM student;
            """)
        
        if cursor is None:
            return GetStudentUniqueFormClassResponse(error_code=error_code, error_message=error_message, form_list=None, class_list=None, house_list=None)
        
        error_code, error_message, form_list = sql_fetching(cursor)
        if form_list is None:
            return GetStudentUniqueFormClassResponse(error_code=error_code, error_message=error_message, form_list=None, class_list=None, house_list=None)
        
        error_code, error_message, cursor = sql_execute(connection,
            f"""
            SELECT DISTINCT class FROM student;
            """)
        
        if cursor is None:
            return GetStudentUniqueFormClassResponse(error_code=error_code, error_message=error_message, form_list=None, class_list=None, house_list=None)
        
        error_code, error_message, class_list = sql_fetching(cursor)
        if class_list is None:
            return GetStudentUniqueFormClassResponse(error_code=error_code, error_message=error_message, form_list=None, class_list=None, house_list=None)

        error_code, error_message, cursor = sql_execute(connection,
            f"""
            SELECT DISTINCT house FROM student WHERE house IS NOT NULL AND house != '';
            """)
        
        if cursor is None:
            return GetStudentUniqueFormClassResponse(error_code=error_code, error_message=error_message, form_list=None, class_list=None, house_list=None)
        
        error_code, error_message, house_list = sql_fetching(cursor)
        if house_list is None:
            return GetStudentUniqueFormClassResponse(error_code=error_code, error_message=error_message, form_list=None, class_list=None, house_list=None)
        
    form_list = [form[0] for form in form_list]
    class_list = [each_class[0] for each_class in class_list]
    house_list = [house[0] for house in house_list]
        
    return GetStudentUniqueFormClassResponse(error_code=ErrorCode.success, error_message="", form_list=form_list, class_list=class_list, house_list=house_list)


class GetStudentInfoRequest(BaseModel):
    form_list: list[int] | None
    class_list: list[str] | None


class GetStudentInfoResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlFetchingError, invalidFile, unknownError, successs
    error_message: str = ""
    table: list[tuple[str, str, int, str, str, str]] | None = None


@app.get("/get_student_info", response_model=GetStudentInfoResponse)
def studnet_info_get(request_data: GetStudentInfoRequest) -> GetStudentInfoResponse:
    """
    Return the student information, optionally filtered by form and class
    """
    global connection
    if connection is None:
        return GetStudentInfoResponse(error_code=ErrorCode.databaseConnectError, error_message="", table=None)
    
    cursor = None
    error_code = ErrorCode.unknownError
    error_message = ""

    with db_lock:
        if request_data.form_list is None and request_data.class_list is None:
            error_code, error_message, cursor = sql_execute(connection,
                f"""
                SELECT student_id, name, form, class, gender, COALESCE(house, '') FROM student
                ORDER BY form, class, name, student_id
                """)
            
        elif request_data.form_list is not None and request_data.class_list is None:
            error_code, error_message, cursor = sql_execute(connection,
                f"""
                SELECT student_id, name, form, class, gender, COALESCE(house, '') FROM student WHERE form IN ({question_mark_placeholders(len(request_data.form_list))})
                ORDER BY form, class, name, student_id
                """,
                params=tuple(request_data.form_list))
            
        elif request_data.form_list is None and request_data.class_list is not None:
            error_code, error_message, cursor = sql_execute(connection,
                f"""
                SELECT student_id, name, form, class, gender, COALESCE(house, '') FROM student WHERE class IN ({question_mark_placeholders(len(request_data.class_list))})
                ORDER BY form, class, name, student_id
                """,
                params=tuple(request_data.class_list))
            
        elif request_data.form_list is not None and request_data.class_list is not None:
            error_code, error_message, cursor = sql_execute(connection,
                f"""
                SELECT student_id, name, form, class, gender, COALESCE(house, '') FROM student WHERE 
                form IN ({question_mark_placeholders(len(request_data.form_list))}) AND 
                class IN ({question_mark_placeholders(len(request_data.class_list))})
                ORDER BY form, class, name, student_id
                """,
                params=tuple(request_data.form_list) + tuple(request_data.class_list))
            
        if cursor is None:
            return GetStudentInfoResponse(error_code=error_code, error_message=error_message, table=None)
        
        error_code, error_message, rows = sql_fetching(cursor)
        if rows is None:
            return GetStudentInfoResponse(error_code=error_code, error_message=error_message, table=None)
        
    return GetStudentInfoResponse(error_code=ErrorCode.success, error_message="", table=rows)


class ChangeStudentInfoRequest(BaseModel):
    current_data: list[list[str]]


class ChangeStudentInfoResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlCommitError, invalidFile, successs
    error_message: str = ""


@app.put("/student_info_changes", response_model=ChangeStudentInfoResponse)
def student_info_changes(request_data: ChangeStudentInfoRequest) -> ChangeStudentInfoResponse:
    """
    Put changes in database student, it reads the student table of the database and compares it with
    the table given by the client, then inserts, changes and deletes the rows that differ
    """
    global connection
    if connection is None:
        return ChangeStudentInfoResponse(error_code=ErrorCode.databaseConnectError)
    
    current_data = request_data.current_data

    current_data: list[list[str]] = [[row[0],
                                    row[1],
                                    row[2] if row[2].isdigit() else "0",
                                    row[3].upper(),
                                    row[4].upper(),
                                    row[5].upper()]
                                        for row in current_data]

    with db_lock:
        error_code, error_message, cursor = sql_execute(connection,
            """
            SELECT student_id, name, form, class, gender, COALESCE(house, '') FROM student
            ORDER BY form, class, name, student_id
            """)
        
        if cursor is None:
            return ChangeStudentInfoResponse(error_code=error_code, error_message=error_message)
    
        error_code, error_message, database_data = sql_fetching(cursor)
        if database_data is None:
            return ChangeStudentInfoResponse(error_code=error_code, error_message=error_message)
        
        # database_index_of: student_id of the database -> its row index, used to record which of the
        # rows the database holds are still present in the table given by the client
        database_index_of: dict[str, int] = {row[0]: row_index for row_index, row in enumerate(database_data)}

        # matched_database_rows: it indicates whether the row of database_data at that index has a
        # student id matching one in the current table
        matched_database_rows: list[bool] = [False] * len(database_data)

        for row in current_data:
            student_id = row[0]
            database_row_index = database_index_of.get(student_id)

            if database_row_index is None:
                error_code, error_message = student_info_sheet_insert(row, connection)
            else:
                matched_database_rows[database_row_index] = True
                error_code, error_message = student_info_sheet_change(row, connection)

            if error_code != ErrorCode.success:
                connection.rollback()
                return ChangeStudentInfoResponse(error_code=error_code, error_message=error_message)

        # Whatever the database holds and the current table no longer has is a deletion
        for row_index, matched in enumerate(matched_database_rows):
            if matched:
                continue

            error_code, error_message = student_info_sheet_delete(database_data[row_index][0], connection)
            if error_code != ErrorCode.success:
                connection.rollback()
                return ChangeStudentInfoResponse(error_code=error_code, error_message=error_message)
    
    error_code, error_message = sql_commit(connection)
    if error_code != ErrorCode.success:
        return ChangeStudentInfoResponse(error_code=error_code, error_message=error_message)
    
    return ChangeStudentInfoResponse(error_code=ErrorCode.success)


def student_info_sheet_change(row: list[str], conn: sqlite3.Connection) -> tuple[int, str]:
    error_code, error_message, cursor = sql_execute(conn, 
        """
        UPDATE student SET name=?, form=?, class=?, gender=?, house=? WHERE student_id=?
        """,
        params=(row[1], row[2], row[3], row[4], row[5], row[0]))
    if cursor is None:
        return error_code, error_message
    
    return ErrorCode.success, ""


def student_info_sheet_insert(row: list[str], conn: sqlite3.Connection) -> tuple[int, str]:
    error_code, error_message, cursor = sql_execute(conn, 
        """
        INSERT INTO student (student_id, name, form, class, gender, house) VALUES 
        (?, ?, ?, ?, ?, ?);
        """,
        params=(row[0], row[1], row[2], row[3], row[4], row[5]))
    if cursor is None:
        return error_code, error_message
    
    return ErrorCode.success, ""


def student_info_sheet_delete(student_id: str, conn: sqlite3.Connection) -> tuple[int, str]:
    error_code, error_message, cursor = sql_execute(conn, 
        """
        DELETE FROM student where student_id = ?;
        """,
        params=(student_id,))
    if cursor is None:
        return error_code, error_message
    
    return ErrorCode.success, ""

class GetEventDefaultScoreResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlFetchingError, successs
    error_message: str = ""
    score_table: list[tuple[str, int]] | None = None


@app.get("/get_event_default_score", response_model=GetEventDefaultScoreResponse)
def event_default_score_get() -> GetEventDefaultScoreResponse:
    """
    Return every row of event_default_score, which holds the 3 scores every project has and one row
    per place of the ranking
    """
    global connection
    if connection is None:
        return GetEventDefaultScoreResponse(error_code=ErrorCode.databaseConnectError, error_message="", score_table=None)
    
    with db_lock:
        error_code, error_message, score_table = event_default_score_get_all(connection)
        if score_table is None:
            return GetEventDefaultScoreResponse(error_code=error_code, error_message=error_message, score_table=None)
        
    return GetEventDefaultScoreResponse(error_code=ErrorCode.success, error_message="", score_table=score_table)


class ChangeEventDefaultScoreRequest(BaseModel):
    default_score: dict[str, int]


class ChangeEventDefaultScoreResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlCommitError, successs
    error_message: str = ""


@app.put("/event_default_score_changes", response_model=ChangeEventDefaultScoreResponse)
def event_default_score_changes(request_data: ChangeEventDefaultScoreRequest) -> ChangeEventDefaultScoreResponse:
    """
    Store the given scores, where every key of default_score is the field of event_default_score it
    belongs to. A field the database does not hold yet is inserted, and one it already holds is
    updated. No row is removed, so a field left out of the request is left untouched
    """
    global connection
    if connection is None:
        return ChangeEventDefaultScoreResponse(error_code=ErrorCode.databaseConnectError, error_message="")
    
    with db_lock:
        for field, score in request_data.default_score.items():
            error_code, error_message = event_default_score_upsert(field, score, connection)
            if error_code != ErrorCode.success:
                connection.rollback()
                return ChangeEventDefaultScoreResponse(error_code=error_code, error_message=error_message)
        
        error_code, error_message = sql_commit(connection)
        if error_code != ErrorCode.success:
            connection.rollback()
            return ChangeEventDefaultScoreResponse(error_code=error_code, error_message=error_message)
        
    return ChangeEventDefaultScoreResponse(error_code=ErrorCode.success, error_message="")


class ChangeRankingScoreRequest(BaseModel):
    ranking_score: list[int]


class ChangeRankingScoreResponse(BaseModel):
    error_code: int  # error_code: databaseConnectError, sqlExecuteError, sqlCommitError, successs
    error_message: str = ""


@app.put("/ranking_score_changes", response_model=ChangeRankingScoreResponse)
def ranking_score_changes(request_data: ChangeRankingScoreRequest) -> ChangeRankingScoreResponse:
    """
    Store the score of every place of the ranking, where the position of a score in ranking_score is
    its place, so the 1st place is the first score of the list

    The ranking rows of the database are rewritten as a whole, which is what removes the places the
    client no longer holds. Only the last place can be removed, so the places of the list always run
    from the 1st to the last one without a gap
    """
    global connection
    if connection is None:
        return ChangeRankingScoreResponse(error_code=ErrorCode.databaseConnectError, error_message="")
    
    with db_lock:
        error_code, error_message = ranking_score_delete_all(connection)
        if error_code != ErrorCode.success:
            connection.rollback()
            return ChangeRankingScoreResponse(error_code=error_code, error_message=error_message)
        
        for index, score in enumerate(request_data.ranking_score):
            error_code, error_message = event_default_score_upsert(EventScore.ranking_field(index + 1), score, connection)
            if error_code != ErrorCode.success:
                connection.rollback()
                return ChangeRankingScoreResponse(error_code=error_code, error_message=error_message)
        
        error_code, error_message = sql_commit(connection)
        if error_code != ErrorCode.success:
            connection.rollback()
            return ChangeRankingScoreResponse(error_code=error_code, error_message=error_message)
        
    return ChangeRankingScoreResponse(error_code=ErrorCode.success, error_message="")


def event_default_score_get_all(conn: sqlite3.Connection) -> tuple[int, str, list[tuple[str, int]] | None]:
    error_code, error_message, cursor = sql_execute(conn, 
        """
        SELECT field, score FROM event_default_score;
        """)
    if cursor is None:
        return error_code, error_message, None
    
    error_code, error_message, score_table = sql_fetching(cursor)
    if score_table is None:
        return error_code, error_message, None
    
    return ErrorCode.success, "", score_table


def event_default_score_upsert(field: str, score: int, conn: sqlite3.Connection) -> tuple[int, str]:
    """
    Store the score of the given field of event_default_score, where the row is inserted when the
    field is not in the table yet and updated otherwise
    """
    error_code, error_message, cursor = sql_execute(conn, 
        """
        INSERT INTO event_default_score (field, score) VALUES (?, ?)
        ON CONFLICT(field) DO UPDATE SET score = excluded.score;
        """,
        params=(field, score))
    if cursor is None:
        return error_code, error_message
    
    return ErrorCode.success, ""


def ranking_score_delete_all(conn: sqlite3.Connection) -> tuple[int, str]:
    """
    Remove every ranking row of event_default_score, as the ranking is always stored as a whole
    """
    error_code, error_message, cursor = sql_execute(conn, 
        """
        DELETE FROM event_default_score WHERE field LIKE ?;
        """,
        params=(f"{EventScore.RANKING_FIELD_PREFIX}%",))
    if cursor is None:
        return error_code, error_message
    
    return ErrorCode.success, ""


def get_local_ip() -> tuple[int, str, str | None]:
    """
    Get the local ip address of this computer

    Return:
        A tuple containing (ErrorCode, error_message, ip_address)
        ErrorCode: ipAddressError, success
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        local_ip = s.getsockname()[0]
    except Exception as e:
        return ErrorCode.ipAddressError, repr(e), None
    
    return ErrorCode.success, "", local_ip


class ServerManager:
    """
    A server manager which handles a local server
    """
    def __init__(self):
        self.server_thread: threading.Thread | None = None
        self.server: uvicorn.Server | None = None
        self.error_code: int | None = None
        self.error_message: str = ""
        self.port = 8000

    def _run(self):
        """
        This function run the server continuously
        """
        try:
            config = uvicorn.Config(
                app=app, 
                host="0.0.0.0", 
                port=self.port, 
                reload=False, 
                loop="asyncio"
            )
            self.server = uvicorn.Server(config)
            self.server.run()

        except Exception as e:
            self.error_code = ErrorCode.createHostError
            self.error_message = repr(e)

    def start_server(self, conn: sqlite3.Connection, port: int) -> tuple[int, str]:
        """
        It starts a new thread for self._run

        Args:
            conn: The connection to SQLite database
            port: The port number of the local server

        Return:
            A tuple containing (ErrorCode, error_message)
            ErrorCode: createHostError, success
        """
        global connection
        connection = conn
        self.port = port

        try:
            self.server_thread = threading.Thread(target=self._run, daemon=True)
            self.server_thread.start()
        except Exception as e:
            return ErrorCode.createHostError, repr(e)
        
        while not (self.server and self.server.started):
            if self.error_code is not None:
                return self.error_code, self.error_message
            
            if self.server_thread and not self.server_thread.is_alive():
                return ErrorCode.createHostError, "Server thread exited unexpectedly during startup."
            
            time.sleep(0.1)

        return ErrorCode.success, ""
    
    def stop_server(self):
        """
        It stops the running server thread
        """
        if self.server and self.server.started:
            self.server.should_exit = True

            if self.server_thread:
                self.server_thread.join(timeout=5)
