#!/bin/bash

aws dynamodb create-table \
  --table-name fbp-chat-table \
  --key-schema AttributeName=PK,KeyType=HASH AttributeName=SK,KeyType=RANGE \
  --attribute-definitions \
      AttributeName=PK,AttributeType=S \
      AttributeName=SK,AttributeType=S \
      AttributeName=GSI0PK,AttributeType=S \
      AttributeName=lastActivityAt,AttributeType=N \
  --billing-mode PAY_PER_REQUEST \
  --global-secondary-indexes '[{"IndexName":"GSI-activity","KeySchema":[{"AttributeName":"GSI0PK","KeyType":"HASH"},{"AttributeName":"lastActivityAt","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}}]'

