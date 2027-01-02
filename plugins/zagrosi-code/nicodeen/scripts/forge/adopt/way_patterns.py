"""How projects declare screens, commands, jobs, queues and tables: one row for each framework, read by `adopt_ways`.

A row names the kind, the files it can stand in, a package that has to be in the file or the project's manifests, and the
text that declares it. The text's group `name` is what the project calls it; without one, the group `name` of the file is.
`<a name>` stands for a name in quotes or, as the group `held`, for the constant or variable that holds it. Where other
libraries have a call of the same name, a last `True` says that the file itself has to name the package."""

from __future__ import annotations

import re
from typing import NamedTuple


class Row(NamedTuple):
    kind: str
    files: re.Pattern[str]
    needs: re.Pattern[str]
    content: re.Pattern[str]
    near: bool


JS, PY, GO, RB, PHP, JVM = r"\.[cm]?[jt]sx?$", r"\.py$", r"\.go$", r"\.rb$", r"\.php$", r"\.(?:java|kt|kts|scala)$"
_Q = r"[\"'`]"
_NAME = r"(?P<name>[^\"'`\n]+)"
_GIVEN = (rf"{_Q}(?P<name>[^\"'`\n]*){_Q}", r"(?P<held>[A-Za-z_$][\w$]*(?:(?:\.|::)[\w$]+)*(?:\([^()\n]*\))?)(?=\s*[,)\]};\n])")
_BRACES = r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*+\})*+\})*+\}"  # What an attribute holds, with two levels of braces inside.
_ARGS = r"\((?:[^()]|\([^()]*\))*\)"  # The arguments of a call, with one level of brackets inside.
_BELOW = r"\s*(?:@[^\n]*\n\s*)*(?:(?:public|private|protected|static|final|suspend|async|fun|void)\s+)*(?:[\w<>\[\]?]+\s+)??(?P<name>\w+)\s*\("  # The method under an annotation.
_PLACED = r"(?P<name>[\w.-]+)"

