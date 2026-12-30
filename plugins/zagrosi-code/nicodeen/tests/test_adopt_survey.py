"""Every way into a program is found, sorted by what it is about and by what a break would cost: `adopt survey`."""

from __future__ import annotations

import cProfile
import time

import pytest

from adopt_support import adopt, begin, commit, forge, shown
from test_undo import write

NEXT, RUBY = '{"dependencies": {"next": "16.0.0"}}', "Rails.application.routes.draw do\nend\n"

# Each framework's own way to say it, and the name the list gives it.
DECLARED = {
    "next page": ({"package.json": NEXT, "app/(shop)/orders/[id]/page.tsx": '"use client";\nexport default function Page() { return null }'}, ["page /orders/[id]"]),
    "next pages folder": ({"package.json": NEXT, "pages/about.tsx": "export default () => null", "pages/_app.tsx": "export default () => null"}, ["page /about"]),
    "a component folder is no address": ({"package.json": '{"dependencies": {"react": "19"}}', "src/pages/Home.tsx": "export default () => null"}, []),
    "a private folder is no page": ({"package.json": NEXT, "app/orders/page.tsx": "export default () => null", "app/_parts/page.tsx": "export default () => null", "app/orders/_lib/route.ts": "export function GET() {}"}, ["page /orders"]),
    "astro's drafts are no pages": ({"package.json": '{"dependencies": {"astro": "6"}}', "src/pages/blog/first.md": "# Hi", "src/pages/blog/_next.md": "# Soon", "src/pages/_parts/head.astro": "<b/>"}, ["page /blog/first"]),
    "svelte page and its data": ({"src/routes/cart/+page.svelte": "<h1>Cart</h1>", "src/routes/cart/+page.server.ts": "export const load = async () => ({})\nexport const actions = { pay: async () => {} }"},
                                 ["page /cart", "POST /cart"]),
    "nuxt": ({"package.json": '{"dependencies": {"nuxt": "4"}}', "pages/cart/index.vue": "<template/>"}, ["page /cart"]),
    "astro": ({"package.json": '{"dependencies": {"astro": "6"}}', "src/pages/blog/first.md": "# Hi"}, ["page /blog/first"]),
    "react router elements": ({"src/App.tsx": '<Routes><Route path="/users" element={<Users />} /><PrivateRoute exact path="bank/:id"><Bank /></PrivateRoute></Routes>'}, ["page /users", "page /bank/:id"]),
    "react router objects": ({"package.json": '{"dependencies": {"react-router": "7"}}', "src/router.ts": 'createBrowserRouter([{ path: "/login", element: login }, { path: "/x" }])'}, ["page /login"]),
    "vue router": ({"package.json": '{"dependencies": {"vue-router": "5"}}', "src/router.ts": "const routes = [{ path: '/orders', component: Orders }]"}, ["page /orders"]),
    "tanstack": ({"src/routes/orders.tsx": 'export const Route = createFileRoute("/orders")({ component: Orders })'}, ["page /orders"]),
    "react native": ({"src/Nav.tsx": '<Stack.Navigator><Stack.Screen name="Checkout" component={Checkout} /></Stack.Navigator>'}, ["screen Checkout"]),
    "commander": ({"package.json": '{"dependencies": {"commander": "14"}}', "cli.js": 'program.command("deploy <site>").action(deploy)'}, ["command deploy"]),
    "yargs": ({"package.json": '{"dependencies": {"yargs": "18"}}', "cli.js": 'yargs.command(["serve", "s"], "Start", {}, run)'}, ["command serve"]),
    "a database's command is none": ({"db.js": 'await client.command("PING")'}, []),
    "oclif": ({"src/commands/app/create.ts": "export default class Create extends Command {}"}, ["command app create"]),
    "npm program": ({"package.json": '{"name": "@acme/shop-cli", "bin": "cli.js"}', "cli.js": "run()"}, ["command shop-cli"]),
    "argparse": ({"tool.py": 'sub.add_parser("import", help="x")\nsub.add_parser("export")'}, ["command import", "command export"]),
    "python script": ({"tools/report.py": 'import argparse\nparser = argparse.ArgumentParser()\nif __name__ == "__main__":\n    main()'}, ["command report"]),
    "python program": ({"pyproject.toml": '[project]\nname = "shop"\n[project.scripts]\nshop = "shop.cli:main"\n'}, ["command shop"]),
    "setuptools program": ({"setup.py": 'setup(entry_points={"console_scripts": ["shopctl = shop.cli:main"]})'}, []),
    "setup.cfg program": ({"setup.cfg": "[options.entry_points]\nconsole_scripts =\n    shopctl = shop.cli:main\n"}, ["command shopctl"]),
    "click": ({"cli.py": 'import click\n@click.group()\ndef cli(): ...\n@cli.group()\ndef db(): ...\n@db.command()\ndef migrate_all(): ...\n@cli.command("send-mail")\n@click.option("--to")\ndef send(to): ...'},
              ["command db migrate-all", "command send-mail"]),
    "click, where a function is given to a group": ({"cli.py": 'import click\n@click.group()\ndef cli(): ...\n@cli.group()\ndef db(): ...\ndef purge_all(): ...\ndef clean_up(): ...\ndb.command("purge")(purge_all)\ncli.command()(clean_up)\n'}, ["command db purge", "command clean-up"]),
    "click, with options over several lines": ({"cli.py": 'import click\n@click.group(\n    name="shop",\n    help="Manage the shop.",\n    short_help="Shop",\n    invoke_without_command=True,\n    no_args_is_help=True,\n    chain=False,\n    context_settings={\n        "auto_envvar_prefix": "SHOP",\n    },\n)\ndef cli(): ...\n'
                                                         '@cli.group()\n@click.option(\n    "--region",\n    default="eu",\n    help="Region",\n)\ndef orders(region): ...\n@orders.command("ls")\ndef list_orders(): ...\n'}, ["command orders ls"]),
    "flask, with commands on its blueprints": (
        {"shop/__init__.py": 'from flask import Blueprint\nbp = Blueprint("students", __name__)\nstaff = Blueprint("staff", __name__, cli_group="teachers")\nbare = Blueprint("bare", __name__, cli_group=None)\n',
         "shop/cli.py": 'import click\nfrom shop import bare, bp, staff\n@bp.cli.command("import")\n@click.argument("path")\ndef import_students(path): ...\n@staff.cli.command("hire")\ndef hire(): ...\n@bare.cli.command("tidy")\ndef tidy(): ...\n'},
        ["command students import", "command teachers hire", "command tidy"]),
    "typer": ({"cli.py": "import typer\napp = typer.Typer()\n@app.command()\ndef clean_up(): ..."}, ["command clean-up"]),
    "django command": ({"shop/management/commands/close_orders.py": "class Command(BaseCommand):\n    pass"}, ["command close_orders"]),
    "cobra": ({"go.mod": "module x\nrequire github.com/spf13/cobra v1.9.0", "cmd/add.go": 'var add = &cobra.Command{\n\tUse:   "add [name]",\n\tShort: "Add",\n}'}, ["command add"]),
    "urfave": ({"go.mod": "module x\nrequire github.com/urfave/cli/v3 v3.0.0", "cli.go": 'cmds := []*cli.Command{{Name: "sync", Flags: []cli.Flag{&cli.StringFlag{Name: "to"}}}}'}, ["command sync"]),
    "go programs": ({"go.mod": "module example.org/me/shop/v2\n", "main.go": "package main\nfunc main() {}", "cmd/worker/main.go": "package main\n\nfunc main() {}"}, ["command shop", "command worker"]),
    "clap": ({"Cargo.toml": '[package]\nname = "nav"\n', "src/main.rs": "fn main() {}",
              "src/cmd.rs": '#[derive(Debug, Parser)]\n#[clap(\n    about,\n    version,\n)]\npub enum Cmd {\n    Add(Add),\n    /// Import\n    ImportAll(Import),\n}\n#[derive(Parser)]\npub struct Import {\n    #[clap(subcommand)]\n'
                            '    pub from: From,\n}\n#[derive(Subcommand)]\npub enum From {\n    #[command(name = "z.lua")]\n    ZLua,\n}'}, ["command add", "command import-all", "command import-all z.lua"]),
    "clap, also without a subcommand": ({"Cargo.toml": '[package]\nname = "pkg"\n[[bin]]\nname = "nav"\npath = "src/bin.rs"\n', "src/bin.rs": "#[derive(Parser)]\nstruct Cli {\n    #[command(subcommand)]\n    command: Option<Cmd>,\n}\n#[derive(Subcommand)]\nenum Cmd {\n    Add,\n}\nfn main() {}"},
                                        ["command nav", "command add"]),
    "click behind a script": ({"pyproject.toml": '[project]\nname = "shop"\n[project.scripts]\nshop = "shop.cli:cli"\n', "shop/cli.py": "import click\n@click.group()\ndef cli(): ...\n@cli.command()\ndef pack(): ..."}, ["command pack"]),
    "a command beside another program": ({"pyproject.toml": '[project]\nname = "shop"\n[project.scripts]\nshop = "shop.web:main"\n', "shop/management/commands/close.py": "class Command(BaseCommand):\n    pass"}, ["command shop", "command close"]),
    "thor": ({"cli.rb": 'class App < Thor\n  desc "publish NAME", "Publish it"\n  def publish(name)\n  end\nend'}, ["command publish"]),
    "laravel command": ({"app/Console/Prune.php": "<?php class Prune { protected $signature = 'orders:prune {--days=}'; }"}, ["command orders:prune"]),
    "symfony command": ({"src/Import.php": "<?php #[AsCommand(name: 'shop:import')] class Import {}"}, ["command shop:import"]),
    "crontab": ({"deploy/crontab": "# nightly\n0 3 * * * /app/bin/cleanup\n"}, ["schedule 0 3 * * * /app/bin/cleanup"]),
    "kubernetes": ({"k8s/job.yaml": "apiVersion: batch/v1\nkind: CronJob\nmetadata:\n  name: close-orders\n"}, ["schedule close-orders"]),
    "worker trigger": ({"wrangler.toml": '[triggers]\ncrons = ["*/30 * * * *"]\n'}, ["schedule */30 * * * *"]),
    "celery": ({"requirements.txt": "celery==6", "tasks.py": '@shared_task(bind=True, max_retries=3)\ndef send_invoice(self, id): ...\n@app.task\ndef sync(): ...'}, ["job send_invoice", "job sync"]),
    "celery beat": ({"conf.py": 'app.conf.beat_schedule = {\n    "close-carts": {\n        "task": "shop.close",\n        "schedule": 60.0,\n    },\n}'}, ["schedule close-carts"]),
    "another tool's task is none": ({"tasks.py": "from invoke import task\n@task\ndef build(c): ..."}, []),
    "apscheduler": ({"jobs.py": 'from apscheduler import Scheduler\nscheduler.add_job(close_orders, "interval", hours=1)'}, ["schedule close_orders"]),
    "node-cron": ({"jobs.ts": 'cron.schedule("0 4 * * *", purge)'}, ["schedule 0 4 * * *"]),
    "cron jobs from options and with a default": ({"jobs.ts": 'new CronJob({ onTick: purge, cronTime: "0 5 * * *" });\ncron.schedule(process.env.CLOSE_AT || "0 6 * * *", close);\n'}, ["schedule 0 5 * * *", "schedule 0 6 * * *"]),
    "airflow": ({"requirements.txt": "apache-airflow==3", "dags/orders.py": 'from airflow import DAG\nwith DAG(\n    schedule="@daily",\n    default_args=dict(owner=team("shop")),\n    dag_id="close_orders",\n):\n    pass\nwith DAG("sync"):\n    pass\n'}, ["schedule close_orders", "schedule sync"]),
    "nest schedule": ({"package.json": '{"dependencies": {"@nestjs/schedule": "6"}}', "a.service.ts": 'class A {\n  @Cron(CronExpression.EVERY_HOUR)\n  async closeOrders() {}\n}'}, ["schedule closeOrders"]),
    "convex crons": ({"convex/crons.ts": 'crons.daily("clear carts", { hourUTC: 3 }, internal.carts.clear)'}, ["schedule clear carts"]),
    "robfig cron": ({"go.mod": "module x\nrequire github.com/robfig/cron/v3 v3.0.1", "main.go": 'package main\nfunc main() { c.AddFunc("@daily", clean) }'}, ["command x", "schedule @daily"]),
    "whenever": ({"config/schedule.rb": "every 1.day, at: '4:30 am' do\n  rake 'x'\nend"}, ["schedule 1.day, at: '4:30 am'"]),
    "laravel schedule": ({"routes/console.php": "<?php Schedule::command('orders:prune')->daily();"}, ["schedule orders:prune"]),
    "spring schedule": ({"Jobs.java": 'class Jobs {\n  @Scheduled(cron = "0 0 * * * *")\n  public void closeOrders() {}\n}'}, ["schedule closeOrders"]),
    "inngest": ({"package.json": '{"dependencies": {"inngest": "4"}}', "fn.ts": 'inngest.createFunction({ id: "send-receipt" }, { event: "paid" }, run)'}, ["job send-receipt"]),
    "sidekiq": ({"app/jobs/mail_job.rb": "class MailJob\n  include Sidekiq::Job\nend"}, ["job MailJob"]),
    "active job": ({"app/jobs/pay_job.rb": "class PayJob < ApplicationJob\nend"}, ["job PayJob"]),
    "laravel job": ({"app/Jobs/Pay.php": "<?php class Pay implements ShouldQueue {}"}, ["job Pay"]),
    "oban": ({"lib/mail.ex": "defmodule Shop.Mail do\n  use Oban.Worker, queue: :mail\nend"}, ["job Shop.Mail"]),
    "bullmq": ({"package.json": '{"dependencies": {"bullmq": "6"}}', "w.ts": 'import { Worker } from "bullmq";\nconst NAME = "receipts";\nnew Worker(NAME, run);\nnew Worker("mail", run)'}, ["queue receipts", "queue mail"]),
    "a browser's worker is none": ({"w.ts": 'new Worker("./worker.js", { type: "module" })'}, []),
    "kafka": ({"package.json": '{"dependencies": {"kafkajs": "3"}}', "c.ts": 'await consumer.subscribe({ topic: "orders", fromBeginning: true })'}, ["queue orders"]),
    "kafka, several topics in one call": ({"package.json": '{"dependencies": {"kafkajs": "3"}}', "c.ts": 'await consumer.subscribe({ topics: ["orders", "refunds"] })', "requirements.txt": "kafka-python==3", "c.py": 'from kafka import KafkaConsumer\nconsumer = KafkaConsumer()\nconsumer.subscribe(["mails", "lines"])\n',
                                           "C.java": 'class C { @KafkaListener(topics = {"stock", "prices"}) void on(String m) {} }'}, ["queue orders", "queue refunds", "queue mails", "queue lines", "queue stock", "queue prices"]),
    "kafka, topics that the consumer is made with": ({"a.py": 'from kafka import KafkaConsumer\none = KafkaConsumer("orders", "refunds", bootstrap_servers="x")\n', "b.py": 'from aiokafka import AIOKafkaConsumer\ntwo = AIOKafkaConsumer(\n    "clicks",\n    "views",\n    bootstrap_servers="x",\n)\n',
                                                       "c.py": 'from confluent_kafka import Consumer\nTOPICS = ["stock"]\nthree = Consumer({"group.id": "g"})\nthree.subscribe(TOPICS)\n'},
                                                      ["queue orders", "queue refunds", "queue clicks", "queue views", "queue ${TOPICS}"]),
    "node-schedule": ({"package.json": '{"dependencies": {"node-schedule": "3"}}', "c.js": 'schedule.scheduleJob("nightly", "0 1 * * *", close);\nschedule.scheduleJob("0 2 * * *", clean);\n'}, ["schedule nightly", "schedule 0 2 * * *"]),
    "names behind other words than name": ({"a.py": 'import dramatiq\n@dramatiq.actor(queue_name="low", actor_name="resize")\ndef resize_image(path): ...\n', "b.py": 'from apscheduler.schedulers.blocking import BlockingScheduler\nsched = BlockingScheduler()\n@sched.scheduled_job("interval", seconds=5)\ndef purge(): ...\n'
                                                                                                                                                                       '@sched.scheduled_job("cron", id="nightly", hour=2)\ndef report(): ...\n', "c.py": 'from airflow.decorators import dag\n@dag(dag_id="orders_hourly", schedule="@hourly")\ndef etl(): ...\n@dag(schedule="@weekly")\ndef weekly(): ...\n'},
                                           ["job resize", "schedule purge", "schedule nightly", "schedule orders_hourly", "schedule weekly"]),
    "kafka listener": ({"C.java": 'class C { @KafkaListener(topics = "orders", groupId = "a") void on(String m) {} }'}, ["queue orders"]),
    "socket.io": ({"package.json": '{"dependencies": {"socket.io": "5"}}', "s.ts": 'socket.on("disconnect", x); socket.on("move", y)'}, ["message move"]),
    "grpc": ({"a.proto": "service Orders {\n  rpc Get (Id) returns (Order);\n}\nservice Users {\n  rpc Get (Id) returns (User);\n}"}, ["rpc Orders.Get", "rpc Users.Get"]),
    "graphql": ({"schema.graphql": '"""Ask."""\ntype Query {\n  orders(first: Int, after: ID): [Order!]!\n  me: User\n}\nextend type Mutation {\n  pay(id: ID!): Order\n}\ntype Order {\n  id: ID!\n}'},
                ["query orders", "query me", "mutation pay"]),
    "graphql, whose roots have names of their own": ({"api/schema.graphql": "schema {\n  query: Root\n  mutation: Changes\n}\n", "api/orders.graphql": 'type Root {\n  "Every order { also old ones"\n  orders: [Order] # not { lines\n}\ntype Changes {\n  """Pays: all of it."""\n  pay(id: ID!): Order\n}\ntype Order {\n  id: ID!\n}\n'},
                                                     ["query orders", "mutation pay"]),
    "webhook": ({"app/api/webhooks/stripe/route.ts": "export async function POST() {}"}, ["POST /api/webhooks/stripe"]),
    "prisma": ({"prisma/schema.prisma": "model Order {\n  id Int @id\n}", "prisma/migrations/1/migration.sql": 'CREATE TABLE "Order" (id int);'}, ["table Order"]),
    "drizzle": ({"package.json": '{"dependencies": {"drizzle-orm": "1"}}', "db.ts": 'export const orders = pgTable("orders", {})'}, ["table orders"]),
    "mongoose": ({"package.json": '{"dependencies": {"mongoose": "9"}}', "m.js": 'const Order = mongoose.model("Order", schema)'}, ["table Order"]),
    "typeorm": ({"package.json": '{"dependencies": {"typeorm": "1"}}', "o.ts": '@Entity("orders")\nexport class Order {}\n@Entity()\nexport class Line {}'}, ["table orders", "table Line"]),
    "django": ({"shop/abstract.py": "class AbstractOrder(models.Model):\n    class Meta:\n        abstract = True", "shop/models.py": "class Order(AbstractOrder):\n    pass\nclass Form(ModelForm):\n    pass"}, ["table Order"]),
    "django models in files of any name": ({"shop/base.py": "from django.db import models\nclass Named(models.Model):\n    class Meta:\n        abstract = True\n", "shop/orders.py": "from shop.base import Named\nclass Order(Named):\n    pass\nclass Basket(dict):\n    pass\n"}, ["table Order"]),
    "a django table made from another package's class": ({"shop/models.py": 'class Category(MP_Node):\n    name = models.CharField("Name", max_length=255)\nclass OwnedMixin(object):\n    owner = models.ForeignKey(User)\nclass Page(TemplateView):\n    name = "x"'},
                                                        ["table Category"]),
    "django pages without code": ({"shop/urls.py": 'urlpatterns = [\n    path("", RedirectView.as_view(url="/shop/"), name="home"),\n    path("faq/", TemplateView.as_view(template_name="faq.html")),\n]'}, ["GET /", "GET /faq/"]),
    "express files": ({"a.js": 'app.use("/files", express.static("up"));\napp.use(express.static("public"));'}, ["GET /files/*", "GET /*"]),
    "starlette files": ({"a.py": 'app.mount("/static", StaticFiles(directory="static"), name="static")'}, ["GET /static/*"]),
    "gin files": ({"go.mod": "module x\nrequire github.com/gin-gonic/gin v1.11.0", "r/r.go": 'package r\nfunc run() { g.StaticFS("/image", files) }'}, ["GET /image/*"]),
    "axum files": ({"Cargo.toml": '[dependencies]\naxum = "0.9"', "src/web.rs": 'fn app() { Router::new().nest_service("/assets", ServeDir::new("assets")) }'}, ["GET /assets/*"]),
    "sqlalchemy": ({"m.py": 'class Order(Base):\n    __tablename__ = "orders"'}, ["table orders"]),
    "sqlalchemy, in its other words": ({"m.py": 'import sqlalchemy\nfrom flask_sqlalchemy import SQLAlchemy\nclass Line(Base):\n    __tablename__ = ("lines")\naudit = Table("audit", Base.metadata, Column("id"))\ntags = db.Table("tags", db.Column("id"))\n'}, ["table lines", "table audit", "table tags"]),
    "sequelize": ({"package.json": '{"dependencies": {"sequelize": "7"}}', "m.js": 'Order.init({}, { sequelize, modelName: "Order" });\n', "migrations/1.js": 'module.exports = { up: (queryInterface) => queryInterface.createTable("audit", {}) }; // sequelize\n'}, ["table Order", "table audit"]),
    "typeorm's steps": ({"package.json": '{"dependencies": {"typeorm": "1"}}', "1.ts": 'import { Table } from "typeorm";\nawait runner.createTable(new Table({ columns: [], name: "orders" }));\n'}, ["table orders"]),
    "gorm": ({"go.mod": "module x\nrequire gorm.io/gorm v1.30.0", "m/o.go": 'package m\ntype Order struct {\n\tID uint `gorm:"primary_key"`\n}\ntype Plain struct {\n\tID uint\n}', "main.go": "package main\nfunc main() {}"}, ["command x", "table Order"]),
    "diesel": ({"Cargo.toml": '[dependencies]\ndiesel = "2"', "src/schema.rs": "diesel::table! {\n    orders (id) {\n        id -> Integer,\n    }\n}"}, ["table orders"]),
    "rails schema": ({"db/schema.rb": 'create_table "orders", force: :cascade do |t|\nend'}, ["table orders"]),
    "jpa": ({"pom.xml": "<x>jakarta.persistence</x>", "Order.java": 'import jakarta.persistence.*;\n@Entity\n@Table(name = "orders")\npublic class Order {}\n@Entity\npublic class Line {}'}, ["table orders", "table Line"]),
    "entity framework": ({"Db.cs": "class Db : DbContext { public DbSet<Order> Orders { get; set; } }"}, ["table Order"]),
    "sql that drops": ({"db/1.sql": "create table orders (id int); create table old (id int);", "db/2.sql": "-- create table never (id int);\ndrop table if exists old;"}, ["table orders"]),
    "npm library": ({"package.json": '{"name": "kit", "main": "./dist/index.js"}', "src/index.ts": 'export { open } from "./open";\nexport * from "./shut";', "src/open.ts": "export function open() {}\nexport function hidden() {}",
                     "src/shut.ts": "export const shut = () => {}"}, ["export open", "export shut"]),
    "npm library, whose files name each other from the top": ({"package.json": '{"name": "kit", "main": "./dist/index.js"}', "tsconfig.json": '{"compilerOptions": {"baseUrl": ".", "paths": {"~/*": ["src/*"]}}}', "src/index.ts": 'export * from "~/lib/open";\nexport * from "src/lib/shut";\n',
                                                               "src/lib/open.ts": "export function open() {}\nfunction hidden() {}\n", "src/lib/shut.ts": "export const shut = () => {}\n"}, ["export open", "export shut"]),
    "a private package is no library": ({"package.json": '{"private": true, "main": "index.js"}', "index.js": "export const x = () => 1"}, []),
    "python library": ({"pyproject.toml": '[project]\nname = "kit"', "src/kit/__init__.py": 'from .core import open_all, _hidden\n', "src/kit/core.py": "def open_all(): ...\n"}, ["export open_all"]),
    "python library with a list": ({"pyproject.toml": '[project]\nname = "kit"', "kit/__init__.py": '__all__ = ["shut"]\nfrom .core import open_all, shut\n'}, ["export shut"]),
    "go library": ({"go.mod": "module x\n", "kit.go": "package kit\n\nfunc Open() {}\n\nfunc hidden() {}\n\ntype Door struct{}\n", "internal/a.go": "package internal\n\nfunc Not() {}\n"}, ["export Open", "export Door"]),
    "rust library": ({"Cargo.toml": '[package]\nname = "kit"', "src/lib.rs": "pub fn open() {}\nfn hidden() {}\npub struct Door;\n"}, ["export open", "export Door"]),
    # Commands that stand under others.
    "argparse, two deep": ({"cli.py": 'import argparse\nsub = argparse.ArgumentParser().add_subparsers()\nuser = sub.add_parser("user").add_subparsers()\nuser.add_parser("show")\norders = sub.add_parser("orders")\nmore = orders.add_subparsers()\nmore.add_parser("show")'},
                           ["command user", "command user show", "command orders", "command orders show"]),
    "argparse, where nothing says what is above": ({"cli.py": 'user.add_parser("show")\norder.add_parser("show")'}, ["command show", "command show (2)"]),
    "commander, two deep": ({"package.json": '{"dependencies": {"commander": "14"}}', "cli.js": 'const user = program.command("user");\nuser.command("add <name>").action(add);\nconst order = program.command("order");\norder.command("add <sku>").action(put);\nprogram.command("db").command("reset").action(reset);'},
                            ["command user", "command user add", "command order", "command order add", "command db", "command db reset"]),
    "typer, two deep": ({"cli.py": 'import typer\napp = typer.Typer()\nusers = typer.Typer()\napp.add_typer(users, name="users")\n@users.command("create")\ndef users_create(name): ...\n@app.command()\ndef create(): ...'}, ["command users create", "command create"]),
    "flask's groups of commands": ({"cli.py": 'from flask.cli import AppGroup\nuser_cli = AppGroup("user")\norder_cli = AppGroup("order")\n@user_cli.command("purge")\ndef a(): ...\n@order_cli.command("purge")\ndef b(): ...'}, ["command user purge", "command order purge"]),
    "cobra, two deep": ({"go.mod": "module example.org/shopctl\nrequire github.com/spf13/cobra v1.9.0", "main.go": "package main\nfunc main() { cmd.Execute() }",
                         "cmd/root.go": 'package cmd\nvar root = &cobra.Command{Use: "shopctl"}\nvar user = &cobra.Command{Use: "user"}\nfunc init() {\n\troot.AddCommand(user, version)\n\tuser.AddCommand(&cobra.Command{\n\t\tUse: "list [name]",\n\t})\n}\nvar version = &cobra.Command{Use: "version"}'},
                        ["command shopctl", "command user", "command user list", "command version"]),
    "urfave, two deep": ({"go.mod": "module example.org/shop\nrequire github.com/urfave/cli/v2 v2.27.0", "main.go": 'package main\nfunc main() {\n\tapp := &cli.App{Name: "shop", Commands: []*cli.Command{\n\t\t{Name: "serve", Subcommands: []*cli.Command{{Name: "http", Action: serve}}},\n\t}}\n\tapp.Run(nil)\n}\nvar cookie = http.Cookie{Name: "id"}'},
                         ["command shop", "command serve", "command serve http"]),
    "yargs, beside commander": ({"package.json": '{"dependencies": {"commander": "14", "yargs": "18"}}', "cli.js": "import yargs from 'yargs';\nyargs(argv).command('serve [port]', 'start', ask, serve).command('get <url>', 'get', ask, get).parse();"}, ["command serve", "command get"]),
    "rake, with brackets": ({"Rakefile": "namespace(:a) { task(:inner) { run } }\ntask(:outer) { run }\nnamespace :b do\n  namespace(:c) { task :deep }\n  task :flat\nend"}, ["command a:inner", "command outer", "command b:c:deep", "command b:flat"]),
    "rake": ({"lib/tasks/users.rake": "namespace :users do\n  desc 'x'\n  task purge: :environment do\n  end\nend\ntask :clean do\nend"}, ["command users:purge", "command clean"]),
    # Names that the code holds or puts together.
    "commander, without texts": ({"package.json": '{"dependencies": {"commander": "14"}}', "cli.js": 'const WIPE = "wipe <db>";\nconst app = new Command();\napp.command(WIPE).action(wipe);\nfor (const one of ALL) app.command(one.name).action(one.run);\napp.command(`db-${kind} <db>`);\napp.command("*").action(help);'},
                                 ["command wipe", "command ${one.name}", "command db-${kind}"]),
    "yargs, with an object": ({"package.json": '{"dependencies": {"yargs": "18"}}', "cli.js": 'yargs.command({ command: "serve [port]", handler: run }).command("$0", "Start", {}, run).command(require("./purge"));'}, ["command serve", 'command ${require("./purge")}']),
    "argparse, without texts": ({"cli.py": 'WIPE = "wipe"\nsub.add_parser(WIPE)\nfor name in ALL:\n    sub.add_parser(name, help="x")\nsub.add_parser(f"db-{kind}")'}, ["command wipe", "command ${name}", "command db-{kind}"]),
    "click, without texts": ({"cli.py": 'import click\nWIPE = "wipe"\n@click.command(WIPE)\ndef a(): ...\n@click.command(name=OTHER, help="x")\ndef b(): ...\n@click.command(cls=Big)\ndef shut_all(): ...'}, ["command wipe", "command ${OTHER}", "command shut-all"]),
    "commander, with a short name or a slash": ({"package.json": '{"dependencies": {"commander": "14"}}', "cli.js": 'program.command("install|i").action(add);\nprogram.command("db/wipe").action(wipe);\nprogram.command("<file>").action(open);'}, ["command install", "command db/wipe"]),
    "argparse, named by word": ({"cli.py": 'sub.add_parser(help="Lists orders", name="drop")\nsub.add_parser("a/b")\nsub.add_parser(\'\'\'deep\'\'\')\nsub.add_parser(help="Lists orders")\nsub.add_parser(*held)'}, ["command drop", "command a/b", "command deep", "command ${*held}"]),
    "click, whose texts name names": ({"cli.py": 'import click\n@click.command(help="Set name=value, then go")\ndef three(): ...\n@click.group()\ndef cli(): ...\n@cli.group(help="name=\'x\' for all")\ndef users(): ...\n@users.command(short_help="name=\'y\'", name="add")\ndef b(): ...'}, ["command three", "command users add"]),
    "a job whose first argument is no name": ({"jobs.py": 'from celery import shared_task\n@shared_task(help="name=\'x\'")\ndef a(self): ...\n@shared_task(LATER)\ndef b(self): ...'}, ["job a", "job b"]),
    "cobra, without texts": ({"go.mod": "module x\nrequire github.com/spf13/cobra v1.9.0", "cmd/a.go": 'package cmd\nconst purge = "purge [name]"\nvar a = &cobra.Command{Use: purge}\nfunc make(name string) *cobra.Command { return &cobra.Command{Use: name + " [id]"} }'}, ["command purge", 'command ${name + " [id]"}']),
    "rake, without texts": ({"lib/tasks/db.rake": 'namespace "db" do\n  task "wipe" => :environment do\n  end\n  ALL.each do |name|\n    task name => :environment do\n    end\n    task "#{name}:seed" do\n    end\n  end\nend\ntask = Task.new\ntask.save'},
                            ["command db:wipe", "command db:${name}", "command db:#{name}:seed"]),
    "a job and a schedule, without texts": ({"jobs.py": 'from celery import shared_task\n@shared_task(bind=True, name=NAME)\ndef a(self): ...', "jobs.js": 'const DAILY = "0 0 * * *";\ncron.schedule(DAILY, send);\ncron.schedule(every(5), send);'}, ["job ${NAME}", "schedule 0 0 * * *", "schedule ${every(5)}"]),
    "queues and tables, without texts": ({"package.json": '{"dependencies": {"amqplib": "1", "knex": "3", "@nestjs/bullmq": "11"}}', "a.ts": 'import type { Channel } from "amqplib";\nchannel.consume(queue.name, read);\n@Processor(QUEUES.MAIL)\nclass Mail {}\nknex.schema.createTable(name, (table) => {});'},
                                         ["queue ${queue.name}", "queue ${QUEUES.MAIL}", "table ${name}"]),
    "go's queues, and calls of the same names": ({"go.mod": "module x\nrequire (\n\tgithub.com/nats-io/nats.go v1.38.0\n\tgithub.com/rabbitmq/amqp091-go v1.10.0\n)", "bus.go": 'package x\nimport "github.com/nats-io/nats.go"\nconst Orders = "orders"\nfunc hear() {\n\tnc.Subscribe(Orders, handle)\n\tnc.QueueSubscribe("mails", "workers", handle)\n\tnc.Subscribe(cfg.Subject, handle)\n\tevents.Subscribe(ch)\n}',
        "rabbit.go": 'package x\nfunc read() {\n\tchannel.Consume(\n\t\tq.Name, // queue (ours, not theirs)\n\t\tname(), // consumer\n\t\ttrue,\n\t\tfalse,\n\t\tfalse,\n\t\tfalse,\n\t\tnil,\n\t)\n\tchannel.ConsumeWithContext(ctx, "bills", "", true, false, false, false, nil)\n}', "cache.go": 'package x\nfunc hear() {\n\trdb.Subscribe(ctx, "cache")\n\tgroup.Consume(ctx, topics, handler)\n}'},
        ["queue orders", "queue mails", "queue ${cfg.Subject}", "queue ${q.Name}", "queue bills"]),
    "an editor's and a menu's commands are none": ({"package.json": '{"dependencies": {"commander": "14", "@tiptap/core": "3"}}', "cli.ts": 'import { program } from "commander";\nprogram.command("sync");\nprogram.command(names.PULL);',
        "image.ts": "editor.chain().focus().command(({ tr }) => { tr.setMeta('a', 1); return true; }).run();", "Emoji.vue": "<script setup>\nprops.command(item)\n</script>", "task.ts": "editor.command(function (props) { return true; });"},
        ["command sync", "command ${names.PULL}"]),
    "a type of TypeScript is no GraphQL": ({"query.ts": "export type Query = {\n  duration: number;\n  progress: number;\n};\nexport type Subscription = { endpoint: string };",
        "schema.ts": "export const typeDefs = gql`\n  type Query {\n    orders: [Order]\n  }\n`;"}, ["query orders"]),
    "steps of a migration copy tables": ({"shop/models.py": "class Order(Base):\n    __tablename__ = 'orders'", "migrations/versions/a1_x.py": "class Order(Base):\n    __tablename__ = 'orders'\nclass Old(Base):\n    __tablename__ = 'old'"}, ["table orders"]),
    "a table that several steps name": ({"package.json": '{"dependencies": {"knex": "3"}}', "src/migrations/v1/10_b.ts": "await knex.schema.createTable(Tables.ORDERS, (t) => {});", "src/migrations/v1/2_a.ts": "await knex.schema.createTable(Tables.ORDERS, (t) => {});"},
        ["table ${Tables.ORDERS}"]),
    "tables by decorator": ({"a.ts": "@Table('person')\nexport class PersonTable {}\n@Table({ schema: 'x', name: 'face' })\nexport class FaceTable {}"}, ["table person", "table face"]),
    "sequelize's classes": ({"a.ts": "import { Table, Model } from 'sequelize-typescript';\n@Table\nexport class Person extends Model {}\n@Table({ timestamps: true })\nexport class Pet extends Model {}\n@Table({ tableName: 'toys' })\nexport class Toy extends Model {}"},
        ["table Person", "table Pet", "table toys"]),
    "bull's queues and what else processes": ({"package.json": '{"dependencies": {"bull": "4"}}', "a.js": 'mailQueue.process(send);\naliasMapper.process(response, (key) => key);\nconst videos = new Queue("video");\nvideos.process(async (job) => cut(job));'},
        ["queue mailQueue", "queue videos"]),
    "go's timers and what else is done once": ({"go.mod": "module x\nrequire github.com/go-co-op/gocron v1.37.0", "main.go": 'package main\nfunc main() {\n\tonce.Do(load)\n\tresp, err := client.Do(req)\n\ttick := time.NewTicker(time.Second)\n\ts.Every(1).Day().\n\t\tAt("10:30").Do(sweep)\n\ts.Cron("0 0 * * *").Do(backup)\n}'},
        ["command x", "schedule sweep", "schedule backup"]),
    "types of an API are no models": ({"shop/models.py": "class Permission(models.Model):\n    name = models.CharField()\nclass Special(Permission):\n    pass", "shop/graphql/types.py": "class UserPermission(Permission):\n    pass"}, ["table Permission", "table Special"]),
    "rust's tests in the file they test": ({"Cargo.toml": '[package]\nname = "shop"', "src/lib.rs": 'pub mod db;\n', "src/db.rs": 'fn make(c: &Connection) { c.execute("CREATE TABLE orders (id int)"); }\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn makes() { c.execute("CREATE TABLE a (id int)"); }\n}\n'},
        ["export db", "table orders"]),
    "a frame around pages is none": ({"src/routes/_public/shops.tsx": 'export const Route = createFileRoute("/_public/shops")({ component: Outlet })', "src/routes/_public/shops.index.tsx": 'export const Route = createFileRoute("/_public/shops/")({ component: Shops })',
        "src/routes/orders/route.tsx": 'export const Route = createFileRoute("/orders")({ component: Outlet })', "src/routes/orders/index.tsx": 'export const Route = createFileRoute("/orders/")({ component: Orders })',
        "src/routes/about.tsx": 'export const Route = createFileRoute("/about")({ component: About })'}, ["page /shops", "page /orders", "page /about"]),
    "a constant that begins with a slash": ({"src/const.ts": 'export const PREFIX = "/api/v2";', "src/orders.controller.ts": 'import { PREFIX } from "./const";\n@Controller()\nexport class Orders {\n  @Get(`${PREFIX}/orders`)\n  list() { return []; }\n}\n'},
        ["GET /api/v2/orders"]),
    "where a pattern of Django ends": ({"shop/urls.py": 'urlpatterns = [re_path(r"^orders/(?P<pk>[0-9]+)/$", views.show), re_path(r"^graphql/$", views.ask)]\n', "shop/views.py": "def show(request, pk):\n    pass\n\n\ndef ask(request):\n    pass\n"},
        ["ALL /orders/(?P<pk>[0-9]+)/", "ALL /graphql/"]),
    "an import by a package's name": ({"package.json": '{"workspaces": ["packages/*", "apps/*"], "dependencies": {"hono": "4"}}', "packages/auth/package.json": '{\n  "name": "@shop/auth"\n}', "packages/bills/package.json": '{"name":"bills"}',
        "packages/auth/server/index.ts": 'import { orders } from "bills/orders";\nimport { twoFactor } from "./routes/two-factor";\nexport const auth = new Hono().route("/two-factor", twoFactor).route("/bills", orders);\n',
        "packages/auth/server/routes/two-factor.ts": 'export const twoFactor = new Hono().post("/setup", (c) => c.json({}));\n', "packages/bills/src/orders.ts": 'export const orders = new Hono().get("/open", (c) => c.json({}));\n',
        "apps/web/router.ts": 'import { auth } from "@shop/auth/server";\nconst app = new Hono();\napp.route("/api/auth", auth);\nexport default app;\n',
        "apps/web/main.ts": 'import app from "./router";\nconst inner = new Hono().get("/state", (c) => c.json({}));\nconst basePath = process.env.BASE_PATH;\nconst server = new Hono();\nserver.route(basePath || "/", app);\nserver.route(process.env.INNER ?? "/inner", inner);\n'}, ["GET /inner/state", "POST /api/auth/two-factor/setup", "GET /api/auth/bills/open"]),
    "pages whose addresses are constants": ({"package.json": '{"dependencies": {"react-router-dom": "6"}}', "src/paths.ts": "export const RoutePaths = {\n  LAYERS: '/layers/list/',\n  TAGS: '/tags/',\n};\n", "src/api.ts": "export const Api = { TAGS: '/api/v1/tags/' };\n",
        "src/routes.tsx": "import { RoutePaths } from 'src/paths';\nexport const routes = [\n  { path: RoutePaths.LAYERS, Component: Layers },\n];\nexport const more = <Route path={RoutePaths.TAGS} element={<Tags />} />;\n"}, ["page /layers/list", "page /tags"]),
    "SQL that a page shows": ({"src/Sample.tsx": "export function Sample() {\n  return <Code text={'CREATE TABLE memories (id int)'} />;\n}\n"}, []),
    "jobs of Rails": ({"app/jobs/application_job.rb": "class ApplicationJob < ActiveJob::Base\nend", "app/jobs/mail_job.rb": "class MailJob < ApplicationJob\nend", "app/jobs/regular/sweep.rb": "module Jobs\n  class Failed < StandardError; end\n  class Sweep < ::Jobs::Scheduled\n    every 1.hour\n  end\nend"},
        ["job MailJob", "job Sweep"]),
    "a signature is no command": ({"a.php": "<?php $signature = hash_hmac('sha256', $body, $key);"}, []),
    "a name that calls and tags give is no constant": ({"cli.py": 'def add(sub, name):\n    sub.add_argument("--x", action="append")\n    for action in ALL:\n        sub.add_parser(action)\n    sub.add_parser(name)', "Tabs.tsx": 'const more = <Tabs.Screen\n  name="Home"\n/>;\nconst all = names.map((name) => <Tabs.Screen name={name} />);'},
                                                   ["command ${action}", "command ${name}", "screen Home", "screen ${name}"]),
    "an attribute behind another that holds brackets": ({"Tabs.tsx": 'const more = <Tabs.Screen\n  options={{ title: "Home", icon: () => { return <Icon color="red" />; } }}\n  {...rest}\n  name="Home"\n/>;\nconst all = names.map((name) => <Tabs.Screen name={name} />);'}, ["screen Home", "screen ${name}"]),
    "constants that no semicolon ends": ({"package.json": '{"dependencies": {"express": "5"}}', "app.js": "const app = express()\nlet base, admin\nbase = '/base'\nadmin = '/admin'\napp.get(base, show)\napp.delete(admin, drop)"}, ["GET /base", "DELETE /admin"]),
    "a name with two texts is none": ({"cli.py": 'def a():\n    own = "open"\n    sub.add_parser(own)\ndef b():\n    own = "shut"\n    sub.add_parser(own)'}, ["command ${own}", "command ${own} (2)"]),
    "an address that is not written yet": ({"app.ts": 'const app = Fastify();\napp.get("/in", show);\napp.register(orders, { prefix:'}, ["GET /in"]),
    "two addresses of one function that are one": ({"items.py": 'from fastapi import APIRouter\nrouter = APIRouter(prefix="/items")\n@router.get("")\n@router.get("/")\ndef items(): ...', "app.py": "from flask import Flask\napp = Flask(__name__)\n@app.route('/f')\n@app.route('/f', methods=['POST'])\ndef f(): ...\n@app.route('/g')\n@app.route('/g')\ndef g(): ..."},
        ["GET /items", "GET /f", "POST /f", "GET /g"]),
    "two calls that read alike and lead elsewhere": ({"go.mod": "module x\n", "web.go": 'package x\nfunc Routes(m *web.Router) {\n\tpath, handler := ping.New()\n\tm.Post(path+"/x", handler)\n\tpath, handler = runs.New()\n\tm.Post(path+"/x", handler)\n}\n'}, ["POST ${path}/x", "POST ${path}/x (2)", "export Routes"]),
    "files beside an API": ({"Cargo.toml": '[dependencies]\naxum = "0.9"', "src/web.rs": 'fn app() { Router::new().nest_service("/api", api()).nest_service("/files", ServeDir::new("files")) }'}, ["GET /files/*"]),
    # Two of one name in a file.
    "a route given twice": ({"app.js": 'const express = require("express");\nconst app = express();\napp.get("/carts", all);\napp.get("/carts", mine);'}, ["GET /carts", "GET /carts (2)"]),
    "two routers of tRPC": ({"api.ts": "export const carts = router({ list: publicProcedure.query(all) });\nexport const orders = router({ list: publicProcedure.query(all) });"}, ["procedure list", "procedure list (2)"]),
    "a schedule used twice": ({"jobs.js": "cron.schedule('0 0 * * *', send);\ncron.schedule('0 0 * * *', () => purge());"}, ["schedule 0 0 * * *", "schedule 0 0 * * * (2)"]),
    # Pages.
    "react router, nested elements": ({"src/App.tsx": '<Routes>\n  <Route path="/" element={<Layout />}>\n    <Route index element={<Home />} />\n    <Route path="orders">\n      <Route index element={<Orders />} />\n      <Route path="new" element={<NewOrder />} />\n    </Route>\n'
                                                      '    <Route path="refunds"><Route path="new" element={<NewRefund />} /></Route>\n  </Route>\n  <Route path="*" element={<Lost />} />\n</Routes>'},
                                      ["page /", "page /orders", "page /orders/new", "page /refunds/new", "page /*"]),
    "react router, nested objects": ({"package.json": '{"dependencies": {"react-router": "7"}}', "src/router.tsx": 'createBrowserRouter([{ path: "/", element: <Root />, children: [\n  { index: true, element: <Home /> },\n  { path: "orders", loader: load, element: <Orders />, children: [{ path: "new", element: <NewOrder /> }] },\n'
                                      '  { element: <About />, path: "about" },\n  { path: "reports", lazy: () => import("./reports") },\n] }])'},
                                     ["page /", "page /orders", "page /orders/new", "page /about", "page /reports"]),
    "vue router with more in each route": ({"package.json": '{"dependencies": {"vue-router": "5"}}', "src/router.js": "export const routes = [\n  { path: '/', component: Home },\n  { path: '/users', meta: { requiresAuth: true }, component: Users },\n];"}, ["page /", "page /users"]),
    "tanstack's first page": ({"src/routes/index.tsx": 'export const Route = createFileRoute("/")({ component: Home })', "src/routes/_auth.orders.tsx": 'export const Route = createFileRoute("/_auth/orders")({ component: Orders })'}, ["page /", "page /orders"]),
    "remix": ({"package.json": '{"dependencies": {"@remix-run/react": "2"}}', **{f"app/routes/{name}": "export default function Page() { return null }" for name in (
        "_index.tsx", "_auth.tsx", "_auth.login.tsx", "orders.tsx", "orders._index.tsx", "orders.$id.tsx", "blog_.$slug.tsx", "about/route.tsx", "about/header.tsx")}},
              ["page /", "page /login", "page /orders", "page /orders/$id", "page /blog/$slug", "page /about"]),
    "several apps in one repository": ({"web/package.json": NEXT, "admin/package.json": '{"dependencies": {"vite": "6"}}', "phone/package.json": '{"dependencies": {"expo-router": "4"}}', "web/app/orders/page.tsx": "export default function Orders() { return null }",
                                        "web/app/orders/order-table.tsx": "export function OrderTable() { return null }", "admin/src/pages/users/UserRow.tsx": "export default function UserRow() { return null }", "phone/app/index.tsx": "export default function Home() { return null }"},
                                       ["page /orders", "page /"]),
    "django's admin": ({"shop/urls.py": 'from django.contrib import admin\nurlpatterns = [path("admin/", admin.site.urls)]\n'}, ["GET /admin/"]),
    # Tables.
    "prisma under the names of its tables": ({"prisma/schema.prisma": 'model Category {\n  id Int @id\n  @@map("categories")\n}\n', "prisma/migrations/1/migration.sql": 'CREATE TABLE "categories" ("id" INTEGER NOT NULL);'}, ["table categories"]),
    "sqlalchemy through a class of the project's own": ({"requirements.txt": "Flask-SQLAlchemy", "app/models.py": "class Order(db.Model):\n    __tablename__ = 'customer_orders'\n    id = db.Column(db.Integer)\nclass Post(Paged, db.Model):\n    id = db.Column(db.Integer)\n"}, ["table customer_orders", "table Post"]),
    "names as each database quotes them": ({"db/schema.sql": 'CREATE TABLE `carts` (id int);\nCREATE TABLE [dbo].[Invoices] (id int);\nCREATE TABLE IF NOT EXISTS "public"."order_items" (id int);\nCREATE UNLOGGED TABLE billing.sessions (id int);\nCREATE TEMP TABLE scratch (id int);\n'},
                                           ["table carts", "table Invoices", "table order_items", "table billing.sessions"]),
    "a migration's way back": ({"db/1.sql": "-- +goose Up\nCREATE TABLE users (id int);\n-- +goose Down\nDROP TABLE users;\n", "mate/1.sql": "-- migrate:up\nCREATE TABLE posts (id int);\n-- migrate:down\nDROP TABLE posts;\n", "more/1_pay.up.sql": "CREATE TABLE payments (id int);", "more/1_pay.down.sql": "DROP TABLE payments;"},
                               ["table users", "table posts", "table payments"]),
    "migrations run in the order of their numbers": ({"db/V2__a.sql": "CREATE TABLE carts (id int);", "db/V10__b.sql": "DROP TABLE carts;\nALTER TABLE old RENAME TO renamed;", "db/V1__c.sql": "CREATE TABLE old (id int);\nINSERT INTO old VALUES ('create table fake (id int)');"}, ["table renamed"]),
    "a drop says nothing about another database": ({"billing/1.sql": "CREATE TABLE events (id int);", "shop/1.sql": "CREATE TABLE events (id int);\nDROP TABLE events;"}, ["table events"]),
    "a type and what a function takes, which only look like pages": ({"package.json": '{"dependencies": {"react-router": "7"}}', "src/router.tsx": (
        "type Row = { component: Item; index: number };\ntype Place = { element: ReactNode, path: string };\nconst { component, index: at } = props;\nconst { element, path: own }: Place = place;\n"
        "rows.push({ component: Card, index: 3 });\nexport const links = places.map(({ element, path: own }) => own);\nexport function show({ element, path: own }: Place): ReactNode { return element; }\n"
        "export const Row = ({ component, path: own = '/' }) => own;\nexport function Guard({ component, path: own }: { component: Item; path: string }) { return component; }\n"
        "Guard.propTypes = { component: PropTypes.elementType, path: PropTypes.string.isRequired };\nfor (const { element, path: own } of Object.values(places)) show(element);\n"
        "export function Held(props) {\n  const { element, path: own } = props;\n  const { row: { element: shown, path: at } }: Held = props;\n  return element;\n}\nexport function both({ all = [{ path: first, element: <First /> }] }) { return all; }\n"
        "const [{ path: own, element }] = places;\nconst place = z.object({ path: z.string(), component: z.any() });\nexport const props = { path: { type: String, required: true }, component: Object };\n"
        "export const at = ({ element, path: own }, index = 0) => own;\nfor (const one of [{ path: more, element: <More /> }]) places.push(one);\nexport function all(rows = [{ path: last, element: <Last /> }]) { return rows; }\n"
        "export const places = [{ index: true, element: <Home /> }, { path: paths.orders, element: <Orders /> }, { path: users, element: <Users /> }];\n")},
        ["page /", "page /${first}", "page /${last}", "page /${more}", "page /${paths.orders}", "page /${users}"]),
    "react router's own list": ({"package.json": '{"dependencies": {"react-router": "7", "@react-router/dev": "7"}}',
        "app/routes.ts": 'import { type RouteConfig, index, layout, prefix, route } from "@react-router/dev/routes";\nexport default [\n  index("routes/home.tsx"),\n  layout("./auth/frame.tsx", [route("login", "./auth/login.tsx")]),\n'
                         '  route("orders", "./orders/frame.tsx", [index("./orders/all.tsx"), route(":id", "./orders/one.tsx")]),\n  ...prefix("api", [route("hooks/pay", "./pay.ts")]),\n] satisfies RouteConfig;\n',
        **{f"app/{name}": "export default function Page() { return null }\n" for name in ("routes/home.tsx", "routes/unused.tsx", "auth/frame.tsx", "orders/frame.tsx", "orders/all.tsx", "orders/one.tsx")},
        "app/auth/login.tsx": "export async function action({ request }) { return signIn(request) }\nexport default function Login() { return null }\n", "app/pay.ts": "export async function action({ request }) { return paid(request) }\n"},
        ["page /", "page /login", "POST /login", "page /orders", "page /orders/:id", "POST /api/hooks/pay"]),
    "remix folders": ({"package.json": '{"dependencies": {"@remix-run/react": "^2.9.0"}}', **{f"app/routes/{name}.tsx": "export default function Page() { return null }" for name in ("about/route", "about/header", "blog/index", "blog/list", "cards/card", "faq")}},
                      ["page /about", "page /blog", "page /faq"]),
    "remix folders of the first kind": ({"package.json": '{"dependencies": {"@remix-run/react": "^1.9.0"}}', **{f"app/routes/{name}.tsx": "export default function Page() { return null }" for name in ("orders/$id", "orders/index")}}, ["page /orders/$id", "page /orders"]),
    "remix folders with a plus": ({"package.json": '{"dependencies": {"@remix-run/react": "^2.9.0", "remix-flat-routes": "0.6"}}', **{f"app/routes/{name}.tsx": "export default function Page() { return null }" for name in ("_auth+/login", "users+/_layout", "users+/index", "users+/$name_+/notes")}},
                                  ["page /login", "page /users", "page /users/$name/notes"]),
    "react router's pages in folders": ({"package.json": '{"dependencies": {"@react-router/dev": "7", "react-router-auto-routes": "1"}}', "app/routes.ts": "import { type RouteConfig } from '@react-router/dev/routes'\nimport { autoRoutes } from 'react-router-auto-routes'\nexport default autoRoutes() satisfies RouteConfig\n",
                                         **{f"app/routes/{name}.tsx": "export default function Page() { return null }" for name in ("_auth/_layout", "_auth/login", "_auth/login.server", "users/$name/+shared/card", "users/$name/index", "robots[.]txt")}},
                                        ["page /login", "page /users/$name", "page /robots.txt"]),
    "solid start": ({"package.json": '{"dependencies": {"@solidjs/start": "1"}}', "src/routes/index.tsx": "export default function Home() {}", "src/routes/orders/[id].tsx": "export default function Order() {}"}, ["page /", "page /orders/[id]"]),
    # A name takes a text only where the code proves it.
    "a constant called as an entry is": ({"package.json": '{"dependencies": {"commander": "14", "bullmq": "5", "drizzle-orm": "1", "express": "5"}}', "cli.js": "const name = 'acme';\nprogram.name(name);\nfor (const cmd of commands) program.command(cmd.name).action(cmd.run);\n",
                                          "jobs.ts": "import { Worker } from 'bullmq';\nconst name = 'acme';\nexport const start = (queue: Conf) => new Worker(queue.name, run);\n", "schema.ts": "import { pgTable } from 'drizzle-orm/pg-core';\nconst name = 'shop';\nexport const make = (t: Conf) => pgTable(t.name, {});\n",
                                          "app.js": "const app = express();\nconst path = '/health';\napp.get(path, ok);\nfor (const hook of hooks) app.post(hook.path, hook.run);\n"},
                                         ["command ${cmd.name}", "queue ${queue.name}", "table ${t.name}", "GET /health", "POST ${hook.path}"]),
    "a constant called as a loop's or a function's own name": ({"package.json": '{"dependencies": {"bullmq": "5"}}', "cli.py": "name = 'acme'\nsub = ArgumentParser(name).add_subparsers()\nfor name, run in COMMANDS.items():\n    sub.add_parser(name).set_defaults(run=run)\n",
                                                               "jobs.ts": "import { Worker } from 'bullmq';\nconst mails = 'mails';\nexport const one = (mails: string) => new Worker(mails, run);\nexport const two = (queue = 'orders') => new Worker(queue, run);\n"},
                                                              ["command ${name}", "queue ${mails}", "queue ${queue}"]),
    "names that other files hold": ({"package.json": '{"dependencies": {"bullmq": "5", "knex": "3"}}', "src/globals.ts": "export enum Tables {\n  USERS = 'app_users',\n}\nexport const JOBS = { MAILS: 'mails' } as const;\n", "src/other.ts": "export const Topics = { MAILS: 'topic-mails', USERS: 'topic-users' };\n",
                                     "src/migrations/001_init.ts": "import { Tables } from '~/globals';\nexport const up = (knex) => knex.schema.createTable(Tables.USERS, (t) => {});\n", "src/worker.ts": "import { Worker } from 'bullmq';\nimport { JOBS } from './globals';\nnew Worker(JOBS.MAILS, run);\n"},
                                    ["table app_users", "queue mails"]),
    "one holder of two": ({"package.json": '{"dependencies": {"bullmq": "5"}}', "q.ts": "import { Worker } from 'bullmq';\nenum Queues { MAILS = 'mails' }\nenum Topics { MAILS = 'topic-mails' }\nnew Worker(Queues.MAILS, run);\n"}, ["queue mails"]),
    "a page's address that another file computes": ({"package.json": '{"dependencies": {"react-router-dom": "6"}}', "src/paths.ts": "export const ORDERS = makePath('orders');\n", "src/api.ts": "export const endpoints = { ORDERS: '/api/v2/orders' };\n",
                                                     "src/App.tsx": "import { ORDERS } from './paths';\nexport const App = () => <Routes><Route path={ORDERS} element={<Orders />} /></Routes>;\n"}, ["page /${ORDERS}"]),
}


