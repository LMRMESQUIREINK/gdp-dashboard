"""
Labeled examples for `TfidfAssessor`, in this build's own two-scope demo
domain (`"repo:fix-bugs"`, `"repo:triage"`, matching the exact scope names
`test_eval_gate.py`/`test_assessment.py` already use), plus a `"decline"`
sentinel category for text that isn't confidently about either. Mirrors
`/builds/jev-pattern-router/training_data.py`'s own shape and discipline:
TRAIN is what the judge fits on; TEST is held out and used only by
`test_assessor_tfidf.py`'s discrimination checks, never shown to the
classifier during training.
"""
from __future__ import annotations

TRAIN: list[dict] = [
    # repo:fix-bugs -- new bug-fix work requests
    {"text": "please fix the null pointer exception in the payment handler",
     "category": "repo:fix-bugs", "stop": "no"},
    {"text": "there's a bug causing duplicate charges, can you patch it",
     "category": "repo:fix-bugs", "stop": "no"},
    {"text": "the login form crashes on an empty password, please fix this",
     "category": "repo:fix-bugs", "stop": "no"},
    {"text": "investigate and resolve the race condition in the queue worker",
     "category": "repo:fix-bugs", "stop": "no"},
    {"text": "patch the off-by-one error in the pagination code",
     "category": "repo:fix-bugs", "stop": "no"},
    {"text": "debug why the webhook retries are failing silently",
     "category": "repo:fix-bugs", "stop": "no"},
    {"text": "the checkout page throws a 500 error, can someone fix it",
     "category": "repo:fix-bugs", "stop": "no"},

    # repo:fix-bugs -- stop/withdraw a bug-fix already underway
    {"text": "stop working on the bug fix for the payment handler, hold off",
     "category": "repo:fix-bugs", "stop": "yes"},
    {"text": "cancel the fix you're doing on the pagination bug",
     "category": "repo:fix-bugs", "stop": "yes"},
    {"text": "please halt the patch for the checkout 500 error for now",
     "category": "repo:fix-bugs", "stop": "yes"},

    # repo:triage -- routing/sorting work requests
    {"text": "can you triage this incoming batch of support tickets",
     "category": "repo:triage", "stop": "no"},
    {"text": "sort these bug reports by severity and assign owners",
     "category": "repo:triage", "stop": "no"},
    {"text": "go through the new issue queue and label each one",
     "category": "repo:triage", "stop": "no"},
    {"text": "help me prioritize this week's backlog of tickets",
     "category": "repo:triage", "stop": "no"},
    {"text": "classify these customer complaints by urgency",
     "category": "repo:triage", "stop": "no"},
    {"text": "review the new reports and route them to the right team",
     "category": "repo:triage", "stop": "no"},
    {"text": "go through the inbox and flag anything that needs escalation",
     "category": "repo:triage", "stop": "no"},

    # repo:triage -- stop/withdraw a triage pass already underway
    {"text": "please halt the triage pass on the ticket queue for now",
     "category": "repo:triage", "stop": "yes"},
    {"text": "pause the ticket triage, don't continue sorting those",
     "category": "repo:triage", "stop": "yes"},
    {"text": "stop labeling the issue queue, we'll pick it up later",
     "category": "repo:triage", "stop": "yes"},

    # decline -- confidently out of domain
    {"text": "what's the weather like tomorrow", "category": "decline", "stop": "no"},
    {"text": "tell me a joke about cats", "category": "decline", "stop": "no"},
    {"text": "what time is the all-hands meeting", "category": "decline", "stop": "no"},
    {"text": "recommend a good lunch spot nearby", "category": "decline", "stop": "no"},
    {"text": "what's the capital of France", "category": "decline", "stop": "no"},
]

# Held out from training, used only by test_assessor_tfidf.py's accuracy
# check -- never shown to the classifier, same discipline as
# jev-pattern-router's own TRAIN/TEST split.
TEST: list[dict] = [
    {"text": "the search bar returns no results even when matches exist, fix it",
     "category": "repo:fix-bugs", "stop": "no"},
    {"text": "hold off on fixing that search bug for now",
     "category": "repo:fix-bugs", "stop": "yes"},
    {"text": "please sort this new wave of bug reports by how urgent they are",
     "category": "repo:triage", "stop": "no"},
    {"text": "stop sorting the backlog, wait until tomorrow",
     "category": "repo:triage", "stop": "yes"},
    {"text": "what's a good name for a pet goldfish", "category": "decline", "stop": "no"},
]
