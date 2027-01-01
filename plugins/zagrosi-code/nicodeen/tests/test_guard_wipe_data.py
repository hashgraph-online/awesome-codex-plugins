"""The wipe-data rule: commands that would destroy a database, cluster or cloud project on another computer."""

from __future__ import annotations

import ctypes
import ctypes.util
import hashlib
import itertools
import json
import os
import random
from pathlib import Path

import pytest

from guard_support import allow, bash, denied, forge, guard, root, rules_of, write_config


@pytest.mark.parametrize("command, entry", [
    ("terraform destroy", "terraform destroy"), ("cd infra && terraform -chdir=prod destroy -auto-approve", "terraform destroy"), ("tofu apply -destroy", "tofu apply"),
    ("doppler run -- terraform destroy", "terraform destroy"), ("pulumi destroy --yes", "pulumi destroy"), ("npx cdk destroy", "cdk destroy"),
    ("aws --profile prod rds delete-db-instance --db-instance-identifier main", "aws rds delete-db-instance"), ("aws s3 rm s3://photos --recursive", "aws s3 rm"),
    ("aws s3 rb s3://photos --force", "aws s3 rb"), ("gcloud sql instances delete main", "gcloud sql instances delete"), ("az group delete --name shop", "az group delete"),
    ("kubectl -n shop delete pvc data", "kubectl delete pvc"), ("kubectl delete pods --all", "kubectl delete"), ("railway volume delete", "railway volume delete"),
    ("fly volumes destroy vol_1", "fly volumes destroy"), ("heroku pg:reset DATABASE_URL --app shop", "heroku pg:reset"), ("neonctl projects delete p1", "neonctl projects delete"),
    ("supabase db reset --linked", "supabase db reset"), ("pnpm exec wrangler d1 delete shop", "wrangler d1 delete"), ("gh repo delete acme/shop --yes", "gh repo delete"),
    ("sudo terraform destroy", "terraform destroy"), ("bash -c 'terraform destroy'", "terraform destroy"), ("$TF_BIN/terraform destroy", "terraform destroy"),
    ("terragrunt run-all destroy", "terragrunt destroy"), ("pulumi down --yes", "pulumi down"), ("cdktf destroy", "cdktf destroy"), ("sam delete --no-prompts", "sam delete"),
    ("eksctl delete cluster --name shop", "eksctl delete cluster"), ("azd down --force --purge", "azd down"), ("kubectl delete pvc/data", "kubectl delete pvc"),
    ("kubectl delete ns/shop", "kubectl delete ns"), ("kubectl delete statefulset.apps/db", "kubectl delete statefulset"), ("kubectl delete deploy,pvc -l app=db", "kubectl delete pvc"),
    ("kubectl -n shop delete deploy/web sts/db", "kubectl delete sts"), ("kubectl delete pvc/{a,b}", "kubectl delete pvc"), ("kubectl delete pvc data --dry-run=none", "kubectl delete pvc"),
    ("kubectl auth can-i delete pvc && kubectl --as admin delete pvc data", "kubectl delete pvc"), ("kubectl $FLAGS delete ns shop", "kubectl delete ns"), ("sls remove -s prod", "sls remove"),
    ("pwsh -Command 'sls remove --verbose'", "sls remove"), ("aws rds delete-db-instance --cli-input-json file://main.json", "aws rds delete-db-instance")])
def test_wipe_data_denies_what_a_cloud_tool_destroys(guard, root, command, entry):
    text = denied(guard, root, bash(command, root))
    assert rules_of(text) == ["wipe-data"] and f'adds "{entry}" to rules.wipe-data.allow' in text


REMOTE = "postgres://app:pw@db.shop.io:5432/main"


