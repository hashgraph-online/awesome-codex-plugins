"""The options of `design`: pictures, typefaces, looks, films and checks of an interface."""
from __future__ import annotations

import argparse

from .typefaces import FACES


def add_commands(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("design", help="Take a page's pictures, cast its type, film it and measure it in a real browser.")
    actions = parser.add_subparsers(dest="design_action", required=True)

    def command(name: str, summary: str, handler: str = "", module: str = "design.design") -> argparse.ArgumentParser:
        item = actions.add_parser(name, help=summary)
        item.set_defaults(handler=(module, handler or name))
        item.add_argument("--browser", help="A Chromium-family browser; found on its own when left out.")
        return item

    pictures = command("pictures", "Have the pictures a page needs made as one shoot, with Codex's image tool.")
    pictures.add_argument("list", help="A pictures.json: the look they share, and what each one shows.")
    pictures.add_argument("--only", action="append", default=[], metavar="NAME", help="Take this picture, again if it exists; repeat for more. Default: those not taken yet.")
    pictures.add_argument("--mend", action="append", default=[], metavar="NAME", help="Lay the pictures it was painted around back into this one and repair the joins; repeat for more.")
    pictures.add_argument("--sharpen", action="append", default=[], metavar="NAME", help="Take a finished picture again in four close parts and join them to one of twice its size, NAME-2x.png; repeat for more.")
    pictures.add_argument("--print", action="store_true", help="Only give the words of the order, for another image tool.")
    pictures.add_argument("--model", help="The Codex model that runs the shoot.")
    pictures.add_argument("--out", required=True, help="Folder for the pictures.")
    prepare = command("prepare", "Grade, scale and compress pictures for the page, and name their colours.")
    prepare.add_argument("picture", nargs="+", help="A picture file.")
    prepare.add_argument("--width", type=int, help="The widest it may be, in pixels; with --split, the widest of each thing.")
    prepare.add_argument("--tone", help="A CSS filter to grade it with, such as 'brightness(.8) contrast(1.06)'.")
    prepare.add_argument("--ground", help="Turn its plain backdrop into exactly this colour, such as #E9ECEB.")
    cut = prepare.add_mutually_exclusive_group()
    cut.add_argument("--trim", action="store_const", dest="cut", const="trim", default="", help="Clean a cut-out's edges and take its empty margin off.")
    cut.add_argument("--split", action="store_const", dest="cut", const="split", help="Save each separate thing on a cut-out as a picture of its own.")
    prepare.add_argument("--quality", type=float, default=0.86, help="From 0.1 to 1 (default 0.86).")
    prepare.add_argument("--kind", choices=["webp", "jpg", "png"], default="webp")
    prepare.add_argument("--out", required=True, help="Folder for the finished files.")
    cast = command("type", "Set the real headline in several typefaces over the page's own ground.", "cast")
    cast.add_argument("--text", required=True, help="The headline as it will read.")
    cast.add_argument("--body", help="A sentence of the running text, with its figures.")
    cast.add_argument("--kind", action="append", choices=list(FACES), default=[], help="Repeat for more. Default: sans.")
    cast.add_argument("--face", action="append", default=[], help="A Google Fonts family to include by name, or one style of it, such as Archivo:ital,wdth,wght@1,88,400; repeat for more.")
    cast.add_argument("--size", type=int, help="Set the words at exactly this many pixels, such as 13 for a label in an app. Default: as a headline.")
    cast.add_argument("--over", help="The picture the headline will lie on.")
    cast.add_argument("--ground", default="#ffffff", help="The colour behind it (default #ffffff).")
    cast.add_argument("--ink", default="#111111", help="The colour of the words (default #111111).")
    cast.add_argument("--out", required=True, help="The picture to write.")
    look = command("look", "Save pictures of a page as it loads, scrolls and changes, to judge by eye.")
    look.add_argument("--width", type=int, action="append", default=[], help="A width in pixels; repeat for more. Default: 390, 820, 1440.")
    look.add_argument("--at", type=float, action="append", default=[], metavar="PLACE", help="Only this place: a share of the way down from 0 to 1, or pixels; repeat for more. Default: the whole page.")
    look.add_argument("--dark", action="store_true", help="Show the dark colour scheme.")
    look.add_argument("--still", action="store_true", help="Ask the page for reduced motion.")
    look.add_argument("--wait", type=float, default=0, help="Seconds to wait before looking, for a page that loads a scene.")
    look.add_argument("--out", required=True, help="Folder for the pictures.")
    check = command("check", "Measure a page at every width; fails when something must be fixed.")
    check.add_argument("--facts", action="append", default=[], help="A file with what the page may state, such as the brief; repeat for more.")
    compare = command("compare", "Show what a change did to every screen: which elements moved, grew, changed, came or went, and by how much.", module="design.design_compare")
    compare.add_argument("--before", "--base", metavar="VERSION", help="The old version: a Git revision, a folder or an address. Default: where this branch started.")
    compare.add_argument("--after", metavar="VERSION", help="The new version: a folder or an address. Default: the files as they are here.")
    compare.add_argument("--serve", metavar="COMMAND", help="Run this in a copy of each version, for a site that needs its server, such as 'npm run dev -- --port {port}'.")
    compare.add_argument("--meant", action="append", default=[], metavar="WHAT", help="A screen or a CSS selector that was meant to change, or `nothing`; fails when anything else did. Repeat for more.")
    compare.add_argument("--width", type=int, action="append", default=[], help="A width in pixels; repeat for more. Default: 390, 820, 1440.")
    compare.add_argument("--dark", action="store_true", help="Compare the dark colour scheme alone. Default: the light one, and the dark one at the last width.")
    compare.add_argument("--still", action="store_true", help="Ask the page for reduced motion.")
    compare.add_argument("--out", metavar="FOLDER", help="Write a page there that shows every changed screen before and after, with pictures for a pull request.")
    own, found = "the page's own folder", "the one that its links fit"
    for item in (look, check, compare):
        item.add_argument("page", nargs="*", help="An HTML file or an address.")
        item.add_argument("--plan", help="A design.json with every screen and state, in place of pages.")
        item.add_argument("--screen", action="append", default=[], help="Only this screen of the plan; repeat for more.")
        item.add_argument("--root", help=f"The folder a local site is served from. Default: {found if item is compare else own}.")
    film = command("film", "Film a page being scrolled from top to bottom, to show someone or to judge its motion.")
    film.add_argument("page", help="An HTML file or an address.")
    film.add_argument("--width", type=int, default=1440, help="The width of the page in pixels (default 1440).")
    film.add_argument("--seconds", type=float, help="How long it runs. Default: by the page's length.")
    film.add_argument("--fps", type=int, default=24)
    film.add_argument("--dark", action="store_true", help="Show the dark colour scheme.")
    film.add_argument("--root", help="The folder a local site is served from. Default: the page's own folder.")
    film.add_argument("--out", required=True, help="The film to write: .mp4 or .webm.")