def names(root):
    return [way.name for way in forge.adopt_ways.find(root)[1]]


@pytest.mark.parametrize("case", DECLARED)
def test_every_kind_of_way_in_is_found(tmp_path, case):
    files, expected = DECLARED[case]
    write(tmp_path, files)
    assert sorted(names(tmp_path)) == sorted(expected)


def test_routes_say_the_address_that_other_files_hang_them_under(tmp_path):
    write(tmp_path, {
        "server/app.ts": 'import express from "express";\nimport users, { admin } from "./users";\nimport shop from "./shop";\nconst app = express();\napp.use("/users", users);\napp.use("/api", shop);\n',
        "server/users.ts": 'const router = Router();\nrouter.get("/", list);\nrouter.get("/:id", one);\nexport default router;\n',
        "server/shop.ts": 'import orders from "./orders";\nconst router = Router();\nrouter.use("/orders", orders);\nexport default router;\n',
        "server/orders.ts": 'const router = Router();\nrouter.post("/:id/pay", pay);\nexport default router;\n',
        "py/main.py": 'from .routers import items\napp = FastAPI()\napp.include_router(items.router, prefix="/items")\n',
        "py/routers/items.py": 'router = APIRouter()\n@router.get("/{id}")\ndef one(id): ...\n',
        "dj/urls.py": 'urlpatterns = [path("shop/", include("dj.shop.urls")), path("faq/", faq)]\n',
        "dj/shop/urls.py": 'urlpatterns = [path("cart/", cart)]\n',
        "os/apps.py": 'class Shop(AppConfig):\n    def ready(self):\n        self.basket_app = apps.get_app_config("basket")\n    def get_urls(self):\n        return [path("basket/", include(self.basket_app.urls[0]))]\n',
        "os/basket/apps.py": 'class Basket(AppConfig):\n    label = "basket"\n    def get_urls(self):\n        return [path("", self.view.as_view()), path("add/<int:pk>/", self.add.as_view())]\n'})
    assert set(names(tmp_path)) == {"GET /users", "GET /users/:id", "POST /api/orders/:id/pay", "GET /items/{id}", "ALL /shop/cart/", "ALL /faq/", "ALL /basket/", "ALL /basket/add/<int:pk>/"}


