"""Tests for mangling_check.py, proven against the real snippets from
'The Complete DevOps Learning Hub' (devopslesson.com Medium index
article) as pasted into this session, not synthetic fixtures alone."""

import json
import os
import subprocess
import sys
import tempfile

from mangling_check import CodeBlock, Verdict, check_dash_mangling

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))

PASSED = 0
FAILED = 0


def check(name, condition):
    global PASSED, FAILED
    if condition:
        PASSED += 1
    else:
        FAILED += 1
        print(f"FAILED: {name}")


# === Real case: the article's own Dockerfile + .gitlab-ci.yml snippets,
#     exactly as received in this session ===

REAL_DOCKERFILE_AS_RECEIVED = """# - - Build stage - -
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
# - - Runtime stage - -
FROM node:20-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
COPY - from=build /app/dist ./dist
COPY - from=build /app/node_modules ./node_modules
COPY package*.json ./
RUN addgroup -S app && adduser -S app -G app
USER app
EXPOSE 3000
HEALTHCHECK - interval=30s - timeout=3s \\
CMD wget -qO- http://localhost:3000/health || exit 1
CMD ["node", "dist/server.js"]
"""

REAL_GITLAB_CI_AS_RECEIVED = """stages: [build, test, scan, deploy]
variables:
  IMAGE: $CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA
build:
  stage: build
  image: docker:24
  services: [docker:24-dind]
  script:
    - docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY
    - docker build -t $IMAGE .
    - docker push $IMAGE
test:
  stage: test
  image: node:20-alpine
  script:
    - npm ci
    - npm test
scan:
  stage: scan
  image: aquasec/trivy:latest
  script:
    - trivy image - exit-code 1 - severity HIGH,CRITICAL $IMAGE
deploy:
  stage: deploy
  image: bitnami/kubectl:latest
  environment: production
  only: [main]
  script:
    - kubectl set image deployment/web-app web-app=$IMAGE
    - kubectl rollout status deployment/web-app
"""

REAL_BACKUP_SH = """#!/usr/bin/env bash
set -euo pipefail
BACKUP_DIR="/var/backups/app"
S3_BUCKET="s3://my-app-backups"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
ARCHIVE="app-${TIMESTAMP}.tar.gz"
log() { echo "[$(date +'%F %T')] $*"; }
log "Creating archive ${ARCHIVE}..."
tar -czf "/tmp/${ARCHIVE}" -C "${BACKUP_DIR}" .
log "Uploading to ${S3_BUCKET}..."
aws s3 cp "/tmp/${ARCHIVE}" "${S3_BUCKET}/${ARCHIVE}"
log "Cleaning up backups older than 7 days..."
find "${BACKUP_DIR}" -type f -mtime +7 -delete
rm -f "/tmp/${ARCHIVE}"
log "Backup complete: ${ARCHIVE}"
"""

report = check_dash_mangling([
    CodeBlock("Dockerfile", REAL_DOCKERFILE_AS_RECEIVED),
    CodeBlock(".gitlab-ci.yml", REAL_GITLAB_CI_AS_RECEIVED),
])
check(
    "the real article's own snippets are flagged systematic",
    report.verdict is Verdict.LIKELY_SYSTEMATIC_MANGLING,
)
check(
    "exactly 6 real occurrences found (2 COPY, 2 HEALTHCHECK, 2 trivy)",
    len(report.occurrences) == 6,
)
check(
    "both code blocks are reported as affected",
    report.blocks_affected == (".gitlab-ci.yml", "Dockerfile"),
)
check(
    "the Dockerfile's two COPY --from lines are both caught",
    sum(1 for o in report.occurrences if o.matched_word == "from") == 2,
)
check(
    "the compound flag name 'exit-code' is reconstructed correctly",
    any(o.matched_word == "exit-code" for o in report.occurrences),
)
check(
    "the explanation states this is about the text as received, not "
    "a claim about the live source",
    "AS RECEIVED" in report.explanation
    and "does not answer" in report.explanation,
)

# === Discrimination: the SAME two commands, correctly rendered with
#     real double-hyphen flags, must come back completely clean ===

CORRECTED_DOCKERFILE = REAL_DOCKERFILE_AS_RECEIVED.replace(
    "COPY - from=build", "COPY --from=build"
).replace(
    "HEALTHCHECK - interval=30s - timeout=3s",
    "HEALTHCHECK --interval=30s --timeout=3s",
)
CORRECTED_GITLAB_CI = REAL_GITLAB_CI_AS_RECEIVED.replace(
    "trivy image - exit-code 1 - severity",
    "trivy image --exit-code 1 --severity",
)

clean_report = check_dash_mangling([
    CodeBlock("Dockerfile", CORRECTED_DOCKERFILE),
    CodeBlock(".gitlab-ci.yml", CORRECTED_GITLAB_CI),
])
check(
    "correctly-rendered double-hyphen flags produce zero findings",
    clean_report.verdict is Verdict.CLEAN and len(clean_report.occurrences) == 0,
)

# === Discrimination: real, unrelated clean commands from the same
#     article (bash script, short real flags like -t/-u/-p/-C) never
#     false-positive ===

