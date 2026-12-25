"""Backs up the hosted database, uploaded photos included, into one encrypted file; and restores it.

    python deploy/vercel/backup.py save <folder>      # writes forkhatri-<UTC time>.fkbackup
    python deploy/vercel/backup.py check <file>       # opens it and shows what is inside
    python deploy/vercel/backup.py restore <file>     # into a NEW database, never over existing data

Environment:
  BACKUP_DATABASE_URL  save: the live database; the direct or session address (port 5432), as its owner
  RESTORE_DATABASE_URL restore: the new, empty database
  BACKUP_PASSPHRASE    all three; at least 16 characters. Keep it somewhere other than the backups:
                       without it nobody can open them
  FK_SECRET            restore, optional: the live value, so that the services can sign in at once

Nothing secret is printed or put on a command line. Needs pg_dump, pg_restore, psql (the same major
version as the database, or newer) and openssl. Keeps the newest 30 backups in the folder."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from deploy.vercel.common import SERVICES, derive  # noqa: E402

KEEP = 30
CIPHER = ("-aes-256-cbc", "-pbkdf2", "-iter", "600000", "-pass", "env:BACKUP_PASSPHRASE")
# Schemas that Supabase or PostgreSQL own; every other one is ForKhatri's.
NOT_OURS = ("information_schema", "public", "auth", "storage", "realtime", "_realtime", "vault", "graphql", "graphql_public", "extensions",
            "pgbouncer", "supabase_functions", "supabase_migrations", "net", "cron")
OURS = "nspname !~ '^pg_' AND nspname <> ALL (ARRAY[" + ",".join(f"'{s}'" for s in NOT_OURS) + "])"


def run(*args: str, db: dict[str, str] | None = None) -> str:
    done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, **(db or {})})
    if done.returncode:
        raise SystemExit(f"{args[0]} failed:\n{done.stderr[-3000:]}")
    return done.stdout


def database(variable: str) -> dict[str, str]:
    """The address as PG* settings, so the password never shows in a list of running programs."""
    u = urlsplit(os.environ.get(variable, ""))
    if not u.hostname:
        raise SystemExit(f"Set {variable}.")
    return {"PGHOST": u.hostname, "PGPORT": str(u.port or 5432), "PGUSER": unquote(u.username or "postgres"), "PGPASSWORD": unquote(u.password or ""),
            "PGDATABASE": u.path.lstrip("/") or "postgres", "PGCONNECT_TIMEOUT": "20"}


def ask(db: dict[str, str], sql: str) -> list[str]:
    return [x for x in run("psql", "-XAtq", "-v", "ON_ERROR_STOP=1", "-c", sql, db=db).splitlines() if x]


def counts(db: dict[str, str]) -> dict[str, int]:
    tables = ask(db, f"SELECT format('%I.%I', nspname, relname) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE relkind='r' AND {OURS} ORDER BY 1")
    if not tables:
        return {}
    rows = ask(db, " UNION ALL ".join(f"SELECT '{t}|' || count(*) FROM {t}" for t in tables))
    return {name: int(n) for name, n in (r.rsplit("|", 1) for r in rows)}


def save(folder: Path) -> None:
    db = database("BACKUP_DATABASE_URL")
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        schemas = ask(db, f"SELECT nspname FROM pg_namespace WHERE {OURS} ORDER BY 1")
        if not schemas:
            raise SystemExit("No ForKhatri data found in this database; nothing was saved.")
        about = {
            "made": stamp, "schemas": schemas, "rows": counts(db),
            "extensions": ask(db, "SELECT extname || '|' || nspname FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace WHERE nspname IN ('public','extensions') ORDER BY 1"),
            "roles": ask(db, f"SELECT DISTINCT r FROM (SELECT pg_get_userbyid(nspowner) AS r FROM pg_namespace WHERE {OURS} UNION SELECT pg_get_userbyid(a.grantee) "
                             f"FROM pg_namespace, aclexplode(nspacl) a WHERE a.grantee <> 0 AND {OURS}) x ORDER BY 1"),
        }
        run("pg_dump", "--format=custom", "--file", str(work / "database.dump"), *(f"--schema={s}" for s in schemas), db=db)
        (work / "about.json").write_text(json.dumps(about, indent=1), encoding="utf-8")
        with tarfile.open(work / "backup.tar", "w") as tar:
            for name in ("about.json", "database.dump"):
                tar.add(work / name, arcname=name)
        part, target = folder / f".{stamp}.part", folder / f"forkhatri-{stamp}.fkbackup"
        run("openssl", "enc", *CIPHER, "-salt", "-in", str(work / "backup.tar"), "-out", str(part))
        part.replace(target)
        look_inside(target)  # a backup that cannot be opened is not a backup
    for old in sorted(folder.glob("forkhatri-*.fkbackup"))[:-KEEP]:
        old.unlink()
    print(f"Saved {target} ({target.stat().st_size / 1e6:.1f} MB, {len(about['rows'])} tables, {sum(about['rows'].values())} rows)")


def unpack(file: Path, work: Path) -> dict:
    run("openssl", "enc", "-d", *CIPHER, "-in", str(file), "-out", str(work / "backup.tar"))
    with tarfile.open(work / "backup.tar") as tar:
        tar.extractall(work, filter="data")
    run("pg_restore", "--list", str(work / "database.dump"))
    return json.loads((work / "about.json").read_text(encoding="utf-8"))


def look_inside(file: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        return unpack(file, Path(tmp))


def restore(file: Path) -> None:
    db = database("RESTORE_DATABASE_URL")
    with tempfile.TemporaryDirectory() as tmp:
        about = unpack(file, Path(tmp))
        present = set(ask(db, f"SELECT nspname FROM pg_namespace WHERE {OURS}")) & set(about["schemas"])
        if present:
            raise SystemExit(f"This database already holds ForKhatri data ({len(present)} schemas). Restore into a new, empty one; nothing was changed.")
        known = set(ask(db, "SELECT rolname FROM pg_roles"))
        me = ask(db, "SELECT current_user")[0]
        for role in about["roles"]:
            if role not in known:
                ask(db, f'CREATE ROLE "{role}"')
            if role != me:
                ask(db, f'GRANT "{role}" TO CURRENT_USER')
                ask(db, f"""DO $$ BEGIN EXECUTE format('GRANT CREATE ON DATABASE %I TO "{role}"', current_database()); END $$""")
        for name, schema in (x.split("|") for x in about["extensions"]):
            ask(db, f'CREATE SCHEMA IF NOT EXISTS "{schema}"; CREATE EXTENSION IF NOT EXISTS "{name}" WITH SCHEMA "{schema}"')
        run("pg_restore", "--exit-on-error", "--single-transaction", "--dbname", db["PGDATABASE"], str(Path(tmp) / "database.dump"), db=db)
    ask(db, "DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='counsel_app') THEN ALTER ROLE counsel_app SET search_path = counsel, public; END IF; END $$")
    if secret := os.environ.get("FK_SECRET"):
        for s in SERVICES.values():
            if s.role in about["roles"]:
                # Hexadecimal, so this text is safe; sent on standard input, not on a command line.
                sql = f"ALTER ROLE {s.role} LOGIN PASSWORD '{derive(secret, f'db:{s.role}')}';"
                subprocess.run(["psql", "-Xq", "-v", "ON_ERROR_STOP=1"], input=sql, text=True, check=True, env={**os.environ, **db})
    different = {t for t, n in counts(db).items() ^ about["rows"].items()}
    if different:
        raise SystemExit(f"Restored, but the row counts differ from the backup in: {', '.join(sorted(different))}")
    print(f"Restored {len(about['rows'])} tables, {sum(about['rows'].values())} rows; every count matches the backup of {about['made']}.")


def main() -> None:
    commands = {"save": save, "check": None, "restore": restore}
    if len(sys.argv) != 3 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    if len(os.environ.get("BACKUP_PASSPHRASE", "")) < 16:
        raise SystemExit("Set BACKUP_PASSPHRASE (at least 16 characters).")
    for tool in ("pg_dump", "pg_restore", "psql", "openssl"):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} is not on PATH.")
    target = Path(sys.argv[2])
    if sys.argv[1] == "check":
        about = look_inside(target)
        print(f"Good backup of {about['made']}: {len(about['schemas'])} schemas, {len(about['rows'])} tables, {sum(about['rows'].values())} rows")
    else:
        commands[sys.argv[1]](target)


if __name__ == "__main__":
    main()
