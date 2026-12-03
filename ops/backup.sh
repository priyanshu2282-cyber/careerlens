#!/usr/bin/env bash
# Run from a trusted runner with PGSERVICE (or libpq PG* settings) and an age public key.
set -euo pipefail
: "${AGE_RECIPIENT:?Set an age public recipient}"
: "${PGDATABASE:?Set the database name}"
: "${PGHOST:?Set the database hostname}"
: "${BACKUP_DIR:?Set a private backup destination}"
umask 077
mkdir -p -- "$BACKUP_DIR"
tmp=$(mktemp "$BACKUP_DIR/.careerlens.XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
revision=$(psql -XAtq -v ON_ERROR_STOP=1 -c "SELECT version_num FROM public.alembic_version")
[[ "$revision" =~ ^[[:alnum:]_]+$ ]] || { echo 'Cannot identify schema revision' >&2; exit 1; }
tables=(users jobs resumes saved_jobs chat_messages)
if [[ $(psql -XAtq -v ON_ERROR_STOP=1 -c "SELECT to_regclass('public.ai_usage') IS NOT NULL") == t ]]; then
  tables+=(ai_usage)
fi
args=()
for table in "${tables[@]}"; do args+=("--table=public.$table"); done
if command -v age >/dev/null; then
  encrypt=(age -r "$AGE_RECIPIENT")
else
  encrypt=(python3 "$(dirname "$0")/age_stream.py" --recipient "$AGE_RECIPIENT")
fi
pg_dump -Fc --data-only --no-owner --no-acl "${args[@]}" | "${encrypt[@]}" > "$tmp"
out="$BACKUP_DIR/careerlens-${revision}-$(date -u +%Y%m%dT%H%M%SZ)-${tmp##*.}.dump.age"
mv -- "$tmp" "$out"
echo "Encrypted backup created at $out"
