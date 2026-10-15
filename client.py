import requests
from typing import Any

from helper import ErrorCode


class ClientManager:
    def __init__(self):
        self.ip_address = "127.0.0.1"
        self.port = 8000

    def init_server_info(self, ip_address: str, port: int):
        """
        initialize variables

        Args:
            ip_address: The ip_address of the server connected to
            port: The port number of the server located in
        """
        self.ip_address = ip_address
        self.port = port

    def verify_app_name(self) -> tuple[int, str]:
        """
        Verify if the server app name is valid, which return an error code to indicate the server situation

        Return:
            A tuple containing (error_code, error_message)
            error_code: databaseConnectError, invalidClient, sqlExecuteError, sqlFetchingError, invalidFile, successs
        """
        json = {"app": "Sportday Management System"}
        try:
            response = requests.get(f"http://{self.ip_address}:{self.port}/verify_app_name", json=json, timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}"
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"]

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e)
        
        return ErrorCode.success, ""
    
    def get_project_name(self) -> tuple[int, str, str]:
        """
        Get project name from the server

        Return:
            A tuple containing (error_code, error_message)
            error_code: databaseConnectError, sqlExecuteError, sqlFetchingError, invalidFile, successs
            project_name: The project name
        """
        try:
            response = requests.get(f"http://{self.ip_address}:{self.port}/get_project_name", timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}", ""
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"], ""

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e), ""
        
        return ErrorCode.success, "", json_dict["project_name"]
    
    def change_project_info(self, project_name) -> tuple[int, str]:
        """
        Request changes in project info

        Args:
            project_name: The project name to be changed to

        Return:
            A tuple containing (error_code, error_message)
            error_code: databaseConnectError, sqlExecuteError, sqlCommitError, invalidFile, successs
        """
        json = {"project_name": project_name}
        try:
            response = requests.put(f"http://{self.ip_address}:{self.port}/project_info_changes", json=json, timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}"
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"]

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e)
        
        return ErrorCode.success, ""
    
    def get_event_default_score(self) -> tuple[int, str, list[tuple[str, int]] | None]:
        """
        Get every row of event_default_score from the server, which holds the 3 scores every project
        has and one row per place of the ranking

        Return:
            A tuple containing (error_code, error_message, score_table)
            score_table: A list of (field, score), where a ranking field holds its place
            error_code: databaseConnectError, sqlExecuteError, sqlFetchingError, serverConnectionError, successs
        """
        try:
            response = requests.get(f"http://{self.ip_address}:{self.port}/get_event_default_score", timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}", None
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"], None

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e), None
        
        return ErrorCode.success, "", json_dict["score_table"]
    
    def change_event_default_score(self, default_score: dict[str, int]) -> tuple[int, str]:
        """
        Request changes on the scores every project has

        Args:
            default_score: A dictionary holding the score to store for each field changed, where the
                key is the field of event_default_score

        Return:
            A tuple containing (error_code, error_message)
            error_code: databaseConnectError, sqlExecuteError, sqlCommitError, serverConnectionError, successs
        """
        json = {"default_score": default_score}
        try:
            response = requests.put(f"http://{self.ip_address}:{self.port}/event_default_score_changes", json=json, timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}"
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"]

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e)
        
        return ErrorCode.success, ""
    
    def change_ranking_score(self, ranking_score: list[int]) -> tuple[int, str]:
        """
        Request changes on the scores of every place of the ranking

        Args:
            ranking_score: The score of every place, where the position of a score in the list is its
                place, so the 1st place is the first score of the list. A place the list does not
                hold is removed from the database, and only the last place can be removed

        Return:
            A tuple containing (error_code, error_message)
            error_code: databaseConnectError, sqlExecuteError, sqlCommitError, serverConnectionError, successs
        """
        json = {"ranking_score": ranking_score}
        try:
            response = requests.put(f"http://{self.ip_address}:{self.port}/ranking_score_changes", json=json, timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}"
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"]

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e)
        
        return ErrorCode.success, ""
    
    def get_student_unique_form_class(self) -> tuple[int, str, list[int], list[str], list[str]]:
        """
        Request 3 list that contain unique form, class and house respectively
        """
        try:
            response = requests.get(f"http://{self.ip_address}:{self.port}/get_student_unique_form_class", timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}", [], [], []
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"], [], [], []

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e), [], [], []
        
        return ErrorCode.success, "", json_dict["form_list"], json_dict["class_list"], json_dict["house_list"]
    
    def get_student_info(self, form_list: list[int] | None=None, class_list: list[str] | None=None) -> \
        tuple[int, str, list[tuple[str, str, int, str, str, str]] | None]:
        """
        Get student information from the server, optionally filtered by form and class

        Args:
            form_list: The list of form filtered
            class_list: The list of class filtered

        Return:
            A tuple containing (error_code, error_message, table)
            error_code: databaseConnectError, sqlExecuteError, sqlFetchingError, invalidFile, unknownError, successs 
        """
        json = {"form_list": form_list, "class_list": class_list}
        try:
            response = requests.get(f"http://{self.ip_address}:{self.port}/get_student_info", json=json, timeout=1)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}", None
            
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"], None
            
        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e), None
        
        return ErrorCode.success, "", json_dict["table"]
    
    def change_student_info(self, current_data: list[list[str]]) -> \
        tuple[int, str]:
        """
        Request changes in student table, the table given holds every row that is not deleted, the
        server compares it with the student table of the database and applies the differences

        Args:
            current_data: The current table, with the rows the user deleted left out

        Return:
            A tuple containing (error_code, error_message)
            error_code: databaseConnectError, sqlExecuteError, sqlCommitError, invalidFile, successs
        """
        json = {"current_data": current_data}
        try:
            response = requests.put(f"http://{self.ip_address}:{self.port}/student_info_changes", json=json, timeout=10)
            if response.status_code != 200:
                return ErrorCode.serverConnectionError, f"Response Status Code:  {response.status_code}"
                
            json_dict: dict = response.json()
            if json_dict["error_code"] != 0:
                return json_dict["error_code"], json_dict["error_message"]

        except Exception as e:
            return ErrorCode.serverConnectionError, repr(e)
            
        return ErrorCode.success, ""