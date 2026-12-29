# CodeFix AI test plan

Run each test manually in the browser and record the actual outcome. Do not mark untested cases as passed.

| ID | Test | Expected result |
|---|---|---|
| TC01 | Register with valid details | Account created; user is redirected to login |
| TC02 | Register with password shorter than 6 characters | Validation warning |
| TC03 | Register using an existing email | Duplicate account is rejected |
| TC04 | Login with incorrect credentials | Error message; remains logged out |
| TC05 | Login with correct credentials | Personal dashboard appears |
| TC06 | Open protected page while logged out | Redirected to login |
| TC07 | Submit valid Python | Result saved and displayed |
| TC08 | Submit code missing a colon | Syntax error result displayed |
| TC09 | Submit code with indentation problem | Indentation error result displayed |
| TC10 | Upload a `.py` file | File is analysed and saved |
| TC11 | Upload another file type | File rejected |
| TC12 | Open history and search/filter | Matching submissions displayed |
| TC13 | Delete a submission | Only the current user's selected item is removed |
| TC14 | Open Learning Center | Topic cards appear and links work |
| TC15 | Submit repeated error category | Dashboard recurring count increases |
| TC16 | Run `python evaluate_model.py` | ML evaluation metrics printed |

## Real-learner usability evaluation
Ask a few beginner Python learners to register, submit code, read the result, open history and explain whether the hint is useful. Record participant count, actual feedback and limitations. Do not invent results.

## Screenshots
Capture login, register, dashboard, code submission, analysis result, history, Learning Center and ML evaluation terminal output.
