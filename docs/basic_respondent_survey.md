# Basic respondent survey

The default voice survey introduces the AI assistant, explains that it is a
survey and asks for the respondent's preferred language. It then asks

1. What's your name?
2. What's your age?
3. What's your gender?

After the final answer, the agent thanks the respondent and ends the session.
The flow does not ask for a separate consent or read-back confirmation.
Answers are stored with the original transcript and remain unconfirmed for
review. Gender is self-described, including the option to say “prefer not to say.”

Migration `0015_basic_respondent_survey` adds the new questionnaire to surveys
using the legacy default. Existing sessions retain their original questionnaire
and history. New surveys use the new default. Custom questionnaires and
follow-up sessions retain their configured behavior.
