import json
import azure.functions as func
import logging
from datetime import datetime
import time
from azure.functions.decorators.core import DataType
import pyodbc
import uuid
app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


connection_string = '' # REDACTED, REPLACE WITH OWN CONNECTION STRING



@app.route(route="authentication")
@app.generic_output_binding(arg_name="log", type="sql", CommandText="dbo.access_log", ConnectionStringSetting="SqlConnectionString", data_type=DataType.STRING)
def authentication(req: func.HttpRequest, log: func.Out[func.SqlRow]) -> func.HttpResponse:
    # logging.info('Python HTTP trigger function processed a request.')

    # get name from request
    identity = req.params.get('name')
    if not identity:
        try:
            req_body = req.get_json()
        except ValueError:
            pass
        else:
            identity = req_body.get('name')

    # name found in request
    if identity:
        try:
            # Connect to database
            conn = pyodbc.connect(connection_string)
            cursor = conn.cursor()
            # check if user is in the database
            cursor.execute(f"SELECT * FROM dbo.staff_list WHERE user_id = '{identity}';")
            row = cursor.fetchone()

            # User authorized (found in database)
            if row:
                log.set(func.SqlRow({"Id": str(
                    uuid.uuid4()), "user_id": identity, "AccessTimeStamp": time.time(), "success": True}))
            
            # User not authorized (not found in database)
            else:
                # logging.info("User not found")
                log.set(func.SqlRow({"Id": str(
                    uuid.uuid4()), "user_id": identity, "AccessTimeStamp": time.time(), "success": False}))
                return func.HttpResponse(
                    "Unauthorized",
                    status_code=200
                )
            
        except Exception as e:
            logging.error(f"Error reading from database: {e}")
            return func.HttpResponse("Error reading from database.", status_code=500)



        return func.HttpResponse(f"Hello {identity}!", status_code=200)
    
    
    else:
        return func.HttpResponse(
            "Identity not found in the query string or in the request body.",
            status_code=400
        )


@app.function_name(name="Access_Monitor")
@app.sql_trigger(arg_name="log",   table_name="access_log",   connection_string_setting="SqlConnectionString")
def todo_trigger(log: str) -> None:


    checked_user = []
    bruteforce_check = False
    batch = json.loads(log)
    for change in batch:

        # ignore delete/update operations
        operation = change["Operation"]
        if operation != 0:
            continue

        status = change["Item"]["success"]
        user_id = change["Item"]["user_id"]

        # ignore users checked aready
        if user_id in checked_user or bruteforce_check == True:
            continue

        try:
            # Connect to database
            conn = pyodbc.connect(connection_string)
            cursor = conn.cursor()

            if status == True:
                cursor.execute(f"SELECT TOP 10 AccessTimeStamp FROM dbo.access_log WHERE user_id = '{user_id}' ORDER BY AccessTimeStamp DESC;")
                checked_user.append(user_id)
            elif status == False:
                cursor.execute(f"SELECT TOP 10 AccessTimeStamp FROM dbo.access_log WHERE success = '{status}' ORDER BY AccessTimeStamp DESC;")
                bruteforce_check = True

            rows = cursor.fetchall()
            if len(rows) < 10:
                    return
                
            # get most recent access time
            new_access_time = rows[0][0]

            # get the time 10th most recent access time
            old_access_time = rows[9][0]

            # calculate the time difference
            time_diff = new_access_time - old_access_time

            # if the time difference is less than 10 seconds, send an email
            if time_diff < 10:
                if status == True:
                    logging.info(f"User found accessing the building too frequently. User = {user_id}")
                    logging.info(f">=10 Access in ({time_diff}) seconds")
                else:
                    logging.info(f"Brutforce attempt detected.")
                    logging.info(f">=10 failed attempts in ({time_diff}) seconds")

                
        except Exception as e:
            logging.error(f"Error reading from database: {e}")
            return