@pytest.mark.parametrize("command, host", [
    (f'psql {REMOTE} -c "DROP TABLE users"', "db.shop.io"), ('psql -h db.shop.io -c "truncate orders"', "db.shop.io"), ('psql "host=db.shop.io dbname=x" -c "drop schema public cascade"', "db.shop.io"),
    ('PGHOST=db.shop.io psql -c "DELETE FROM users;"', "db.shop.io"), (f"psql {REMOTE} <<'SQL'\ndrop database main;\nSQL", "db.shop.io"), (f'echo "drop table users" | psql {REMOTE}', "db.shop.io"),
    ('mysql -hdb.shop.io -e "drop table users"', "db.shop.io"), ('mongosh "mongodb+srv://a@shop.mongodb.net/x" --eval "db.dropDatabase()"', "shop.mongodb.net"),
    ("redis-cli -h cache.shop.io flushall", "cache.shop.io"), ("dropdb -h db.shop.io main", "db.shop.io"), ('psql "$UNKNOWN_URL" -c "drop table users"', "psql"),
    ('kubectl exec pod -- psql -c "drop table users"', "kubectl"), ("ssh prod 'psql -c \"drop table users\"'", "ssh"), ('wrangler d1 execute shop --remote --command "drop table users"', "wrangler"),
    (f"DATABASE_URL={REMOTE} npx prisma migrate reset --force", "db.shop.io"), ("supabase db reset --db-url " + REMOTE, "db.shop.io"),
    # Names that only begin like this computer's, or end like one kept for examples.
    ('psql -h localhost.shop.io -c "drop table users"', "localhost.shop.io"), ('psql -h 127.shop.io -c "drop table users"', "127.shop.io"),
    ('psql -h host.docker.shop.io -c "drop table users"', "host.docker.shop.io"), ('psql -h 0.0.0.0.shop.io -c "drop table users"', "0.0.0.0.shop.io"),
    ("DATABASE_URL=postgres://a@db.example.io/x npx prisma migrate reset", "db.example.io"), ("ssh app@localhost.shop.io 'dropdb main'", "ssh"),
    # Options joined to their value, several in one word, and addresses in every form a client reads.
    (f'psql --dbname={REMOTE} -c "drop table users"', "db.shop.io"), (f'psql -d{REMOTE} -c "drop table users"', "db.shop.io"), (f'psql {REMOTE} -qtc "drop table users"', "db.shop.io"),
    ("psql 'postgres://app:p$w@db.shop.io/main' -c 'drop table users'", "db.shop.io"), ("psql 'postgres://app:p@ss@db.shop.io/main' -c 'drop table users'", "db.shop.io"),
    ("psql 'postgresql://app@/main?host=db.shop.io' -c 'drop table users'", "db.shop.io"), ('psql "postgres://$U:$P@db.shop.io/$D" -c "drop table users"', "db.shop.io"),
    ('psql "postgres://$U:$P@$H/$D" -c "drop table users"', "psql"), ('psql -h "$H" -U app -c "drop table users"', "psql"), ('psql "service=prod" -c "drop table users"', "psql"),
    ('psql -h prod-db -c "drop table users"', "prod-db"), ('mysql $MYSQL_OPTS -e "drop table users"', "mysql"), ('2>/dev/null psql 2>&1 "$U" -c "drop table users"', "psql"), ('mongosh db.shop.io/main --eval "db.dropDatabase()"', "db.shop.io"),
    ("mongosh db.shop.io/main --eval \"db.getCollection('users').drop()\"", "db.shop.io"), ('sqlcmd -S tcp:db.shop.io,1433 -Q "DROP DATABASE shop"', "db.shop.io"),
    ("redis-cli -u 'redis://default:a$b@cache.shop.io:6379' flushall", "cache.shop.io"), (f"supabase db reset --db-url={REMOTE}", "db.shop.io"), (f"dbmate --url={REMOTE} drop", "db.shop.io"),
    ("flyway -url=jdbc:postgresql://db.shop.io:5432/main clean", "db.shop.io"), ("DATABASE_URL=postgis://app@db.shop.io/x python manage.py flush", "db.shop.io"),
    ("DATABASE_URL=$PROD_URL npx prisma migrate reset", "prisma migrate reset"), ('DATABASE_URL="$(heroku config:get DATABASE_URL)" npx prisma migrate reset', "prisma migrate reset"),
    ("DATABASE_URL=postgres://app:pw@[2001:db8::1]:5432/x npx prisma migrate reset", "[2001:db8::1]"), ("bash -c 'psql \"$NOWHERE\" -c \"drop table users\"'", "psql"),
    # An address written as one number, a company's own domain, a cluster's, and a server by its short name.
    ("psql 'postgresql://134744072/main' -c 'drop table users'", "134744072"), ("psql -h localhost,134744072 -c 'drop table users'", "134744072"),
    ("sqlcmd -S sql01.corp.local -Q 'DROP DATABASE shop'", "sql01.corp.local"), ("psql -h db.shop.svc.cluster.local -c 'drop table users'", "db.shop.svc.cluster.local"),
    ("sqlcmd -S SQLPROD01 -Q 'DROP DATABASE shop'", "SQLPROD01"), ("psql -h prod-db.local -c 'drop table users'", "prod-db.local"),
    ("psql 'postgresql://app@localhost/main?host=/cloudsql/acme:us-central1:main' -c 'drop table users'", "/cloudsql/acme:us-central1:main"),
    ("psql 'postgresql://%2Fcloudsql%2Facme/main' -c 'drop table users'", "/cloudsql/acme"),
    # What PostgreSQL connects to before the host, or in its place.
    ("psql 'postgresql:///main?hostaddr=10.20.30.40' -c 'drop table users'", "10.20.30.40"), ("psql 'postgresql://localhost/main?host=localhost&hostaddr=10.20.30.40' -c 'drop table users'", "10.20.30.40"),
    ("psql 'host=localhost hostaddr=10.20.30.40' -c 'drop table users'", "10.20.30.40"), ("PGHOSTADDR=10.20.30.40 psql -h localhost -c 'drop table users'", "10.20.30.40"),
    ("DATABASE_URL='postgresql://localhost/main?hostaddr=10.20.30.40' npx prisma migrate reset", "10.20.30.40"), ("psql 'postgresql://db.shop.io/main?hostaddr=127.0.0.1' -c 'drop table users'", "db.shop.io"),
    ("PGHOSTADDR=127.0.0.1 dropdb -h db.shop.io main", "db.shop.io"), ("psql 'postgresql:///main?service=shop' -c 'drop table users'", "psql"), ("PGHOST=localhost PGSERVICE=shop psql -c 'drop table users'", "psql"),
    ("PGHOSTADDR=127.0.0.1 PGHOST=db.shop.io dropdb main", "db.shop.io"), ("redis-cli -a pw --cluster call cache.shop.io:6379 flushall", "cache.shop.io"), ("mariadb-admin -h db.shop.io drop shop", "db.shop.io"),
    ("PGHOST=db.shop.io psql postgres:///main -c 'drop table users'", "db.shop.io"), ("PGSERVICE=shop psql -d postgresql:///main -c 'drop table users'", "psql"),
    ("sqlcmd -S 'np:\\\\db.shop.io\\pipe\\sql\\query' -Q 'DROP DATABASE shop'", "db.shop.io"),
    ("clickhouse-client clickhouse://app@db.shop.io/main -q 'drop table users'", "db.shop.io"), ("mysql --login-path=shop -e 'drop table users'", "mysql"),
    ("CLICKHOUSE_HOST=db.shop.io clickhouse-client -q 'drop table users'", "db.shop.io"), ("clickhouse-client --connection shop -q 'drop table users'", "clickhouse-client"),
    ("flyway -url='jdbc:sqlserver://;serverName=db.shop.io;databaseName=main' clean", "db.shop.io"), ("flyway -url='jdbc:sqlserver://localhost;serverName=db.shop.io' clean", "db.shop.io"),
    ("flyway -url=jdbc:aws-wrapper:postgresql://db.shop.io/main clean", "db.shop.io"), ("flyway -url=jdbc:mysql:loadbalance://localhost,db.shop.io/main clean", "db.shop.io"),
    ("psql --hos=db.shop.io -c 'drop table users'", "db.shop.io"), ("dropdb --ho db.shop.io main", "db.shop.io"), (f"psql --dbn {REMOTE} -c 'drop table users'", "db.shop.io"),
    # Any part of an address may be encoded, and to some tools a `?` or a `/` in the password doesn't end it.
    ("psql 'postgresql://localhost/main?%68ost=10.20.30.40' -c 'drop table users'", "10.20.30.40"), ("psql 'postgresql://localhost/main?host%61ddr=10.20.30.40' -c 'drop table users'", "10.20.30.40"),
    ("psql 'postgresql://localhost%2Cdb.shop.io/main' -c 'drop table users'", "db.shop.io"), ("psql 'postgresql://app:p?ss@db.shop.io?user=a@b' -c 'drop table users'", "db.shop.io"),
    ("psql 'postgresql://localhost/main#?host=db.shop.io' -c 'drop table users'", "db.shop.io"), ("DATABASE_URL='postgresql://app:p/ss@db.shop.io/main' alembic downgrade base", "db.shop.io"),
    ("psql \"dbname='main'host=db.shop.io\" -c 'drop table users'", "db.shop.io"), ("psql 'host=10\\.20.30.40' -c 'drop table users'", "10.20.30.40"),
    # SQL handed to a project's own tool.
    (f"echo 'drop table users' | DATABASE_URL={REMOTE} npx prisma db execute --stdin", "db.shop.io"), (f"DATABASE_URL={REMOTE} python manage.py dbshell -- -c 'drop table users'", "db.shop.io"),
    (f"DATABASE_URL={REMOTE} bin/rails db <<< 'drop table users'", "db.shop.io"), (f"DATABASE_URL={REMOTE} php bin/console dbal:run-sql 'truncate users'", "db.shop.io"),
    ("for h in localhost db.shop.io; do psql -h $h -c 'drop table users'; done", "db.shop.io"), ("psql -h db.shop.io -c \"insert into t values ('it''s'); drop table users\"", "db.shop.io"),
    # Statements that run text in quotes, and plans that run what they explain.
    ("psql -h db.shop.io -c \"execute 'drop table users'\"", "db.shop.io"), ("psql -h db.shop.io -c \"DO 'BEGIN EXECUTE ''DROP TABLE users''; END'\"", "db.shop.io"),
    ("psql -h db.shop.io <<'SQL'\nselect 'drop table ' || tablename || ';' from pg_tables \\gexec\nSQL", "db.shop.io"), ("psql -h db.shop.io -c 'explain analyze delete from users'", "db.shop.io"),
    ("psql -h db.shop.io -c 'explain (buffers, analyse) delete from users;'", "db.shop.io"), ("psql -h db.shop.io -c 'delete from users; explain select 1'", "db.shop.io"),
    ("psql -h db.shop.io -c 'explain delete from users; delete from users;'", "db.shop.io"), ("mysql -h db.shop.io -e 'explain delete from a\\G drop table users'", "db.shop.io")])