clean_sh_report = check_dash_mangling([CodeBlock("backup.sh", REAL_BACKUP_SH)])
check(
    "the real bash backup script produces zero findings",
    clean_sh_report.verdict is Verdict.CLEAN,
)

# === The comment-line shape "# - - Build stage - -" (the article's own
#     real Dockerfile stage dividers) must never be mistaken for a
#     mangled flag -- capitalized real words, not lowercase flag names ===

comment_only = check_dash_mangling([
    CodeBlock("comment", "# - - Build stage - - \n# - - Runtime stage - - \n"),
])
check(
    "capitalized comment-divider dashes are never flagged",
    comment_only.verdict is Verdict.CLEAN,
)

# === A real short flag written with accidental spacing ("ls - l") is a
#     single lowercase letter, deliberately excluded -- distinct from a
#     genuine long-flag mangling, which always uses a real word ===

short_flag_report = check_dash_mangling([CodeBlock("cmd", "ls - l /tmp\n")])
check(
    "a single-letter short flag with stray spacing is not flagged "
    "(the detector only targets long, word-shaped flag names)",
    short_flag_report.verdict is Verdict.CLEAN,
)

# === Isolated: one single occurrence, confined to one block, is
#     reported distinctly from the systematic case -- not yet strong
#     enough evidence on its own ===

isolated_report = check_dash_mangling([
    CodeBlock("one-liner", "docker rm - force mycontainer\n"),
])
check(
    "a single occurrence in one block is ISOLATED_OCCURRENCE, not "
    "systematic",
    isolated_report.verdict is Verdict.ISOLATED_OCCURRENCE,
)
check(
    "isolated occurrences are still reported, just under a softer verdict",
    len(isolated_report.occurrences) == 1,
)

# === The cross-block spread counts as systematic even below the raw
#     count threshold -- two independent blocks each with one hit is
#     stronger evidence than one block with two hits ===

spread_report = check_dash_mangling([
    CodeBlock("a", "docker rm - force img\n"),
    CodeBlock("b", "trivy image - severity HIGH\n"),
])
check(
    "two occurrences spread across two different blocks is systematic "
    "even though the raw count (2) is below the default threshold (3)",
    spread_report.verdict is Verdict.LIKELY_SYSTEMATIC_MANGLING,
)

# === No code blocks at all is a clean, empty result, not an error ===

empty_report = check_dash_mangling([])
check("an empty list of code blocks is CLEAN, not an error", empty_report.verdict is Verdict.CLEAN)

# === Real CLI round trip: the module now ships a command-line entry
#     point (added when this check was wired into the ruthless-gate
#     procedure's own "run everything that is runnable" step, so a gate
#     round can run it as a real command against supplied code-block
#     files instead of hand-writing the CodeBlock plumbing inline).
#     Proven as an actual subprocess call against real fixture files on
#     disk, the same convention as every other CLI round-trip test in
#     this project -- not just an in-process function call. ===

with tempfile.TemporaryDirectory() as tmp:
    dockerfile_path = os.path.join(tmp, "Dockerfile")
    gitlab_ci_path = os.path.join(tmp, ".gitlab-ci.yml")
    backup_path = os.path.join(tmp, "backup.sh")
    with open(dockerfile_path, "w", encoding="utf-8") as f:
        f.write(REAL_DOCKERFILE_AS_RECEIVED)
    with open(gitlab_ci_path, "w", encoding="utf-8") as f:
        f.write(REAL_GITLAB_CI_AS_RECEIVED)
    with open(backup_path, "w", encoding="utf-8") as f:
        f.write(REAL_BACKUP_SH)

    mangled_cli = subprocess.run(
        [sys.executable, os.path.join(_THIS_DIR, "mangling_check.py"),
         dockerfile_path, gitlab_ci_path, "--json"],
        capture_output=True, text=True,
    )
    check(
        "the CLI exits 1 (gate-failing) on the real systematic case",
        mangled_cli.returncode == 1,
    )
    cli_report = json.loads(mangled_cli.stdout)
    check(
        "the CLI's --json output matches the in-process verdict exactly",
        cli_report["verdict"] == Verdict.LIKELY_SYSTEMATIC_MANGLING.value
        and len(cli_report["occurrences"]) == 6,
    )

    clean_cli = subprocess.run(
        [sys.executable, os.path.join(_THIS_DIR, "mangling_check.py"), backup_path],
        capture_output=True, text=True,
    )
    check(
        "the CLI exits 0 (clean) on a real unrelated script",
        clean_cli.returncode == 0 and "Verdict: CLEAN" in clean_cli.stdout,
    )

    threshold_cli = subprocess.run(
        [sys.executable, os.path.join(_THIS_DIR, "mangling_check.py"),
         dockerfile_path, "--min-occurrences-for-systematic", "10"],
        capture_output=True, text=True,
    )
    check(
        "--min-occurrences-for-systematic is really parsed and applied, "
        "not ignored (the Dockerfile alone has 4 real occurrences in one "
        "block, below a raised threshold of 10, so it now reads as "
        "ISOLATED_OCCURRENCE and exits 0 instead of 1)",
        threshold_cli.returncode == 0
        and "Verdict: ISOLATED_OCCURRENCE" in threshold_cli.stdout,
    )

print(f"\n{PASSED} passed, {FAILED} failed")
sys.exit(1 if FAILED else 0)