ROWS = tuple(Row(kind, re.compile(files), re.compile(needs), re.compile(content.replace("<a name>", given), re.MULTILINE), bool(near)) for kind, files, needs, content, *near in (
    ("screen", JS, r"", rf"<\w+\.Screen\b(?:[^>{{]|{_BRACES})*?\bname=(?:\{{\s*)?<a name>"),
    ("screen", r"\.dart$", r"", r"\bGoRoute\([^()]*?\bpath:\s*<a name>"),

    ("command", JS, r"\bcitty\b", r"\bdefineCommand\(\s*\{\s*meta\s*:\s*\{[^}]*?\bname\s*:\s*<a name>"),
    ("command", r"(?:^|/)src/commands/(?P<name>.+)\.[jt]s$", r"", r"\bextends\s+(?:\w*Command)\b"),
    ("command", r"(?:^|/)management/commands/(?P<name>[a-z]\w*)\.py$", r"", r"^class Command\b"),
    ("command", GO, r"\balecthomas/kong\b", r"^\s*(?P<name>[A-Z]\w*)\s[^`\n]*`[^`\n]*\bcmd:\""),
    ("command", r"(?:^|/)cmd/(?P<name>[\w.-]+)/main\.go$", r"", r"^func main\("),
    ("command", r"(?:^|/)src/bin/(?P<name>[\w-]+)(?:/main)?\.rs$", r"", r"\bfn main\b"),
    ("command", r"\.rs$", r"\bclap\b", r"\.subcommand\(\s*(?:clap::)?(?:Command|App|SubCommand)::(?:new|with_name)\(\s*<a name>"),
    ("command", RB, r"\bThor\b|\bthor\b", rf"^\s*desc\s+{_Q}(?P<name>[\w:-]+)[^\"'\n]*{_Q}\s*,"),
    ("command", PHP, r"", rf"\$signature\s*=\s*{_Q}(?P<name>[\w:-]+)"), ("command", PHP, r"", r"#\[AsCommand\(\s*(?:name\s*:\s*)?<a name>"),
    ("command", JVM, r"\bpicocli\b", r"@(?:CommandLine\.)?Command\([^)]*?\bname\s*=\s*<a name>"),
    ("command", r"\.cs$", r"\bSystem\.CommandLine\b", r"\bnew\s+Command\(\s*<a name>"),
    ("command", r"\.ex$", r"", r"\bdefmodule\s+Mix\.Tasks\.(?P<name>[\w.]+)"),

    ("schedule", r"(?:^|/)(?:crontab(?:\.txt)?|[\w.-]+\.cron|cron\.d/[\w.-]+)$", r"", r"^(?P<name>(?:@\w+|(?:[\d*/,-]+[ \t]+){4}[\w*/,-]+)[ \t]+\S[^\n]*)$"),
    ("schedule", r"\.ya?ml$", r"", r"^kind:\s*CronJob\b[\s\S]{0,400}?^\s+name:\s*[\"']?" + _PLACED),
    ("schedule", r"(?:^|/)wrangler\.(?:toml|jsonc?)$", r"", r"\bcrons\"?\s*[=:]\s*\[\s*\"(?P<name>[^\"]+)\""),
    ("schedule", r"(?:^|/)netlify\.toml$", r"", r"^[ \t]*\[functions\.[^\]\n]+\][^\[]*?^[ \t]*schedule\s*=\s*\"(?P<name>[^\"\n]+)\""),
    ("schedule", r"(?:^|/)netlify/functions/.+\.[cm]?[jt]s$", r"", r"(?:\bconst\s+config\b[^;]*?\bschedule\s*:|\bhandler\b[^=\n]*=\s*schedule\()\s*<a name>"),
    ("schedule", PY, r"\bbeat_schedule|BEAT_SCHEDULE\b", rf"{_Q}{_NAME}{_Q}\s*:\s*\{{[^{{}}]*?{_Q}task{_Q}\s*:"),
    ("schedule", PY, r"\bapscheduler\b", r"\.add_job\(\s*(?:func\s*=\s*)?(?P<name>[\w.]+)"),
    ("schedule", PY, r"^\s*import schedule\b", r"\bschedule\.every\([^)]*\)[\w.()\"':]*\.do\(\s*(?P<name>[\w.]+)"),
    ("schedule", PY, r"\bairflow\b", rf"\bDAG\(\s*(?:(?:[^()]|{_ARGS})*?\bdag_id\s*=\s*)?<a name>"),
    ("schedule", PY, r"\barq\b", r"\bcron\(\s*(?P<name>\w+)\s*,"),
    ("schedule", JS, r"", r"\b(?:cron\.schedule|new\s+CronJob|CronJob\.from)\(\s*(?:\{[^{}]*?\bcronTime\s*:\s*)?(?:[\w$.]+\s*(?:\|\||\?\?)\s*)?<a name>"),
    ("schedule", JS, r"\bnode-schedule\b", r"\bscheduleJob\(\s*<a name>"),
    ("schedule", JS, r"@nestjs/schedule", rf"@(?:Cron|Interval){_ARGS}{_BELOW}"),
    ("schedule", JS, r"", r"\bcrons\.(?:interval|hourly|daily|weekly|monthly|cron)\(\s*<a name>"),
    ("schedule", JS, r"\bfirebase-functions\b", r"\bexport\s+const\s+(?P<name>\w+)\s*=\s*(?:[\w.]+(?:\([^()]*\))?\.)*(?:onSchedule|onRun)\b"),
    ("schedule", GO, r"\brobfig/cron\b", r"\.(?:AddFunc|AddJob)\(\s*<a name>"),
    ("schedule", GO, r"\bgocron\b", r"\.(?:Every|Cron|CronWithSeconds)\([^;{}]*?\)\s*\.Do\(\s*(?P<name>[\w.]+)|\bgocron\.NewTask\(\s*(?P<other>[\w.]+)"),
    ("schedule", r"\.rs$", r"\btokio[-_]cron[-_]scheduler\b", r"\bJob::new(?:_async)?\(\s*<a name>"),
    ("schedule", r"(?:^|/)config/schedule\.rb$", r"", r"^\s*every\s+(?P<name>[^\n]+?)\s+do\b"),
    ("schedule", PHP, r"", rf"(?:\$schedule->|\bSchedule::)(?:command|job|call|exec)\(\s*(?:new\s+)?{_Q}?(?P<name>[\w:\\-]+)"),
    ("schedule", JVM, r"", rf"@Scheduled{_ARGS}{_BELOW}"),
    ("schedule", r"\.cs$", r"", r"\bRecurringJob\.AddOrUpdate(?:<[^>]*>)?\(\s*<a name>"),

    ("job", JS, r"\binngest\b", r"\.createFunction\(\s*\{[^{}]*?\bid\s*:\s*<a name>"),
    ("job", JS, r"@trigger\.dev/", r"\b(?:schemaTask|task|schedules\.task)\(\s*\{\s*id\s*:\s*<a name>"),
    ("job", JS, r"\bagenda\b", r"\bagenda\.define\(\s*<a name>"),
    ("job", JS, r"\bfirebase-functions\b", r"\bexport\s+const\s+(?P<name>\w+)\s*=\s*(?:[\w.]+(?:\([^()]*\))?\.)*(?:onDocument\w+|onMessagePublished|onObject\w+|onValue\w+|onCreate|onUpdate|onDelete|onWrite|onPublish|onFinalize)\b"),
    ("job", GO, r"\briverqueue/river\b", r"\briver\.AddWorker\(\s*\w+,\s*&?(?P<name>[\w.]+)"),
    ("job", RB, r"", r"^\s*class\s+(?!ApplicationJob\b)(?P<name>[\w:]+)\s*<\s*(?:ApplicationJob|ActiveJob::Base)\b"),
    ("job", r"(?:^|/)app/(?:jobs|workers|sidekiq)/.+\.rb$", r"", r"^\s*class\s+(?!(?:\w+::)*(?:Application\w*|Base|Scheduled)\b)(?P<name>[\w:]+)\s*<(?!\s*(?:\w*::)*(?:\w*(?:Error|Exception)|Struct)\b)"),
    ("job", RB, r"", r"^\s*class\s+(?P<name>[\w:]+)[^\n]*\n(?:(?!\s*class\b)[^\n]*\n){0,6}?\s*include\s+Sidekiq::(?:Job|Worker)\b"),
    ("job", PHP, r"", r"\bclass\s+(?P<name>\w+)[^{]*\bimplements\b[^{]*\bShouldQueue\b"),
    ("job", r"\.cs$", r"", r"\bclass\s+(?P<name>\w+)[^{]*:\s*[^{]*\b(?:BackgroundService|IHostedService|IJob)\b"),
    ("job", r"\.ex$", r"", r"\bdefmodule\s+(?P<name>[\w.]+)\s+do(?:(?!\bdefmodule\b)[\s\S]){0,2000}?\buse\s+Oban\.Worker\b"),

    ("queue", JS, r"\bbullmq\b", r"\bnew\s+Worker(?:<[^()]*>)?\(\s*<a name>\s*,", True),
    ("queue", JS, r"[\"'](?:bull|bee-queue)[\"']", rf"\b(?P<name>\w*[qQ]ueue\w*)\.process\(\s*(?:{_Q}|async\b|\w|\()"),
    ("queue", JS, r"[\"'](?:bull|bee-queue)[\"']", r"\b(?P<name>(?!\w*[qQ]ueue)\w+)\s*(?::[^=\n]{1,80})?=\s*new\s+(?:Queue|Bull)\b(?=[\s\S]*?\b(?P=name)\.process\()"),
    ("queue", JS, r"\bpg-boss\b", r"\bboss\.work\(\s*<a name>"),
    ("queue", JS, r"@nestjs/", r"@(?:Processor|EventPattern|MessagePattern|RabbitSubscribe|SqsMessageHandler)\(\s*(?:\{[^}]*?\b(?:name|queue|cmd)\s*:\s*)?<a name>"),
    ("queue", JS, r"\bkafkajs\b", r"\.subscribe\(\s*\{[^{}]*?\btopics?\s*:\s*\[?\s*<a name>"),
    ("queue", JS, r"\bamqplib\b", r"\.consume\(\s*<a name>\s*,", True),
    ("queue", r"(?:^|/)wrangler\.toml$", r"", r"^\[\[queues\.consumers\]\][\s\S]{0,200}?^\s*queue\s*=\s*\"(?P<name>[^\"]+)\""),
    ("queue", PY, r"kafka", r"(?:\b(?:AIO)?KafkaConsumer\(|\.subscribe\(\s*\[)\s*<a name>"), ("queue", PY, r"kafka", r"\.subscribe\(\s*(?!\[)(?:topics\s*=\s*)?<a name>", True),
    ("queue", PY, r"\bpika\b", r"\bbasic_consume\([^)]*?\bqueue\s*=\s*<a name>"),
    ("queue", GO, r"\bkafka\b", r"\bReaderConfig\{[^{}]*?\bTopic:\s*<a name>"),
    ("queue", GO, r"\bnats-io/", r"\.(?:Queue|Chan|Pull)?Subscribe\(\s*(?!ctx\b)<a name>\s*,", True),
    ("queue", GO, r"\bamqp", r"\.Consume(?:WithContext\(\s*[\w.()]+\s*,|\()\s*<a name>(?:\s*,(?:[^,()/]|/(?!/)|//[^\n]*+|\([^()]*\))*+){5}\s*,"),  # No other `Consume` takes that many.
    ("queue", r"(?:^|/)karafka\.rb$", r"", r"^\s*topic\s+[:\"'](?P<name>[\w.-]+)"),
    ("queue", JVM, r"", r"@(?:Kafka|Rabbit|Jms|Sqs)Listener\((?:[^()]*?\b(?:topics|queues|destination|value)\s*=\s*)?\{?\s*<a name>"),
    ("message", JS, r"\bsocket\.io\b", rf"\bsocket\.on\(\s*{_Q}(?!(?:dis)?connect|error){_NAME}"),
    ("rpc", r"\.proto$", r"", r"^\s*rpc\s+(?P<name>\w+)\s*\("),

    ("table", r"\.prisma$", r"", r"^\s*model\s+(?P<name>\w+)\s*\{(?:[^}]*?@@map\(\s*(?:name\s*:\s*)?\"(?P<other>[^\"\n]+)\")?"),
    ("table", JS, r"\bdrizzle-orm\b", r"\b(?:pg|mysql|sqlite)Table\(\s*<a name>"),
    ("table", JS, r"\bsequelize\b", r"\bsequelize\.define\(\s*<a name>"), ("table", JS, r"", r"@Table\(\s*(?:\{[^{}]*?\b(?:tableName|name)\s*:\s*)?<a name>"),
    ("table", JS, r"\bsequelize-typescript\b", r"@Table\b(?:\((?![^()]*\b(?:tableName|name)\s*:)[^()]*\))?\s*(?:export\s+)?(?:default\s+)?class\s+(?P<name>\w+)"),
    ("table", JS, r"\bmongoose\b", rf"\bmodel(?:<[^()]*>)?\(\s*{_Q}(?P<name>\w+){_Q}\s*,"),
    ("table", JS, r"\btypeorm\b|@mikro-orm/", rf"@Entity\((?:[^()]*?{_Q}(?P<other>\w+){_Q})?[^()]*\)\s*(?:@[^\n]*\n\s*)*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(?P<name>\w+)"),
    ("table", JS, r"\b(?:knex|sequelize)\b", r"\bcreateTable\(\s*<a name>"), ("table", JS, r"\bsequelize\b", r"\bmodelName\s*:\s*<a name>"),
    ("table", JS, r"\btypeorm\b", r"\bnew\s+Table\(\s*\{[^{}]*?\bname\s*:\s*<a name>"),
    ("table", PY, r"", r"^\s+__tablename__\s*(?::[^=\n]+)?=\s*\(?\s*(?:[rRfFuU]{1,2}(?=[\"']))?<a name>"),
    ("table", PY, r"\bsqlalchemy\b", rf"\bTable\(\s*{_Q}(?P<name>\w+){_Q}\s*,\s*(?:\w+\.)*\w*meta"), ("table", PY, r"(?i:\bflask[-_]sqlalchemy\b)", rf"\bdb\.Table\(\s*{_Q}(?P<name>\w+){_Q}"),
    ("table", PY, r"\bsqlmodel\b", r"^class\s+(?P<name>\w+)\([^)]*\btable\s*=\s*True"),
    ("table", GO, r"\bgorm\b", r"^type\s+(?P<name>[A-Z]\w*)\s+struct\s*\{(?:[^`}]|`(?![^`]*gorm:)[^`]*`)*`[^`]*gorm:\""),
    ("table", GO, r"\bentgo\.io/ent\b", r"^type\s+(?P<name>[A-Z]\w*)\s+struct\s*\{\s*ent\.Schema\b"),
    ("table", r"\.rs$", r"\bdiesel\b", r"\btable!\s*\{\s*(?:\w+::)*(?P<name>\w+)\s*\("),
    ("table", r"\.rs$", r"\bsea[-_]orm\b", r"\btable_name\s*=\s*\"(?P<name>\w+)\""),
    ("table", r"(?:^|/)db/schema\.rb$", r"", r"^\s*create_table\s+\"(?P<name>\w+)\""),
    ("table", PHP, r"", rf"\bSchema::create\(\s*{_Q}(?P<name>\w+)"),
    ("table", JVM, r"\b(?:jakarta|javax)\.persistence\b", r"@Entity\b(?:\([^()]*\))?\s*(?:@(?!Table\b)[^\n]*\n\s*)*(?:@Table\((?:[^()]*?\bname\s*=\s*\"(?P<other>\w+)\")?[^()]*\)\s*)?(?:@[^\n]*\n\s*)*(?:\w+\s+)*?class\s+(?P<name>\w+)"),
    ("table", r"\.cs$", r"", r"\bDbSet<(?P<name>\w+)>"),
    ("table", r"\.ex$", r"", r"^\s*schema\s+\"(?P<name>\w+)\"\s+do\b"),
    ("table", r"\.kt$", r"", r"\bobject\s+\w+\s*:\s*\w*Table\(\s*\"(?P<name>\w+)\""),
) for given in (_GIVEN if "<a name>" in content else _GIVEN[:1]))

