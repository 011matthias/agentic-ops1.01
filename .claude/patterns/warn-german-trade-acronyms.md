---
name: warn-german-trade-acronyms
enabled: true
event: stop
action: warn
message: German trade or legal abbreviation in a reply to the owner: write it in normal words (plumbing and heating companies, their national trade association), abbreviation at most once in brackets. See feedback_talking_to_owner.
source: 2027-01-02 missed-memory-recall (owner: 'what is SHK and ZVSHK? please use normal terminology')
created: 2027-01-02
pattern: '\b(SHK|ZVSHK|ZDH|GModG|Handwerkskammer-?Umfrage)\b'
---
Explain what went wrong, when, and what to do instead.
