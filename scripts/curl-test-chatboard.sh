#!/bin/bash

# 1. Get your API URL from the SAM output (prints "https://xxxx.execute-api.us-east-1.amazonaws.com")
aws cloudformation describe-stacks --stack-name <your-stack> \
  --query "Stacks[0].Outputs[?OutputKey=='...'][0].OutputValue" --output text
# (or check sam deploy's output — look for the HttpApi Url / endpoint)

# 2. Grab an access token — easiest from a logged-in browser session.
#    Or decode-and-eyeball the token from localStorage if you want to see claims.

# 3. Test the topics list (expects {"topics": []} on the fresh table)
curl -s https://xxxx.execute-api.us-east-1.amazonaws.com/topics \
  -H "Authorization: Bearer eyJraWQ..." 

# 4. Create a topic
curl -s -X POST https://xxxx.execute-api.us-east-1.amazonaws.com/topics \
  -H "Authorization: Bearer eyJraWQ..." \
  -H "Content-Type: application/json" \
  -d '{"title":"Test thread","text":"first post"}'

# 5. List again — your new topic should now appear
curl -s https://xxxx.execute-api.us-east-1.amazonaws.com/topics \
  -H "Authorization: Bearer eyJraWQ..."

# 6. Post a reply to the topic id returned in step 4
curl -s -X POST https://xxxx.execute-api.us-east-1.amazonaws.com/topics/<topic-id>/messages \
  -H "Authorization: Bearer eyJraWQ..." \
  -H "Content-Type: application/json" \
  -d '{"text":"hello from curl"}'

# 7. Read the thread back
curl -s https://xxxx.execute-api.us-east-1.amazonaws.com/topics/<topic-id>/messages?after=0 \
  -H "Authorization: Bearer eyJraWQ..."
