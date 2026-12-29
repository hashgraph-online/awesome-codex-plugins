"""The tools that can wipe data and the words that make them: clouds, clusters, database clients and migration tools."""

from __future__ import annotations

from typing import NamedTuple

from .shell_reader import ShellReader

# Programs that run the command named after them, here or in the place they work on.
CONTAINERS = frozenset({"docker", "docker-compose", "podman"})
ENGINE_COMMANDS = frozenset({"compose", "container", "down", "exec", "run", "system", "volume"})  # Before these stand the engine's own options.
PLACES = frozenset({"aws", "dokku", "fly", "flyctl", "gcloud", "heroku", "kamal", "railway"})  # These work on their own computers.
RUNNERS = frozenset({*"""npm pnpm yarn bun doppler infisical op dotenv dotenvx env-cmd cross-env mise asdf poetry uv pipenv bundle chamber aws-vault
    direnv symfony sail ddev lando herd su py python php ruby node ssh kubectl oc""".split(), *CONTAINERS, *PLACES,
                     *ShellReader.WRAPPERS, *ShellReader.SHELLS, ""})  # And one only the shell knows, as in `$RUN psql`.
KEPT = r"ns|namespaces?|pvc?s?|persistentvolume(?:claim)?s?|statefulsets?|sts"  # The kinds of a cluster that hold data.
_POSTGRES = "-U --username -u --user -p --port -c --command -f --file -v --set --variable -o --output -L --log-file -P --pset -F -R -T"
_LIBPQ = "PGSERVICE PGHOST PGHOSTADDR"
MYSQL_OPTIONS = "-u --user -p -P --port -D --database -e --execute -S --socket --protocol --defaults-file --defaults-extra-file"
NICKNAMES = frozenset({"--login-path", "--connection"})  # Options that name a server only the client's own files know.


class Wipe(NamedTuple):
    """What a tool does to destroy something, by its words and the options it needs for it."""
    does: str
    options: str = ""


class Client(NamedTuple):
    """How a database client learns its server: from options that name it, from options that may hold a whole address and, where `words`
    is set, from its other words, or from the first of its variables that is set. What its other options with a value hold says nothing
    about it."""
    host: str
    address: str = ""
    values: str = ""
    variable: str = ""
    words: bool = False


def _by_tool(kind: type, *rows: tuple) -> dict[str, list]:
    found: dict[str, list] = {}
    for names, *row in rows:
        for name in names.split("|"):
            found.setdefault(name, []).append(kind(*row))
    return found


# What these destroy lives elsewhere, whatever this project's settings say.
CLOUD: dict[str, list[Wipe]] = _by_tool(
    Wipe, ("terraform|tofu|terragrunt", "destroy"), ("terraform|tofu|terragrunt", "apply", "--?destroy"), ("pulumi", "destroy|down|dn"),
    ("cdk|cdktf", "destroy"), ("sst|serverless|sls", "remove"), ("sam", "delete"), ("azd", "down"), ("eksctl", "delete cluster"),
    ("aws", r"(?:rds|redshift|docdb|neptune|elasticache|efs|fsx|backup) delete-\S+|dynamodb delete-(?:table|backup)|s3 rb"
            r"|s3api delete-(?:bucket|objects)|ec2 (?:delete-(?:volume|snapshot)|terminate-instances)|cloudformation delete-stack"
            r"|eks delete-cluster|kms schedule-key-deletion"),
    ("aws", "s3 rm", "--recursive"),
    ("gcloud", r"(?:sql (?:instances|databases|backups)|projects|storage buckets|firestore databases|spanner (?:instances|databases)"
               r"|bigtable (?:instances|tables)|compute (?:disks|snapshots|instances)|container clusters) delete"),
    ("gcloud", "storage rm", "-r|-R|--recursive"), ("gsutil", "rb"), ("gsutil", "rm", "-r|-R|-a"), ("bq", "rm"),
    ("az", r"(?:group|aks|sql (?:db|server)|storage (?:account|container)|cosmosdb|postgres \S+|mysql \S+|disk|snapshot|vm) delete"),
    ("kubectl|oc", f"delete (?:{KEPT})"), ("kubectl|oc", "delete", "--all"), ("railway", "volume delete"),
    ("fly|flyctl", "(?:apps?|volumes?|vol|postgres|pg|mpg) destroy"), ("heroku", "pg:reset|apps:destroy|addons:destroy"),
    ("neon|neonctl", "(?:projects?|branch(?:es)?|databases?) delete"), ("turso", "(?:db|group) destroy"),
    ("pscale", "(?:database|branch) delete"), ("supabase", "projects delete"), ("supabase", "db reset", "--linked"),
    ("firebase", "firestore:delete|database:remove"), ("wrangler", "d1 delete|r2 bucket delete|kv namespace delete"),
    ("doctl", "(?:databases|projects|compute volume|kubernetes cluster) delete"), ("gh|glab", "repo delete"),
    # On another computer's engine, that is.
    ("docker|docker-compose|podman", "(?:compose )?down", "-v|--volumes"), ("docker|podman", "volume (?:rm|remove|prune)"),
    ("docker|podman", "system prune", "--volumes"))