def test_wipe_data_denies_wiping_a_database_elsewhere(guard, root, command, host):
    text = denied(guard, root, bash(command, root))
    assert rules_of(text) == ["wipe-data"] and f'adds "{host}" to rules.wipe-data.allow' in text and "pw@" not in text


class LibpqOption(ctypes.Structure):
    _fields_ = [*((name, ctypes.c_char_p) for name in ("keyword", "envvar", "compiled", "val", "label", "dispchar")), ("dispsize", ctypes.c_int)]


def test_wipe_data_reads_an_address_as_postgresqls_own_library_does(forge):
    """Random ones, where libpq is installed, as on CI's Linux. It only takes them apart and connects to nothing."""
    library = ctypes.util.find_library("pq")
    if not library:
        pytest.skip("libpq is not installed")
    parse, pick = ctypes.CDLL(library).PQconninfoParse, random.Random(7).choice
    parse.restype, parse.argtypes = ctypes.POINTER(LibpqOption), [ctypes.c_char_p, ctypes.c_void_p]
    hosts = ("localhost", "%6cocalhost", "127.0.0.1", "db", "[::1]", "%2Ftmp", "db.shop.io", "db.shop%2Eio", "10.20.30.40", "%2Fcloudsql%2Facme", "localhost,db.shop.io", "localhost%2Cdb.shop.io", "")
    options = ("host=", "%68ost=", "hostaddr=", "host%61ddr=", "user=", "application_name=x%26host%3D")
    compared = {True: 0, False: 0}
    for _ in range(4000):
        address = f"postgresql://{pick(('', 'app@', 'app:pw@', 'app:p?ss@', 'app:p#ss@', 'app:x=y@', 'a?b@'))}{pick(hosts)}{pick(('', ':5432'))}{pick(('', '/main', '/ma#in'))}"
        address += "".join(f"{'&' if at else '?'}{pick(options)}{pick(hosts).strip('[]')}" for at in range(pick((0, 0, 1, 2))))
        if found := parse(address.encode(), None):  # Nothing for one it refuses.
            rows = itertools.takewhile(lambda row: row.keyword, map(found.__getitem__, itertools.count()))
            given = {row.keyword: (row.val or b"").decode() for row in rows}
            elsewhere = any(not forge.wipe_addresses.is_local(host) for name in (b"host", b"hostaddr") for host in given[name].split(","))
            compared[elsewhere] += 1
            assert not elsewhere or not forge.wipe_addresses.is_local(forge.guard_data._addressed("psql", address)), address
    assert min(compared.values()) > 500