EXPRESS = '{"private": true, "dependencies": {"express": "5"}}'

# One file hangs up the routes of another: the files, and the addresses that a caller then uses.
HUNG = {
    "two routers of one file": (
        {"package.json": EXPRESS, "routes.js": "const shop = express.Router(), admin = express.Router();\nshop.get('/products', list);\nadmin.delete('/users/:id', remove);\nmodule.exports = { shop, admin };\n",
         "app.js": "const { shop, admin } = require('./routes');\nconst app = express();\napp.use('/shop', shop);\napp.use('/admin', requireAdmin, admin);\n"},
        ["GET /shop/products", "DELETE /admin/users/:id"]),
    "a router that the call requires itself, and a function that makes one": (
        {"package.json": EXPRESS, "app.js": "const makeRefunds = require('./refunds');\nconst app = express();\napp.use('/carts', require('./carts'));\napp.use('/refunds', makeRefunds(db));\n",
         "carts.js": "const router = require('express').Router();\nrouter.post('/checkout', pay);\nmodule.exports = router;\n",
         "refunds.js": "module.exports = (db) => {\n  const router = express.Router();\n  router.delete('/:id', remove);\n  return router;\n};\n"},
        ["POST /carts/checkout", "DELETE /refunds/:id"]),
    "hono": (
        {"package.json": '{"dependencies": {"hono": "4"}}', "books.ts": "const books = new Hono()\nbooks.get('/:id', one)\nexport default books\n", "authors.ts": "export const authors = new Hono()\n  .get('/', all)\n",
         "index.ts": "import books from './books'\nimport { authors } from './authors'\nconst app = new Hono().basePath('/api')\napp.route('/books', books)\napp.route('/authors', authors)\n"},
        ["GET /api/books/:id", "GET /api/authors"]),
    "fastify": (
        {"package.json": '{"dependencies": {"fastify": "5"}}', "orders.ts": "export const orders: FastifyPluginAsync = async (app) => {\n  app.delete('/:id', remove)\n}\n",
         "server.ts": "import { orders } from './orders'\nconst fastify = Fastify()\nfastify.register(orders, { prefix: '/v1/orders' })\nfastify.register(async (api) => {\n  api.get('/ping', async () => 1)\n}, { prefix: '/inner' })\n"},
        ["DELETE /v1/orders/:id", "GET /inner/ping"]),
    "nest, under one address for all": (
        {"package.json": '{"dependencies": {"@nestjs/core": "11"}}', "main.ts": "app.setGlobalPrefix('api');\n", "app.module.ts": "@Module({ controllers: [Orders] })\nexport class AppModule {}\n", "orders.ts": "import { Controller, Get } from '@nestjs/common';\n@Controller('orders')\nexport class Orders {\n  @Get(':id')\n  one() {}\n}\n"},
        ["GET /api/orders/:id"]),
    "fastapi": (
        {"settings.py": 'class Settings:\n    API: str = "/api/v1"\n\n\nsettings = Settings()\n', "users.py": 'public = APIRouter()\nadmin = APIRouter(prefix="/admin")\n@public.get("/profile/{name}")\ndef profile(name): ...\n@admin.delete("/users/{id}")\ndef remove(id): ...\n',
         "api.py": "import users\napi = APIRouter()\napi.include_router(users.public)\napi.include_router(users.admin)\n", "main.py": "from api import api\nfrom settings import settings\napp = FastAPI()\napp.include_router(api, prefix=settings.API)\n"},
        ["GET /api/v1/profile/{name}", "DELETE /api/v1/admin/users/{id}"]),
    "flask, where a blueprint's routes stand in files of their own": (
        {"shop/__init__.py": 'from flask import Blueprint\nbp = Blueprint("shop", __name__, url_prefix="/old")\nfrom shop import orders\n', "shop/orders.py": 'from shop import bp\n@bp.get("/orders/<int:id>")\ndef one(id): ...\n',
         "blog.py": 'bp = Blueprint("blog", __name__, url_prefix="/blog")\n@bp.get("/new")\ndef new(): ...\n', "app.py": 'from shop import bp as shop_bp\nimport blog\napp = Flask(__name__)\napp.register_blueprint(shop_bp, url_prefix="/shop")\napp.register_blueprint(blog.bp)\n'},
        ["GET /shop/orders/<int:id>", "GET /blog/new"]),
    "django": (
        {"settings.py": 'ROOT_URLCONF = "urls"\n', "urls.py": 'from django.contrib import admin\nfrom django.urls import include, path\nrouter = DefaultRouter()\nrouter.register(r"orders", OrderViewSet)\nurlpatterns = [\n    path("admin/", admin.site.urls),\n    path("api/", include(router.urls)),\n'
                    '    path("teams/", include([path("", teams), path("<int:pk>/", team)])),\n    path("users/", include([path("<int:pk>/", user)])),\n]\n'},
        ["GET /admin/", "ALL /api/orders", "ALL /teams/", "ALL /teams/<int:pk>/", "ALL /users/<int:pk>/"]),
    "go, where functions are given a group": (
        {"go.mod": "module x\nrequire github.com/gin-gonic/gin v1.11.0\n", "main.go": 'package main\nimport "x/routes"\nfunc main() {\n\tr := gin.Default()\n\tv1 := r.Group("/api")\n\troutes.Users(v1)\n\troutes.Orders(v1.Group("/orders"), db)\n}\n',
         "routes/routes.go": 'package routes\nfunc Users(rg *gin.RouterGroup) {\n\trg.GET("/users", list)\n}\nfunc Orders(g *gin.RouterGroup, db *DB) {\n\tg.POST("/:id/pay", pay)\n}\n'},
        ["command x", "GET /api/users", "POST /api/orders/:id/pay"]),
    "go, where a function makes a router": (
        {"go.mod": "module x\nrequire github.com/go-chi/chi/v5 v5.2.0\n", "a/a.go": 'package a\nimport "github.com/go-chi/chi/v5"\nfunc Routes() http.Handler {\n\tr := chi.NewRouter()\n\tr.Mount("/debug", debug())\n\treturn r\n}\nfunc debug() http.Handler {\n\tr := chi.NewRouter()\n\tr.Get("/vars", vars)\n\treturn r\n}\n', "main.go": "package main\nfunc main() {}\n"},
        ["command x", "GET /debug/vars"]),
    "axum": (
        {"Cargo.toml": '[dependencies]\naxum = "0.8"\n', "src/users.rs": 'pub fn router() -> Router {\n    Router::new().route("/{id}", get(one).delete(remove))\n}\n',
         "src/web.rs": 'mod users;\nfn app() -> Router {\n    Router::new().nest("/users", users::router()).nest("/inner", Router::new().route("/ping", get(ping)))\n}\nasync fn run() {\n    axum::serve(listener, app()).await.unwrap();\n}\n'},
        ["GET /users/{id}", "DELETE /users/{id}", "GET /inner/ping"]),
    "actix": (
        {"Cargo.toml": '[dependencies]\nactix-web = "4"\n', "src/users.rs": '#[get("/{id}")]\nasync fn one() {}\npub fn routes(cfg: &mut web::ServiceConfig) {\n    cfg.service(one);\n}\n',
         "src/web.rs": 'mod users;\nfn app() {\n    App::new().service(web::scope("/users").configure(users::routes));\n}\n'},
        ["GET /users/{id}"]),
    "axum, where several modules have a function of one name": (
        {"src/main.rs": 'use crate::shop::{self, lines as rows};\nmod health;\nmod items;\nmod shop;\n\nasync fn main() {\n    axum::serve(listener, app()).await.unwrap();\n}\n\nfn app() -> Router {\n    let all = items::router();\n    let more = extra();\n    Router::new().nest("/health", health::router()).nest("/items", all).nest("/shop", shop::router()).nest("/rows", rows::router())\n'
                        '        .nest("/admin", admin()).nest("/more", more)\n}\n\nfn admin() -> Router {\n    Router::new().route("/", get(list)).nest("/sub", Router::new().route("/e", get(list)))\n}\n\nfn extra() -> Router {\n    Router::new().route("/f", get(list))\n}\n',
         "src/health/mod.rs": "mod routes;\npub use routes::router;\n", **{f"src/{file}.rs": f'pub fn router() -> Router {{\n    Router::new().route("/{own}", get(list))\n}}\n' for file, own in (("health/routes", "a"), ("items", "b"), ("shop/mod", "c"), ("shop/lines", "d"))}},
        ["GET /health/a", "GET /items/b", "GET /shop/c", "GET /rows/d", "GET /admin", "GET /admin/sub/e", "GET /more/f"]),
}