# These wipe the database that the project's settings name.
DATABASE: dict[str, list[Wipe]] = _by_tool(
    Wipe, ("prisma", "migrate reset"), ("prisma", "db push", "--force-reset|--accept-data-loss"), ("drizzle-kit", "push", "--force"),
    ("typeorm|typeorm-ts-node-commonjs|typeorm-ts-node-esm", "schema:drop"), ("knex", "migrate:rollback", "--all"),
    ("sequelize|sequelize-cli", "db:drop|db:migrate:undo:all"), ("artisan", "migrate:(?:fresh|refresh|reset)|db:wipe"),
    ("rails|rake", r"db:(?:drop|reset|purge|truncate_all|migrate:reset|schema:load)(?::\S+)?"), ("alembic", "downgrade base"),
    ("manage.py|django|django-admin", "flush|reset_db"), ("console", "doctrine:(?:database|schema):drop", "--force|-f"),
    ("supabase", "db reset", "--db-url"), ("mix", r"ecto\.(?:drop|reset)"), ("flyway", "clean"), ("dbmate", "drop"),
    ("migrate", "drop", "--?database"))
# These wipe only what is on this computer, which nobody minds while someone watches.
HERE: dict[str, list[Wipe]] = _by_tool(
    Wipe, ("supabase", "db reset"), ("supabase", "stop", "--no-backup"), ("sail", "down", "-v|--volumes"), ("mvn|mvnw", "flyway:clean"),
    ("gradle|gradlew|sbt", "flywayClean"), ("rails|rake", "db:(?:seed:replant|setup)"), ("console", "doctrine:fixtures:load"),
    ("payload", "migrate:fresh"), ("mikro-orm", "(?:migration|schema):fresh"))
# These hand SQL to that database.
QUERIES: dict[str, list[Wipe]] = _by_tool(
    Wipe, ("prisma", "db execute"), ("typeorm|typeorm-ts-node-commonjs|typeorm-ts-node-esm", "query"), ("artisan", "db"),
    ("rails", "db|dbconsole"), ("manage.py|django|django-admin", "dbshell"), ("console", "doctrine:query:sql|dbal:run-sql"))
# These hand SQL to a database elsewhere.
SENDERS: dict[str, list[Wipe]] = _by_tool(
    Wipe, ("turso|pscale", r"\S+"), ("wrangler", "d1 execute", "--remote"), ("heroku", "pg:psql"), ("railway", "connect"),
    ("gcloud", "sql connect"), ("fly|flyctl", "(?:postgres|pg|mpg) (?:connect|import)"))
CLIENTS: dict[str, list[Client]] = _by_tool(
    Client, ("psql|pgcli", "-h --host", "-d --dbname", _POSTGRES, _LIBPQ, True),
    ("dropdb", "-h --host", "--maintenance-db", "-U --username -p --port", _LIBPQ),
    ("mysql|mariadb|mysqladmin|mariadb-admin", "-h --host", "", MYSQL_OPTIONS, "MYSQL_HOST"), ("mycli", "-h --host", "-d --dsn", MYSQL_OPTIONS, "MYSQL_HOST", True),
    ("mongosh|mongo", "--host", "", "-u --username -p --password --port --eval -f --file --authenticationDatabase", "", True),
    ("sqlcmd", "-S --server", "", "-U --user-name -P -d --database-name -Q --query -q --initial-query -i --input-file -o --output-file -v",
     "SQLCMDSERVER"),
    ("usql", "", "", "-c --command -f --file -o --out -v --set --variable", "", True),
    ("clickhouse|clickhouse-client", "-h --host", "", "-u --user --password --port -d --database -q --query", "CLICKHOUSE_HOST", True),
    ("redis-cli|valkey-cli", "-h", "-u", "-p -a --pass --user -n -s -r -i"), ("sqlite3|duckdb", ""))
TOOLS = frozenset({*CLOUD, *DATABASE, *SENDERS, *CLIENTS})
JUDGED = RUNNERS | TOOLS