# What a Python decorator above a function says it is, by the last part of its name, and a package that has to be there.
DECORATED = {
    "command": ("command", re.compile(r"\b(?:click|typer|flask|asyncclick|cloup)\b", re.IGNORECASE)),
    **dict.fromkeys(("shared_task", "task", "actor", "job", "db_task", "flow"), ("job", re.compile(r"\b(?:celery|dramatiq|huey|django[-_]rq|rq|prefect|procrastinate|taskiq)\b", re.IGNORECASE))),
    **dict.fromkeys(("periodic_task", "db_periodic_task", "scheduled_job", "dag"), ("schedule", re.compile(r""))),
    "agent": ("queue", re.compile(r"\bfaust\b")), "subscriber": ("queue", re.compile(r"\bfaststream\b"))}

# Whose code can hold what no row above names, and how to list it by hand.
GAPS = tuple((what, re.compile(files), re.compile(content, re.MULTILINE), how) for what, files, content, how in (
    ("Screens of a native app", r"\.(?:swift|kt)$", r"\bimport SwiftUI\b|\bUIViewController\b|@Composable\b|\bAppCompatActivity\b", "read the views and their navigation"),
    ("Windows of a desktop program", r"\.(?:cs|vb|cpp|py|java)$", r"\bSystem\.Windows\b|\bWinForms\b|\bQMainWindow\b|\bimport tkinter\b|\bjavafx\b", "read each window and its buttons"),
    ("Addresses below which a library answers", r"\.[cm]?[jt]s$", r"\.\s*(?:use|route|register|mount)\(\s*[\"'`]/[^\"'`\n]*[\"'`]\s*,(?:[^;()]|\((?:[^()]|\([^()]*\))*\))*?\b(?:getRouter|registerPlugin|build(?:Authenticated)?Router|graphqlHTTP|expressMiddleware|createExpressMiddleware|createHandler|createProxyMiddleware|swaggerUi|trpcServer|ExpressAuth|createYoga|apiReference|serve(?=\(\s*\{))\b|\w\.build(?:Authenticated)?Router\("
     r"|(?:\bfrom\s*|\brequire\(\s*)[\"'](?:express-http-proxy|http-proxy-middleware|swagger-ui-express)[\"']|\b(?:SwaggerModule\.setup|svelteKitHandler|SvelteKitAuth)\(|\bexposeStatusRoute\s*:", "read what it adds there"),
    ("Forms that a page of Astro answers itself", r"\.astro$", r"\bAstro\.request\.method\b", "read what each page does with a POST"),
    ("Addresses that REST framework adds to each viewset, such as /{pk}/ and those of @action,", r"\.py$", r"\b\w*(?:Default|Simple)Router\(", "read each viewset that a router takes"),
    ("Messages that another library may hand over", r"\.go$", r"\.(?:(?:P?Subscribe|Consume|ReceiveMessage)\(\s*(?:\w+\.)*(?:[cC]tx|[cC]ontext)\b|Consume\(\s*func\b)", "read what each Subscribe and Consume listens to"),
    ("Jobs that a timer repeats", r"\.go$", r"\btime\.(?:NewTicker|Tick)\(", "read what each one starts"),
    ("Commands that yargs takes from a folder", r"\.[cm]?[jt]s$", r"\.\s*commandDir\(", "read each file that commandDir names"),
    ("Tables of an ORM that is not read", r"\.(?:py|[cm]?[jt]s)$", r"^[ \t]*(?:from|import)\s+(?:peewee|tortoise|mongoengine|pony|beanie|odmantic|piccolo|ormar)\b|(?:\bfrom\s*|\brequire\(\s*)[\"'](?:objection|bookshelf|waterline)[\"']",
     "read each model"),
    ("Commands and jobs of a shell script", r"\.(?:sh|bash|zsh|ps1)$", r"\bcase\s+[\"']?\$\{?1\b|\bgetopts\b|^param\(", "read what each argument does"),
    ("Addresses in front of pages that loadChildren brings in", r"\.ts$", r"\bloadChildren\s*:", "read each loadChildren"),
    ("Screens that a Flutter app names in code of its own", r"\.dart$", r"\b(?:AutoRoute|MaterialPageRoute|CupertinoPageRoute)\(|\bonGenerateRoute\b", "read each route"),
    ("Handlers of a bot", r"\.(?:py|[cm]?[jt]s)$", r"^[ \t]*(?:import|from)\s+(?:discord|telegram|telebot|aiogram|slack_bolt)\b|(?:\bfrom\s*|\brequire\(\s*|\bimport\s*)[\"'](?:discord\.js|@slack/bolt|grammy|telegraf|node-telegram-bot-api)[\"'/]",
     "read each command and event it answers")))
