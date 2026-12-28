#!/bin/sh
# Create a page on the wiki that the mirror has and the wiki does not.
#
#   sh tools/wiki-create.sh -n <file.md>     say what would be created, send nothing
#   WIKI_TOKEN=... sh tools/wiki-create.sh <file.md>
#
# WHY THIS EXISTS (#716). tools/wiki-push.sh says of a page the wiki lacks
# "this publishes an existing page and cannot create one. Create the page on
# the wiki, pull, then push", and tools/wiki-publish.sh leaves such pages to be
# "created by hand first". By hand is the web interface, one page at a time,
# with the title and the parent chosen from a menu - which is how a section of
# a dozen new pages stops being written. This does it from the file.
#
# WHERE THE PAGE GOES is read off the path, the way tools/wiki-pull.sh lays the
# mirror out: wiki/<tree>/<dir>/<page>.md is a child of wiki/<tree>/<dir>/
# index.md. The parent MUST already be in wiki/.ids, and a page whose parent is
# not there is refused rather than put at the top of the collection, where a
# reader would find it with no category over it.
#
# THE TITLE is the file's first line, `# <title>`, and is sent as the title
# field and never as body text: Outline keeps the title in a field of its own,
# and a heading sent as the body becomes a second title on the page (#165).
#
# IT REFUSES A TITLE THAT IS ALREADY UNDER THE PARENT. Running this twice must
# not leave two pages with one name, which the wiki would accept and a reader
# could not tell apart.
#
# AFTER IT, pull: WIKI_PULL_DISCARD=1 sh tools/wiki-pull.sh lays the page out
# at the path the wiki gives it, and the commit of that pull is the record.
#
# NO TOKEN OR HOST LIVES HERE. WIKI_TOKEN and WIKI_URL come from the
# environment, as tools/wiki-push.sh requires.
set -eu

URL=${WIKI_URL:-https://wiki.prismarouting.com.br}
REPO=$(cd "$(dirname "$0")/.." && pwd)
INDEX="$REPO/wiki/.ids"
DRY=0
case "${1:-}" in
  -n|--dry-run) DRY=1; shift ;;
esac
[ $# -eq 1 ] || {
  echo "usage: WIKI_TOKEN=... sh tools/wiki-create.sh <file.md>" >&2
  echo "       sh tools/wiki-create.sh -n <file.md>" >&2
  exit 2
}
FILE=$1
[ -f "$FILE" ] || { echo "error: $FILE does not exist" >&2; exit 1; }
if [ "$DRY" = 0 ] && [ -z "${WIKI_TOKEN:-}" ]; then
  echo "error: WIKI_TOKEN is not set, so nothing can be created." >&2
  echo "       sh tools/wiki-create.sh -n <file> says what would be, and" >&2
  echo "       needs no token." >&2
  exit 2
fi
[ -f "$INDEX" ] || {
  echo "error: $INDEX does not exist, so the parent's id cannot be looked up." >&2
  echo "       Run tools/wiki-pull.sh, which writes it." >&2
  exit 1
}

REL=$(python3 -c '
import os, sys
print(os.path.relpath(os.path.abspath(sys.argv[1]),
                      os.path.join(sys.argv[2], "wiki")))' "$FILE" "$REPO")
if awk -v want="$REL" '$1 == want { found = 1 } END { exit !found }' "$INDEX"; then
  echo "error: $REL is already on the wiki; this creates, wiki-push.sh updates." >&2
  exit 1
fi
PARENT_REL=$(dirname "$REL")/index.md
case "$REL" in
  */*) ;;
  *) echo "error: $REL is at the top of the mirror: it has no directory, so no parent." >&2
     exit 1 ;;
esac
[ "$(basename "$REL")" != index.md ] || {
  echo "error: $REL is a category's own page, which this does not create:" >&2
  echo "       a category is made in the web interface, with its icon and colour" >&2
  echo "       (PADRAO-DOCUMENTACAO.md section 4)." >&2
  exit 1
}
# A category with no pages under it yet is laid out by the pull as a file,
# <dir>.md, and becomes <dir>/index.md only when it has its first child. So
# the first page of a new category is created under <dir>.md.
PARENT_ID=$(awk -v want="$PARENT_REL" -v alt="$(dirname "$REL").md" \
                '$1 == want || $1 == alt { print $2; found = 1; exit }
                 END { exit !found }' "$INDEX") || {
  echo "error: the parent $PARENT_REL is not in $INDEX." >&2
  echo "       A page is created under the index.md of its own directory, and" >&2
  echo "       that page has to exist on the wiki first." >&2
  exit 1
}

PAYLOAD=$(mktemp)
trap 'rm -f "$PAYLOAD"' EXIT
python3 - "$FILE" "$PAYLOAD" "$PARENT_ID" <<'PYEOF'
import json, sys
path, payload, parent = sys.argv[1:4]
text = open(path, encoding="utf-8").read()
first, _, rest = text.partition("\n")
if not first.startswith("# ") or not first[2:].strip():
    sys.exit("error: %s must open with `# <title>`: that line is the page's "
             "title, and is not sent as body text." % path)
title = first[2:].strip()
body = rest.lstrip("\n")
json.dump({"title": title, "text": body, "parentDocumentId": parent,
           "publish": True}, open(payload, "w"))
print("  title: %s" % title)
print("  words: %d" % len(body.split()))
PYEOF
echo "  parent: $PARENT_REL ($PARENT_ID)"

if [ "$DRY" = 1 ]; then
  echo "  (-n: nothing sent)"
  exit 0
fi

info=$(curl -sk -X POST "$URL/api/documents.info" -H "Authorization: Bearer $WIKI_TOKEN" \
  -H "Content-Type: application/json" -d "{\"id\":\"$PARENT_ID\"}")
COLLECTION=$(printf '%s' "$info" | python3 -c '
import json, sys
try:
    print(json.load(sys.stdin)["data"]["collectionId"])
except Exception:
    sys.exit("error: could not read the parent on the wiki; is the token valid?")')

# The same title already under the parent: refuse, do not create a twin.
TITLE=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["title"])' "$PAYLOAD")
kids=$(curl -sk -X POST "$URL/api/documents.list" -H "Authorization: Bearer $WIKI_TOKEN" \
  -H "Content-Type: application/json" -d "{\"parentDocumentId\":\"$PARENT_ID\",\"limit\":100}")
printf '%s' "$kids" | python3 -c '
import json, sys
title = sys.argv[1]
d = json.load(sys.stdin)
if any(x.get("title") == title for x in d.get("data", [])):
    sys.exit("error: %r is already under that parent on the wiki. Pull, and "
             "edit it with wiki-push.sh." % title)' "$TITLE"

python3 - "$PAYLOAD" "$COLLECTION" <<'PYEOF'
import json, sys
p = json.load(open(sys.argv[1]))
p["collectionId"] = sys.argv[2]
json.dump(p, open(sys.argv[1], "w"))
PYEOF

curl -sk -X POST "$URL/api/documents.create" -H "Authorization: Bearer $WIKI_TOKEN" \
  -H "Content-Type: application/json" -d "$(cat "$PAYLOAD")" | python3 -c '
import json, sys
d = json.load(sys.stdin)
if not d.get("ok"):
    sys.exit("error: the wiki refused the page: %s" % d)
print("  created: %s (%s)" % (d["data"]["title"], d["data"]["id"]))
print("  now: WIKI_PULL_DISCARD=1 sh tools/wiki-pull.sh, and commit the pull")'
