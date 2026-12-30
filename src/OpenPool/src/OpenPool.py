import boto3
import json
import os
import logging
from botocore.exceptions import ClientError
# from numpy i`mport record
from FBPLib.getCurrentWeek import getCurrentWeek
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.event_handler.api_gateway import CORSConfig
from fbpblockchain.blockchain import Blockchain as BChainClass

logging.basicConfig(format="%(levelname)s %(message)s")
logger = logging.getLogger()
logger.info("Initializing OpenPool Lambda function")  # Log initialization message
logger.setLevel(logging.INFO)

cors_config = CORSConfig(
    allow_origin="*",
    allow_headers=["Content-Type", "X-Amz-Date", "Authorization", "X-Api-Key", "X-Amz-Security-Token"],
    max_age=86400,
    allow_credentials=False,
)
app = APIGatewayHttpResolver(cors=cors_config)
logger.info("OpenPool Lambda function initialized successfully")

lambda_client = boto3.client("lambda")

FBP_SCHEDULE_TABLE_NAME = os.environ.get("FBPScheduleTableName", "2026-Schedule")
CLOUDFRONT_DOMAIN = os.environ.get("CloudFrontDomain")
HTML_TO_PDF_FUNCTION = os.environ.get("HTMLtoPDF", "HTMLtoPDF")

# This lamdda function is responsible for all of the work needed to figure out who
# won for the week.
# Step 0:  Make sure the pool is closed for the week that just ended.
# If it is still open, log an error and bail.  We don't want to calculate results while the pool is still open.
# (This should have already been done by the SetPoolStatusClose Lambda, but we can be extra sure here.)
# Calculate the weekly NFL results
# Update the weekly results in the database, including wins/losses for each user and determining the weekly winner.
# Open the pool for the next week.
# Send out the weekly results email to all users.
# That should do it.  : -)

BC=BChainClass()
BC.add_block("OpenPool Lambda initialized", week="0", email="fbpadmin@my-fbp.com", event="openPool")

