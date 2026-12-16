#!/bin/bash

aws logs put-account-policy  \
  --policy-name LambdaRetention30 \
  --policy-type RETENTION_POLICY \
  --policy-document '{"retentionInDays": 30, "enforcementMode": "RETROACTIVE"}' \
  --selection-criteria 'LogGroupNamePrefix="/aws/lambda"'

