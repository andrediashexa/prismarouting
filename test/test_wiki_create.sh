#!/bin/sh
# Does tools/wiki-create.sh put a new page where the mirror says it goes, and
# refuse the cases that would leave the wiki worse than it found it? (#716)
#
# NO WIKI IS REACHED. `curl` is a stub on PATH that answers from the
# environment and copies what documents.create would have been sent, because
# the thing under test is that payload: the parent, the collection, the title
# as a field and not as body text (#165), and that nothing is sent on -n.
set -u
fail=0
ok()  { echo "  [ ok ] $*"; }
bad() { echo "  FAIL: $*"; fail=$((fail+1)); }

REPO=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# A repository of its own, so the script's idea of the mirror is this one.
mkdir -p "$WORK/repo/tools" "$WORK/repo/wiki/exemplos" "$WORK/bin"
cp "$REPO/tools/wiki-create.sh" "$WORK/repo/tools/"
printf 'exemplos/index.md parent-0001\nexemplos/ja-existe.md page-0002\n' \
  > "$WORK/repo/wiki/.ids"
printf '# Exemplos\n\nCenários.\n' > "$WORK/repo/wiki/exemplos/index.md"
printf '# Já existe\n\nCorpo.\n' > "$WORK/repo/wiki/exemplos/ja-existe.md"
mkdir -p "$WORK/repo/wiki/solto"
printf '# Sem pai\n\nCorpo.\n' > "$WORK/repo/wiki/solto/sem-pai.md"

cat > "$WORK/bin/curl" <<'STUB'
#!/bin/sh
url=""; data=""
while [ $# -gt 0 ]; do
  case "$1" in
    -d) data=$2; shift 2 ;;
    http*|https*) url=$1; shift ;;
    -H) case "$2" in Authorization*) printf '%s' "$2" > "$WIKI_CAPTURE.auth" ;; esac; shift 2 ;;
    -X|--max-time) shift 2 ;;
    *) shift ;;
  esac
done
case "$url" in
  *documents.info)  printf '{"ok":true,"data":{"id":"parent-0001","collectionId":"col-77"}}' ;;
  *documents.list)  printf '{"ok":true,"data":[{"id":"page-0002","title":"%s"}]}' "${STUB_KID:-Já existe}" ;;
  *documents.create)
    printf '%s' "$data" > "$WIKI_CAPTURE"
    printf '{"ok":true,"data":{"id":"new-0003","title":"x"}}' ;;
  *) printf '{"ok":false}' ;;
esac
STUB
chmod +x "$WORK/bin/curl"
export PATH="$WORK/bin:$PATH" WIKI_CAPTURE="$WORK/sent.json"
SH="sh $WORK/repo/tools/wiki-create.sh"
cd "$WORK/repo"

echo "=== a new page is created under its directory's index ==="
printf '# Cenário novo\n\nAbertura.\n\n## Passo\n\nTexto com acentuação.\n' \
  > wiki/exemplos/cenario-novo.md
WIKI_TOKEN=t $SH wiki/exemplos/cenario-novo.md > "$WORK/out" 2>&1; rc=$?
[ $rc -eq 0 ] && ok "exit 0" || bad "exit $rc: $(cat "$WORK/out")"
py() { python3 -c "import json,sys; d=json.load(open('$WORK/sent.json')); print($1)"; }
[ "$(py 'd["title"]')" = "Cenário novo" ] && ok "the title is the field" || bad "title: $(py 'd["title"]')"
[ "$(py 'd["parentDocumentId"]')" = "parent-0001" ] && ok "under the directory's index" || bad "parent wrong"
[ "$(py 'd["collectionId"]')" = "col-77" ] && ok "in the parent's collection" || bad "collection wrong"
[ "$(py 'd["publish"]')" = "True" ] && ok "published" || bad "not published"
case "$(py 'd["text"]')" in
  "# "*) bad "the heading was sent as body text" ;;
  Abertura*) ok "the heading is not in the body, the opening sentence is first" ;;
  *) bad "body starts: $(py 'd["text"][:30]')" ;;
