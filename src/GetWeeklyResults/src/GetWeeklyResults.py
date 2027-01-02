from calendar import c
import email
import json
from decimal import Decimal
from math import pi
from operator import index
import os
import re
from typing import Any, List, Dict
import boto3
import logging
from botocore.exceptions import ClientError
from boto3.dynamodb.conditions import Attr
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.event_handler.api_gateway import CORSConfig
from FBPLib.getCurrentWeek import getCurrentWeek
from fbpblockchain.blockchain import Blockchain as BChainClass


'''
This function retrieves the weekly results for each user based on their picks and the actual game results for the week.
It queries the FBPWeeklyResults table for the current week and returns the results sorted by the
number of correct picks. It also updates the winner field for the user with the most correct picks.
This is used by the front end to display the weekly results sheet for each user.
'''

logger = logging.getLogger()
logger.info("Initializing GetWeeklyResults Lambda function")  # Log initialization message
logger.setLevel(logging.INFO)

cors_config = CORSConfig(
    allow_origin="*",  # Or specify your domain like "https://yourdomain.com"
    allow_headers=["Content-Type", "X-Amz-Date", "Authorization", "X-Api-Key", "X-Amz-Security-Token"],
    max_age=86400,  # Cache preflight for 24 hours
    allow_credentials=False
)

app=APIGatewayHttpResolver(cors=cors_config)

BC = BChainClass()
BC.add_block(
    "GetWeeklyResults Lambda initialized",
    week="0",
    email="fbpadmin@my-fbp.com",
    event="GetWeeklyResults",
)

@app.get("/getWeeklyResults")
def getWeeklyResults():
    caller = "unknown"
    event=app.current_event.raw_event
    invocationSource = event.get("invocationSource" "")
    if invocationSource == "advanced-messaging-service":
        logger.info("Called from advanced-messaging-service lambda")
        caller = "advanced-messaging-service"
    else:
        logger.info("Called from unknown source")
    
    week_value = "0"
    FBP_WEEKLY_RESULTS_TABLE = os.environ.get('FBPWeeklyResultsTableName', '2026-FBP-Weekly-Results-v2')
    logger.info(f"Using DynamoDB table: {FBP_WEEKLY_RESULTS_TABLE}")  # Log the table name being used
    BC.add_block(
        "Retrieving weekly results",
        week="0",
        email="fbpadmin@my-fbp.com",
        event="GetWeeklyResults",
    )
   
    FBP_USERS_TABLE_NAME = os.environ.get('FBPUsersTableName', 'FBP-Users')
    logger.info(f"Using FBP Users DynamoDB table: {FBP_USERS_TABLE_NAME}")
    dynamodb = boto3.resource('dynamodb')
    resultsTable = dynamodb.Table(FBP_WEEKLY_RESULTS_TABLE) 
    usersTable = dynamodb.Table(FBP_USERS_TABLE_NAME)

    def decimal_default(value):
        if isinstance(value, Decimal):
            return int(value) if value % 1 == 0 else float(value)
        raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")

    week=getCurrentWeek()
    if week is None:
        BC.add_block(
            "Could not determine current week",
            week="0",
            email="fbpadmin@my-fbp.com",
            event="GetWeeklyResults",
        )
        return {
            'statusCode': 500,
            'body': json.dumps({'message': 'Could not determine current week'}),
        }
    weekStr = str(week)
    BC.add_block(
        "Retrieving weekly results",
        week=weekStr,
        email="fbpadmin@my-fbp.com",
        event="GetWeeklyResults",
    )

    if int(week) == 1 and caller == "unknown":
        week_value = "1"
        BC.add_block(
            "Week 1: No results to show",
            week="1",
            email="fbpadmin@my-fbp.com",
            event="GetWeeklyResults",
        )
        return {
            'statusCode': 200,
            'body': json.dumps({'message': 'Results will be available after week 1'}),
        }
    ##
    if caller == "unknown":
        logger.info("Caller is unknown, proceeding with previous week's results.")
        week = int(week) - 1
    elif caller == "advanced-messaging-service":
        ## week remains the current week for advanced-messaging-service
        logger.info("Caller is advanced-messaging-service, using current week's results.")
    logger.info(f"Retrieving results for week: {week}")
    BC.add_block(
        f"Retrieving results for week: {week} for caller: {caller}",
        week=weekStr,
        email="fbpadmin@my-fbp.com",
        event="GetWeeklyResults",
    )
    try:
        # Filter the scan for the current week's results.
        response = resultsTable.scan(
            FilterExpression=Attr('week').eq(Decimal(week))
        )

        allUserPicks  = response.get('Items', [])
        if not allUserPicks:
            logger.warning(f"No picks found for week {week}")
            BC.add_block(
                f"No picks found for week {week}",
                week=str(week),
                email="fbpadmin@my-fbp.com",
                event="GetWeeklyResults",
            )
            return {
                'statusCode': 404,
                'body': json.dumps({'message': f'No picks found for week {week}'}),
            }
        # get the displaName from usersTable for each user and add it to the results.
        userPicks = []
        for user in allUserPicks:
            email = user['email']
            userResponse = usersTable.get_item(Key={'email': email})
            userItem = userResponse.get('Item')
            if userItem and userItem.get('userType') == 'user':
                user['displayName'] = userItem.get('displayName', 'Unknown User')
                user['profilePicture'] = userItem.get('profilePicture', '')
                userPicks.append(user)
            # Skip of userType is not 'user'
        sortedPicks=sortWeeklyResults(picks=userPicks)
        return {
            'statusCode': 200,
            'body': json.dumps(sortedPicks, default=decimal_default),
        }
    except ClientError as e:
        logger.error(f"DynamoDB Error: {e}")
        BC.add_block(
            f"DynamoDB Error: {e}",
            week=week_value,
            email="fbpadmin@my-fbp.com",
            event="GetWeeklyResults",
        )
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'DynamoDB Error'}),
        }
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        BC.add_block(
            f"Unexpected error: {e}",
            week=week_value,
            email="fbpadmin@my-fbp.com",
            event="GetWeeklyResults",
        )
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Unexpected error'}),
        }


def sortWeeklyResults(picks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(picks, key=lambda x: x['correctpicks'], reverse=True)

def lambda_handler(event, context):
    return app.resolve(event, context)  