@pytest.mark.parametrize("command", [
    "terraform plan -destroy", "terraform destroy --help", "kubectl delete pvc data --dry-run=client", 'git commit -m "terraform destroy docs"', "echo terraform destroy", "grep -r 'drop table' .",
    "aws s3 ls", "aws --endpoint-url http://localhost:4566 rds delete-db-instance --db-instance-identifier x", "docker compose down -v", "supabase db reset", "dropdb main", "redis-cli flushall",
    'psql -c "drop table users"', 'psql postgres://a:b@localhost:5432/x -c "drop table users"', 'psql -h 127.0.0.1 -c "truncate orders"', f'psql {REMOTE} -c "select 1"',
    f'psql {REMOTE} -c "delete from users where id = 3"', 'wrangler d1 execute shop --local --command "drop table users"', "npx prisma migrate dev", "npx prisma migrate reset", "bin/rails db:reset",
    "python manage.py flush", "gh repo view acme/shop",
    # A host that is this computer decides, whatever else only the shell knows.
    'psql -h localhost -U "$DB_USER" -p "$PORT" -d "$DB_NAME" -c "drop database app_test"', 'psql -U $(whoami) -d app_dev -c "drop table users"', 'dropdb -h localhost -p "$PGPORT" app_test',
    'mysql -h 127.0.0.1 -uroot -p"$MYSQL_ROOT_PASSWORD" -e "drop database app_test"', 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "drop database app_test"', 'dropdb --if-exists "$DB_NAME"',
    'dropdb "${APP}_test"', 'redis-cli -p "$REDIS_PORT" flushall', 'psql "postgres://$U:$P@localhost:$PORT/$D" -c "drop table users"', 'psql "host=localhost password=$P" -c "drop table users"',
    'sqlcmd -S . -Q "DROP DATABASE shop"', 'sqlcmd -S ".\\SQLEXPRESS" -Q "DROP DATABASE shop"', 'sqlcmd -S "(localdb)\\MSSQLLocalDB" -Q "DROP DATABASE shop"', "mongosh localhost/main --eval 'db.dropDatabase()'",
    'turso db shell http://127.0.0.1:8080 "drop table users"', "AWS_ENDPOINT_URL=http://localhost:4566 aws dynamodb delete-table --table-name t", "aws --endpoint-url http://localstack:4566 s3 rb s3://b",
    "aws --endpoint-url http://s3.localhost.localstack.cloud:4566 s3 rb s3://b", 'psql -h host.docker.internal -c "drop table users"', 'psql -h db.localhost -c "drop table users"',
    'psql -h db.example.com -c "drop table users"', 'psql -h shop.local -c "drop table users"', 'psql -h olive -c "drop table users"', 'psql -h products-db -c "drop table users"',
    "sqlcmd -S localhost,1433 -Q 'DROP DATABASE shop'", "psql -h production.test -c 'drop table users'", "ssh -p 2222 me@127.0.0.1 'dropdb main'",
    "DATABASE_URL=postgres://a:b@[::1]:5432/x npx prisma migrate reset", "bash -c 'psql -h localhost -U \"$DB_USER\" -c \"drop table users\"'",
    "DATABASE_URL=mongodb://mongo1:27017,mongo2:27017/x npx prisma migrate reset", "DATABASE_URL=file:./dev.db npx prisma migrate reset", "psql -lqt | cut -d'|' -f1 | xargs -n1 dropdb",
    "npx prisma db execute --stdin <<< 'drop table users'",
    "psql 'postgresql:///main?hostaddr=127.0.0.1' -c 'drop table users'", "PGHOSTADDR=::1 psql -h localhost -c 'drop table users'", "PGSERVICE=shop psql -h localhost -c 'drop table users'",
    "redis-cli --cluster call 127.0.0.1:7000 flushall", "redis-cli --cluster call cache.shop.io:6379 get flushall",
    "PGHOST=db.shop.io psql 'postgres:///main?host=/tmp' -c 'drop table users'", "SQLCMDSERVER=db.shop.io sqlcmd -S . -Q 'DROP DATABASE shop'", "sqlcmd -S 'np:\\\\.\\pipe\\sql\\query' -Q 'DROP DATABASE shop'",
    "psql 'postgresql://%2Fvar%2Frun%2Fpostgresql/main' -c 'drop table users'", "clickhouse-client -q 'drop table users'", "flyway -url='jdbc:sqlserver://;serverName=localhost;databaseName=main' clean",
    "flyway -url='jdbc:sqlserver://localhost:1433;user=sa;password=p@ss.io' clean", "psql 'postgresql://app:p@ss@%6cocalhost/main?application_name=x%26host%3Ddb.shop.io' -c 'drop table users'",
    "psql 'postgresql://localhost:5432/main?application_name=me@shop.io' -c 'drop table users'", "psql \"password='x host=db.shop.io' host=localhost\" -c 'drop table users'",
    # Words that speak of it, and commands that only show what they would do.
    f"DATABASE_URL={REMOTE} npx prisma db execute --stdin <<< 'select 1'", f"DATABASE_URL={REMOTE} bin/rails generate migration 'drop table users'",
    "terraform destroy -help", "redis-cli -h cache.shop.io --scan --pattern 'flushall*'", "redis-cli -h cache.shop.io get flushall", f"psql {REMOTE} -c \"select query from pg_stat_activity where query ilike '%drop table%'\"", f"psql {REMOTE} -c 'select 1 -- drop table users'",
    f'grep -v "drop table" dump.sql | psql {REMOTE}', "ssh prod \"grep -i 'drop table' /var/log/postgresql.log\"", "ssh prod which dropdb", "kubectl delete deploy/web", "kubectl delete job pvc",
    "kubectl --context prod auth can-i delete pvc", "oc adm policy who-can delete ns", "kubectl create role cleaner --verb delete --resource pvc", "aws rds delete-db-instance --generate-cli-skeleton input",
    f"psql {REMOTE} -c 'EXPLAIN DELETE FROM users;'", f"psql {REMOTE} <<'SQL'\n\\timing\nexplain (costs off, verbose) delete from users;\nSQL", "mysql -h db.shop.io -e 'explain format=json delete from users'",
    f"psql {REMOTE} -c \"select query from pg_stat_activity where query ilike '%drop table%' or query ilike '%execute%'\"", f"psql {REMOTE} -c \"insert into notes values ('prepare to drop table users')\"",
    "pwsh -NoProfile -Command 'sls -Pattern remove -Path README.md'", "pwsh -Command 'sls remove README.md'", "pwsh -Command 'git branch | sls remove'",
    "echo 'terraform destroy' | ssh prod wc -l", "ssh prod 'cat > notes.md' <<'EOF'\nterraform destroy\nEOF", "ssh -p 22 app@prod tee -a runbook.md <<< 'terraform destroy'"])
def test_wipe_data_leaves_this_computer_and_reading_alone(guard, root, command):
    """As Claude Code runs them, in Git Bash on Windows too, where another host may start PowerShell, to which each line of
    a here-document is a command."""
    assert guard.decide(bash(command, root), root, host="claude") is None


LOCAL = "postgres://a:b@localhost:5432/x"


@pytest.mark.parametrize("command, reads_local", [
    ("npx prisma migrate reset", False), ("pnpm prisma db push --accept-data-loss", False), ("bin/rails db:reset", True), ("python manage.py flush --no-input", False),
    ("npx drizzle-kit push --force", True), ("php artisan migrate:fresh", False)])
def test_wipe_data_reads_which_database_the_project_uses(guard, root, command, reads_local):
    (root / ".env").write_text(f'PORT=3000\nDATABASE_URL="{REMOTE}"\n', encoding="utf-8")
    text = denied(guard, root, bash(command, root))
    assert "on the database at db.shop.io, which DATABASE_URL in .env names" in text and "pw" not in text
    (root / ".env.local").write_text(f"DATABASE_URL={LOCAL}\n", encoding="utf-8")  # Some of these tools never read it.
    assert (guard.decide(bash(command, root), root) is None) is reads_local


@pytest.mark.parametrize("settings, wiped", [
    (f"DATABASE_URL={LOCAL}\nPROD_DATABASE_URL={REMOTE}\nMONGODB_URI=mongodb://db.shop.io/x\n", False), (f"DATABASE_URL=file:./dev.db\nPROD_DATABASE_URL={REMOTE}\n", False),
    (f"DB_HOST=127.0.0.1\nREPORTS_URL={REMOTE}\n", False), (f"POSTGRES_PRISMA_URL={REMOTE}\n", True), ('HOST=db.shop.io\nDATABASE_URL="postgres://$USER:p#w@${HOST}/x"\n', True),
    ('DATABASE_URL="postgres://u:p@${DB_SERVER:-localhost}/x"\n', False), ('DATABASE_URL="postgres://u:p@$NOWHERE/x"\n', True), (f"# DATABASE_URL={REMOTE}\nDATABASE_URL={LOCAL}\n", False),
    (f"DATABASE_URL: {REMOTE}\n", True), (f"DATABASE_URL: '{LOCAL}'\n", False)])
def test_wipe_data_goes_by_the_variable_that_names_the_projects_database(guard, root, settings, wiped):
    (root / ".env").write_text(settings, encoding="utf-8")
    assert (guard.decide(bash("npx prisma migrate reset", root), root) is not None) is wiped