def generate_picksheet_pdf(week):
    logger.info(f"Generating picksheet PDF for week {week}")
    logger.info(f"Table name: {FBP_SCHEDULE_TABLE_NAME}")
    schedule = boto3.resource("dynamodb").Table(FBP_SCHEDULE_TABLE_NAME).query(
        KeyConditionExpression=boto3.dynamodb.conditions.Key("Week").eq(week)
    ).get("Items", [])
    domain = f"https://{CLOUDFRONT_DOMAIN}" if CLOUDFRONT_DOMAIN else "https://my-fbp.com"

    rows_html = ""
    for i, game in enumerate(schedule):
        away, home = game.get("Away", ""), game.get("Home", "")
        spread = game.get("Spread", "")
        underdog = game.get("Underdog", "")
        away_spread = f"+{spread}" if underdog == "A" else f"-{spread}" if spread else ""
        home_spread = f"+{spread}" if underdog == "H" else f"-{spread}" if spread else ""
        row_class = "game-even" if i % 2 == 0 else "game-odd"
        rows_html += (
            f'<tr class="{row_class}">'
            f'<td><input type="checkbox" name="game{i}" value="A"></td>'
            f'<td><img src="{domain}/images/{away}.gif" style="width:20px;height:20px;"> {away} {away_spread}</td>'
            f'<td><img src="{domain}/images/{home}.gif" style="width:20px;height:20px;"> {home} {home_spread}</td>'
            f'<td><input type="checkbox" name="game{i}" value="H"></td>'
            f"</tr>"
        )

    html = f"""<!doctype html><html><head><meta charset="UTF-8">
<style>
  body {{ font-family: Arial, sans-serif; font-size: 9px; color: #000; background: #fff; margin: 0.5cm; }}
  table {{ border-collapse: collapse; width: auto; }}
  th {{ background-color: #4caf50; color: #fff; padding: 3px 8px; text-align: center; }}
  td {{ padding: 2px 6px; text-align: center; vertical-align: middle; border-bottom: 1px solid #e0e0e0; }}
  tr.game-even td {{ background-color: #f9f9f9; }}
  tr.game-odd td {{ background-color: #fff; }}
  img {{ width: 20px; height: 20px; }}
</style></head>
<body>
<h2 style="text-align:center">FBP Week {week} Pick Sheet</h2>
<table><thead><tr><th>Pick</th><th>Away</th><th>Home</th><th>Pick</th></tr></thead>
<tbody>{rows_html}</tbody></table>
</body></html>"""

    year = os.environ.get("Year")
    filename = f"picksheet_week_{week}_{year}.pdf"
    payload = json.dumps({"html": html, "filename": filename, "base_url": domain})
    powertools_event = {
        "version": "2.0",
        "routeKey": "POST /htmlToPdf",
        "rawPath": "/htmlToPdf",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "body": payload,
        "requestContext": {
            "routeKey": "POST /htmlToPdf",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "POST",
                "path": "/htmlToPdf",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }
    response = boto3.client("lambda").invoke(
        FunctionName=HTML_TO_PDF_FUNCTION,
        InvocationType="RequestResponse",
        Payload=json.dumps(powertools_event),
    )
    result = json.loads(response["Payload"].read())
    logging.info(f"HTMLtoPDF result: {result}")
    return result

@app.get("/openPool")
def do_openPool():
    try:
        week = getCurrentWeek()
        weekStr=str(week)
        open_pool_status_check()
        BC.add_block(data = "open_pool_status_check completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        ##
        # This where you need to call SettleFinalScores before proceeding with the rest of the open pool logic.
        # Then you have all spreads and final scores ready for import.
        ##
        invoke_settle_final_scores()
        BC.add_block(data = "invoke_settle_final_scores completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        invoke_import_spreads_and_final_scores()
        BC.add_block(data = "invoke_import_spreads_and_final_scores completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        invoke_calc_weekly_results()
        BC.add_block(data = "invoke_calc_weekly_results completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        invoke_update_weekly_results()
        BC.add_block(data = "invoke_update_weekly_results completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        invoke_update_total_correct_and_incorrect_picks()
        BC.add_block(data = "invoke_update_total_correct_and_incorrect_picks completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        invoke_advanced_messaging_service("weeklywinner")
        BC.add_block(data = "invoke_advanced_messaging_service completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        set_pool_open()
        ##
        BC.add_block(data = "set_pool_open completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        ##
        # If I generate spreads here, I don't need to worry about the current week being set to last week.
        ##
        generate_spreads_for_new_week()
        BC.add_block(data = "generate_spreads_for_new_week completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        import_spreads_and_final_scores_for_new_week()
        BC.add_block(data = "import_spreads_and_final_scores_for_new_week completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
        week=getCurrentWeek()
        try:
            if not week:
                raise ValueError("Week is not defined")
            pdfWeek = int(week)
            pdf_result = generate_picksheet_pdf(pdfWeek)
            logging.info(f"Picksheet PDF generated: {pdf_result}")
            pdfWeekStr=str(pdfWeek)
            BC.add_block(data = "generate_picksheet_pdf completed", week=pdfWeekStr, email="fbpadmin@my-fbp.com", event="openPool")
        except Exception as e:
            logging.exception(f"Error generating picksheet PDF: {e}")  # Non-fatal
            pdfWeek=str(pdfWeek)
            BC.add_block(data = f"Error generating picksheet PDF: {e}", week=pdfWeekStr, email="fbpadmin@my-fbp.com", event="openPool")
        invoke_advanced_messaging_service("picksheet")
        BC.add_block(data = "invoke_advanced_messaging_service for picksheet completed", week=weekStr, email="fbpadmin@my-fbp.com", event="openPool")
    except RuntimeError as e:
        logging.error(f"openPool halted: {e}")
        BC.add_block(
            data=f"openPool halted: {e}",
            week=str(getCurrentWeek() or "0"),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
        return {"statusCode": 500, "body": json.dumps({"status": "error", "message": str(e)})}

def open_pool_status_check():
    # Make user that the pool is closed.
    # If not, bail and log an error.
    FBPConfigTableName = os.environ.get("FBPConfigTableName", "FBP-Config")
    configTable = boto3.resource("dynamodb").Table(FBPConfigTableName)
    current_week = getCurrentWeek()
    try:
        response = configTable.get_item(Key={"Week": current_week})
        if "Item" in response:
            pool_open = response["Item"].get("poolOpen", True)
            if pool_open:
                logging.error(
                    f"Pool is still open for week {current_week}. Cannot proceed with opening the pool for the new week."
                )
                BC.add_block(
                    data=f"Pool is still open for week {current_week}. Cannot proceed with opening the pool for the new week.",
                    week=str(current_week),
                    email="fbpadmin@my-fbp.com",
                    event="openPool",
                )
                raise RuntimeError(f"Pool is still open for week {current_week}. Cannot proceed with opening the pool for the new week.")
            else:
                logging.info(
                    f"Pool is closed for week {current_week}. Proceeding with opening the pool for the new week."
                )
                BC.add_block(
                    data=f"Pool is closed for week {current_week}. Proceeding with opening the pool for the new week.",
                    week=str(current_week),
                    email="fbpadmin@my-fbp.com",
                    event="openPool",
                )
        else:
            logging.error(f"Configuration for current week {current_week} not found.")
            BC.add_block(
                data=f"Configuration for current week {current_week} not found.",
                week=str(current_week),
                email="fbpadmin@my-fbp.com",
                event="openPool",
            )
            raise RuntimeError(f"Configuration for current week {current_week} not found.")

    except ClientError as e:
        logging.exception(f"Error checking pool status for week {current_week}: {e}")
        BC.add_block(
            data=f"Error checking pool status for week {current_week}: {e}",
            week=str(current_week),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
        raise RuntimeError(f"Error checking pool status for week {current_week}: {e}")

##
# Green light.  Let's do this thing.  : -)
##

##
# Invokes the SettleFinalScores Lambda function to settle final scores for the current week.
# This function creates the csv file in s3 that is needed to calculate the weekly results.
##
def invoke_settle_final_scores():
    week = getCurrentWeek()
    powertools_event = {
        "version": "2.0",
        "routeKey": "GET /settleFinalScores",
        "rawPath": "/settleFinalScores",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "requestContext": {
            "routeKey": "GET /settleFinalScores",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "GET",
                "path": "/settleFinalScores",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }

    settleFinalScoresFunction = os.environ.get(
        "SettleFinalScores", "SettleFinalScores"
    )
    response = lambda_client.invoke(
        FunctionName=settleFinalScoresFunction,
        InvocationType="RequestResponse",
        Payload=json.dumps(powertools_event),
    )
    body = json.loads(response.get("Payload").read())
    logging.info(
        "SettleFinalScores response: message=%s, recordsProcessed=%s, Week=%s",
        body.get("message"),
        body.get("recordsProcessed"),
        body.get("Week"),
    )
    if response.get("StatusCode") == 200:
        logging.info(
            f"SettleFinalScores succeeded for the current week: {week}."
        )
        BC.add_block(
            data=f"SettleFinalScores succeeded for the current week: {week}.",
            week=str(week),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
    else:
        logging.error(
            f"SettleFinalScores failed with status code: {response.get('StatusCode')}"
        )
        BC.add_block(
            data=f"SettleFinalScores failed with status code: {response.get('StatusCode')}.",
            week=str(getCurrentWeek() or "0"),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
        raise RuntimeError(f"SettleFinalScores failed with status code: {response.get('StatusCode')}")
    ##
    # You need to import the results for the week that just ended before you can calculate the weekly results, so call the ImportResults Lambda first.
    # This will import the spreads and final scores for the week that just ended, which are needed to calculate the weekly results.
    ##
    ##
    # Call the ImportSpreadsAndFinalScores Lambda to import the spreads and final scores for the new week.
    # This will allow the spreads and final scores to be in place by the time the users
    # start making their picks for the new week.
    ##
def invoke_import_spreads_and_final_scores():
    week = getCurrentWeek()
    powertools_event = {
        "version": "2.0",
        "routeKey": "GET /importSpreadsAndFinalScores",
        "rawPath": "/importSpreadsAndFinalScores",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "body": "",
        "requestContext": {
            "routeKey": "GET /importSpreadsAndFinalScores",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "GET",
                "path": "/importSpreadsAndFinalScores",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }

    importSpreadsAndFinalScoresFunction = os.environ.get(
        "ImportSpreadsAndFinalScores", "ImportSpreadsAndFinalScores"
    )
    response = lambda_client.invoke(
        FunctionName=importSpreadsAndFinalScoresFunction,
        InvocationType="RequestResponse",
        Payload=json.dumps(powertools_event),
    )
    result = json.loads(response["Payload"].read())
    body = json.loads(result["body"]) if isinstance(result.get("body"), str) else result.get("body", {})
    logging.info(f"ImportSpreadsAndFinalScores Response: {result}")
    logging.info(
        "ImportSpreadsAndFinalScores body: message=%s, recordsProcessed=%s, Week=%s",
        body.get("message"),
        body.get("recordsProcessed"),
        body.get("Week"),
    )
    if response.get("StatusCode") == 200 and result.get("statusCode") in (200, 202):
        logging.info(
            f"ImportSpreadsAndFinalScores succeeded, pool is now open for the new week: {week}."
        )
        recordsProcessed = body.get("recordsProcessed")
        BC.add_block(
            data=f"ImportSpreadsAndFinalScores succeeded: {recordsProcessed} records processed, pool is now open for the new week: {week}.",
            week=str(week),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
    else:
        logging.error(
            f"ImportSpreadsAndFinalScores failed with status code: {result.get('statusCode', response.get('StatusCode'))}"
        )
        BC.add_block(
            data=f"ImportSpreadsAndFinalScores failed with status code: {result.get('statusCode', response.get('StatusCode'))}.",
            week=str(week),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
        raise RuntimeError(f"ImportSpreadsAndFinalScores failed with status code: {result.get('statusCode', response.get('StatusCode'))}")
def invoke_calc_weekly_results():
    powertools_event = {
        "version": "2.0",
        "routeKey": "GET /calcWeeklyResults",
        "rawPath": "/calcWeeklyResults",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "body": json.dumps(
            {
                "data": app.current_event.raw_event.get("data", {}),
                "parent_request_id": app.lambda_context.aws_request_id,
                "timestamp": app.current_event.raw_event.get("timestamp"),
            }
        ),
        "requestContext": {
            "routeKey": "GET /calcWeeklyResults",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "GET",
                "path": "/calcWeeklyResults",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }

    calcWeeklyResultsFunction = os.environ.get("CalcWeeklyResults", "CalcWeeklyResults")

    try:
        response = lambda_client.invoke(
            FunctionName=calcWeeklyResultsFunction,
            InvocationType="RequestResponse",
            Payload=json.dumps(powertools_event),
        )
        logging.info(f"Calc Weekly Results Response: {response}")
        result = json.loads(response["Payload"].read())
        logging.info(f"Calc Weekly Results Result: {result}")
        if result.get("statusCode") == 200:
            body = result.get("body")
            logging.info(f"Calc Weekly Results Body: {body}")
            if isinstance(body, str):
                body = json.loads(body)
            if result.get("statusCode") == 200:
                logging.info(f"Calc Weekly Results Body: {body}")
                logging.info("Calc Weekly Results succeeded, proceeding to next steps.")
        else:
            logging.error(
                f"Calc Weekly Results failed with status code: {result.get('statusCode')}"
            )
            raise RuntimeError(f"Calc Weekly Results failed with status code: {result.get('statusCode')}")
    except (ClientError, Exception) as e:
        raise RuntimeError(f"Error invoking Calc Weekly Results Lambda: {e}")


    # Next, UpdateWeeklyResults -- this one will update the user's wins/losses and determine the
    # weekly winner.
def invoke_update_weekly_results():
    powertools_event = {
        "version": "2.0",
        "routeKey": "GET /updateWeeklyResults",
        "rawPath": "/updateWeeklyResults",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "body": json.dumps(
            {
                "data": app.current_event.raw_event.get("data", {}),
                "parent_request_id": app.lambda_context.aws_request_id,
                "timestamp": app.current_event.raw_event.get("timestamp"),
            }
        ),
        "requestContext": {
            "routeKey": "GET /updateWeeklyResults",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "GET",
                "path": "/updateWeeklyResults",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }

    updateWeeklyResultsFunction = os.environ.get(
        "UpdateWeeklyResults", "UpdateWeeklyResults"
    )
    logging.info(
        f"Invoking UpdateWeeklyResults Lambda function: {updateWeeklyResultsFunction}"
    )
    BC.add_block(
        data=f"Invoking UpdateWeeklyResults Lambda function: {updateWeeklyResultsFunction}",
        week=str(getCurrentWeek() or "0"),
        email="fbpadmin@my-fbp.com",
        event="openPool",
    )

    try:
        response = lambda_client.invoke(
            FunctionName=updateWeeklyResultsFunction,
            InvocationType="RequestResponse",
            Payload=json.dumps(powertools_event),
        )
        logging.info(f"UpdateWeeklyResults Response: {response}")
        result = json.loads(response["Payload"].read())
        logging.info(f"UpdateWeeklyResults Result: {result}")
        if result.get("statusCode") == 200:
            body = result.get("body")
            logging.info(f"UpdateWeeklyResults Body: {body}")
            if isinstance(body, str):
                body = json.loads(body)
                logging.info(f"UpdateWeeklyResults Body: {body}")
                logging.info("UpdateWeeklyResults succeeded, proceeding to next steps.")
                # Here you would add the logic to invoke the next Lambda functions for emailing users, updating pool status, etc.
        else:
            logging.error(
                f"UpdateWeeklyResults failed with status code: {result.get('statusCode')}"
            )
            BC.add_block(
                data=f"UpdateWeeklyResults failed with status code: {result.get('statusCode')}",
                week=str(getCurrentWeek() or "0"),
                email="fbpadmin@my-fbp.com",
                event="openPool",
            )
            raise RuntimeError(f"UpdateWeeklyResults failed with status code: {result.get('statusCode')}")
    except (ClientError, Exception) as e:
        raise RuntimeError(f"Error invoking UpdateWeeklyResults Lambda: {e}")


##
# this calls a method from UpdateWeeklyResults
##
@app.get("/OPupdateTotalCorrectAndIncorrectPicks")
def invoke_update_total_correct_and_incorrect_picks():
    powertools_event = {
        "version": "2.0",
        "routeKey": "GET /updateTotalCorrectAndIncorrectPicks",
        "rawPath": "/updateTotalCorrectAndIncorrectPicks",
        "rawQueryString": "",
        "headers": {
            "content-type": "application/json"
        },
        "requestContext": {
            "routeKey": "GET /updateTotalCorrectAndIncorrectPicks",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "GET",
                "path": "/updateTotalCorrectAndIncorrectPicks",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local"
            }
        },
        "isBase64Encoded": False
    }

    updateTotalCorrectAndIncorrectPicksFunction = os.environ.get("UpdateWeeklyResults", "UpdateWeeklyResults")
    logging.info(
        f"Invoking UpdateWeeklyResults Lambda function: {updateTotalCorrectAndIncorrectPicksFunction}"
    )
    BC.add_block(
        data=f"Invoking UpdateWeeklyResults Lambda function: {updateTotalCorrectAndIncorrectPicksFunction}",
        week=str(getCurrentWeek() or "0"),
        email="fbpadmin@my-fbp.com",
        event="openPool",
    )

    try:
        response = lambda_client.invoke(
            FunctionName=updateTotalCorrectAndIncorrectPicksFunction,
            InvocationType="RequestResponse",
            Payload=json.dumps(powertools_event),
        )
        logging.info(f"UpdateWeeklyResults Response: {response}")
        result = json.loads(response["Payload"].read())
        logging.info(f"UpdateWeeklyResults Result: {result}")
        if result.get("statusCode") == 200:
            body = result.get("body")
            logging.info(f"UpdateWeeklyResults Body: {body}")
            if isinstance(body, str):
                body = json.loads(body)
                logging.info(f"UpdateWeeklyResults Body: {body}")
                logging.info("UpdateWeeklyResults succeeded, proceeding to next steps.")
                # Here you would add the logic to invoke the next Lambda functions for emailing users, updating pool status, etc.
        else:
            logging.error(
                f"UpdateWeeklyResults failed with status code: {result.get('statusCode')}"
            )
            BC.add_block(
                data=f"UpdateWeeklyResults failed with status code: {result.get('statusCode')}",
                week=str(getCurrentWeek() or "0"),
                email="fbpadmin@my-fbp.com",
                event="openPool",
            )
            raise RuntimeError(f"UpdateWeeklyResults failed with status code: {result.get('statusCode')}")
    except (ClientError, Exception) as e:
        raise RuntimeError(f"Error invoking UpdateWeeklyResults Lambda: {e}")

    
    
    
    
    ##
    # msgType indicates the type of message to send, e.g., "picksheet" or "weeklywinner".
    ##
def invoke_advanced_messaging_service(msgType):
    def create_message_event(messaging_data):

            return {
                "invoking_service": "OpenPool",
                "version": "2.0",
                "routeKey": "POST /advanced-messaging",
                "rawPath": "/advanced-messaging",
                "rawQueryString": "",
                "headers": {"content-type": "application/json"},
                "body": json.dumps(messaging_data),
                "requestContext": {
                    "http": {
                        "method": "POST",
                        "path": "/advanced-messaging",
                        "protocol": "HTTP/1.1",
                        "sourceIp": "127.0.0.1",
                        "userAgent": "sam-local",
                    },
                    "routeKey": "POST /advanced-messaging",
                    "stage": "$default",
                },
                "isBase64Encoded": False,
            }

    sendMessageFunction = os.environ.get(
            "AdvancedMessagingService", "AdvancedMessagingService"
        )
    message_data = {}
    if msgType not in ["picksheet", "weeklywinner"]:
        raise ValueError(f"Invalid message type: {msgType}")
    # sendMessageEvent = create_message_event(message_data)
    # logger.info(f"Sending message with event: {sendMessageEvent}")
    # response = lambda_client.invoke(
    #         FunctionName=sendMessageFunction,
    #         InvocationType="RequestResponse",
    #         Payload=json.dumps(sendMessageEvent),
    #     )
    # result = json.loads(response["Payload"].read())
    # if not result.get("success"):
    #     raise RuntimeError(f"SendMessage (email/picksheet) failed: {result.get('error')}")

    # logging.info(f"SendMessage Response: {response}")
    # BC.add_block(
    #     data=f"SendMessage Response: {response}",
    #     week=str(getCurrentWeek() or "0"),
    #     email="fbpadmin@my-fbp.com",
    #     event="openPool",
    # )
    if msgType == "weeklywinner":
        message_data = {"channel": "email", "message_type": "weeklywinner"}
    if msgType == "picksheet":
        message_data = {"channel": "email", "message_type": "picksheet"}
    sendMessageEvent = create_message_event(message_data)
    response = lambda_client.invoke(
            FunctionName=sendMessageFunction,
            InvocationType="RequestResponse",
            Payload=json.dumps(sendMessageEvent),
        )
    result = json.loads(response["Payload"].read())
    if not result.get("success"):
        raise RuntimeError(f"SendMessage (email/weeklywinner) failed: {result.get('error')}")

    logging.info(f"SendMessage Response: {response}")
    BC.add_block(
        data=f"SendMessage Response: {response}",
        week=str(getCurrentWeek() or "0"),
        email="fbpadmin@my-fbp.com",
        event="openPool",
    )
def set_pool_open():
    setPoolOpenFunction = os.environ.get("SetPoolStatusOpen", "SetPoolStatusOpen")
    powertools_event = {
        "version": "2.0",
        "routeKey": "POST /setPoolStatusOpen",
        "rawPath": "/setPoolStatusOpen",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "body": '{"poolOpen": true, "create_next_week": true}',
        "requestContext": {
            "routeKey": "POST /setPoolStatusOpen",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "POST",
                "path": "/setPoolStatusOpen",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }
    response = lambda_client.invoke(
        FunctionName=setPoolOpenFunction,
        InvocationType="RequestResponse",
        Payload=json.dumps(powertools_event),
    )
    if response.get("StatusCode") == 200:
        logging.info(
            f"SetPoolStatusOpen succeeded, pool is now open for the new week: {response.get('Week')}."
        )
        BC.add_block(
            data=f"SetPoolStatusOpen succeeded, pool is now open for the new week: {response.get('Week')}.",
            week=str(response.get("Week") or getCurrentWeek() or "0"),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
    else:
        logging.error(
            f"SetPoolStatusOpen failed with status code: {response.get('StatusCode')}"
        )
        raise RuntimeError(f"SetPoolStatusOpen failed with status code: {response.get('StatusCode')}")
        ##
def generate_spreads_for_new_week():
    powertools_event = {
        "version": "2.0",
        "routeKey": "POST /generateSpreads",
        "rawPath": "/generateSpreads",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "body": "",
        "requestContext": {
            "routeKey": "POST /generateSpreads",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "POST",
                "path": "/generateSpreads",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }
    generateSpreadsFunction = os.environ.get("GenerateSpreads", "GenerateSpreads")
    response = lambda_client.invoke(
        FunctionName=generateSpreadsFunction,
        InvocationType="RequestResponse",
        Payload=json.dumps(powertools_event),
    )
    if response.get("StatusCode") == 200:
        logging.info("GenerateSpreads succeeded for the new week.")
        BC.add_block(
            data="GenerateSpreads succeeded for the new week.",
            week=str(getCurrentWeek() or "0"),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
    else:
        logging.error(
            f"GenerateSpreads failed with status code: {response.get('StatusCode')}"
        )
        raise RuntimeError(f"GenerateSpreads failed with status code: {response.get('StatusCode')}")
    ##
    # Call the ImportSpreadsAndFinalScores Lambda to import the spreads for the new week.
    # This will allow the spreads to be in place by the time the users
    # start making their picks for the new week.
    ##
def import_spreads_and_final_scores_for_new_week():
    powertools_event = {
        "version": "2.0",
        "routeKey": "GET /importSpreadsAndFinalScores",
        "rawPath": "/importSpreadsAndFinalScores",
        "rawQueryString": "",
        "headers": {"content-type": "application/json"},
        "body": "",
        "requestContext": {
            "routeKey": "GET /importSpreadsAndFinalScores",
            "stage": "$default",
            "requestId": "local-request-id",
            "apiId": "local",
            "http": {
                "method": "GET",
                "path": "/importSpreadsAndFinalScores",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "sam-local",
            },
        },
        "isBase64Encoded": False,
    }

    ##
    # Now, import the Spreads for the new week.
    # This will allow the spreads to be in place by the time the users start making their picks for the new week.
    ##
    importSpreadsAndFinalScoresFunction = os.environ.get(
        "ImportSpreadsAndFinalScores", "ImportSpreadsAndFinalScores"
    )
    response = lambda_client.invoke(
        FunctionName=importSpreadsAndFinalScoresFunction,
        InvocationType="RequestResponse",
        Payload=json.dumps(powertools_event),
    )
    result = json.loads(response["Payload"].read())
    body = json.loads(result["body"]) if isinstance(result.get("body"), str) else result.get("body", {})
    logging.info(f"ImportSpreadsAndFinalScores (new week) Response: {result}")
    if response.get("StatusCode") == 200 and result.get("statusCode") in (200, 202):
        result_week = body.get("Week")
        logging.info(
            f"ImportSpreadsAndFinalScores succeeded, pool is now open for the new week: {result_week}."
        )
        BC.add_block(
            data=f"ImportSpreadsAndFinalScores succeeded, pool is now open for the new week: {result_week}.",
            week=str(result_week or getCurrentWeek() or "0"),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
    else:
        logging.error(
            f"ImportSpreadsAndFinalScores failed with status code: {result.get('statusCode', response.get('StatusCode'))}"
        )
        BC.add_block(
            data=f"ImportSpreadsAndFinalScores failed with status code: {result.get('statusCode', response.get('StatusCode'))}.",
            week=str(getCurrentWeek() or "0"),
            email="fbpadmin@my-fbp.com",
            event="openPool",
        )
        raise RuntimeError(f"ImportSpreadsAndFinalScores (new week) failed with status code: {result.get('statusCode', response.get('StatusCode'))}")

@app.post("/generatePicksheetPdf")
def generatePicksheetPdf():
    body = app.current_event.json_body or {}
    week = body.get("Week") or getCurrentWeek()
    if week is None:
        raise ValueError("Week is required")
    week = int(week)
    result = generate_picksheet_pdf(week)
    return {"statusCode": 200, "body": json.dumps({"result": result})}

def lambda_handler(event, context):
        return app.resolve(event, context)
    