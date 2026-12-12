#!/bin/sh
# Publish the worked example, and nothing else, as a read-only ProntoView page.
#
#     sh site/viewer.sh _site/viewer
#
# ProntoView is pinned by version and by the digest of its release wheel, so a
# changed download fails the build rather than reaching the site.
set -eu
OUT="$1"
VERSION=0.12.0
WHEEL="prontoview-$VERSION-py3-none-any.whl"
DIGEST=ff235105486b1aa9c5ee4f158a9f09c7898736289b989bf22124a2cfbf7e17e8
TMP="$(mktemp -d)"
curl -fsSL -o "$TMP/$WHEEL" "https://github.com/dromologue-ai/prontoview/releases/download/v$VERSION/$WHEEL"
echo "$DIGEST  $TMP/$WHEEL" | sha256sum -c -
pip install --quiet "$TMP/$WHEEL"

ONTOLOGY=examples/practice/record-meeting-actions/ontology
RECORDS=examples/worked-example
prontoview publish "$OUT" \
  --source actions="$ONTOLOGY/ontology.ttl" --source actions="$ONTOLOGY/imports/skos.ttl" \
  --about actions=ontology --title actions="Meeting actions ontology" \
  --description actions="The terms and the shape the two skills share: a meeting, an action, its owner, due date and status." \
  --source first-draft="$RECORDS/actions-first-draft.ttl" --map first-draft=actions \
  --title first-draft="First draft of the records (step 3)" \
  --description first-draft="What the agent wrote first. Run the check to see the two faults." \
  --source fixed="$RECORDS/actions.ttl" --map fixed=actions \
  --title fixed="Fixed records (step 4)" \
  --description fixed="The records after the fixes. They meet every rule." \
  --source week-later="$RECORDS/actions-a-week-later.ttl" --map week-later=actions \
  --title week-later="A week later (step 5)" \
  --description week-later="The chasing skill has marked the keys done. The records still meet every rule." \
  --home https://skill-ontology.ai/worked-example/ --home-label "Back to the worked example" \
  --page-title "Worked example in ProntoView | Skill-O"