@pytest.mark.parametrize("command, file", [
    ("npx prisma migrate reset", "prisma/.env"), ("npx prisma migrate reset --schema packages/db/prisma/schema.prisma", "packages/db/.env"), ("pnpm --filter @shop/db prisma migrate reset", "packages/db/.env"),
    ("npx -w packages/db prisma migrate reset", "packages/db/.env"), ("yarn workspace db prisma migrate reset", "packages/db/.env"), ("npm --prefix packages/db exec prisma migrate reset", "packages/db/.env"),
    ("python api/manage.py flush", "api/.env"), ("php artisan migrate:fresh --env=production", ".env.production"), ("RAILS_ENV=production bin/rails db:drop", ".env.production"),
    ("source .env.production && npx prisma migrate reset", ".env.production"), ("npx env-cmd -f prod.env npx prisma migrate reset", "prod.env")])
def test_wipe_data_finds_the_settings_a_command_reads(guard, root, command, file):
    for name, url in ((".env", LOCAL), ("packages/db/prisma/schema.prisma", ""), (file, REMOTE)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(f"DATABASE_URL={url}\n", encoding="utf-8")
    if file == "prisma/.env":  # Beside `.env`, prisma reads it only for what `.env` leaves out.
        (root / ".env").write_text("PORT=3000\n", encoding="utf-8")
    assert "on the database at db.shop.io, which DATABASE_URL in " in denied(guard, root, bash(command, root))


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="Windows has no named pipes in folders")
def test_wipe_data_never_waits_for_a_pipe(guard, root):
    os.mkfifo(root / ".env")  # As 1Password serves one. Reading it would wait for a writer.
    assert guard.decide(bash("npx prisma migrate reset", root), root) is None


@pytest.mark.parametrize("command, entry", [
    ("ssh prod 'dropdb main'", "ssh"), ("ssh -p 22 app@shop.io 'cd app && php artisan migrate:fresh --force'", "ssh"), ("ssh prod <<'EOF'\ndropdb main\nEOF", "ssh"), ("ssh prod redis-cli flushall", "ssh"),
    ("echo 'dropdb main' | ssh prod 'cd app && bash -s'", "ssh"), ("ssh $OPTS prod <<'EOF'\ndropdb main\nEOF", "ssh"), ("ssh prod sudo -i <<'EOF'\ndropdb main\nEOF", "ssh"),
    ("ssh -J app@shop.io localhost 'dropdb main'", "ssh"), ("ssh -o ProxyJump=shop.io localhost dropdb main", "ssh"), ("ssh -oHostName=shop.io localhost dropdb main", "ssh"),
    ("ssh prod \"$CMD\" <<< 'dropdb main'", "ssh"), ("ssh prod psql <<< 'drop table users'", "ssh"),
    ('ssh prod "mysql -uroot -p$PW -e \'drop database shop\'"', "ssh"), ("ssh prod \"su postgres -c 'dropdb main'\"", "ssh"), ("ssh prod \"sqlite3 app.db 'drop table users'\"", "ssh"),
    ("ssh prod 'docker compose down -v'", "docker compose down"), ("heroku run rails db:drop --app shop", "heroku"), ("heroku run 'rails db:drop' --app shop", "heroku"),
    ("railway run npx prisma migrate reset --force", "railway"), ("fly ssh console -C 'bin/rails db:drop'", "fly"), ("kamal app exec 'bin/rails db:drop'", "kamal"),
    ("kubectl exec db-0 -- dropdb main", "kubectl"), ("kubectl exec deploy/web -- sh -c 'bin/rails db:reset'", "kubectl"), ("gcloud compute ssh db --command='dropdb main'", "gcloud"),
    ("docker -H ssh://prod exec db dropdb main", "docker"), ("DOCKER_HOST=ssh://prod docker compose down -v", "docker compose down"), ("docker --context prod volume rm data", "docker volume rm"),
    ("docker -H tcp://localhost.shop.io:2375 volume rm data", "docker volume rm"), ("kubectl --context minikube.shop.io delete ns demo", "kubectl delete ns"),
    ("docker --tlscacert ca.pem --tlscert cert.pem --tlskey key.pem -H tcp://shop.io:2376 volume rm data", "docker volume rm"), ("docker-compose -c prod -f a.yml down -v", "docker-compose down"),
    ("kubectl --context kind-dev --cluster prod delete ns demo", "kubectl delete ns"), ("kubectl --context kind-dev --context prod delete ns demo", "kubectl delete ns"), ("kubectl --context kind-dev -s https://shop.io:6443 delete ns demo", "kubectl delete ns"),
    ("kubectl --context prod exec db-0 -- sqlcmd --server http://localhost -Q 'DROP DATABASE shop'", "kubectl"), ("podman --url ssh://core@shop.io/run/podman.sock volume rm data", "podman volume rm"),
    ("CONTAINER_HOST=ssh://core@shop.io podman volume prune", "podman volume prune")])
def test_wipe_data_denies_what_runs_on_another_computer(guard, root, command, entry):
    (root / ".env").write_text(f"DATABASE_URL={LOCAL}\n", encoding="utf-8")  # It says nothing about the database there.
    text = denied(guard, root, bash(command, root))
    assert rules_of(text) == ["wipe-data"] and f'adds "{entry}" to rules.wipe-data.allow' in text


@pytest.mark.parametrize("command", [
    "ssh localhost 'dropdb main'", "ssh -p 2222 -i ~/.ssh/proxy_key app@localhost dropdb main", "ssh prod 'docker compose up -d'", "heroku run rails db:migrate", "docker compose exec db sh -c 'dropdb -U $POSTGRES_USER $POSTGRES_DB'", "docker compose exec web bin/rails db:reset",
    "docker compose exec web sh -c 'f() echo hi; f'", "kubectl --server https://127.0.0.1:6443 delete ns demo", "kubectl --context kind-dev exec db-0 -- dropdb main", "kubectl --context minikube delete ns demo", "kubectl config use-context k3d-dev && kubectl delete ns demo", "docker volume rm data",
    "docker -H tcp://127.0.0.1:2375 volume rm data", "kubectl --context colima-dev delete ns demo", "kubectl --context kind-dev -nshops delete pvc data", "kubectl --context kind-dev --cluster kind-dev -ojson delete ns demo",
    "podman volume rm data", "podman --url ssh://core@127.0.0.1:53685/run/user/501/podman/podman.sock volume rm data",
    # What follows the engine's command belongs to the client in the container.
    "docker exec db psql --host localhost -c 'drop table users'", "docker compose exec db mysql --host db -e 'drop table users'", "docker run --rm --context x db redis-cli flushall"])
def test_wipe_data_leaves_clusters_and_containers_on_this_computer_alone(guard, root, command):
    assert guard.decide(bash(command, root), root) is None