@pytest.mark.parametrize("case", HUNG)
def test_a_route_says_the_address_under_which_its_router_hangs(tmp_path, case):
    files, expected = HUNG[case]
    write(tmp_path, files)
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert sorted(way.name for way in ways) == sorted(expected) and not any("may lack" in gap or "group elsewhere" in gap for gap in gaps)


def test_routes_that_functions_without_a_router_add_in_go(tmp_path):
    """Gitea's own router, and packages under names of their own."""
    write(tmp_path, {"go.mod": "module example.com/shop\n", "routers/init.go": 'package routers\nimport (\n\tapiv1 "example.com/shop/routers/api/v1"\n\tweb_routers "example.com/shop/routers/web"\n\t"example.com/shop/modules/web"\n)\n'
                     'func Normal() *web.Router {\n\tr := web.NewRouter()\n\tr.Mount("/api/v1", apiv1.Routes())\n\tr.Mount("/admin", web_routers.Routes())\n\treturn r\n}\n',
                     "main.go": "package main\nfunc main() {}\n", "routers/web/web.go": 'package web\nfunc Routes() *web.Router {\n\tm := web.NewRouter()\n\taddOrders(m)\n\taddLines := func() {\n\t\tm.Get("/lines", lines.List)\n\t}\n\tm.Group("/{type:open}", addLines, signedIn)\n\tm.Group("/{type:paid}", addLines)\n\tm.Group("/shops", func() {\n\t\tm.Get("/{id}", shops.Show)\n\t\taddLines()\n\t\taddPrices := func() {\n\t\t\tm.Get("/prices", prices.List)\n\t\t}\n\t\tm.Group("/{type:new}", addPrices)\n\t})\n\treturn m\n}\nfunc addOrders(m *web.Router) {\n\tm.Get("/orders", orders.List)\n}\n',
                     "routers/api/v1/api.go": 'package v1\nfunc Routes() *web.Router {\n\tm := web.NewRouter()\n\tm.Group("/user", func() {\n\t\tm.Combo("/repos", scoped()).Get(repo.List).\n\t\t\tPost(bind(Option{}), repo.Create)\n\t\tm.Group("/{id}", func() {\n\t\t\tm.Get("", user.Show)\n'
                     '\t\t\tm.Methods("PUT, DELETE", "/star", user.Star)\n\t\t}, reqToken())\n\t})\n\tm.Get("/version", misc.Version)\n\treturn m\n}\n'})
    assert names(tmp_path) == ["GET /api/v1/user/repos", "POST /api/v1/user/repos", "GET /api/v1/user/{id}", "PUT /api/v1/user/{id}/star", "DELETE /api/v1/user/{id}/star", "GET /api/v1/version", "GET /admin/{type:open}/lines", "GET /admin/{type:paid}/lines", "GET /admin/shops/lines", "GET /admin/shops/{id}", "GET /admin/shops/{type:new}/prices", "GET /admin/orders", "command shop"]


