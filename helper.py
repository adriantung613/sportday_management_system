# Basic color element for the app
APP_BG = "#1e1e1e"
APP_FG = "#d4d4d4"
APP_MUTED_FG = "#8c8c8c"  # Used for minor elements such as subtitle or footer
APP_BORDER = "#3c3c3c"  # Border for widgets in the app
APP_ERROR = "#f14c4c"  # Used for an invalid value, both the message that says so and its underline

# Color used for widgets in the app
APP_BUTTON_BG = "#0e639c"
APP_BUTTON_FG = "#ffffff"
APP_ENTRY_BG = "#1e1e1e"
APP_ENTRY_FG = "#d4d4d4"

# Color used for the class "SheetFrame", apply to header and cell of the sheet respectively
APP_HEADER_BG = "#2d2d30"
APP_HEADER_FG = "#f0f0f0"
APP_CELL_BG = "#252526"
APP_CELL_FG = "#cccccc"


class ErrorCode:
    """
    A class used to encode the type of error to an integer
    """
    success = 0
    fileAlreadyExist = 1
    fileNotExist = 2
    databaseConnectError = 3
    sqlExecuteError = 4
    sqlFetchingError = 5
    sqlCommitError = 6
    invalidFile = 7
    ipAddressError = 8
    createHostError = 9
    invalidClient = 10
    serverConnectionError = 11
    unknownError = 12


def error_code_decode(error_code: int) -> str:
    """
    Returns the decoded error_code meaning

    Args:
        error_code: The error code given

    Return:
        The meaning of the error_code
    """
    error_code_meaning = ["success", "fileAlreadyExist", "fileNotExist", "databaseConnectError", "sqlExecuteError", "sqlFetchingError", "sqlCommitError",
                          "invalidFile", "ipAddressError", "createHostError", "invalidClient", "serverConnectionError", "unknownError"]
    
    return error_code_meaning[error_code]


class EventScore:
    """
    A class used to hold everything about the scores stored in the event_default_score table, which
    holds the score of the events every project has and one row per place of the ranking

    Every score is a whole number, and the field of a row is what names the score it holds
    """

    # The events every project has, and the score each of them starts at
    DEFAULT = {"Participation Score": 1, "Absent Score": -1, "DQ Score": 0}

    # The field of a ranking row is this prefix followed by its place, so that the place of a row can
    # always be read back from the field itself, such as "Ranking Score 1"
    RANKING_FIELD_PREFIX = "Ranking Score "

    @staticmethod
    def ranking_field(place: int) -> str:
        """
        Build the field that holds the score of a place of the ranking

        Args:
            place: The place of the ranking, where 1 is the 1st place

        Return:
            The field of that place, such as "Ranking Score 1"
        """
        return f"{EventScore.RANKING_FIELD_PREFIX}{place}"

    @staticmethod
    def ranking_place(field: str) -> int | None:
        """
        Read the place back from the field of a row of event_default_score

        Args:
            field: The field of a row of event_default_score

        Return:
            The place of the ranking, or None when the field does not hold a ranking score
        """
        if not field.startswith(EventScore.RANKING_FIELD_PREFIX):
            return None

        place = field[len(EventScore.RANKING_FIELD_PREFIX):]
        if not place.isdigit() or int(place) < 1:
            return None

        return int(place)

    @staticmethod
    def is_valid(value: str) -> bool:
        """
        Check whether the text of a score entry can be stored, which requires it to be present and
        to be a whole number, as the score column of event_default_score only holds integers

        Args:
            value: The text of a score entry

        Return:
            Whether the text is a whole number
        """
        text = value.strip()
        if text.startswith(("-", "+")):
            text = text[1:]

        return text.isdigit()

    @staticmethod
    def place_label(place: int) -> str:
        """
        The label of a place of the ranking

        Args:
            place: The place of the ranking, where 1 is the 1st place

        Return:
            The label of that place, such as "1st Place" or "11th Place"
        """
        if 10 <= place % 100 <= 20:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(place % 10, "th")

        return f"{place}{suffix} Place"


def question_mark_placeholders(no_of_values: int) -> str:
    """
    Build the "?,?,?" placeholder list used by a SQL "IN" clause for the given number of values

    Only the shape of the clause is generated here, every value is still bound through the
    params argument of sql_execute

    Args:
        no_of_values: The number of values the "IN" clause will compare against

    Return:
        A string such as "?,?,?" holding exactly no_of_values placeholders
    """
    return ",".join("?" * no_of_values)