esac
[ "$(cat "$WORK/sent.json.auth")" = "Authorization: Bearer t" ] \
  && ok "the token is sent as a bearer header, and only there" \
  || bad "the bearer header was not sent:  the bearer header: $(cat "$WORK/sent.json.auth")"
case "$(py 'd["text"]')" in *acentuação*) ok "accents survive" ;; *) bad "accents lost" ;; esac

echo "=== the first page of a category that has no children yet ==="
printf 'novacat.md new-cat-0009\n' >> "$WORK/repo/wiki/.ids"
printf '# Novacat\n\nx\n' > wiki/novacat.md
mkdir -p wiki/novacat; printf '# Primeira\n\nCorpo.\n' > wiki/novacat/primeira.md
rm -f "$WORK/sent.json"
WIKI_TOKEN=t $SH wiki/novacat/primeira.md > "$WORK/out" 2>&1; rc=$?
[ $rc -eq 0 ] && [ "$(py 'd["parentDocumentId"]')" = "new-cat-0009" ] \
  && ok "a category laid out as <dir>.md is the parent of its first child" \
  || bad "first child: rc=$rc $(cat "$WORK/out")"

echo "=== what it refuses ==="
rm -f "$WORK/sent.json"
WIKI_TOKEN=t $SH wiki/exemplos/ja-existe.md > "$WORK/out" 2>&1; rc=$?
[ $rc -ne 0 ] && grep -q "already on the wiki" "$WORK/out" \
  && ok "a page the mirror already has is wiki-push's" || bad "existing page: rc=$rc"
WIKI_TOKEN=t $SH wiki/solto/sem-pai.md > "$WORK/out" 2>&1; rc=$?
[ $rc -ne 0 ] && grep -q "is not in" "$WORK/out" \
  && ok "a page whose parent is not on the wiki is refused, not put at the top" || bad "no parent: rc=$rc"
printf 'sem título\n' > wiki/exemplos/sem-titulo.md
WIKI_TOKEN=t $SH wiki/exemplos/sem-titulo.md > "$WORK/out" 2>&1; rc=$?
[ $rc -ne 0 ] && grep -q "must open with" "$WORK/out" \
  && ok "a file with no title heading is refused" || bad "no title: rc=$rc"
printf '# Outra categoria\n\nx\n' > wiki/exemplos/nova-index.md
mkdir -p wiki/cat2; printf '# Cat\n\nx\n' > wiki/cat2/index.md
WIKI_TOKEN=t $SH wiki/cat2/index.md > "$WORK/out" 2>&1; rc=$?
[ $rc -ne 0 ] && grep -q "category" "$WORK/out" \
  && ok "a category's own page is made in the interface" || bad "category: rc=$rc"
printf '# Já existe\n\nOutro arquivo, mesmo título.\n' > wiki/exemplos/gemeo.md
WIKI_TOKEN=t $SH wiki/exemplos/gemeo.md > "$WORK/out" 2>&1; rc=$?
[ $rc -ne 0 ] && grep -q "already under that parent" "$WORK/out" \
  && ok "a title already under the parent is not created twice" || bad "twin: rc=$rc $(cat "$WORK/out")"
[ ! -e "$WORK/sent.json" ] && ok "and none of those sent a page" || bad "a refused page was sent"
$SH wiki/exemplos/cenario-novo.md > "$WORK/out" 2>&1; rc=$?
[ $rc -ne 0 ] && grep -q "WIKI_TOKEN is not set" "$WORK/out" \
  && ok "no token, no creation" || bad "no token: rc=$rc"

echo "=== -n sends nothing ==="
rm -f "$WORK/sent.json"
$SH -n wiki/exemplos/cenario-novo.md > "$WORK/out" 2>&1; rc=$?
[ $rc -eq 0 ] && grep -q "nothing sent" "$WORK/out" && [ ! -e "$WORK/sent.json" ] \
  && ok "the dry run says what it would do, needs no token and sends nothing" \
  || bad "dry run: rc=$rc"

echo
[ $fail -eq 0 ] && echo "ALL TESTS PASSED" || echo "$fail FAILURES"
[ $fail -eq 0 ]