def test_a_router_of_any_type_is_followed_and_what_only_looks_like_one_is_left_out(tmp_path):
    write(tmp_path, {"go.mod": "module example.com/base\n", "apis/base.go": 'package apis\nfunc NewRouter(app core.App) {\n\tpbRouter := router.NewRouter(app)\n\tapiGroup := pbRouter.Group("/api")\n\tbindOrders(app, apiGroup)\n}\n',
                     "main.go": "package main\nfunc main() {}\n", "apis/orders.go": 'package apis\nfunc bindOrders(app core.App, rg *router.RouterGroup[*core.RequestEvent]) {\n\tsub := rg.Group("/orders").Bind(RequireAuth())\n\tsub.GET("/{id}", show)\n}\n',
                     "jsvm/binds.go": 'package jsvm\nfunc bind(v any) {\n\tapis.Static(v, true)\n\tapis.Static(os.DirFS(v), true)\n\te.Static(assets, "public")\n}\n',
                     "tools/src/main.rs": "fn main() {\n    let r = self;\n    total.merge(r);\n}\n"})
    assert names(tmp_path) == ["GET /api/orders/{id}", "GET ${assets}/*", "command base"]


def test_a_long_schema_is_read(tmp_path):
    write(tmp_path, {"schema.graphql": '"""' + "x" * (1 << 20) + '"""\ntype Query {\n  orders: [Order]\n}\n'})
    assert names(tmp_path) == ["query orders"]


def test_a_router_that_nothing_hangs_up_is_told(tmp_path):
    write(tmp_path, {"package.json": EXPRESS, "a.js": "const router = express.Router();\nrouter.get('/list', list);\nmodule.exports = router;\n", "app.js": "for (const file of files) app.use(prefix(file), load(file));\n",
                     "examples/b.js": "const router = express.Router();\nrouter.get('/demo', demo);\nmodule.exports = router;\n"})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways] == ["GET /list"]
    assert "1 of 1 route may lack the beginning of the address, as what hangs up the router was not followed to where the program starts: a.js:2." in gaps