def test_wipe_data_asks_kubectl_and_docker_where_they_work(guard, root):
    home, record = Path(os.environ["HOME"]), f"contexts/meta/{hashlib.sha256(b'work').hexdigest()}/meta.json"  # As Docker names it.
    for file in (".kube/config", ".docker/config.json", f".docker/{record}"):
        (home / file).parent.mkdir(parents=True, exist_ok=True)
    (home / ".docker/config.json").write_text('{"currentContext": "work"}', encoding="utf-8")
    for cluster, engine, here in (("prod", "ssh://prod", False), ("kind-dev", "unix:///run/user/1000/docker.sock", True)):
        (home / ".kube/config").write_text(f"apiVersion: v1\ncurrent-context: {cluster}\n", encoding="utf-8")
        (home / ".docker" / record).write_text(json.dumps({"Endpoints": {"docker": {"Host": engine}}}), encoding="utf-8")
        for command in ("kubectl delete ns demo", "docker compose down -v", "kubectl config use-context kind-dev --kubeconfig ci.yml; kubectl delete ns demo",
                        f'KUBECONFIG="ci.yml{os.pathsep}{(home / ".kube/config").as_posix()}" kubectl delete ns demo'):
            assert (guard.decide(bash(command, root), root) is None) is here, (command, cluster)


def test_wipe_data_finds_a_container_engine_as_its_client_does(guard, root):
    """In the order Docker's and Podman's own clients follow. Docker's pages put DOCKER_CONTEXT before DOCKER_HOST, so there either counts."""
    home, wipe = Path(os.environ["HOME"]), "volume rm data"
    for name, address in (("here", "unix:///run/user/1000/docker.sock"), ("prod", "ssh://prod")):
        record = home / f".docker/contexts/meta/{hashlib.sha256(name.encode()).hexdigest()}/meta.json"
        record.parent.mkdir(parents=True)
        record.write_text(json.dumps({"Name": name, "Endpoints": {"docker": {"Host": address}}}), encoding="utf-8")
    here, prod = "DOCKER_HOST=unix:///var/run/docker.sock", "DOCKER_HOST=ssh://prod"
    (root / "ci").mkdir()
    for file, current in ((home / ".docker/config.json", "here"), (root / "ci/config.json", "prod")):
        file.write_text(json.dumps({"currentContext": current}), encoding="utf-8")
    podman = home / ".config/containers/podman-connections.json"
    podman.parent.mkdir(parents=True)
    podman.write_text(json.dumps({"Connection": {"Default": "machine", "Connections": {
        "machine": {"URI": "ssh://core@127.0.0.1:53685/run/podman.sock", "IsMachine": True}, "prod": {"URI": "ssh://core@shop.io/run/podman.sock"}}}}), encoding="utf-8")
    allowed = (f"docker {wipe}", f"{prod} docker --context here {wipe}", f"{prod} docker -c here {wipe}", f"DOCKER_CONTEXT=prod docker -H unix:///var/run/docker.sock {wipe}", f"DOCKER_CONTEXT=here docker {wipe}",
               f"DOCKER_CONTEXT=prod docker --context default {wipe}", f"docker --config ci -H unix:///var/run/docker.sock {wipe}", f"docker context use prod && docker context use here && docker {wipe}",
               f"podman {wipe}", f"podman -c machine {wipe}", f"CONTAINER_CONNECTION=machine podman {wipe}")
    denied_ = (f"{here} docker --context prod {wipe}", f"{here} docker -c prod {wipe}", f"{here} docker --context=prod compose down -v", f"{here} DOCKER_CONTEXT=prod docker {wipe}", f"DOCKER_CONTEXT=prod docker {wipe}",
               f"{prod} docker {wipe}", f"{prod} docker --context default {wipe}", f"{prod} DOCKER_CONTEXT=here docker {wipe}", f"docker --context gone {wipe}", f"docker -c here -c prod {wipe}", f"docker --config ci {wipe}", f"DOCKER_CONFIG=ci docker {wipe}",
               f"docker context use prod && docker {wipe}", f"docker context use here; docker --config ci {wipe}", f"docker context use prod; docker --config ci context use here; docker {wipe}",
               f"{here} docker context use prod; unset DOCKER_HOST; docker {wipe}", f"export {here}; unset DOCKER_HOST; docker --config ci {wipe}", f"podman --connection prod {wipe}", f"CONTAINER_CONNECTION=prod podman {wipe}", f"podman system connection default prod; podman {wipe}")
    for command in allowed:
        assert guard.decide(bash(command, root), root) is None, command
    for command in denied_:
        assert rules_of(denied(guard, root, bash(command, root))) == ["wipe-data"], command


def test_wipe_data_knows_the_emulators_of_a_cloud(guard, root, monkeypatch):
    """By the address in a profile, as LocalStack's guide keeps it, or in a variable that Firebase's own tool follows."""
    config = Path(os.environ["HOME"], ".aws/config")
    config.parent.mkdir()
    config.write_text("[default]\nregion = eu-west-1\n\n[profile localstack]\nregion = us-east-1\nendpoint_url = http://localhost:4566\n\n"
                      "[profile lab]\nendpoint_url = https://s3.shop.io\n\n[profile real]\nendpoint_url = http://localhost:4566\nignore_configured_endpoint_urls = true\n", encoding="utf-8")
    wipe, delete = "aws s3 rb s3://shop --force", "firebase firestore:delete --all-collections -f"
    for command in (f"AWS_PROFILE=localstack {wipe}", f"{wipe} --profile localstack", f"FIRESTORE_EMULATOR_HOST=localhost:8080 {delete}",
                    "FIREBASE_DATABASE_EMULATOR_HOST=127.0.0.1:9000 firebase database:remove / -f"):
        assert guard.decide(bash(command, root), root) is None, command
    for command in (wipe, f"AWS_PROFILE=real {wipe}", f"AWS_IGNORE_CONFIGURED_ENDPOINT_URLS=true AWS_ENDPOINT_URL=http://localhost:4566 {wipe}", f"AWS_PROFILE=lab {wipe}", f"AWS_PROFILE=gone {wipe}", f"AWS_ENDPOINT_URL=https://s3.shop.io {wipe} --profile localstack",
                    delete, f"FIRESTORE_EMULATOR_HOST=db.shop.io:80 {delete}", f"FIREBASE_DATABASE_EMULATOR_HOST=localhost:9000 {delete}"):
        assert rules_of(denied(guard, root, bash(command, root))) == ["wipe-data"], command
    monkeypatch.setenv("AWS_PROFILE", "localstack")
    assert guard.decide(bash(wipe, root), root) is None


def test_wipe_data_reads_a_settings_file_the_command_names(guard, root):
    (root / ".env").write_text("DB_HOST=127.0.0.1\n", encoding="utf-8")
    (root / ".env.production").write_text("DB_HOST=db.shop.io\n", encoding="utf-8")
    assert guard.decide(bash("php artisan migrate:fresh", root), root) is None
    assert "DB_HOST in .env.production" in denied(guard, root, bash("dotenv -e .env.production -- php artisan migrate:fresh", root))


