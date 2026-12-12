#!/bin/bash

# 1. Get your API URL from the SAM output (prints "https://xxxx.execute-api.us-east-1.amazonaws.com")
#aws cloudformation describe-stacks --stack-name fbp \
#  --query "Stacks[0].Outputs[?OutputKey=='ChatBoardFunctionName'][0].OutputValue" --output text

# (or check sam deploy's output — look for the HttpApi Url / endpoint)

# 2. Grab an access token — easiest from a logged-in browser session.
#    Or decode-and-eyeball the token from localStorage if you want to see claims.


# Token:
#oidc.user:https://cognito-idp.us-east-1.amazonaws.com/us-east-1_KSCUrIP04:5oqpn67fegod7ibdthr3el78jr	
#{"id_token":"eyJraWQiOiJJb01YQWpFU0VmbHgrN0dmaHYxdlVXVitWTmNFQmg3Y2pJRnZQVWlPTXhjPSIsImFsZyI6IlJTMjU2In0.eyJhdF9oYXNoIjoicVpfVmVaVjFwZFZmRnVsdWMxR3laZyIsInN1YiI6Ijg0MDgwNGE4LWYwMjEtNzA1MC0yZWJhLWI0NGVjMTkwY2JmNiIsImNvZ25pdG86Z3JvdXBzIjpbIkZCUC1BZG1pbiJdLCJlbWFpbF92ZXJpZmllZCI6dHJ1ZSwiYW1yIjpbInB3ZCJdLCJpc3MiOiJodHRwczovL2NvZ25pdG8taWRwLnVzLWVhc3QtMS5hbWF6b25hd3MuY29tL3VzLWVhc3QtMV9LU0NVcklQMDQiLCJjb2duaXRvOnVzZXJuYW1lIjoiODQwODA0YTgtZjAyMS03MDUwLTJlYmEtYjQ0ZWMxOTBjYmY2Iiwib3JpZ2luX2p0aSI6ImY1NzczOTZlLTc5YTUtNDY4OS05YzQwLWRiZWE2YzQ1NWY0ZSIsImF1ZCI6IjVvcXBuNjdmZWdvZDdpYmR0aHIzZWw3OGpyIiwiYWNyIjoidXJuOmNvZ25pdG86bG9hOjEiLCJldmVudF9pZCI6ImE1NDU3ZjE3LTgxYzItNDdmMy1hMTA5LTYyMWUyYzk1NTI0YSIsInRva2VuX3VzZSI6ImlkIiwiYXV0aF90aW1lIjoxNzk2OTExMjQ2LCJleHAiOjE3OTY5MTQ4NDYsImlhdCI6MTc5NjkxMTI0NiwianRpIjoiNmJhNTllZmQtYzA1OS00M2Y0LThjOWEtMGQ4NDMwYTU5M2U1IiwiZW1haWwiOiJjaHVja3NjaHdpbmdAcHJvdG9uLm1lIn0.JNkxj1jIMhRxffskeTBbrLcI1xtd-btL9_FoeDsWtA36Px_fXQCK4PUnX2FIQlUPchcBVKiblTvAkVu6XtVCY63oGxgsDVmtw0R3OhrjuNQqjvzmKeijGToVf3aFy2aZ5BuMWPwxrQZ0eBDmegxVc5bmXvQVkh7PeQ38eQe0Vr1vf9Srro7OLeOzll0eBimPHu6W1r7l_I07zvxA5MWlDpmISKRMvosUfDC6oHZtDQ5joU_mWjCN5AlzZY4R16NvCGNDWBzJUd5S08QSsO5sSDKkTe-uNVJ8gjuftOsPsGFk8LS4KQiMp1ZHn7svVs2G7MsmaWRziqHFJPbcVZmosw","session_state":null,"access_token":"eyJraWQiOiJGN3JoQklLUjFTaHJTNmhVSzVaZ0JicW0rSXJjaTR4UFJEdkFGZ3lCejAwPSIsImFsZyI6IlJTMjU2In0.eyJzdWIiOiI4NDA4MDRhOC1mMDIxLTcwNTAtMmViYS1iNDRlYzE5MGNiZjYiLCJjb2duaXRvOmdyb3VwcyI6WyJGQlAtQWRtaW4iXSwiYW1yIjpbInB3ZCJdLCJpc3MiOiJodHRwczovL2NvZ25pdG8taWRwLnVzLWVhc3QtMS5hbWF6b25hd3MuY29tL3VzLWVhc3QtMV9LU0NVcklQMDQiLCJ2ZXJzaW9uIjoyLCJjbGllbnRfaWQiOiI1b3FwbjY3ZmVnb2Q3aWJkdGhyM2VsNzhqciIsIm9yaWdpbl9qdGkiOiJmNTc3Mzk2ZS03OWE1LTQ2ODktOWM0MC1kYmVhNmM0NTVmNGUiLCJhY3IiOiJ1cm46Y29nbml0bzpsb2E6MSIsImV2ZW50X2lkIjoiYTU0NTdmMTctODFjMi00N2YzLWExMDktNjIxZTJjOTU1MjRhIiwidG9rZW5fdXNlIjoiYWNjZXNzIiwic2NvcGUiOiJwaG9uZSBvcGVuaWQgZW1haWwiLCJhdXRoX3RpbWUiOjE3OTY5MTEyNDYsImV4cCI6MTc5NjkxNDg0NiwiaWF0IjoxNzk2OTExMjQ2LCJqdGkiOiIxYTk4Y2U3My1jNGVjLTQ5ZGYtYmUwOC02NzExMWY0NmNiM2QiLCJ1c2VybmFtZSI6Ijg0MDgwNGE4LWYwMjEtNzA1MC0yZWJhLWI0NGVjMTkwY2JmNiJ9.wE_KRCA1XFYZ2QmL3iYQvW9BAvcaVMUpnO9UNxWtjW1APovA1RQEsD1nf6G1XERbvhV8EvpVN9DBOnk_JxtBIwHeko02LWMBWdphsGtm7DrIh2mayUbn9Yd7J8_WBLbx6YFHIHReqw4GOgBTT39Wir4EjDykYueWeEoOrqWjJl2XfWTuwPzCl4xJTBzB3WWi9R2IX7gHRHnd1Tn_xEDMLeOkKUsXVq6cQQxbyZxJuAgednGvrdce6Wh_B22npm2O0xn7KqCWpjIutesVPLnSOqF0yUCfW03kQvQyuf20t7_IqmUwGyQn0I4caP_hnhJEQLHHGLqMw2pXUd3q9TkaDA","refresh_token":"eyJjdHkiOiJKV1QiLCJlbmMiOiJBMjU2R0NNIiwiYWxnIjoiUlNBLU9BRVAifQ.B5HH1pcrBMnCmOvspTHB18n9cHFLbm2rHa4kvbbcm8SmpmRdCHB_YJCuazkCG1Luizy-rO1cAGkis5OcD3SQlEOL0yMfTJUxs5uuz1xXl5E3ILUvbJ-CHOriT7BKN5ADsfKryYqz2eXI5WH1lgMY5CCB-NTNmMSQMwQIcyshE_qcvP00SVzoZZd45LMQG5y3eERYaUrd_vDqOhBjlUPiXT5ymkxD0U_pK0b1-q8dsCz0Dt8fmImJkDBfi2wuFNH5RgGbxzM7f2AJZTRGkJZ4Ao58Dh6yYzN5tqLhENktXYWdQQmCTnkbcQi36vY1JHhDT_JNK5ILf-n0BO2DlKukrw.2qACBG-svPcVHjle.sxXeiDUk49B9gfskKOh66iSim0zOXKlcif-PloX2NoSyIgLzCq3HNN5V2N07OG7dWXt4qi_AjFNXUbdWi7zAC_P_zy-hgVV0vvhVn5Q693xpDTcEgg5t5dxlq8xlxhPG3Y_WMhbCHBcjG4xFWJAo8aIAGGoqwU43CALNkEzX0C2SarGkRabM8gj6MQCowtM6718w-vO0qs0a5I3zNwJBwZpBW6N6Lm4dbR1-4NctbQrhq2lGJ9ywy_iiEhPAIsm3PQZk341WPBk_E6g5hTyxIrSbVqPHW2-8u7mARq3iRm9bZ0xme9GpcEBiR-1XoRrhcujC6YJwicdgjVxswvMaTcBhx62DWBKEDddjOJh4txg__S0H1P20sJAbUK-P8lJNEfer1fZD9Ehhob6uvEQOgvEZvavk99Ha_FWnU4Y4KNxHSoVgLOOwtHJo_gpKGJxgzPYBSUWSozjQniryKdTYZJ_jinJyBXjR2dGnsKoyU_WnY7zSL3238xHfC-dTX1rlJdCol2PlZmvAeu3--6K8O1we2Bm5I8qv8rUO30EmnYZmdYqMT9V5wjvYCyu7FIa6aINA7nNC60RqdXziw0hfIR0ha_H4HTu4i_qDlVgH51CnRItPsr23WJQ1wI0m53ROze6dPIsNDnHTMm5kd6CD3R_TWQnlh1JoczjWf1IAam9O5IjqMrRFF1WB2oClmThjzMK-yGOcpwCCntDdHNaJr7PqxqOk1DawhVJJQ8arqxTIT9AkA1UCKPKo0-2VyxioAsAjZwJZOykIsHwcN2ZURouf0wBTwYJGYGLtS9MVhYYpE21BCQS9cN9935v6lDbJ41sV28evKx8ZkAD_IfHJ9tbvn3nwXkfOtSHmTTbQtrQY4yFf72XBqaGIyBxAj0lTSl9SRIYIvsL76-bYNN7vFJFPg_AH30dm47MfAiNXsTgULvNcNfWgTb5Lrod7cDo96UJ5_sDQuzLik99hcj_UUAo32jQXgsJ8d9SSrz-iqxtzbhvkvlA26rCIzzBVAFMcYqWQWBRnplt6xPjx3i5L1KEm4V3MnTkcLxY9kDj9qXPrJ0U2npNefwQ99INvw34E0rYByyxnb6D4LowYVIBNx6sWhZjDs-yvAhzpAuj3P6G2tOMQ6aqwVI0SGFZGyUpfpbMy9LBR534anF1px9iLz5D1FRWJhB1MNWtyrPwDzBGGdfVVwSLeHWMOQb8AUDaRLvc_M9y6pYYOWHhmHqKPhtgyK4iOTWo8Omm1C6nfOuXYCt2k0HRAVXiuHKXYm56PUSm2n3AeHOYx8Y7_1OiMPg_MDzsrNSntPgqx3rM-fNeFhiuKNFKZ6N0cK7yrA6Wi-f6aGMr270N8EvluF24Wn3VyBJyOsV9xko_FBxCdIsEpsZpkHqCTNLjF_n-fYw.0iQuUQ7M62ukh1Ijaps3vQ","token_type":"Bearer","scope":"openid email phone","profile":{"sub":"840804a8-f021-7050-2eba-b44ec190cbf6","cognito:groups":["FBP-Admin"],"email_verified":true,"iss":"https://cognito-idp.us-east-1.amazonaws.com/us-east-1_KSCUrIP04","cognito:username":"840804a8-f021-7050-2eba-b44ec190cbf6","origin_jti":"f577396e-79a5-4689-9c40-dbea6c455f4e","aud":"5oqpn67fegod7ibdthr3el78jr","event_id":"a5457f17-81c2-47f3-a109-621e2c95524a","token_use":"id","exp":1796914846,"iat":1796911246,"email":"chuckschwing@proton.me"},"expires_at":1796914846}
# 3. Test the topics list (expects {"topics": []} on the fresh table)
curl -s https://w4l7e5cym9.execute-api.us-east-1.amazonaws.com/topics \
  -H "Authorization: Bearer eyJraWQ..." 

# 4. Create a topic
curl -s -X POST https://w4l7e5cym9.execute-api.us-east-1.amazonaws.com/topics \
  -H "Authorization: Bearer eyJraWQ..." \
  -H "Content-Type: application/json" \
  -d '{"title":"Test thread","text":"first post"}'

# 5. List again — your new topic should now appear
curl -s https://w4l7e5cym9.execute-api.us-east-1.amazonaws.com/topics \
  -H "Authorization: Bearer eyJraWQ..."

# 6. Post a reply to the topic id returned in step 4
curl -s -X POST https://w4l7e5cym9.execute-api.us-east-1.amazonaws.com/topics/<topic-id>/messages \
  -H "Authorization: Bearer eyJraWQ..." \
  -H "Content-Type: application/json" \
  -d '{"text":"hello from curl"}'

# 7. Read the thread back
curl -s https://w4l7e5cym9.execute-api.us-east-1.amazonaws.com/topics/<topic-id>/messages?after=0 \
  -H "Authorization: Bearer eyJraWQ..."