# What a route leads to: the place of the code that answers, where that is another file, and all that the route names.
LEADS = {
    "express": (
        {"package.json": EXPRESS, "cart.ts": "export function addItem(req, res) {}\nexport function requireUser(req, res, next) {}\nexport function limit(n) {}\n",
         "app.ts": 'import { addItem, requireUser, limit } from "./cart";\nconst app = express();\napp.post("/a", requireUser, limit(5), addItem);\napp.get("/b", [\n  requireUser,\n], addItem);\napp.get("/c", requireUser, async (req, res) => { res.json(1); });\n'
                   'app.route("/d").get(requireUser, addItem);\napp.get("/e", addItem, (err, req, res, next) => { next(); });\n'},
        {"POST /a": ("cart.ts:1", "requireUser, limit(5), addItem"), "GET /b": ("cart.ts:1", "[requireUser], addItem"), "GET /c": ("", "requireUser, …"), "GET /d": ("cart.ts:1", "requireUser, addItem"), "GET /e": ("cart.ts:1", "addItem")}),
    "a handler that a caller or a setting picks": (
        {"package.json": EXPRESS, "orders.js": "exports.open = (req, res) => { res.json([]); };\nexports.closed = (req, res) => { res.status(401).end(); };\n",
         "app.js": "const { closed, open } = require('./orders');\nconst app = express();\nfunction one(app, list = closed) { app.get('/one', list); }\nfunction two(app, { list } = { list: closed }) { app.get('/two', list); }\nfunction three(app, options) { const { list = closed } = options; app.get('/three', list); }\n"
                   "function four(app, options) { const list = options.list || closed; app.get('/four', list); }\none(app, open);\ntwo(app, { list: open });\nthree(app, { list: open });\nfour(app, { list: open });\nconst list = process.env.DEMO ? open : closed;\napp.get('/five', list);\napp.get('/six', closed);\n"},
        {**{f"GET /{path}": ("", "list") for path in ("one", "two", "three", "four", "five")}, "GET /six": ("orders.js:2", "closed")}),
    "fastify": (
        {"package.json": '{"dependencies": {"fastify": "5"}}', "cart.ts": "export async function addItem(req, res) {}\nexport function requireUser(req, res) {}\n",
         "app.ts": 'import { addItem, requireUser } from "./cart";\nconst app = Fastify();\napp.post("/a", { preHandler: [requireUser] }, addItem);\napp.route({ method: "GET", url: "/b", preHandler: requireUser, handler: addItem });\n'},
        {"POST /a": ("cart.ts:1", "{preHandler:[requireUser]}, addItem"), "GET /b": ("cart.ts:1", "requireUser, addItem")}),
    "echo, which names what comes first last": (
        {"go.mod": "module x\nrequire github.com/labstack/echo/v4 v4.13.0\n", "api/cart.go": "package api\nfunc AddItem(c echo.Context) error { return nil }\nfunc RequireUser(next echo.HandlerFunc) echo.HandlerFunc { return next }\n",
         "web/web.go": 'package web\nimport (\n\t"github.com/labstack/echo/v4"\n\t"x/api"\n)\nfunc run() {\n\te := echo.New()\n\te.POST("/a", api.AddItem, api.RequireUser)\n}\n'},
        {"POST /a": ("api/cart.go:2", "api.RequireUser, api.AddItem")}),
    "go, where two functions give different handlers one name": (
        {"go.mod": "module shop\n", "api/api.go": "package api\nfunc (a *OrderAPI) List(c *gin.Context) {}\nfunc (a *AdminAPI) List(c *gin.Context) {}\n",
         "web/web.go": 'package web\nimport "shop/api"\nfunc Shop() {\n\tg := gin.New()\n\torders := api.OrderAPI{DB: db}\n\tg.GET("/a", orders.List)\n}\nfunc Admin() {\n\tg := gin.New()\n\torders := api.AdminAPI{DB: db}\n\tg.GET("/b", orders.List)\n}\n'},
        {"GET /a": ("api/api.go:2", "orders.List"), "GET /b": ("api/api.go:3", "orders.List")}),
    "fastapi, where the function stands right below": (
        {"models.py": "class Item(BaseModel):\n    title: str\n", "items.py": 'from models import Item\nrouter = FastAPI()\n@router.get("/a", response_model=Item)\ndef read(): ...\n'}, {"GET /a": ("", "")}),
    "flask": ({"views.py": "def add():\n    return 1\n", "app.py": 'from views import add\napp = Flask(__name__)\napp.add_url_rule("/a", view_func=add, methods=["POST"])\napp.add_url_rule("/b", view_func=add, endpoint="b")\n'},
              {"POST /a": ("views.py:1", "view_func=add"), "GET /b": ("views.py:1", "view_func=add")}),
    "starlette, whose endpoint is the function": ({"views.py": "async def add(request):\n    return 1\n", "app.py": 'from starlette.applications import Starlette\nfrom starlette.routing import Route\nfrom views import add\napp = Starlette(routes=[Route("/a", methods=["POST"], endpoint=add)])\n'}, {"POST /a": ("views.py:1", "endpoint=add")}),
    "next": ({"package.json": NEXT, "lib/cart.ts": "export async function add(req) {\n  return 1;\n}\nexport function withUser(f) { return f; }\n", "app/api/cart/route.ts": 'import { add, withUser } from "@/lib/cart";\nexport const POST = withUser(add);\n'}, {"POST /api/cart": ("lib/cart.ts:1", "")}),
    "axum": ({"src/cart.rs": "pub async fn add_item() {}\n", "src/web.rs": 'mod cart;\nfn app() {\n    let app = Router::new().route("/a", post(cart::add_item));\n}\n'}, {"POST /a": ("src/cart.rs:1", "cart::add_item")}),
}


@pytest.mark.parametrize("case", LEADS)
def test_a_route_leads_to_the_code_that_answers(tmp_path, case):
    files, expected = LEADS[case]
    write(tmp_path, files)
    assert {way.name: (way.behind, way.leads) for way in forge.adopt_ways.find(tmp_path)[1] if way.kind == "route"} == expected


def test_go_chains_and_methods_are_read_and_lead_to_their_code(tmp_path):
    write(tmp_path, {
        "go.mod": "module shop\n", "router/router.go": 'package router\nimport "shop/api"\nfunc Create() {\n\tg := gin.New()\n\torders := api.OrderAPI{DB: db}\n\tg.Group("/user").Use(auth.RequireAdmin).POST("", users.Create)\n\tg.Group("/").Use(auth.Require).POST("/order", orders.Create)\n'
                            '\tg.Match([]string{http.MethodGet, "HEAD"}, "/health", health)\n\tg.GET("version", version)\n}\n',
        "api/order.go": "package api\n\nfunc (a *OrderAPI) Create(c *gin.Context) {\n\ta.DB.Create(o)\n}\n", "database/order.go": "package database\n\nfunc (d *DB) Create(o Order) {}\n"})
    ways = {way.name: way for way in forge.adopt_ways.find(tmp_path)[1] if way.kind == "route"}
    assert set(ways) == {"POST /user", "POST /order", "GET /health", "HEAD /health", "GET /version"}
    assert ways["POST /order"].behind == "api/order.go:3"


def test_a_command_leads_to_the_code_that_runs_it(tmp_path):
    write(tmp_path, {
        "Cargo.toml": '[package]\nname = "nav"\n', "src/main.rs": "fn main() {}",
        "src/cmd.rs": "#[derive(Subcommand)]\npub enum Cmd {\n    Add(Add),\n    Edit(Edit),\n    Prune,\n}\nimpl Run for Cmd {\n    fn run(&self) {\n        match self {\n            Cmd::Add(cmd) => cmd.run(),\n            Cmd::Edit(cmd) => cmd.run(),\n"
                      "            Self::Prune => prune::all(),\n        }\n    }\n}\n#[derive(Parser)]\npub struct Edit {\n    #[command(subcommand)]\n    pub how: How,\n}\n#[derive(Subcommand)]\npub enum How {\n    Raise,\n}\n",
        "src/add.rs": "use crate::cmd::{Add, Run};\nimpl Run for Add {\n    fn run(&self) {\n        remove_file(old);\n    }\n}\n", "src/prune.rs": "pub fn all() {}\n",
        "src/edit.rs": "impl Run for Edit {\n    fn run(&self) {\n        match self.how {\n            How::Raise => db.raise(),\n        }\n    }\n}\n"})
    ways = {way.name: way for way in forge.adopt_ways.find(tmp_path)[1]}
    assert {name: way.behind for name, way in ways.items()} == {"command add": "src/add.rs:3", "command edit": "src/edit.rs:2", "command prune": "src/prune.rs:1", "command edit raise": "src/edit.rs:4"}
    assert "remove_file" in ways["command add"].text
    assert [one["name"] for one in survey(tmp_path, "--covers", "src/add.rs")[1]["list"]] == ["command add"]


def test_a_django_route_leads_to_its_view(tmp_path):
    write(tmp_path, {
        "shop/urls.py": 'from . import views\nurlpatterns = [path("cart/", views.cart, name="cart"), path("pay/", login_required(views.PayView.as_view()), name="pay")]\n',
        "shop/views.py": "def cart(request):\n    ...\n\n\nclass PayView(View):\n    def post(self, request):\n        order.delete()\n",
        "big/apps.py": 'class Config(AppConfig):\n    def ready(self):\n        self.list_view = get_class(\n            "big.lists", "ListView")\n    def get_urls(self):\n        return [path("lists/", self.list_view.as_view(), name="lists")]\n',
        "big/lists.py": "class ListView(View):\n    pass\n"})
    ways = {way.name: way for way in forge.adopt_ways.find(tmp_path)[1]}
    assert {name: way.behind for name, way in ways.items()} == {"ALL /cart/": "shop/views.py:1", "ALL /pay/": "shop/views.py:5", "ALL /lists/": "big/lists.py:1"}
    assert {one["name"]: one["why"] for one in survey(tmp_path, "--all")[1]["list"]}["ALL /pay/"] == ["money", "data loss", "no test names it"]


def test_a_name_that_several_files_use_says_its_file(tmp_path):
    write(tmp_path, {"a/tasks.sql": "create table line (id int);", "go.mod": "module x\nrequire gorm.io/gorm v1", "b/m.go": 'package b\ntype Line struct {\n\tID uint `gorm:"x"`\n}', "c/m.go": 'package c\ntype Line struct {\n\tID uint `gorm:"x"`\n}', "main.go": "package main\nfunc main() {}"})
    assert {"table Line in b/m.go", "table Line in c/m.go"} <= set(names(tmp_path))


def test_what_only_shows_the_product_is_left_out_and_said(tmp_path):
    write(tmp_path, {"server.js": 'const app = express();\napp.get("/orders", list);', "shop/snippets/api.js": 'const app = express();\napp.get("/snippets", list);',
                     "examples/demo/server.js": 'const app = express();\napp.get("/demo", list);', "tests/server.test.js": 'app.get("/fake", x)'})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways] == ["GET /orders", "GET /snippets"]
    assert gaps == ["1 way in under examples left out: they show the product, they are not it."]


FRONT = "Addresses that all pages have in front"


@pytest.mark.parametrize("name,text,said", [
    ("mobile/router.dart", "AutoRoute(page: Home.page, initial: true),", "Screens that a Flutter app names in code of its own"), ("views.py", "from flask_appbuilder import expose", "Flask-AppBuilder's routes"),
    ("bot.js", 'const { Client } = require("discord.js");', "Handlers of a bot"), ("bot.py", "from telegram.ext import Application", "Handlers of a bot"),
    ("cache.go", 'package shop\nfunc hear() {\n\trdb.Subscribe(r.Context(), "cache")\n}', "Messages that another library may hand over"), ("bus.go", "package shop\nfunc hear() {\n\tevents.Subscribe(ch)\n}", None),
    ("sweep.go", "package shop\nfunc sweep() {\n\ttick := time.NewTicker(5 * time.Minute)\n}", "Jobs that a timer repeats"),
    ("board.js", 'app.use("/admin/queues", requireAdmin, serverAdapter.getRouter());', "Addresses below which a library answers"),
    ("board.js", 'app.use(\n  "/admin/queues",\n  mayRead("jobs"),\n  serverAdapter.getRouter(),\n);', "Addresses below which a library answers"), ("next.config.js", 'module.exports = { basePath: "/shop" };', FRONT),
    ("next.config.mjs", "const basePath = process.env.BASE;\nexport default { basePath, output: 'export' };", FRONT), ("nuxt.config.ts", "export default defineNuxtConfig({ app: { baseURL: '/docs/' } });", FRONT),
    ("astro.config.mjs", "export default defineConfig({ site: 'https://shop.example', base: '/docs' });", FRONT), ("svelte.config.js", "const config = { kit: { paths: { base: dev ? '' : '/docs' } } };", FRONT),
    ("vite.config.ts", "export default { plugins: [remix({ basename: '/docs' })] };", FRONT), ("pages.tsx", "const pages = <BrowserRouter\n  basename='/docs'\n><Pages /></BrowserRouter>;", FRONT),
    ("pages.tsx", "createBrowserRouter([{ path: '/a', element: <A /> }], { basename: '/docs' });", FRONT), ("pages.ts", "createRouter({ history: createWebHistory('/docs/'), routes });", FRONT), ("pages.js", "new VueRouter({ mode: 'history', base: '/docs/', routes });", FRONT),
    ("astro.config.mjs", "export default defineConfig({ base: '/' });", None), ("vite.config.ts", "export default { base: './' };\nconsole.warn(`${basename} not built`);", None), ("nuxt.config.ts", "runtimeConfig: { public: { baseURL: 'https://api.example' } }", None),
    ("nuxt.config.js", "export default { router: { middleware: ['auth'], base: '/docs/' } };", FRONT), ("app.config.ts", "export default defineConfig({ server: { preset: 'static', baseURL: '/docs' } });", FRONT),
    ("nitro.config.ts", "export default defineNitroConfig({ routeRules: { '/a/**': { cors: true } }, baseURL: '/docs' });", FRONT), ("pages.tsx", "const pages = <Router base='/docs'><Pages /></Router>;", FRONT),
    ("pages.ts", "const providers = [{ provide: APP_BASE_HREF, useValue: '/docs' }];", FRONT), ("pages.ts", "const providers = [{ provide: APP_BASE_HREF, useValue: '/' }];", None),
    ("nuxt.config.ts", "export default defineNuxtConfig({ app: { head: { title: 'Shop' } }, auth: { baseURL: '/api/auth' }, runtimeConfig: { public: { baseURL: process.env.API } } });", None),
    ("nuxt.config.ts", "export default defineNuxtConfig({ app: { head: { script: [{ innerHTML: JSON.stringify({ of: { logo: { url: '/x.png' } } }) + '{' }] }, baseURL: '/docs/' } });", FRONT),
    ("nuxt.config.ts", "export default defineNuxtConfig({ 'app': { 'baseURL': '/docs/' } });", FRONT), ("nuxt.config.ts", "export default defineNuxtConfig({ 'app': { 'baseURL': '/' } });", None), ("next.config.js", 'module.exports = { "basePath": "/shop" };', FRONT),
    ("nitro.config.ts", "export default defineNitroConfig({ $production: { baseURL: '/docs' } });", FRONT), ("pages.tsx", "createBrowserRouter([{ path: '/a', element: <A /> }], { 'basename': '/docs' });", FRONT),
    ("nuxt.config.ts", "export default defineNuxtConfig({ app: live ? { baseURL: '/docs/' } : {} });", FRONT), ("nuxt.config.js", "export default { router: { extendRoutes(routes) { routes.push({ path: '*' }); }, base: '/docs/' } };", FRONT),
    ("nuxt.config.ts", "export default defineNuxtConfig({ app: { baseURL: '/' }, runtimeConfig: { public: { baseURL: '/v1' } } });", None), ("nitro.config.ts", "export default defineNitroConfig({ publicAssets: [{ baseURL: 'images', dir: 'public' }] });", None), ("pages.tsx", "const pages = <Router base={import.meta.env.BASE_URL.replace(/\\/$/, '')}><Pages /></Router>;", None),
    ("pages.ts", "createRouter({ history: createWebHistory(), routes });", None), ("pages.ts", "createRouter({ history: createWebHistory(import.meta.env.BASE_URL), routes });", None),
    ("cli.js", 'require("yargs").commandDir("commands").argv;', "Commands that yargs takes from a folder"), ("models.py", "from peewee import Model", "Tables of an ORM that is not read"), ("limits.js", 'app.use("/api", rateLimit({ max: 5 }));', None),
    ("src/main.ts", "SwaggerModule.setup('docs', app, document);", "Addresses below which a library answers"), ("gateway.js", "const pass = require('express-http-proxy');\napp.use('/users', pass('http://users:8001'));", "Addresses below which a library answers"),
    ("gateway.ts", "import { createProxyMiddleware as pass } from 'http-proxy-middleware';\napp.use('/users', pass({ target }));", "Addresses below which a library answers"), ("docs.js", "const swaggerUI = require('swagger-ui-express');\napp.use('/docs', swaggerUI.serve, swaggerUI.setup(document));", "Addresses below which a library answers"),
    ("src/hooks.server.ts", "export const handle = ({ event, resolve }) => svelteKitHandler({ event, resolve, auth });", "Addresses below which a library answers"), ("src/hooks.server.ts", "export const handle = async ({ event, resolve }) => resolve(event);", None),
    ("health.js", "server.register(require('@fastify/under-pressure'), { exposeStatusRoute: true });", "Addresses below which a library answers"), ("guards.js", "app.use(cors());\napp.use('/orders', limiter);", None),
    ("src/pages/register.astro", "---\nif (Astro.request.method === 'POST') await save(Astro.request);\n---\n<form method='post'></form>", "Forms that a page of Astro answers itself"),
    ("src/pages/about.astro", "---\nconst { title } = Astro.props;\n---\n<h1>{title}</h1>", None), ("next.config.js", "module.exports = {\n  // basePath: '/shop',\n};", None),
    ("shop/urls.py", "from rest_framework import routers\nfrom shop import views\nrouter = routers.SimpleRouter()", "Addresses that REST framework adds to each viewset, such as /{pk}/ and those of @action,"),
    ("icons.ts", 'export const icons = { discord, telegram };\nconst help = "ask us on discord";', None)])
