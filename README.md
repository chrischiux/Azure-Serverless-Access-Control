# Access control system
This goal of this project is to learn the creation and deployment of **MS Azure** serverless functions

## Scenario
Users will tap their card on a reader, and the reader will send the card
information to the first function. Using the received information, the first
function will check if user is authorized, log the request, and respond letting
the door know to open or not.
Second function monitors the request log for possible brute force attempts
and suspicious activity and notify if any is found.

## Description of Solution Design
### Function 1 - Authentication
Triggered by HTTP request. <br>
To use this function, the user’s name is included in the request argument.
Using ODBC (pyodbc) a SELECT query is executed on the staff_list table to
checks if the requested name is in the Azure SQL database table of
authorized users.<br>
If the user is found in the table, a welcome message is send as HTTP
response, else an unauthorized message is send.
Using Azure SQL output binding, each request is logged in the database
table access_log including time of request, user’s name, and if it was
authorized or not.
#### Azure SQL Database
The database consists of 2 tables, staff_list & access_log. Change tracking is
enabled on the access_log table to allow for database change trigger of the
second function.

### Function 2 - Access Monitor
Triggered by database change on table access_log. In our case they are
additions to the table.
A delay of 1 second is set for between function triggers. If there are multiple
additions to the database table between function trigger, changes are sent as
a batch for next function trigger. We iterate through the list of additions.
If the new record is for a failed authentication, using ODBC the function
reads the 10 most recent failed attempts and checks if the duration between
failed attempts is too frequent (<10 seconds) and notifies of a possible brute
force attempt by outputting a warning.<br>
SQL query illustration: `SELECT TOP 10 AccessTimeStamp FROM
dbo.access_log WHERE success = 'False' ORDER BY AccessTimeStamp DESC;`
<br>If the new record is for a successful authentication, the function retrieves the
10 most recent request made by that user and checks if they have been
making too many requests in a short time period (< 10 seconds). A warning
message is sent out if this is found.<br>
SQL query illustration: `SELECT TOP 10 AccessTimeStamp FROM
dbo.access_log WHERE user_id = 'chris' ORDER BY AccessTimeStamp DESC;`
## Setup
To setup SQL database run the following query

1. create access log table
CREATE TABLE access_log (
    [Id] UNIQUEIDENTIFIER PRIMARY KEY,
    [user_id] NVARCHAR(200) NOT NULL,
    [AccessTimeStamp] FLOAT NOT NULL,
    [success] bit NOT NULL
);

2. create staff list table
CREATE TABLE staff_list (
    [id] char(200) PRIMARY KEY,
    [user_id] NVARCHAR(200) NOT NULL
);

3. populate staff list table
INSERT INTO [dbo].[staff_list] VALUES ('1', 'chris'); 

4. setup change tracking on database
ALTER DATABASE [Database Name]
SET CHANGE_TRACKING = ON
(CHANGE_RETENTION = 1 DAYS, AUTO_CLEANUP = ON);

4. setup change tracking on access_log table
ALTER TABLE [dbo].[access_log] ENABLE CHANGE_TRACKING;


To invoke function 1, send HTTP request with parameter "name" and value "chris"
