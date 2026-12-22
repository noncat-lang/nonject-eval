#!/usr/bin/env bash
# Runs a command with a PostgreSQL server: the one of PGHOST if it is set, otherwise a
# temporary one that is removed afterwards.
#
#   scripts/with_postgres.sh COMMAND...
set -euo pipefail
if [ -n "${PGHOST:-}" ]; then exec "$@"; fi

bin=${PG_BIN:-$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)}
[ -x "$bin/initdb" ] || { echo "with_postgres: no PostgreSQL found; set PGHOST or PG_BIN" >&2; exit 2; }
dir=$(mktemp -d)
as() { "$@"; }
# The server refuses to run as root.
if [ "$(id -u)" = 0 ]; then
  chown postgres "$dir"
  as() { setpriv --reuid=postgres --regid=postgres --init-groups "$@"; }
fi
stop() {
  (cd / && as "$bin/pg_ctl" -D "$dir/data" -m immediate stop >/dev/null 2>&1) || true
  rm -rf "${dir:?}"
}
trap stop EXIT
# A socket in the private directory only: no TCP port.
(cd / && as "$bin/initdb" -D "$dir/data" -U postgres -A trust >/dev/null &&
  as "$bin/pg_ctl" -D "$dir/data" -o "-k $dir -c listen_addresses=''" -l "$dir/log" -w start >/dev/null) ||
  { cat "$dir/log" >&2 || true; exit 2; }
export PGHOST=$dir PGUSER=postgres PGDATABASE=postgres
"$@"