def test_what_a_project_uses_is_told_and_not_what_it_mentions(tmp_path, name, text, said):
    write(tmp_path, {name: text, "app.js": "const app = express();\napp.get('/orders', list);"})
    gaps = adopt(tmp_path, "survey")[1]["gaps"]
    assert [gap.partition(" are not")[0] for gap in gaps] == ([said] if said else [])


def test_the_base_of_vite_is_told_where_a_router_takes_it(tmp_path):
    """Otherwise it stands in front of what the pages load, and of no page."""
    write(tmp_path, {"vite.config.ts": "export default defineConfig({ base: '/docs/' });", "app.js": "const app = express();\napp.get('/orders', list);"})
    assert adopt(tmp_path, "survey")[1]["gaps"] == []
    write(tmp_path, {"pages.ts": "createRouter({ history: createWebHistory(import.meta.env.BASE_URL), routes });"})
    assert adopt(tmp_path, "survey")[1]["gaps"] == [f"{FRONT} are not in this list: read base in vite.config.ts."]


def test_a_call_that_may_be_another_librarys_is_no_queue_but_is_told(tmp_path):
    write(tmp_path, {"package.json": '{"dependencies": {"bullmq": "6", "amqplib": "1", "rate-limiter-flexible": "5"}}', "limits.js": "limiter.consume(req.ip, 1);\n", "threads.js": 'new Worker(file, { eval: true });\nnew Worker("./cut.js");\n',
                     "examples/a.js": "limiter.consume(req.ip, 1);\n", "app.js": "const app = express();\napp.get('/orders', list);\n"})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways] == ["GET /orders"]
    assert gaps == ["What may wait for messages in limits.js, threads.js is not in this list: those files don't name the library whose call that is."]


def test_what_cannot_be_read_is_said(tmp_path):
    write(tmp_path, {"config/routes.rb": RUBY, "ios/App.swift": "import SwiftUI\nstruct Home: View {}", "run.sh": 'case "$1" in\n  start) ;;\nesac'})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert ways == []
    assert [gap.partition(" are ")[0] for gap in gaps] == ["Rails routes", "Screens of a native app", "Commands and jobs of a shell script", "No way in was found: start from what the README tells people to run or call."]
    assert gaps[2].endswith("read what each argument does in run.sh.")
    write(tmp_path, {"r.go": 'package r\nfunc run() {\n\tg.GET("/health", health)\n\tplugins.Start(db, g.Group("/plugin/:id"), log)\n}\n'})
    assert "Routes that a function or a package adds elsewhere are not in this list: read what is handed a router in r.go." in forge.adopt_ways.find(tmp_path)[2]


def test_commands_that_only_the_running_program_adds_are_told(tmp_path):
    write(tmp_path, {"cli.py": "import click\nfrom parts import groups\n@click.group()\ndef cli(): ...\nfor one in groups:\n    cli.add_command(one)\n@click.group(cls=LazyGroup, lazy_subcommands={'pay': 'shop.pay'})\ndef more(): ...\n@click.command()\ndef pack(): ...\n"})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways] == ["command pack"]
    assert "Which commands cli.py:8, cli.py:6 adds is only known when it runs: they show here without the group in front of them." in gaps


def test_commands_that_their_own_file_adds_are_under_their_group(tmp_path):
    write(tmp_path, {"cli.py": "import click\n@click.group()\ndef cli(): ...\n@cli.group()\ndef db(): ...\n@click.command()\ndef initdb(): ...\n@click.command()\ndef purge(): ...\ncli.add_command(initdb)\ndb.add_command(purge)\n"})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert sorted(way.name for way in ways) == ["command db purge", "command initdb"] and gaps == ["No route was found in 1 code file."]


def test_tables_that_only_alembics_steps_make_are_told(tmp_path):
    """What a later step drops, renames or a model stands for is no gap, and what a step's way back makes is none either."""
    steps = {"1": '    op.create_table("orders", sa.Column("id"))\n    op.create_table("audit", sa.Column("id"))\n    op.create_table("old", sa.Column("id"))\n    op.create_table("mails", sa.Column("id"))\n', "2": '    op.drop_table("old")\n    op.rename_table("mails", "letters")\n'}
    write(tmp_path, {"shop/models.py": 'class Order(Base):\n    __tablename__ = "orders"\n', **{f"migrations/versions/{name}_step.py": f'from alembic import op\ndef upgrade():\n{text}def downgrade():\n    op.create_table("back")\n' for name, text in steps.items()}})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways] == ["table orders"]
    assert "Tables that Alembic's steps make, and for which no model stands in the code, are not in this list: audit, letters." in gaps


def test_a_plugin_whose_routes_are_not_read_is_named(tmp_path):
    write(tmp_path, {"package.json": '{"private": true, "dependencies": {"fastify": "5"}}', "app.js": "const fastify = require('fastify')();\nfastify.register(require('./orders'), { prefix: '/orders' });\nfastify.get('/status', status);\n",
                     "orders.js": "module.exports = async (f) => {\n  f.get('/', list);\n};\n"})
    _, ways, gaps = forge.adopt_ways.find(tmp_path)
    assert [way.name for way in ways] == ["GET /status"] and "Routes that a function or a package adds elsewhere are not in this list: read what is handed a router in orders.js." in gaps


SHOP = {
    "app/api/checkout/route.ts": "export async function POST(req) { await stripe.paymentIntents.create(req) }",
    "app/api/orders/[id]/route.ts": "export async function GET() {}\nexport async function DELETE() { await db.order.delete() }",
    "app/api/login/route.ts": "export async function POST() {}", "app/api/register/route.ts": "export async function POST() {}",
    "app/api/help/route.ts": "export async function GET() {}", "app/api/help/[topic]/route.ts": "export async function GET() {}",
    "prisma/schema.prisma": "model Order {\n id Int @id\n}\nmodel OrderLine {\n id Int @id\n}\n",
    "tests/orders.test.ts": 'await fetch(`/api/orders/${id}`, { method: "DELETE" })\nfetch("/api/help/12")\nfetch("/api/help")'}


def survey(root, *args):
    return adopt(root, "survey", *args)


def test_areas_come_by_subject_and_the_riskiest_first(tmp_path):
    write(tmp_path, SHOP)
    code, found = survey(tmp_path)
    assert code == 0 and found["ways"] == 9 and found["kinds"] == {"route": 7, "table": 2}
    areas = {row["area"]: row for row in found["areas"]}
    assert set(areas) == {"orders", "sign-in", "help", "other"}
    assert areas["orders"]["ways"] == 4 and {"money", "data loss"} <= set(areas["orders"]["why"])
    assert [row["area"] for row in found["areas"]][0] == "orders" and areas["help"]["why"] == []
    assert "list" not in found


def test_a_way_in_says_why_a_break_would_hurt(tmp_path):
    write(tmp_path, SHOP)
    listed = {one["name"]: one for one in survey(tmp_path, "--all")[1]["list"]}
    assert listed["POST /api/checkout"]["why"] == ["money", "no test names it"]
    assert listed["DELETE /api/orders/[id]"]["why"] == ["money", "data loss"]
    assert listed["POST /api/login"]["why"] == ["sign-in", "no test names it"]
    assert listed["GET /api/help/[topic]"]["why"] == [] and listed["GET /api/help/[topic]"]["line"] == 1


@pytest.mark.parametrize("code,why", [
    ("req.session!.destroy(() => res.end())", []), ("req.session.destroy()", []), ("res.cookies.delete('id')", []), ("cache.delete(req.url)", []),
    ("db.users.deleteMany({ id })", ["data loss"]), ("db.session.delete(user)", ["data loss"]), ("fs.rmSync(folder)", ["data loss"])])
def test_ending_a_session_loses_no_data(tmp_path, code, why):
    write(tmp_path, {"package.json": '{"dependencies": {"express": "4"}}', "app.js": f'const app = express();\napp.post("/end", (req, res) => {{\n  {code};\n}});\n', "app.test.js": 'test("ends", () => post("/end"));\n'})
    assert [one["why"] for one in survey(tmp_path, "--all")[1]["list"]] == [why]


@pytest.mark.parametrize("route,why", [
    ('post("/users"', ["sign-in"]), ('patch("/api/users/:userId"', ["sign-in"]), ('put("/account"', ["sign-in"]), ('get("/users/:userId"', []), ('post("/users/:userId/photo"', []), ('post("/bankAccounts"', ["money"])])
def test_who_may_sign_in_is_a_risk_too(tmp_path, route, why):
    write(tmp_path, {"package.json": '{"dependencies": {"express": "4"}}', "app.js": f"const app = express();\napp.{route}, answer);\n", "app.test.js": f"it('answers', () => call.{route}));\n"})
    assert [one["why"] for one in survey(tmp_path, "--all")[1]["list"]] == [why]


def test_an_area_or_a_glob_lists_its_ways_in(tmp_path):
    write(tmp_path, SHOP)
    assert {one["name"] for one in survey(tmp_path, "--area", "sign-in")[1]["list"]} == {"POST /api/login", "POST /api/register"}
    assert {one["name"] for one in survey(tmp_path, "--covers", "/api/orders", "--covers", "table *")[1]["list"]} == {"GET /api/orders/[id]", "DELETE /api/orders/[id]", "table Order", "table OrderLine"}
    assert {one["name"] for one in survey(tmp_path, "--covers", "app/api/help/**")[1]["list"]} == {"GET /api/help", "GET /api/help/[topic]"}
    assert {one["area"] for one in survey(tmp_path, "--area", "sign-in", "--area", "help")[1]["list"]} == {"sign-in", "help"}
    code, found = survey(tmp_path, "--area", "carts")
    assert code == 1 and "orders" in found["areas"] and not found["success"]
    write(tmp_path, {"lib/db.ts": "export const db = open()"})
    assert survey(tmp_path, "--covers", "lib/**")[1]["error"] == "No way in starts in 1 file such as lib/db.ts. They can be an area all the same: what they do shows in the ways in that use them."


@pytest.mark.parametrize("glob,covered", [
    ("/", {"GET /"}), ("/**", {"GET /", "GET /shop", "POST /shop/cart/items", "GET /shops"}), ("/shop", {"GET /shop", "POST /shop/cart/items"}), ("/shop/**", {"GET /shop", "POST /shop/cart/items"}),
    ("/shop/*", set()), ("POST *", {"POST /shop/cart/items"}), ("app.js", {"GET /", "GET /shop", "POST /shop/cart/items", "GET /shops"}), ("GET /shop", {"GET /shop"})])
def test_what_a_glob_covers(tmp_path, glob, covered):
    write(tmp_path, {"app.js": 'app.get("/", home);\napp.get("/shop", shop);\napp.post("/shop/cart/items", add);\napp.get("/shops", all);'})
    assert {one["name"] for one in survey(tmp_path, "--covers", glob)[1].get("list", [])} == covered


def nest(main, **files):
    """An application of NestJS that starts as told, beside other files."""
    return {"src/orders.controller.ts": "import { Controller, Get } from '@nestjs/common';\n@Controller('orders')\nexport class OrdersController {\n  @Get()\n  list() {}\n}\n",
            "src/app.module.ts": "import { OrdersController } from './orders.controller';\n@Module({ controllers: [OrdersController] })\nexport class AppModule {}\n",
            "src/main.ts": main + "await app.listen(3000);\n", **{f"src/{name}.ts": text for name, text in files.items()}}


# What an editor or an agent has written so far.
BROKEN_OFF = {
    "a table of Django": {"config/urls.py": "from django.urls import include, path\nfrom shop import views\nurlpatterns = [path('orders/', views.index), path('shop/', include('shop.urls",
                          "shop/urls.py": "from django.urls import path\nfrom shop import views\nurlpatterns = [path('open/', views.index)]\n", "shop/views.py": "def index(request): ...\n"},
    "a router of FastAPI": {"main.py": "from fastapi import FastAPI\nfrom shop import router\napp = FastAPI()\n@app.get('/orders')\ndef listed(): ...\napp.include_router(router="},
    "a mount of Starlette": {"main.py": "from starlette.applications import Starlette\nfrom starlette.routing import Mount, Route\nshop = Starlette(routes=[Route('/orders', listed)])\nroutes = [Mount('/api', app="},
    "a command": {"cli.py": "import argparse\nsub = argparse.ArgumentParser().add_subparsers()\nsub.add_parser('orders')\nsub.add_parser(help='Lists them', name="},
    "a route of Fastify": {"app.js": "const app = require('fastify')();\napp.get('/orders', list);\napp.route({ method: 'GET', url: '/users', preHandler: slow, handler:"},
    "a pattern": {"shop.js": "const express = require('express');\nclass Shop {\n  constructor() {\n    this.app = express();\n    this.app.get('/orders', list);\n    const { app } ="},
    "an entry": nest("import { config } from './config';\nconst app = await NestFactory.create(AppModule);\napp.setGlobalPrefix(config.api.prefix);\n", config="export const config = { port: 3000, api:"),
    "a value": nest("import { options } from './options';\nconst app = await NestFactory.create(AppModule, new FastifyAdapter(options));\n", options="export const options ="),
}


@pytest.mark.parametrize("where", BROKEN_OFF)
def test_a_file_that_breaks_off_ends_neither_the_survey_nor_the_scan(tmp_path, where):
    write(tmp_path, BROKEN_OFF[where])
    ways, doors = forge.adopt_ways.find(tmp_path)[1], forge.security_scan.scan(tmp_path)[0]["doors"]
    assert "orders" in {way.name.strip("/").rpartition(" ")[2].strip("/") for way in ways} and (where == "a command" or doors)