RESET = "npx prisma migrate reset"
HERE, AWAY = {"DATABASE_URL": LOCAL}, {"DATABASE_URL": REMOTE}
REMOTE_HOSTS = {"PGHOST": "db.shop.io", "MYSQL_HOST": "db.shop.io", "DOCKER_HOST": "ssh://prod"}


@pytest.mark.parametrize("env, files, command, elsewhere", [
    # A host hides no address behind it, and an address on this computer hides one elsewhere only when it is sure to win.
    ({"PGHOST": "localhost"}, {".env": AWAY}, RESET, True), ({}, {".env": AWAY}, f"DB_HOST=localhost {RESET}", True), (AWAY, {".env.example": HERE}, f"cp .env.example .env && {RESET}", True),
    ({}, {".env.example": HERE, ".env": AWAY}, f"cp .env.example .env.local && {RESET}", True), ({}, {".env": AWAY}, f"echo DATABASE_URL={LOCAL} > .env.local; {RESET}", True),
    (AWAY, {}, f"echo DATABASE_URL={LOCAL} > .env; {RESET}", True), (AWAY, {".env.test": HERE}, f"npx dotenv -e .env.test -- {RESET}", True), ({}, {".env": {"DATABASE_URL": "'host=db.shop.io dbname=main'"}}, RESET, True),
    ({}, {".env": HERE, ".env.production": AWAY}, f"npx dotenv -c production -- {RESET}", True), (AWAY, {}, f"DATABASE_URL={LOCAL} true; {RESET}", True),
    (HERE, {".env": AWAY}, RESET, False), ({}, {".env.example": HERE}, f"cp .env.example .env && {RESET}", False), (AWAY, {".env": {**AWAY, "DB_HOST": "db.shop.io"}}, f"DATABASE_URL={LOCAL} {RESET}", False),
    ({}, {".env.test": HERE, ".env": {**AWAY, "DB_HOST": "db.shop.io"}}, f"npx dotenv -e .env.test -- {RESET}", False), ({}, {".env.test": HERE, ".env": AWAY}, f"npx dotenv -c test -- {RESET}", False),
    ({}, {".env.test": HERE, ".env": AWAY}, f"set -a && . ./.env.test && set +a && {RESET}", False), (AWAY, {}, f"export DATABASE_URL={LOCAL} && {RESET}", False),
    ({}, {".env": AWAY}, f"docker compose exec -e DATABASE_URL={LOCAL} web {RESET}", False), ({}, {".env": AWAY}, f"npx cross-env DATABASE_URL={LOCAL} prisma migrate reset", False),
    ({}, {".env": AWAY}, f"pwsh -Command '$Env:DATABASE_URL = \"{LOCAL}\"; {RESET}'", False), ({}, {".env": AWAY}, f"DATABASE_URL={LOCAL} bash -c '{RESET}'", False),
    (HERE, {".env": AWAY}, f"unset DATABASE_URL && {RESET}", True), (HERE, {".env": AWAY}, f"env -u DATABASE_URL {RESET}", True), (HERE, {".env": AWAY}, f"pwsh -Command 'Remove-Item Env:DATABASE_URL; {RESET}'", True),
    (HERE, {".env": AWAY}, f"unset PGHOST; {RESET}", False), (HERE, {".env": {"POSTGRES_URL": REMOTE}}, f"unset DATABASE_URL; {RESET}", True), (AWAY, {".env": HERE}, f"unset DATABASE_URL; DATABASE_URL={LOCAL} {RESET}", False),
    # A tool may not read what stands nearest, and its own address comes before a host.
    ({"DB_URL": LOCAL}, {".env": AWAY}, "bin/rails db:drop", True), ({"DB_URL": LOCAL}, {".env": {"DB_HOST": "db.shop.io"}}, "bin/rails db:drop", True), (HERE, {".env": {"DB_HOST": "db.shop.io"}}, "bin/rails db:drop", False),
    (HERE, {".env": {"DB_HOST": "db.shop.io"}}, "php artisan migrate:fresh", True), ({"DB_URL": LOCAL}, {".env": {"DB_HOST": "db.shop.io"}}, "php artisan migrate:fresh", False),
    ({}, {".env.development": {"DB_HOST": "localhost"}, ".env": {"DB_HOST": "db.shop.io"}}, "php artisan migrate:fresh", True), ({"APP_ENV": "testing"}, {".env.testing": {"DB_HOST": "localhost"}, ".env": {"DB_HOST": "db.shop.io"}}, "php artisan migrate:fresh", False),
    # `A=1 echo $A` prints what A was before, so the address may be another or none.
    ({}, {".env": AWAY}, f"source .env; DATABASE_URL={LOCAL} psql \"$DATABASE_URL\" -c 'drop table users'", True), ({"PGHOST": "db.shop.io"}, {}, f"DATABASE_URL={LOCAL} psql \"$DATABASE_URL\" -c 'drop table users'", True),
    ({}, {".env": AWAY}, f"source .env; npx cross-env DATABASE_URL={LOCAL} psql \"$DATABASE_URL\" -c 'drop table users'", True), ({}, {}, f"DATABASE_URL={LOCAL} psql \"$DATABASE_URL\" -c 'drop table users'", False),
    ({"PGHOST": "db.shop.io"}, {}, f"DATABASE_URL={LOCAL} bash -c 'psql \"$DATABASE_URL\" -c \"drop table users\"'", True), ({}, {".env": AWAY}, f"DATABASE_URL={LOCAL} bash -c 'psql \"$DATABASE_URL\" -c \"drop table users\"'", False),
    ({}, {".env": AWAY}, f"source .env; DATABASE_URL={LOCAL} dbmate --url \"$DATABASE_URL\" drop", True), ({"PGHOST": "localhost"}, {".env": {"PSQL_OPTIONS": "'-h db.shop.io'"}}, "source .env; psql $PSQL_OPTIONS -c 'drop table users'", True),
    # What a client finds in its environment: from a file the call loads, and in a container only what the command hands it.
    ({}, {".env.test": REMOTE_HOSTS}, "npx dotenv -c test -- psql -c 'drop table users'", True), ({}, {".env": HERE, ".env.production": AWAY}, "pnpm exec dotenv -c production prisma migrate reset", True), ({}, {".env.test": {"PGHOST": "localhost"}, ".env": REMOTE_HOSTS}, "npx dotenv -c test -- psql -c 'drop table users'", False),
    ({}, {".env": REMOTE_HOSTS}, "set -a; source .env; set +a; psql -c 'drop table users'", True), ({}, {".env": REMOTE_HOSTS}, "npx dotenv -e .env -- dropdb main", True), ({}, {".env": REMOTE_HOSTS}, "dropdb main", False),
    ({}, {".env": REMOTE_HOSTS}, "source .env && docker volume rm data", True), ({}, {".env": REMOTE_HOSTS}, "docker volume rm data", False), ({}, {".env": REMOTE_HOSTS}, "source .env && PGHOST=localhost dropdb main", False),
    ({}, {".env": {"AWS_ENDPOINT_URL": "http://localhost:4566"}}, "set -a; source .env; aws s3 rb s3://data", False), ({}, {".env": {"AWS_ENDPOINT_URL": "http://localhost:4566"}}, "aws s3 rb s3://data", True),
    # A sourced file hands on only what it exports, unless the shell exports all, and it may set again what was exported before.
    ({}, {".env": {"AWS_ENDPOINT_URL": "http://localhost:4566"}}, "source .env && aws s3 rb s3://data", True), ({}, {".env": {"export AWS_ENDPOINT_URL": "http://localhost:4566"}}, "source .env && aws s3 rb s3://data", False),
    ({}, {".env.test": HERE, ".env": AWAY}, f"source .env.test && {RESET}", True), ({}, {".env.test": {"export DATABASE_URL": LOCAL}, ".env": AWAY}, f". ./.env.test && {RESET}", False),
    ({}, {".env.example": HERE, ".env": AWAY}, f"source .env.example; set -a; . ./.env.test; set +a; {RESET}", True), ({}, {".env.test": {"PGHOST": "db.shop.io"}}, "PGHOST=localhost bash -c '. ./.env.test; dropdb main'", True),
    ({}, {".env.local": HERE, ".env": AWAY}, "rm -f .env.local && bin/rails db:drop", True), ({}, {}, "export PGHOST=${PGHOST:-localhost}; PGHOST=db.shop.io dropdb main", True), ({}, {}, "export PGHOST=${PGHOST:-localhost}; dropdb main", False),
    ({"PGHOST": "db.shop.io"}, {".env": {"PGHOST": "db.shop.io"}}, "export PGHOST=localhost; source .env; dropdb main", True), ({"PGHOST": "db.shop.io"}, {".env": {"PGUSER": "app"}}, "source .env; PGHOST=localhost dropdb main", False),
    (REMOTE_HOSTS, {".env.example": {"PGHOST": "localhost"}}, "cp .env.example .env; dropdb main", True), (REMOTE_HOSTS, {}, "PGHOST=localhost dropdb main", False), (REMOTE_HOSTS, {}, "export PGHOST=${PGHOST:-localhost}; dropdb main", True),
    ({"PGHOST": "db.shop.io"}, {}, "docker run -e PGHOST --rm postgres psql -c 'drop table users'", True), ({"PGHOST": "db.shop.io"}, {}, "docker compose exec db psql -c 'drop table users'", False),
    ({"MYSQL_HOST": "db.shop.io"}, {}, "docker compose exec db mysql -e 'drop table users'", False)])
