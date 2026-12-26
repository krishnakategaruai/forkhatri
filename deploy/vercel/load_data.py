"""Copies the test data into the deployment's hosted database (deploy/vercel/README.md).

Reads the five local databases (never changes them) and the photos the services keep on
disk, and writes everything into one hosted PostgreSQL database (Supabase): each service
keeps its own schemas and its own login. Nothing outside those schemas is touched.

    python deploy/vercel/load_data.py            # first load; refuses if the schemas exist
    python deploy/vercel/load_data.py --replace  # drop the hosted ForKhatri schemas and load again

Environment: SOURCE_ADMIN_URL (local), TARGET_ADMIN_URL (hosted; the direct or session
address, port 5432), FK_SECRET (the same value as in Vercel). Secrets are never printed.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

import asyncpg

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from deploy.vercel.common import SERVICES, derive  # noqa: E402

SOURCE_DATABASE = {
    "identity": "forkhatri_identity", "mangaly": "mangaly", "milavn": "forkhatridb", "vyapar": "vyapar", "counsel": "counsel",
}
MEDIA = {
    "mangaly": ROOT / "modules/MOD03-mangalya/mangaly-service/.local-media",
    "milavn": ROOT / "modules/MOD02-milavn/milavn-service/.local-media",
    "vyapar": ROOT / "modules/MOD01-vyapar/vyapar-service/uploads",
    "counsel": ROOT / "modules/MOD04-counsel/counsel-service/.local-files",
}
OWN_SCHEMAS = "SELECT nspname FROM pg_namespace WHERE nspname !~ '^pg_' AND nspname NOT IN ('information_schema', 'public') ORDER BY 1"
MEDIA_SQL = """
CREATE SCHEMA {schema};
CREATE SEQUENCE {schema}.media_seq;
CREATE TABLE {schema}.media (
    path text PRIMARY KEY,
    data bytea NOT NULL,
    deleted boolean NOT NULL DEFAULT false,
    seq bigint NOT NULL UNIQUE DEFAULT nextval('{schema}.media_seq')
);
GRANT USAGE ON SCHEMA {schema} TO {role};
GRANT SELECT, INSERT, UPDATE ON {schema}.media TO {role};
GRANT USAGE ON SEQUENCE {schema}.media_seq TO {role};
"""


def with_database(url: str, database: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, "/" + quote(database, safe=""), parts.query, ""))


def run(args: list[str]) -> None:
    done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise SystemExit(f"{Path(args[0]).name} failed:\n{done.stderr[-4000:]}")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--replace", action="store_true", help="drop the hosted ForKhatri schemas first")
    args = parser.parse_args()
    if os.environ.get("FK_SITE", "").strip().lower() == "live":
        raise SystemExit("FK_SITE=live: test data is never loaded into Live. Nothing was changed.")
    source, target, secret = (os.environ[k] for k in ("SOURCE_ADMIN_URL", "TARGET_ADMIN_URL", "FK_SECRET"))
    if urlsplit(source).netloc.rsplit("@", 1)[-1] == urlsplit(target).netloc.rsplit("@", 1)[-1]:
        raise SystemExit("Source and target are the same server; nothing was changed.")
    for tool in ("pg_dump", "pg_restore"):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} is not on PATH (it ships with PostgreSQL).")

    local = {n: await asyncpg.connect(with_database(source, d)) for n, d in SOURCE_DATABASE.items()}
    schemas = {n: [r[0] for r in await c.fetch(OWN_SCHEMAS)] for n, c in local.items()}
    hosted = await asyncpg.connect(target)
    ours = [s for group in schemas.values() for s in group] + [s.media_schema for s in SERVICES.values() if s.media_env]
    if len(ours) != len(set(ours)):
        raise SystemExit("Two local databases use the same schema name; nothing was changed.")
    present = [r[0] for r in await hosted.fetch("SELECT nspname FROM pg_namespace WHERE nspname = ANY($1)", ours)]
    if present and not args.replace:
        raise SystemExit(f"Already loaded ({len(present)} ForKhatri schemas exist). Use --replace to load again.")

    database = await hosted.fetchval("SELECT current_database()")
    for service in SERVICES.values():
        owner = f"{service.name}_owner"
        for role, password in ((owner, secrets.token_hex(32)), (service.role, derive(secret, f"db:{service.role}"))):
            exists = await hosted.fetchval("SELECT 1 FROM pg_roles WHERE rolname = $1", role)
            # Names are fixed constants and passwords are hexadecimal, so this text is safe.
            await hosted.execute(f"{'ALTER' if exists else 'CREATE'} ROLE {role} LOGIN PASSWORD '{password}'")
            await hosted.execute(f"GRANT {role} TO CURRENT_USER")
        await hosted.execute(f'GRANT CREATE ON DATABASE "{database}" TO {owner}')
    for schema in present:
        await hosted.execute(f'DROP SCHEMA "{schema}" CASCADE')
    # Counsel's "no two bookings at the same time" rule; local databases keep it in public too.
    await hosted.execute("CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public")
    # A pooler may drop connection options, so Counsel's search path is set on its login.
    await hosted.execute("ALTER ROLE counsel_app SET search_path = counsel, public")

    for service in SERVICES.values():
        name = service.name
        with tempfile.TemporaryDirectory() as folder:
            dump = str(Path(folder) / "data.dump")
            picks = [f"--schema={s}" for s in schemas[name]]
            run(["pg_dump", "--format=custom", "--no-comments", *picks, "--file", dump, "--dbname", with_database(source, SOURCE_DATABASE[name])])
            run(["pg_restore", "--exit-on-error", "--single-transaction", "--dbname", target, dump])
        rows = different = files = 0
        for schema, table in await local[name].fetch("SELECT schemaname, tablename FROM pg_tables WHERE schemaname = ANY($1)", schemas[name]):
            query = f'SELECT count(*) FROM "{schema}"."{table}"'
            expected = await local[name].fetchval(query)
            rows += expected
            found = await hosted.fetchval(query)
            if found != expected:
                different += 1
                print(f"  {schema}.{table}: {expected} rows locally, {found} hosted")
        if service.media_env:
            await hosted.execute(MEDIA_SQL.format(schema=service.media_schema, role=service.role))
            root = MEDIA[name]
            for path in sorted(root.rglob("*")) if root.is_dir() else []:
                if path.is_file():
                    await hosted.execute(f"INSERT INTO {service.media_schema}.media (path, data) VALUES ($1, $2)", path.relative_to(root).as_posix(), path.read_bytes())
                    files += 1
        await local[name].close()
        print(f"{name}: {rows} rows, {files} files, {different} tables differ", flush=True)
    await hosted.close()


if __name__ == "__main__":
    asyncio.run(main())