def test_calls_in_one_another_end_no_survey(tmp_path):
    """Three hundred of them in one expression: more than a function of Python can call itself for, and than are followed."""
    write(tmp_path, {"config/urls.py": "from django.urls import include, path\nurlpatterns = [" + "path('a/', include([" * 300 + "path('last/', views.index)" + "]))" * 300 + "]\n"})
    [way] = forge.adopt_ways.find(tmp_path)[1]
    assert way.name.endswith("/a/a/last/") and way.unsure


def test_a_command_covers_those_below_it(tmp_path):
    write(tmp_path, {"cli.py": 'import argparse\nsub = argparse.ArgumentParser().add_subparsers()\ndb = sub.add_parser("db").add_subparsers()\ndb.add_parser("reset")\nsub.add_parser("dbt")'})
    assert {one["name"] for one in survey(tmp_path, "--covers", "command db")[1]["list"]} == {"command db", "command db reset"}


def test_long_lines_and_many_files_take_no_longer_than_their_size(tmp_path):
    """A test that holds a picture as text, addresses in one line, Django code that names no route, and settings with nothing but empty lines."""
    write(tmp_path, {"package.json": EXPRESS, "app.js": 'const app = express();\napp.get("/a", (req, res) => res.end());\n', "tests/a.test.js": f"const picture = '{'ab09' * 100_000}';\nconst all = '{'/a/b' * 50_000}';\nfetch('/a')\n",
                     "shop/urls.py": "urlpatterns = []\n", "shop/data.py": f"NAMES = '{'a.b.' * 50_000}'\nMORE = '{'x' * 200_000}'\n",
                     "netlify.toml": "\n" * 200_000})
    started = time.process_time()
    _, found = survey(tmp_path, "--all")
    assert [(one["name"], one["why"]) for one in found["list"]] == [("GET /a", [])] and time.process_time() - started < 15  # Under a second here.


@pytest.mark.parametrize("line", ["k={" + "a:{a:1,b:2,c:[1,2]}," * 4_000 + "}", "f=(" + "{app}," * 20_000 + "x)=>1", "[" * 20_000 + "app," * 20_000 + "]" * 20_000, "".join(f"class A{one}{{b(x){{this.app=x.app}}}}" for one in range(4_000))],
                         ids=["the types of a name", "patterns that a function takes", "lists in lists", "classes that take a member of another"])
def test_a_packed_file_beside_a_server_takes_seconds(tmp_path, line):
    write(tmp_path, {"package.json": '{"private": true, "dependencies": {"@nestjs/core": "11", "express": "5"}}', "src/packed.js": f"const b = 1;{line};{'a.getInstance();' * 6}\n",
                     "src/shop.js": "const express = require('express');\nclass Shop {\n  constructor() {\n    this.app = express();\n    this.app.get('/orders', list);\n  }\n}\nnew Shop().app.listen(3000);\n",
                     "src/items.controller.ts": "import { Controller, Get } from '@nestjs/common';\n@Controller('items')\nexport class ItemsController {\n  @Get()\n  all() {}\n}\n", "src/app.module.ts": "@Module({ controllers: [ItemsController] })\nexport class AppModule {}\n", "src/main.ts": "const app = await NestFactory.create(AppModule);\nawait app.listen(3001);\n"})
    started = time.process_time()
    assert {way.name for way in forge.adopt_ways.find(tmp_path)[1]} == {"GET /items", "GET /orders"} and time.process_time() - started < 15  # Under two seconds here.


def test_a_name_that_a_file_takes_from_a_server_again_and_again_takes_seconds(tmp_path):
    """A few more, and `reached` gives them up."""
    write(tmp_path, {"package.json": EXPRESS, "parts.ts": "import express from 'express';\nexport class Parts {\n  app = express();\n  constructor() { this.app.get('/orders', list); }\n}\n",
                     "app.ts": "import { Parts } from './parts';\nconst made = new Parts();\n" + "var { app } = made;\n" * 700})
    started = time.process_time()
    assert [way.name for way in forge.adopt_ways.find(tmp_path)[1]] == ["GET /orders"] and time.process_time() - started < 15  # Under two seconds here.


def test_many_functions_of_one_name_take_no_longer_than_their_number(tmp_path):
    """As the views of a thousand Django apps have: each route looks for its own."""
    write(tmp_path, {"shop/urls.py": "from . import views\nurlpatterns = [\n" + "".join(f'    path("a{number}/", views.index),\n' for number in range(300)) + "]\n",
                     "shop/views.py": "def index(request): ...\n", "other/views.py": "def index(request): ...\n" * 20_000})
    started = time.process_time()
    ways = forge.adopt_ways.find(tmp_path)[1]
    assert {way.behind for way in ways} == {"shop/views.py:1"} and len(ways) == 300 and time.process_time() - started < 15  # Under a second here.


# Projects of many parts, each with the code of one part and that of the program that hangs up all of them.
MANY = {
    "Django's apps": lambda parts: {"shop/__init__.py": "", "shop/settings.py": "ROOT_URLCONF = 'shop.urls'\n",
        "shop/urls.py": "from django.urls import include, path\nurlpatterns = [" + ", ".join(f"path('part{one}/', include('part{one}.urls'))" for one in parts) + "]\n",
        **{f"part{one}/{name}.py": text for one in parts for name, text in (("urls", "from django.urls import path\nfrom . import views\nurlpatterns = [path('', views.index)]\n"), ("views", "def index(request): ...\n"))}},
    "Fastify's plugins": lambda parts: {"package.json": '{"dependencies": {"fastify": "5"}}',
        "app.js": "const app = require('fastify')();\n" + "".join(f"app.register(require('./part{one}'), {{ prefix: '/part{one}' }});\n" for one in parts) + "app.listen({ port: 3000 });\n",
        **{f"part{one}.js": "module.exports = async (app) => {\n  app.get('/', list);\n  app.get('/:id', show);\n};\n" for one in parts}},
    "guards in lists of lists": lambda parts: {"package.json": EXPRESS, "guards.ts": "const last = (req, res, next) => next();\n" + "".join(
            f"export const {name} = [{', '.join([inner] * (len(parts) // 5))}];\n" for name, inner in (("inner", "last"), ("middle", "inner"), ("outer", "middle"))),
        "orders.ts": "import { Router } from 'express';\nexport const orders = Router();\n" + "".join(f"orders.get('/part{one}', list);\n" for one in parts),
        "app.ts": f"import express from 'express';\nimport {{ orders }} from './orders';\nimport {{ outer }} from './guards';\nconst app = express();\napp.use([{', '.join(['outer'] * (len(parts) // 5))}], orders);\napp.listen(3000);\n"},
    "entries of one table": lambda parts: {"shop/__init__.py": "", "shop/settings.py": "ROOT_URLCONF = 'shop.urls'\n", "shop/views.py": "def index(request): ...\n",
        "shop/urls.py": "from django.urls import path\nfrom . import views\nurlpatterns = []\n" + "".join(f"urlpatterns += [path('page{one}/', views.index)]\n" for one in range(8 * len(parts)))}}


@pytest.mark.parametrize("kind", MANY)
def test_twice_as_many_parts_take_twice_the_work(tmp_path, kind):
    """Counted in calls, which stay the same however busy the computer is."""
    def calls(number):
        write(tmp_path / str(number), MANY[kind](range(number)))
        counted = cProfile.Profile()
        assert len(counted.runcall(forge.adopt_ways.find, tmp_path / str(number))[1]) >= number
        return sum(one.callcount for one in counted.getstats())

    assert calls(120) < calls(60) * 2.6


def test_files_that_can_load_each_other_are_of_one_program():
    """Twice as many take twice the work: each pair of them would be four times as much, and fill the memory in a large project."""
    def calls(number):
        code = {**{f"src/part{one}.ts": "export const part = (name) => require('./' + name);\n" for one in range(number)}, "web/main.ts": "start();\n"}
        files, counted = forge.module_files.ModuleFiles(code, list(code), code.get, lambda name: forge.scanned_code.Code(code[name], ".ts")), cProfile.Profile()
        assert counted.runcall(files.program, "src/part0.ts") == frozenset(code) - {"web/main.ts"}
        return sum(one.callcount for one in counted.getstats())

    assert calls(400) < calls(200) * 2.6


def test_many_classes_that_each_keep_a_router_take_seconds(tmp_path):
    """As the usual starters for TypeScript write a route: each router is `router`, so each one is met wherever another is hung up."""
    parts = range(300)
    write(tmp_path, {"package.json": EXPRESS,
                     "src/app.ts": "import express from 'express';\n" + "".join(f"import {{ Part{one} }} from './part{one}';\n" for one in parts)
                     + "const app = express();\n" + "".join(f"app.use('/part{one}', new Part{one}().router);\n" for one in parts) + "app.listen(3000);\n",
                     **{f"src/part{one}.ts": f"import {{ Router }} from 'express';\nexport class Part{one} {{\n  router = Router();\n  constructor() {{ this.router.get('/:id', show); }}\n}}\n" for one in parts}})
    started = time.process_time()
    ways = forge.adopt_ways.find(tmp_path)[1]
    assert {way.name for way in ways} == {f"GET /part{one}/:id" for one in parts} and not any(way.unsure for way in ways) and time.process_time() - started < 15  # Two seconds here.


STAFF = {"urls.py": "\n".join(['urlpatterns = [', *(f'    path("{path}", view),' for path in (
    "accounts/login/", "accounts/register/", "accounts/orders/", "password-reset/", "dashboard/login/", "dashboard/orders/", "dashboard/orders/<int:pk>/", "api/current/user/password", *(f"dashboard/page{number}/" for number in range(30)))), "]"]),
         "models.py": "class Order(models.Model):\n    pass\nclass Benefit(models.Model):\n    pass\n"}


def test_sign_in_is_one_area_wherever_its_pages_stand(tmp_path):
    write(tmp_path, STAFF)
    listed = {one["name"]: one for one in survey(tmp_path, "--all")[1]["list"]}
    assert {name for name, one in listed.items() if one["area"] == "sign-in"} == {f"ALL /{path}" for path in ("accounts/login/", "accounts/register/", "password-reset/", "dashboard/login/", "api/current/user/password")}
    assert listed["ALL /password-reset/"]["why"] == ["sign-in", "no test names it"]  # Resetting that loses nothing.
    assert {listed[name]["area"] for name in ("table Order", "ALL /dashboard/orders/", "ALL /dashboard/orders/<int:pk>/")} == {"order"}


@pytest.mark.parametrize("files,name,tested", [
    ({"src/cmd.rs": "#[derive(Subcommand)]\nenum Cmd {\n    Add,\n}\n", "tests/a.rs": "#[test]\nfn add() {}"}, "command add", False),
    ({"src/cmd.rs": "#[derive(Subcommand)]\nenum Cmd {\n    Add,\n}\n#[cfg(test)]\nmod tests {\n    fn t() { cmd.args([\"add\", \"x\"]); }\n}\n"}, "command add", True),
    ({"cli.py": "import click\n@click.command()\ndef pack(): ...", "tests/test_cli.py": "runner.invoke(cli.pack, [])"}, "command pack", True),
    ({"cli.py": "import click\n@click.command()\ndef send_mail(): ...", "tests/test_cli.py": "send_mail()"}, "command send-mail", True),
    *(({"cli.py": 'import argparse\nsub = argparse.ArgumentParser().add_subparsers()\nbring = sub.add_parser("import").add_subparsers()\nbring.add_parser("z")', "tests/test_cli.py": f"def test_it():\n    assert run({words})"}, "command import z", tested)
      for words, tested in ((["add", "z"], False), (["import", "z"], True), (["import z --merge"], True))),
    ({"app.go": 'package a\nfunc run() { g.GET("/current/user", a.GetUser) }', "app_test.go": 'package a\nfunc Test() { get("current/user") }'}, "GET /current/user", True),
    ({"go.mod": "module x\n", "app.go": 'package a\nfunc run(a *API) { g.GET("/me", a.CurrentUser) }', "user.go": "package a\nfunc (a *API) CurrentUser() {}", "user_test.go": "package a\nfunc Test() { a.CurrentUser() }"}, "GET /me", True),
    *(({"shop/urls.py": "from django.conf.urls.i18n import i18n_patterns\nfrom django.urls import path\nfrom . import views\nurlpatterns = i18n_patterns(path('', views.home), path('offers/<slug:slug>/', views.page))\n",
        "shop/views.py": "def home(request): ...\ndef page(request, slug): ...\n", "tests/test_shop.py": f"def test_it(client):\n    {asked}\n"}, f"ALL /${{language}}/{name}", tested)
      for asked, name, tested in (("client.get(f'/offers/{slug}/')", "offers/<slug:slug>/", True), ("client.get('/orders/')", "offers/<slug:slug>/", False), ("client.get('/')", "", True), ("'/'.join(words)", "", False))),
    *(({"package.json": EXPRESS, "app.js": 'const app = require("express")();\napp.get("/", home);\napp.post(`/${config.hook}`, receive);\n', "tests/app.test.js": f"test('it', async () => {{\n  {asked};\n}});\n"}, name, tested)
      for asked, name, tested in (
          ('await request(app).get("/")', "GET /", True), ('await page.goto("/")', "GET /", True), ('await client.getAsync("/")', "GET /", True), ('await app.request("/")', "GET /", True), ('fetch("/")', "GET /", True),
          ('budget("/", 3)', "GET /", False), ('new Widget("/")', "GET /", False), ('widgetPath("/")', "GET /", False), ('headers.get("/")', "GET /", False), ('cookies.get("/")', "GET /", False), ('nock("http://api.test").get("/")', "GET /", False),
          ('await request(app).post("/")', "POST /${config.hook}", True))),  # Which address that is, nobody can say here.
    ({"go.mod": "module x\n", "app.go": 'package a\nfunc run() { g.GET("/", list) }', "app_test.go": 'package a\nfunc Test() { r := httptest.NewRequest(http.MethodGet, "/", nil) }'}, "GET /", True),
    ({"config.py": "from django.urls import path\nurlpatterns = [path('done/', pick())]\n", "tests/test_done.py": "config = {}\n"}, "ALL /done/", False)])
def test_whether_a_test_names_a_way_in(tmp_path, files, name, tested):
    write(tmp_path, files)
    listed = {one["name"]: one for one in survey(tmp_path, "--all")[1]["list"]}
    assert ("no test names it" not in listed[name]["why"]) == tested


def test_files_that_change_often_say_so(tmp_path):
    write(tmp_path, SHOP)
    begin(tmp_path)
    for number in range(6):
        write(tmp_path, {"app/api/help/route.ts": f"export async function GET() {{ return {number} }}"})
        commit(tmp_path)
    listed = {one["name"]: one for one in survey(tmp_path, "--all")[1]["list"]}
    assert listed["GET /api/help"]["why"] == ["app/api/help/route.ts changed 6 times in a year"]
    said = shown(tmp_path, "survey")
    assert "9 ways in: 7 routes, 2 tables" in said and "orders: 4 ways in  [" in said and "changed 6 times in a year" in said