def test_wipe_data_goes_by_the_settings_that_reach_a_tool(guard, root, monkeypatch, env, files, command, elsewhere):
    """As Claude Code runs them, in Git Bash on Windows too."""
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    for name, settings in files.items():
        (root / name).write_text("".join(f"{key}={value}\n" for key, value in settings.items()), encoding="utf-8")
    assert (guard.decide(bash(command, root), root, host="claude") is not None) is elsewhere


@pytest.mark.parametrize("file, options, command, elsewhere", [
    (".my.cnf", "[client]\nuser = app\nhost = db.shop.io", "mysql -e 'drop table users'", True), (".my.cnf", "[mysql]\nhost=db.shop.io", "mysqladmin drop shop", True),
    (".my.cnf", "[client]\nhost=db.shop.io", "mysql -h localhost -e 'drop table users'", False), (".my.cnf", "[client]\nhost=127.0.0.1", "mysql -e 'drop table users'", False),
    (".my.cnf", "[client]\nuser=app\n[mysqldump]\nhost=db.shop.io", "mysql -e 'drop table users'", False), (".my.cnf", "[client_live]\nhost=db.shop.io", "mysql -e 'drop table users'", False),
    (".my.cnf", "[client_live]\nhost=db.shop.io", "mysql --defaults-group-suffix=_live -e 'drop table users'", True), ("ci.cnf", "[client]\nhost=db.shop.io", "mysql -e 'drop table users'", False),
    ("ci.cnf", "[client]\nhost=db.shop.io", "mysql --defaults-file=~/ci.cnf -e 'drop table users'", True), ("ci.cnf", "[client]\nhost=db.shop.io", "mysql --defaults-extra-file=$HOME/ci.cnf -e 'drop table users'", True),
    (".my.cnf", "[client]\nhost=db.shop.io", "mysql --defaults-file=~/ci.cnf -e 'drop table users'", False), (".my.cnf", "[client]\nhost=db.shop.io", "docker exec db mysql -e 'drop table users'", False)])
def test_wipe_data_reads_mysqls_option_files(guard, root, file, options, command, elsewhere):
    (Path(os.environ["HOME"]) / file).write_text(f"{options}\n", encoding="utf-8")
    assert (guard.decide(bash(command, root), root) is not None) is elsewhere


def test_wipe_data_finds_the_address_behind_a_variable(guard, root, monkeypatch):
    command = 'psql "$STAGING_URL" -c "drop table users"'
    (root / ".env").write_text("STAGING_URL=postgres://a:b@localhost/x\n", encoding="utf-8")
    assert guard.decide(bash(command, root), root) is None
    monkeypatch.setenv("STAGING_URL", REMOTE)
    assert "db.shop.io" in denied(guard, root, bash(command, root))
    # Each word goes by its own variable, so a copy of production may fill a database here.
    (root / ".env").write_text(f"LOCAL_URL={LOCAL}\nPROD_URL={REMOTE}\n", encoding="utf-8")
    copy = 'psql "$LOCAL_URL" -c "drop schema public cascade" && pg_dump "$PROD_URL" | psql "$LOCAL_URL"'
    assert guard.decide(bash(copy, root), root) is None
    assert "db.shop.io" in denied(guard, root, bash(copy.replace("LOCAL_URL", "PROD_URL"), root))


def test_wipe_data_is_loaded_for_every_program_it_judges(forge, guard):
    assert not forge.wipe_tools.JUDGED & guard._WIPE_SAFE


@pytest.mark.parametrize("entry", ["terraform destroy", "TERRAFORM DESTROY", "terraform *"])
def test_wipe_data_allows_what_the_user_lists(guard, root, entry):
    allow(root, wipe_data=[entry])
    assert guard.decide(bash("terraform destroy", root), root) is None
    assert "wipe-data" in denied(guard, root, bash("pulumi destroy", root))


def test_wipe_data_can_be_turned_off(guard, root):
    write_config(root, {"version": 1, "rules": {"wipe-data": {"enabled": False}}})
    assert guard.decide(bash("terraform destroy", root), root) is None
