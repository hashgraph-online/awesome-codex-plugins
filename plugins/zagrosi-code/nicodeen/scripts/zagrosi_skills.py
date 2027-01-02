#!/usr/bin/env python3
"""Import a private package exclusively from a complete, SHA-256-bound manifest."""
from __future__ import annotations

import builtins
import hashlib
import importlib.util
import os
import json
import keyword
import re
import shutil
import signal
import stat
import sys
from pathlib import Path
from types import MappingProxyType


_SOURCE_LIMIT = 16 * 1024 * 1024


def _regular_bytes(descriptor: int, path: str) -> bytes:
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > _SOURCE_LIMIT:
            raise ImportError(f"Not a bounded single-link regular source: {path}")
        # What the file holds and one byte more, which tells of a file that grows. Never the limit: Windows goes through
        # every page of the buffer that a read asks for, which takes a second for all the sources.
        data = b""
        while part := os.read(descriptor, before.st_size + 1 - len(data)):
            data += part
        after = os.fstat(descriptor)
        def signature(item):
            return (item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns, item.st_ctime_ns)
        if len(data) != before.st_size or signature(before) != signature(after):
            raise ImportError(f"Source changed while reading: {path}")
        return data
    finally:
        os.close(descriptor)


def _unlinked(*paths: str | Path) -> list[tuple]:
    """What tells each path from another one put in its place. A link among them is refused."""
    identities = []
    for path in paths:
        info = os.lstat(path)
        attributes = getattr(info, "st_file_attributes", 0)
        if stat.S_ISLNK(info.st_mode) or attributes & 0x400:
            raise ImportError(f"Linked source path: {path}")
        identities.append((info.st_dev, info.st_ino, info.st_mode, attributes))
    return identities


def _read_sources(folder: Path, names) -> dict[str, bytes]:
    """A folder's files. The way to it is walked once for all of them, from the root down, and no link is followed."""
    strict = all(hasattr(os, flag) for flag in ("O_CLOEXEC", "O_NOFOLLOW", "O_DIRECTORY")) and os.open in os.supports_dir_fd
    if not strict:
        way = _unlinked(folder, *folder.parents)
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
        sources = {}
        for name in names:
            path = os.path.join(folder, name)
            before = _unlinked(path)
            sources[name] = _regular_bytes(os.open(path, flags), path)
            if _unlinked(path) != before:
                raise ImportError(f"Source path changed while reading: {path}")
        if _unlinked(folder, *folder.parents) != way:
            raise ImportError(f"Source path changed while reading: {folder}")
        return sources
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    directory = os.open(folder.anchor, flags | os.O_DIRECTORY)
    try:
        for part in folder.parts[1:]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        return {name: _regular_bytes(os.open(name, flags | os.O_NONBLOCK, dir_fd=directory), os.path.join(folder, name))
                for name in names}
    finally:
        os.close(directory)


def bootstrap(manifest: dict[str, str], cli_path: Path, namespace: str):
    """Validate all sources, then lazily execute only their verified byte snapshots."""
    forbidden = set(sys.stdlib_module_names) | set(sys.builtin_module_names) | set(dir(builtins))
    identifier = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
    if not isinstance(namespace, str) or not identifier.fullmatch(namespace) or namespace in forbidden or keyword.iskeyword(namespace):
        raise ImportError("Invalid or shadowing package namespace")
    if any(name == namespace or name.startswith(namespace + ".") for name in sys.modules):
        raise ImportError(f"Package namespace already exists: {namespace}")
    if not isinstance(manifest, dict) or not manifest:
        raise ImportError("An explicit nonempty source manifest is required")
    cli_path = Path(os.path.abspath(cli_path))
    try:
        source_root = cli_path.resolve(strict=True).parent
    except (OSError, RuntimeError) as exc:
        raise ImportError("Cannot resolve the runtime source directory") from exc
    modules, hashes, folders, root = {}, {}, {}, None
    for relative, digest in dict(manifest).items():
        if not isinstance(relative, str) or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ImportError("Invalid source manifest entry")
        folder, _, file = relative.rpartition("/")
        if not folder or not file.endswith(".py"):
            raise ImportError(f"Invalid source path: {relative}")
        names = [*folder.split("/"), file[:-3]]  # Text, not a Path for each file: this runs at the start of every command.
        if package := names[-1] == "__init__":
            names.pop()
        if any(not identifier.fullmatch(name) or name in forbidden or keyword.iskeyword(name) or name.startswith("__") for name in names):
            raise ImportError(f"Invalid or shadowing module path: {relative}")
        if root is None:
            root = names[0]
        if names[0] != root:
            raise ImportError("All modules must belong to one package directory")
        name = ".".join((namespace, *names[1:]))
        if name in modules or name in {namespace + ".CLI_PATH", namespace + ".MODULE_NAMES", namespace + ".verify_sources"}:
            raise ImportError(f"Module name collision: {name}")
        modules[name] = (relative, package)
        hashes[name] = digest
        folders.setdefault(folder, {})[file] = name
    if namespace not in modules or not modules[namespace][1]:
        raise ImportError("Package __init__.py is missing")
    for name in modules:
        if name != namespace and (name.rpartition(".")[0] not in modules or not modules[name.rpartition(".")[0]][1]):
            raise ImportError(f"Parent package is missing: {name}")

    def verify_sources():
        checked = {}
        for relative, names in folders.items():
            folder = source_root / relative
            try:
                sources = _read_sources(folder, names)
            except OSError as exc:
                raise ImportError(f"Cannot safely read the sources in {folder}: {exc}") from exc
            for file, data in sources.items():
                if hashlib.sha256(data).hexdigest() != hashes[names[file]]:
                    raise ImportError(f"Source digest mismatch: {folder / file}")
                checked[names[file]] = data
        return checked

    sources = verify_sources()  # Nothing is compiled or executed before this completes.

    class BoundModules:
        """Finds and loads these modules for the import system. Up to Python 3.13 its base classes, in `importlib.abc`, would
        load others that no command uses."""

        def find_spec(self, fullname, path=None, target=None):
            if fullname != namespace and not fullname.startswith(namespace + "."):
                return None
            if fullname not in modules:
                raise ModuleNotFoundError(f"Unbound module: {fullname}", name=fullname)
            relative, package = modules[fullname]
            return importlib.util.spec_from_loader(fullname, self, origin=str(source_root / relative), is_package=package)

        def create_module(self, spec):
            return None

        def exec_module(self, module):
            relative, package = modules[module.__name__]
            module.__file__, module.__cached__ = str(source_root / relative), None
            if package:
                module.__path__ = []
            if module.__name__ == namespace:
                module.CLI_PATH = cli_path
                module.MODULE_NAMES = MappingProxyType({relative: name for name, (relative, _) in modules.items()})
                module.verify_sources = verify_sources
            exec(compile(sources[module.__name__], module.__file__, "exec", dont_inherit=True), module.__dict__)

    finder = BoundModules()
    package = importlib.util.module_from_spec(finder.find_spec(namespace))
    if sys.modules.setdefault(namespace, package) is not package:
        raise ImportError(f"Package namespace already exists: {namespace}")
    sys.meta_path.insert(0, finder)
    try:
        finder.exec_module(package)
    except BaseException:
        sys.meta_path.remove(finder)
        for name in list(sys.modules):
            if name == namespace or name.startswith(namespace + "."):
                del sys.modules[name]
        raise
    return package


# BEGIN RUNTIME MANIFEST
RUNTIME_MANIFEST = {
    "forge/__init__.py": "ff6702479361e7a32adde3da19091e39984efb009f18de8b33d939a7ab65e5b0",
    "forge/adopt/__init__.py": "7a24c43b87e4b7b53a9a34b487804298b78380b69da5b356c49952f2100d1f43",
    "forge/adopt/adopt_area.py": "9f6544193139d0ce46a056c43fbad2466d8ef14e3d5ece16623abcb2bcd2f3d2",
    "forge/adopt/adopt_check.py": "b3ea171d27b570b04eb4ee9a683282d1fa449499b472f8cee43da34e6c787727",
    "forge/adopt/adopt_cli.py": "68ca5e0746fd53d7bd8c8733f267f60f001581a1b28a0ebb17b87a4397f25ed5",
    "forge/adopt/adopt_ledger.py": "0b8ff2cc779d322c6d3efc504f808fb9e1e74cd77210f185c54b234629a1fc54",
    "forge/adopt/adopt_lookup.py": "87168720d9423434ac2d1c7c2c88822cbc0a4dd31cea08b2ee100fc1eba479fa",
    "forge/adopt/adopt_mistakes.py": "022a46e1046fc64bcfb5e6f3564515c20cc9fca28272ab1e26ca7060e044a157",
    "forge/adopt/adopt_proof.py": "2b867cee152b6d9ab9fe45b67df25f8b094850b42ff7d34a4a7dad7fa6437c6f",
    "forge/adopt/adopt_rerun.py": "082cbd2fd60dc10fc151b6fca6d2a4f21a779e7bc465c08d30aa50d875c315a1",
    "forge/adopt/adopt_structure.py": "f771b66fa0c495294b965bdbe03b5c503c823378f0cbc01dc9a1bb2586326af2",
    "forge/adopt/adopt_survey.py": "a4fc30936bf4f707f3d6a786d34a42c3d429493d1305d3ccb9eaea8201843fa5",
    "forge/adopt/adopt_ways.py": "6c0fa47bde9603c55c39bfabae96552a6383614febfb27636d6334384169f66b",
    "forge/adopt/adopted.py": "19f6124ad16c1b16642ea968d70d20ae2128428271c13375bd5230c84e477bd6",
    "forge/adopt/code_places.py": "3b4cf8d97a2f868634feacde902c9b10e454d401b13d8d50ad4eb021e736c86b",
    "forge/adopt/code_uses.py": "d7c9f9b30157b0afbb5ec89c8012f7a2c4644f82a4dccdcbc354c8ff03c8344f",
    "forge/adopt/failed_tests.py": "bbd86c014823aaaa7ca471d15cf872ff45bd69e202fcd561e51e44f7f14df1eb",
    "forge/adopt/observed.py": "864ecb05eeb53e7c9ebcf8dfeeabf02957bb17e4d49aa9eb6a9611e500413de3",
    "forge/adopt/way.py": "955d23ce68611f28c83018b59c85b7e701bfafcd6b7b5483a2cd0de8cff4a0c7",
    "forge/adopt/way_commands.py": "3d73ba064a02a0f33f49be3dba4487957912cf5e1c204fd6a85cde93ae60b5b9",
    "forge/adopt/way_fronts.py": "289af9818605b8326434337c2738f2b1bca32f77eed843111d55b1338edd6518",
    "forge/adopt/way_go.py": "a4d57a505144bce0eb776dd0cfa26544d6bf7ef72166cdb8a7983aa1437286ce",
    "forge/adopt/way_groups.py": "2b6e6ee8c5c1d7d550811e5e6b3b11d936d638df3b7f1c73cf324c84c0105292",
    "forge/adopt/way_handlers.py": "9207a3c6c480107fce0924e5a0209d531db1ecab4926eac2076f5a1f07993400",
    "forge/adopt/way_holders.py": "752062303f91cca708e8405c9c5522a2545f9462f9463715aba1ba2b01e54ac3",
    "forge/adopt/way_hung.py": "e024a0011e77601fddf38ad26ce84966618eb38098c2b2f967195af6c97736e2",
    "forge/adopt/way_lists.py": "b341b95dd1cc5888031f63f9c9447f3a4bf6150d6630bc9b26fb664ad426cb51",
    "forge/adopt/way_members.py": "809c5c752e3e02d7e9ccafe07b56f93df1dad24fea3f532d039a08319cfbb3ef",
    "forge/adopt/way_mounts.py": "889807e76fb11e0665a740daaeec51a6666fbd7f3d36d845f78558bcacae3a6f",
    "forge/adopt/way_names.py": "cf8879aacda3c5d246dab82607b86c0b0a0f26e4a050fd63a18685a9361c95e6",
    "forge/adopt/way_nest.py": "74e7345e737b70a4580934841320e5618acee389a6b2c219f0b1c5784d9093c6",
    "forge/adopt/way_pages.py": "17a27ea3fd52714bc5f9f0ea7c878fe06eb91dbb9f5e374fd35c3b58b986d18d",
    "forge/adopt/way_patterns.py": "6dd160fd7b9861fc2037a7b95bfc406501e08a42e266896f1b3d53908b58bb0c",
    "forge/adopt/way_plugins.py": "30a29a73cc21bab7bb7fffcd248b94b92622cd33f6735abd92845a6494b60632",
    "forge/adopt/way_routers.py": "0bd49bd3502f83aa84f0364d9a55d883dbcfd123cec7e07680278de34d235986",
    "forge/adopt/way_rust.py": "2149088edb780d5d90f7b7581d9bcbd038f0aab912b44bdb079595fd76c17aa4",
    "forge/adopt/way_served.py": "b37aae20042128dc05b7ac1d3ec868becaa222ccbc09827c93d5cad6152b9808",
    "forge/adopt/way_tables.py": "367365b77eb5bba479f7820c83429fa263e76f28e7a15a9c9354144ce6042121",
    "forge/adopt/way_uses.py": "29b630e8b5eaf681277fcabb52ad74f380840105e809b20f06fc07b53c5f4070",
    "forge/adopt/way_whole.py": "f3776340b4649174d6e2290d77494c7d04d44d8f32581bb869991f553dc4f443",
    "forge/adopt/way_words.py": "2a9019c0ebeebe4afac57ba4b290cb6fcd59a57c2d45fd1d6dc9fc54e93f8a44",
    "forge/changes/__init__.py": "b70c0deea4fcaa0c4429a7f3d7f88342537633fbc190121c0f536e3ca9df84ed",
    "forge/changes/change_range.py": "fe3bfb9631e35b49d0e223ab7284e7348bcfb990bfbec5f4a3d0e3e7afe1430d",
    "forge/changes/change_snapshot.py": "ef8557dd861ed9cec104e16b984d8907ea513aa0804d58b696c89a0420b84e29",
    "forge/changes/changed_file.py": "b8263e892fb1e9f7cc64048ecba3dab5d24928e51b95227a492bb6752c4505d7",
    "forge/changes/changes_cli.py": "6863856a542164cbde1006cc87d184c6e4373fff669eacbec38940321fd39456",
    "forge/changes/copied_code.py": "c946693f1db7ef93654d907afcaf2baafeae630c21a60373933bc77022fb5c0a",
    "forge/changes/diffs.py": "b05fae7e7b059ed630726ae5288bf95d6ae338a0e9d7adffc4c833eaab768260",
    "forge/changes/git_listing.py": "8c17c7c5a626f1c4fc357173900b81c1a1087909f2e65e01fbcfc6ad2e55493a",
    "forge/changes/impact.py": "d0b12ea19097cbbc66d70735284b968436b9281367aab705bc4bbf7d5e9302b9",
    "forge/changes/integrity.py": "984e77d5c12c4d412d3b52a482f69505bc2aacb6b9f96e8fd90d23cd0e8f93ae",
    "forge/changes/leftover_code.py": "7a1c4271272196f2e2e273e180724d964440674917b41f004a761150852574e4",
    "forge/changes/leftover_comments.py": "767b3986399cf5fedde9869e37457d5835e1049330392af4d4c6b89f9bf76c2c",
    "forge/changes/leftover_files.py": "9c49bcad1cc7e68fdf8d26cda97bf71f601d806557c3bac966b19525ed8a5912",
    "forge/changes/leftovers.py": "3670f2fc6b3fe3d0b60bb4ed6e240eae58f0a42b96ce76d5767a6c7f33b9c7aa",
    "forge/changes/merged_upstream.py": "bf194b658a40cf36ccce53706541a33803e40a46f5930741e3f0f5bd5a5d3f91",
    "forge/changes/module_names.py": "25975ebf7e099e3cad9a41a66fc7c5604f6eecf5c32b3b6378fb860aad206cec",
    "forge/changes/path_kinds.py": "81eddfb06281ae8cc7fccafa1532431f4f086134aa7045196f21ea731abb4e75",
    "forge/changes/provenance.py": "0463de436d17693d5e267aa42c2d7b38f498bed93e5947b97c3201e58072d9d8",
    "forge/changes/python_paths.py": "d771b3de51f2a00ee323eb977fc3cc95dc4564b002b3e35d2bd869390e4f354f",
    "forge/changes/script_paths.py": "8ea1015329c9d3e1af24637bcd847f4497eb3f7687bd03b6723ba50d61ced29b",
    "forge/changes/whose_files.py": "a88e63f7d6835a66d84828831ed59e1fd402aea758627e71f0c72b93e01c5579",
    "forge/changes/why.py": "a132f1e5f76a8d9278b2772725df2cc6bd8b35f128b838ae21326fd773d05163",
    "forge/checks/__init__.py": "0993eace45cbe5090e465d14009c8e6bb32c4f624a2d71ef57e83703d486c879",
    "forge/checks/before_runs.py": "58f36c2e044b0bd0363b5fc84f5ea4a9037c79561379e38421ed9b0c10534b14",
    "forge/checks/checks_cli.py": "f6f774461f9f0142c01e9eefca58e1c4f6fb6105ea1f7e0bab281c34d541d6d4",
    "forge/checks/compatibility.py": "703dd7e33a09960e7ec2e6cddcea86f1c54a07e1a683b19ac5419a7d7ca7f40b",
    "forge/checks/debt.py": "71d210142527f604b412b1d0a8d86294b6e884fe693ed7a8275b09dc61e6e28d",
    "forge/checks/differential.py": "c420e8565877566c09e0cdd23e9704ea34f43a17afe9215f0764b6685373c3a8",
    "forge/checks/implement_verify.py": "7c20388493dac0bd67dd7e75430172afd3dd3a7d09678381cc7939d782a69f29",
    "forge/checks/moved_commands.py": "183797a998330f96abff68d547965ee9ad03177a04d00e640a194f3f69536122",
    "forge/checks/mutable_inputs.py": "9dbaf1a2ea47d0ca2f448cdf07f1f7d51b07c1158451471e15a672ab78b43413",
    "forge/checks/own_change.py": "107f9b6e4e1bbd74ffb143dca12b1c0e41f1510d100287f24f5991e3d33488b8",
    "forge/checks/pair_chain.py": "4831966e270e2304fbb45b8f2a6bb7019497f1517ef4408db94bf7116f0d0475",
    "forge/checks/performance.py": "8c1a235a1f4036731734250719a95bdb74d71671b5d669496b8681e88d6571f9",
    "forge/checks/probe_runner.py": "e394d0764e1083c3a5adc12ac8010f2f15b32d3a286777f7461af846856400d5",
    "forge/checks/reanchor.py": "4c50d4d5592250c813f1e2f7ecca23b8deb245419729711b7f3b3aa4e4560493",
    "forge/checks/red_runs.py": "f01352a96ab223ffd9b5bb6a6eb0de9961403ff90ed4acb8d28a16f766f1e5d8",
    "forge/checks/run_counts.py": "f6492d17fb8b668ded3f498b03c44c31271e9012a40d1f305736575f6e8bb046",
    "forge/checks/verification.py": "09b0205942b1aab2742ba2c50f4ae0bc8bbae760dfb3f06cc0a3d4fb2e3e30b2",
    "forge/checks/verification_allowance.py": "f075b59430da611ecfc3e82cefb05f5c7ab31f02e9e686804f434c5a3be47317",
    "forge/checks/workflow_checks.py": "5df790fdac3bd39f19fb7c38d14509a2b8c7caa308f21ee96d891c0e86179e2c",
    "forge/cli.py": "7c355ff54b0ea934244a58033fe03b833812107db619fcef8d0a7834c4eff962",
    "forge/core/__init__.py": "2a3b69fb8b7a031947b747a9304c8d4623a70e2c396741c33663d3d86434a44e",
    "forge/core/agent_view.py": "d44ad7f14904f30f046e37876981be61930e7e195cc0fe88d581588d7e72d941",
    "forge/core/answer_time.py": "a640e6a6d490841133880815b8c2b830f5e09ab2646c0fcb21d6a93672933c97",
    "forge/core/child_process.py": "37abdc73e7a57bcd1614bdc98b478a70dba99c49a9c85b03be8795f019cadfcc",
    "forge/core/command_args.py": "0ef88105c7e39f78b858a5f57936c15a4882ed50bb4d6ba6fc6ade6da8a36a5f",
    "forge/core/command_catalog.py": "3da98ef7f2114d4a1cc276f776e1f3eda0904128ad10af257c64fd0ba8d95ba9",
    "forge/core/diagnostics.py": "c64e17223795d5a3ad4208ee8c357a55084fe08776bde325e351566ae2e1bbc4",
    "forge/core/evidence_text.py": "e69fb5c13bd465b60e9cc52ee33a5c4769ef36c0dc5774996cf24d7703a7629d",
    "forge/core/git_files.py": "4741fef273cc9c8b65ae39253b7a89238ce6c08db988f4df4ee7ae2cd1cf1372",
    "forge/core/headless.py": "eb93821ea8f056e25bde37444a528e8237b6eb5b1ed239c0c55584e7da4ac6dd",
    "forge/core/left_behind.py": "0a60bdbebe1b2a506a4ff9d8d533e222d7ec11321154c1a730f2b6b7b0092923",
    "forge/core/managed_path.py": "aa9e0a351ca3ffb1d5e91e00c00df94a6340b4e17dc6faa465f01af3a2a3f0d9",
    "forge/core/markdown.py": "61f681bb15ce17e36d45a77a904eb316a6130f508eb25f3a0d76c32d4c05f96e",
    "forge/core/markdown_layout.py": "9b8346d244abc03a850163f621d130d996230bd805f0bbd0b745bfeb15f716a8",
    "forge/core/model_names.py": "d7e41901fac1ef9f614f6b14462053a7faf314cf5103e54414596e28fe9e8219",
    "forge/core/models.py": "d559705fa0ef6b19824fefd243e938417edca6748a43a467425bdf9c51977e23",
    "forge/core/old_python.py": "1853515d1290960d35a38d95f5f9f601b422bc409c722ea0409e8f648e745d5c",
    "forge/core/output.py": "0a3dc4cd237490203416f7c81f147f0d753a153f680ec0ee157aff8c17301213",
    "forge/core/plan_blocks.py": "9bde41573c53b803124c39b6c582012bef7d179f56cf5bdba5b4e491e2868fa7",
    "forge/core/policy.py": "45262a1728682e9dd14d5c0c07384281192b84dd4edd4471e8bb42fc0a1c82c2",
    "forge/core/quality.py": "ac168003ffe0423dace11041a79ccac69576aac308f3802d3bd9c75f3ff2b148",
    "forge/core/quality_profiles.py": "3d74a4c6a2178e1e538802da5330bc3b4ecdefc43f96b3faa6ac6a96610657eb",
    "forge/core/readable.py": "d6e0cee4a2a376f6bdf1c2d0dc05dcf8bf4c7ff1b8bf369ec011d7bf31f323c2",
    "forge/core/readable_flight.py": "86d136460620e3c4d74775641a13a45e0b6b82859742fe9500de78297d066960",
    "forge/core/readable_run.py": "2ed401da3516abf26a3e19dc28454f01fd0e09cebf73a6fd8f587af7afdfddff",
    "forge/core/recognize_tests.py": "eb1944d0f56aa33b5d75539eb2dc134152cde4772f91ec47e6dc6d52ab1ea131",
    "forge/core/redaction.py": "1b1ecda07d3461f2535f9341cd0f0223c4b177e40eb58a78ceab8e2d0c0146f9",
    "forge/core/session.py": "1cbdd0a858abc9dc59d47f1bb0a0641d9a00879cc073f1e03a2b4b5dd8f2dde3",
    "forge/core/shared_options.py": "61711a18a4b76f9f2155df7c942fc92e6e95f2939fa3f2bcc6f451385fa9298b",
    "forge/core/storage.py": "4e895c2c6858a039d9943eeb80787582de399ce9a921ec6c579fa19a6e659b75",
    "forge/core/term_groups.py": "b0e575a428e347755bb7b1cf7654dcbd325636fa92b841bc35b050931ae486a6",
    "forge/core/throwaway.py": "310d39cd2bcdbce9038fb02599167d35b99964995ec9ed5abd8127c4012c282d",
    "forge/core/tool_files.py": "1371053d01ffd14476d0260f9791eb2638acac4f0eff009a6b37c932d9964acf",
    "forge/core/word_budgets.py": "1979e92dc703d54baa89593db3ff040d71cfc7ad0c868d475b5208b178c33d33",
    "forge/core/wording.py": "5a4e894206d0303ec9af7c3b2efb3fd6af3d1e804f9a289183feab1544f6bad2",
    "forge/delivery/__init__.py": "60b2ab1a2aeb16ce850bbcf9dc8c151a734dd0ba33e139e969848afe4714ed1b",
    "forge/delivery/attestation.py": "67147ec053474031bfd723e7f620d0efc3423482e24334a25ae6fc50d2afb3ad",
    "forge/delivery/attestation_records.py": "8c26ccbfa415b5e96f43c7a090b2b07015625ec785b8d71e7740ebb5474f8a56",
    "forge/delivery/certificate.py": "840d07feb0f245fd956cc102a3bca8a0e7763c644a5b4c9094d3d4263f576d12",
    "forge/delivery/delivery.py": "4ad475c4884d8c57ee29a688e35230bb8ed59d1a820721d0e637379494699d50",
    "forge/delivery/delivery_artifacts.py": "dc83b921f38e57c1cc06d373577be7b31c3cab016f6c547bedbe1f71bc0bc84c",
    "forge/delivery/delivery_cli.py": "57e0238b37ff819c01995241300fd9ffb4b79dc7c0bbaec6a89acd7b9013ca96",
    "forge/delivery/delivery_group.py": "661188eec8e6266adcd7fe72ac074edab60d9abe102d3778bbc5d0cb869fc627",
    "forge/delivery/delivery_stages.py": "5eab03617d69891d7dcb0c35b0899feaf423519ccf4f420c86e203bdf46d9704",
    "forge/delivery/delivery_summary.py": "a46369c41c72586654850b357d220c820d7e8c12668ccc9d27a9965126235232",
    "forge/delivery/delivery_sync.py": "9f079bad04ba89e6e7b4b5b4c0eb0faa0e6ee68626f0d3b3b0059300c97b6db4",
    "forge/delivery/event_intake.py": "d7644c74b7eb8c2174b130bc8123c13d268eda821323fff0d5c4d7ad89edbf02",
    "forge/delivery/experiments.py": "a6092b256daa956ac96888dd4cf8226740c3fd8523927d4c965b5df8654ce8ee",
    "forge/delivery/json_schema.py": "d9f7fbb1727127f4d6d8cd9b55fe9332219f4c6d9262ff17cfbb412353b1bcfe",
    "forge/delivery/outcomes.py": "2b8bad1c2e2999ac990470d40a913cc774f0b8c1b2bc40ab6f03a6df29378b38",
    "forge/design/__init__.py": "0173fb99deffa88f512195ea2eda0bc0746f20d87cbc2abe0cd627b2a2e2a89c",
    "forge/design/browser.py": "aa73db42b21f87d453b0b8e4c9f1cd40a4b0d899dc3767c9e61640ee8d449030",
    "forge/design/compare_elements.py": "851c819c607f38b5bc60dd5878643928e66b5d28e96a764cfc1083ee680826b0",
    "forge/design/compare_page.py": "bf364a07797880edc21b2f591b7e220871e4d542c2482b46baf3d8418285a8c0",
    "forge/design/compare_pixels.py": "0cac88d6075ef1e883e5e6498acb6fca05defa5e09ff5b194ef971fa600e3e8c",
    "forge/design/compare_report.py": "85ffbda20cc862cb068a57f0fdf8cd10f39cd3e6bd0e105e47579b3f843c3e62",
    "forge/design/compare_screen.py": "1b5da57c5020f1f7fb73249347f36daae12146766d1d3aaba1792461e80fb553",
    "forge/design/compare_visit.py": "8a970f649373b5243838d5b1f0b73d94d9ac6d2db0db1755028f56b14301bc8f",
    "forge/design/compare_words.py": "4d102e2538685aa712f96b22994bf362ed885a22aa1098dfae1353d3a7f6abac",
    "forge/design/design.py": "4546737a216e53a629c4aec64ddf7c046f30d2845fb1ae20f0e2a8d352658ee6",
    "forge/design/design_check.py": "56bdb66b874411fac150944b6b73ef3306b5b68fbf82d648e1fe26d856320614",
    "forge/design/design_cli.py": "192c327d11b343312b62d90889ac8b91177f1b647c407abf7d5cf47aa455c658",
    "forge/design/design_compare.py": "7ed233bfcb67ca66d4d2e1eac64b0453f73301622913d9a62ed1b5b3ad60c0d4",
    "forge/design/design_look.py": "3ba3a6d11a2e8ab3250f490e9d26401dce55f60b9bd9bf1f46d3ac078678bc04",
    "forge/design/design_pictures.py": "7c55a4b647924b74f47cd6011bc20f80f9f76f4dc9209d8a1bd84dd25acd226b",
    "forge/design/design_plan.py": "4a55a720d64fe113a30b8fb302fa735cc0625ecd4d4f4e3219a4830366c58bf2",
    "forge/design/design_type.py": "f4899d22d49afb42bcc27d643716f75d77a54a31172c9eaa0ffe430c4d00b7a1",
    "forge/design/design_versions.py": "0e72e96cc872540f45f081bc5e637103c75915793c9235b5964ef06437988081",
    "forge/design/design_words.py": "480e86a3540686cea5b42517ffa459fb757a705aafd717e897d1586191b1a6ca",
    "forge/design/element_match.py": "c6d6cca2b7cf3da950481f242442ee34831514ef5e75f2a7304477e3a3dae1a9",
    "forge/design/element_readings.py": "b44974b26d7a65c3e7ae501df0cbfef4e1b9f4d30dea6de539f131833e21954d",
    "forge/design/held_page.py": "83f6f697dcd485fd0e3283a21de3c2e19de88d7210897e6fa08f36bdb160d1ee",
    "forge/design/installed_browser.py": "d87f09451a082c05246ddab1cf8a4ae510b00a398f088ec1bd2f28f1b33d9eb0",
    "forge/design/outside_files.py": "5dd822390c22875e0fcd8ec0a5388f2a95a88d17e30de73a118bddafd16b79e7",
    "forge/design/page_script.py": "647b796071ae7508829fa4fb7c74989fa36df825d04ec26fb8d493dd4849ba40",
    "forge/design/picture_files.py": "5013da729ce5d6bcf1b2557cf5562ea9829980c3b08b02109183712f90e7c7f1",
    "forge/design/scroll_driven.py": "3a5403695fc8f9b43d1e0ba71758a3c66642a75ae979be0a96f370c785001057",
    "forge/design/site_pages.py": "95ba889bbf27f427b52b79ae88cda3e029387ccc2e43bfc0d2c8f98419796b82",
    "forge/design/typefaces.py": "273299ae84ac64586c6dee632f8489bc5beaa0b72ccfe5798fa3b89cc6079487",
    "forge/design/version_servers.py": "e431ea8da2db9b073388664f23652fe385c1e6ad8b760dfb37d5b27830653e1c",
    "forge/detached/__init__.py": "168eb6ef79a4e763bcfb8d297454658078c9130ee6215df698dc5c0bbf6b65b0",
    "forge/detached/authority.py": "e23e62484b4c59a0194bd49aa088c1f8538a2bc7b6e6f26d201ffa68d72b9558",
    "forge/detached/detached_authority.py": "005263502fdee323b2ee310df4c3125232d3c4eaeef022b5fd16a8c01e3c5580",
    "forge/detached/detached_cli.py": "6332e2315bd045032a60f29027bd1fe5b3b88ae41081aed3d6e5f7fe2bfab458",
    "forge/detached/detached_context.py": "b5681464d8dd466780fefd0cbfe1c510084a3a1632514d1bd4e8e0955d19fb06",
    "forge/detached/detached_contract.py": "0f835012fdd8bd78807bb803b8859af77897425f893179f1f39b727aca313eac",
    "forge/detached/detached_progress.py": "7f18b4bc277ce6459bdade86df3cb7258f562420f264b705ed9a45c1890331e1",
    "forge/detached/detached_record.py": "54ecf2a307b733ed9c019b163e99c26c5c6aa7f39608e3e3ca2ad7adcac32530",
    "forge/detached/detached_setup.py": "ff4182bf1c27817c989fdc44dd1e5a65da23b954302c6b76949724bbf3bb9784",
    "forge/detached/detached_state.py": "2ebb063d8088e8d5b1e46a65fd581928db503a299868e897818b0e3cdaaefea6",
    "forge/detached/handoff.py": "ac0bc0f7c4416ea446bb9bb88d3487856090f6ef6468672e34a69579a6a66573",
    "forge/detached/handoff_host.py": "dc2cf63f76a42d45f10fdea492d6502f714844a8154ea1c0fdb7f9a2b7c502c3",
    "forge/detached/handoff_wire.py": "7a98c6b0586848cbc3ba4b4be816ecb0db5a70ef9d469efbe90f4afebe45a446",
    "forge/detached/locks.py": "d78f6960a7c51b741df163758032d2e21f049ae4ed4ea8039d1d6c7447537cb9",
    "forge/detached/pinners.py": "6ef7482ad5ffdca30686725a382dbacad5bc7d5c88bdce61d2bce9aa240d07fb",
    "forge/detached/planning_snapshot.py": "d0ecbc0f94df8ccf499e665c8b508d8bb0d11722803400b95139bfd28b64ae2d",
    "forge/detached/processes.py": "a04e84044b0edbc30ae2befcbd9772a72e1075bac5993bae22117a26aa18290e",
    "forge/detached/recovery.py": "7221b25c4d656888fd1b3ea3d829f1c2d9a0bc4507d06b4a1b2ca83a5a2e4649",
    "forge/detached/secure_io.py": "423b4a54f0f71a13c0231d877ff6189b20530f6d0a6a357bd8ad99e7b766a97f",
    "forge/detached/sources.py": "b24561393329dc21d5e68f92c9e5d91bf2ff03c15e487f2e46852a3aa14187b9",
    "forge/detached/test_hashes.py": "2de8fed6a30702d75050d0dce940f9b23cc0ea3b988ec00a84919fcfc1e7b580",
    "forge/detached/transaction_io.py": "fe9486ee699f30f77b8b49fb09480009b6a3b5492b24c6fa14c21f97655c0be6",
    "forge/detached/transaction_state.py": "0483a8a61c34add850a872717590575409db24813af947bf78ab03852130287f",
    "forge/detached/unit12_adapter.py": "1b51a650381436058329ac489070cfcde4ef5b9855dac5962a091b818d9f7a0a",
    "forge/guard/__init__.py": "edc203b516c7f48a1242c8608600864f7a87ab8e7b6566ffe6f78d783edab0f6",
    "forge/guard/guard_binary.py": "8c7c710d6ca3d28b583191a57c3ba03a2cc0d0c6883655d31747edbc159f35cc",
    "forge/guard/guard_checkouts.py": "aa15b8eadb1da5c44ab85c9577fc5daaaf30984e68b144920ee8a117e70ea625",
    "forge/guard/guard_config.py": "b1d4b1fae6216b305ad8ae398faaa96290d89daa1eab35c719a0fa31b2ec88d8",
    "forge/guard/guard_context.py": "d4dcbd87882d628ade07b7fc76e70c8a662f675eb051d466d0b2903d5b2b2877",
    "forge/guard/guard_copies.py": "1f33ff129d00233d926d05be95eff721b2d4fc7e9a0366830d9f9f8a8d47a026",
    "forge/guard/guard_curl.py": "c10e1d83cd57ddd4da6d7792e2b179a68ee769e21b4758b83d8d39ac6efd0c79",
    "forge/guard/guard_data.py": "9ace637b4c65b69bf0e05121cff296777387d3f5d4258d56b620f4a43d71a287",
    "forge/guard/guard_delete.py": "7a892911452842becac36f12e5ba6c8b736b45f2694a5939096a15325d0e4356",
    "forge/guard/guard_edits.py": "996379f5a7f955ec7425de14857d807d3a7565ab6de81363fc534b26073e3661",
    "forge/guard/guard_fetch.py": "9468250354db38b17483e9fdf7b5e7969b6d0311a55761119cddc11d3533218d",
    "forge/guard/guard_files.py": "803bfa00b79d600700bcdc33b17463a06302207c790247663f9b900b319e089d",
    "forge/guard/guard_find.py": "ece0259bc7aa79bab12184ffb02dd4018afb0692b68a47ec2872142fafd39364",
    "forge/guard/guard_git.py": "423aa978b5422581c920eeec5cf537bce645d320f18f7b3965f602bd34553404",
    "forge/guard/guard_git_options.py": "7c804b2e8555e776b0c761c996b7b27eeb0dc8b95c82923c810c832a68dad91d",
    "forge/guard/guard_powershell.py": "4c51aae8faf56ee0b24a1ea57e596189a7cd695594ace614fdb875cafcc88f60",
    "forge/guard/guard_push.py": "86fedbf502fa3582ee1272b085b572b11df2a5a93ea5e6cb1f7e75dab9393f9b",
    "forge/guard/guard_push_targets.py": "54ee2c7a94e714de34017b1e60b17678270de655f0e0520717052504302f2d80",
    "forge/guard/guard_replay.py": "050248c97ef20003d6d989594f4e01e2e9beed81349ace32c1f0391c454c3b8f",
    "forge/guard/guard_rewrites.py": "d356c0f48ea277d7fc081a78607b22a27fce0380120725df822c1c1388719425",
    "forge/guard/guard_secrets.py": "c3553fc01d601f49acca70a7baaa7c7df975c0437ca47b505050cbf4e38a123e",
    "forge/guard/guard_tamper.py": "d82b8e1ab1a619188603d5f466638f694a2c6c91b7ddf570540586535d6e4dc1",
    "forge/guard/guard_text.py": "98f3eebbf0a735da5d613d8e53dd9f3a15e68a698e935a7b5886148566d5dc42",
    "forge/guard/guard_wget.py": "6e543565a063394deada7af332696ad47d74f908f37407d62cd47726dda96c50",
    "forge/guard/guardrails.py": "8ba539479b4f4ffba9aae718fbc0ca15870f8d3e6673ac6ebda3a8c89aa44eb5",
    "forge/guard/shell_effects.py": "367da4617f2f786751844931895e60d25b092c3884618c5168c832f0335b9241",
    "forge/guard/shell_expansion.py": "4750126e2c9b6eaebe8cf98bed1b523d54455fa5ed5402b1f0f8618ececb388b",
    "forge/guard/shell_globs.py": "1314693830e6557babafe51cc4e439fd875266ea2f976b05a71a47b1ac23584f",
    "forge/guard/shell_options.py": "14e3e73cb9111aa0cb7b3e2be9508a83e9a00667a1c95cfe03153142ca3f12dc",
    "forge/guard/shell_parse.py": "6e7437ea2f7cf61b7e6a681330b5888e9399a9b99970baefff48aef1e2550c47",
    "forge/guard/shell_paths.py": "44c62c03fc4773b78185501fe8b2e71b9c79e6fd1756def261f7e7fd9de4daa6",
    "forge/guard/shell_printf.py": "46ff4962e1a1d2bf0cf4070a1c24c6ba2d3f1e7992bdff96d2a14f839b706bdd",
    "forge/guard/shell_reader.py": "1aec23e5706ee528bf0cfce507dbcf9097f4c1b8a127b3c1be636bca4a6b2621",
    "forge/guard/shell_scopes.py": "8f0832e2e00495fc01ebeadf07fb9d40ab2b6ec37ed0716fb7de3098712b10d3",
    "forge/guard/shell_state.py": "fe74f6ff91b5dc193e3deaca3370483be38d801a7e0ad91aa0f0ca5bfff43821",
    "forge/guard/shell_targets.py": "ec9f5e55b8dad0e1b0172afd7c89cf0437d02cac5f348d1baa19adb1d7e1e1a1",
    "forge/guard/shell_windows.py": "eb662c92959c90ce5ea7cc3b71efa1cb646b9993ddfe72acbbf2310024eef946",
    "forge/guard/shell_words.py": "bb06bd198611f6e0a1d6cc2f9a0ef57eb13d126ea0356416a1964fa6b0d4363e",
    "forge/guard/shell_wrappers.py": "2b46b32cc8187e12af08adab1555d62eb88998a4b067d8a2fa18255a0bf2741e",
    "forge/guard/wipe_addresses.py": "0e421166bbf446cad8f60693d743c40b50eed8a090e5455c9274807c97354c78",
    "forge/guard/wipe_calls.py": "87b3d9dec1bc1955e430e5f444568fa68859dc95b7d947e1c423cef4f2de9276",
    "forge/guard/wipe_places.py": "3a0f3791435acd64bb4664907b8b710c7d6b3160610f509586e21d14cacb77d2",
    "forge/guard/wipe_settings.py": "5201c3defc1a8dd8f8e98772940135d8bbe1c9e691c690f76254da27777a03a9",
    "forge/guard/wipe_tools.py": "9b02742c883ab821e11fce0057cf89d7e40d992ac6cf7b64f24c904e2e27349a",
    "forge/hooks/__init__.py": "4562aabd31cffcc8bc7518c070e001cdb4567db38cc51b0c33ba14a5d9e79103",
    "forge/hooks/context_hooks.py": "5c44805bb398aa38d62836d12e9abc554191cb6a8e5a4957f644c1f406986412",
    "forge/hooks/finish_check.py": "6da3b2071c6d021a2a0256620f1d2b7f11384a49c798bf755090c6988c6edd2a",
    "forge/hooks/helper_allowlist.py": "830195f2b5de0712df6b27c41524c681781a93ac0ccbb4b85cd46e6a7166eee1",
    "forge/hooks/hook_calls.py": "5c0dd6fd94405ceb6be8e04b4d4c72ceedb8e2a4b56b5ead275c0e73e2cec3f7",
    "forge/hooks/hook_entries.py": "83ff59e9c1815bf88e89afa8b6cc68fcd5e99d68f213652d76373ed1c5daca48",
    "forge/hooks/hook_install.py": "7e50bdcada9b56624a75c41f16622214a3d1609ebb34c9ff8fb2d80f1e1348c6",
    "forge/hooks/hook_launcher.py": "81688dd0b5d2dce504036ceed909c2aaf1823c63d29de1acca0c371d8e864ca7",
    "forge/hooks/hook_run.py": "6186f759f145b7802ee7f2849b08e8dde2eba2bdacf5f7ef6df0b1ccacf0b4dc",
    "forge/hooks/hook_self_test.py": "a7bf1ae2e39e6ce9ebcd4c37f0bcb5b3eb15cd7d100469856a7f88f5c9255b8b",
    "forge/hooks/hook_settings.py": "c126e306413574c6a14f12f127c02085f57d29071b0189da7105f3a39c1f9f8a",
    "forge/hooks/hook_table.py": "1daa4318e87e5c91f970b6b7ffd8e60b038abac6cf61c5e9355db6691631e11e",
    "forge/hooks/hooks.py": "c7fb1430b3372e870604702335e4b6a622b1719e3e4bb2db5c0cdb9cab9ba820",
    "forge/hooks/hooks_cli.py": "6aa4f60db93f398404282a07e7cf6b4f5bc84eb7e506000212de5fae83fef749",
    "forge/hooks/resume_brief.py": "ef19e2f4cce7fa65291196ada58d22aaeac3f242db2cc14aa21eec151718185c",
    "forge/hooks/rule_briefs.py": "3d1dedcaf5f1e142ee2c892486caeae0fd3b41a9ff01f0866f26e942629eda02",
    "forge/hooks/stop_gate.py": "11de54a7186231d9ee255b5d232e944f80481595699225b34839e0c16c48ea23",
    "forge/implement/__init__.py": "6abfaba3c059c9dd570881b3be031260bf8da63c2c75dc2bdc6172945be014d3",
    "forge/implement/actions.py": "93b52feb8607a609b0ccb0e354e4b2874da886ed56d42258e7a40486a5ab4ae6",
    "forge/implement/build_measurements.py": "735817b053324845c964805daf76edba7e815fbb14ca3b23126e211a79a3ebe8",
    "forge/implement/carried.py": "9dacbfe2e63adf8d162cf0afe3afa5d7da056564b01655471922c3b691ae212b",
    "forge/implement/debugging.py": "eb0e787104be0f2d92940dea28481cc5fc7dfc822769c997558e857a9b9da128",
    "forge/implement/direct.py": "42e054a78f8e7e66f374fd6cf9673b2351f88e2fa077da8864df1b32d3cfafd7",
    "forge/implement/direct_stages.py": "d15da1807c4139f4cef3c8b79e69c80e8c99a1e6afb7fbeeacf747743fd81ccf",
    "forge/implement/implement_cli.py": "a156ab74e67471cab7d146fbe414fa6feac173f657636fb6229836b10880e295",
    "forge/implement/implement_setup.py": "5793dd546d2ffe552077bf2029ef8667889d616ef40a03f9695d9b514c24fc41",
    "forge/implement/needed_proof.py": "d77b82d337e3e42a6f7441b711c5e5e9e9ed56e0932b45ff32fe20b765235803",
    "forge/implement/progress.py": "1776051e4139d08228df8d87d9ceeefa2a0f5795627c1935723f6b337c3e2661",
    "forge/implement/readiness.py": "b6350b17484d64732b30c49b7f3167ef644c44777435ad260fba39a43e19da32",
    "forge/implement/record_section.py": "461e13968ff27e1298a7d588e102d0a27761a470b4f32c99b52b1df9a528d453",
    "forge/implement/resume.py": "4740c614b30a2529c8b0f6b0e17c0b8b6ba044799f6c46bafaa93023eafd922d",
    "forge/implement/scheduling.py": "ff39726f304168b7a331afb84ef0e5bae3dd5520c5956302c944fa3ce8f09002",
    "forge/implement/session_links.py": "72710fec5558c65035e633c82bfe511cb0e807a74cbbc24aabb26c5b40b7670c",
    "forge/implement/state.py": "45da3508112f42bc67e3fce10940905343f707da212ca56bc6ed77b96f696748",
    "forge/implement/state_first.py": "b25211c4e757678f70f30769f44fac1d77fa20605ac93453745b7b721ef7931b",
    "forge/implement/status.py": "52e97d05118e4e41a5dd63add0583c87c3b8039f8443b8f940d35b9576c22e17",
    "forge/implement/usage.py": "cd6efb21bbb52775c56fb280271d344c71a396130e250e9f2cb83d652483cc70",
    "forge/install/__init__.py": "7db8061e26b27e3ea6326cb2de5db4388cbe673f2051c45318e39a397b27e3ce",
    "forge/install/automatic_updates.py": "6b1a8e68f29b1d3b36b06090805867a45e0c969d0b223e6110cff990e2641e58",
    "forge/install/capabilities.py": "a51475fb46961d4774fcbf7ca63a4089ed5ed939c6aee2d121519608e34013e3",
    "forge/install/codex_config.py": "6f7c71c5adfef9d2f9b841e43409b48156ac541ac165531286ac9e7306782d89",
    "forge/install/doctor.py": "431b47182d3da69b69208ec69dcd3544e62ea7f5032bcbf9a8fb7835c577b002",
    "forge/install/hosts.py": "a1624f2967a5c082a31dcd0c0b6aac1eeafb9c4b4b85477bd624d4087623ce4e",
    "forge/install/install_cli.py": "3dd80d82086bb24a1ae2ba7be2532fdd03182aaf7696d960527a0592cf2e99ae",
    "forge/install/installation.py": "7a8ca2d02aa43e366dc4cd46c04b0aa1574600fd19ce2621243c656c52809e5d",
    "forge/install/plugin_cache.py": "08b395da7c9c813dd4fcdb798bf4e952d4c3d54521b085c31ca71d211b95d43e",
    "forge/issues/__init__.py": "ef91ff6fb5b5d20979b812bc42cf53e364949e0385f199f51a70fd065d43aaac",
    "forge/issues/issue_command.py": "d500148459af100fbb3907c7c54db5f91707b62fe0efefa8a6a5c470666f82af",
    "forge/issues/issue_leads.py": "697d64393e10fcfcefbac205d7856deaf120b36a0be55d37a868e2e0b5fb44a9",
    "forge/issues/issue_left.py": "b69ea2e2e4e13357389945fffe2ee6e2817fdd7c8aa84bb0062f1e987218d7cd",
    "forge/issues/issue_list.py": "0f6a7114bc87d04c98ae3a809843f9de360c1ca2f8779789ce835b499ea4085e",
    "forge/issues/issue_privacy.py": "10caf34bf7bb378f8243f295484c2501742444e81d46b6af05f056f6b941d5eb",
    "forge/issues/issue_reader.py": "993b30d99a30bd76ca6916e09932c0b98225b649ecbf72f165d5dafc589d6dfe",
    "forge/issues/issue_record.py": "de63da5b10db8977c5d1c768f940c946e0c05acf6a7164de9a991cf467180705",
    "forge/issues/issue_send.py": "fb982f8fac263d8d2cf886e83d0a6295caffd8e0fb6ecdf1068b51647225b9f9",
    "forge/issues/issue_shelf.py": "acd415888e8850898773a1099b90f4cf613a66f43bcee2533c6653109074a907",
    "forge/issues/issue_sort.py": "523a1f628fcaf28b7282546f9781ae244c18a8854cfbf1cfbc3d799a4efc8e88",
    "forge/issues/issue_source.py": "04346e44dc5371af0a87761a4e7972961bfd585c53bed534c6c265acdc1f9f19",
    "forge/issues/issue_text.py": "46213ef3f63a92f059b8987560f32ee522b3113653e36424e31ac3c3e21b31bb",
    "forge/issues/issues.py": "153ede80884966b2f4f346f3963cc30ce63a386f023471551a999131a19b8461",
    "forge/issues/issues_cli.py": "325065613d5f613dba57821a878b4c627432bf6cf7159167049b62dd57824c81",
    "forge/overnight/__init__.py": "329b6276e5ee17e7ff798dcfb5d02be876f4daf9b06da91f35249c314433b9a3",
    "forge/overnight/overnight_branch.py": "5487c3e87fd1ba899a5c01ecdbd4617faaee7d18467330aafd9d58c480f35841",
    "forge/overnight/overnight_cli.py": "96679847ba598bf1b533b5458c04af4d63bcf46e13a5a7ef240011b263457e4c",
    "forge/overnight/overnight_commits.py": "943d67db311c0c678bee212716b0bb4861a07b8c92dc5f8b816d9794846913a9",
    "forge/overnight/overnight_copies.py": "ab9f3932ae6c0abdf6733da1e10bed46e322ac8d7c4619bbc5cca918164787bc",
    "forge/overnight/overnight_guard.py": "d3bf1b46ebc7ada06ac69d9a112fe94626aa260d7453e83865c5f829a04522de",
    "forge/overnight/overnight_lists.py": "d2196a424c81a6f6a8e501c3894f9092219d3a79eff783dd040e2a924d5d3de4",
    "forge/overnight/overnight_reach.py": "4a0c98769aa29ed365faf3e1904b527bd180c73be721359d59dbb93e321ef3c6",
    "forge/overnight/overnight_report.py": "49a32e541e3dbcc7702e42066832cfae39747720e7d142c305d97cc64bf65893",
    "forge/overnight/overnight_run.py": "55c8d4e515630de11e948fc2ab3966e07d9c8eb0d9c9d41525531851193edcb5",
    "forge/overnight/overnight_session.py": "cca9729038b572b4fcb0cbb7527d96bf01e13dcd290af201255b618bbaf0ed47",
    "forge/overnight/overnight_start.py": "8b1d921515f4c8f5283ad100a8bde45521bf65b75183242364427f3115fe0fd0",
    "forge/overnight/overnight_state.py": "7d25ede9f532ffc54eae27fd3cc17b949bfdba0b0f15de823c6346de0eb313a8",
    "forge/overnight/overnight_tree.py": "f955eb87b1f33e3832243d60584c1c0548ffd46c9fc1aec11007a50130e1cfec",
    "forge/overnight/overnight_units.py": "1739ab34537277f2c09105102fc57e7cfdd64da250739e5089278ddabe7a0cce",
    "forge/overnight/overnight_words.py": "d946799d6a9afd13acf67f012834cd139173eeedb2e3930984d7bbda26510cb1",
    "forge/overnight/overnight_work.py": "c8263adfc85416b2a62aee49383f80fb10a8d183829d3c0bb30494e32c53d3ab",
    "forge/overnight/unattended.py": "54575426505fe726d4c455c1477fef1ae61c27397555f7ecbb1b2c80aac45bcf",
    "forge/packages/__init__.py": "5a1c8e4732a3d02d30da940c9d1c6d8ecbed55de45ef3989f56690758278c0b4",
    "forge/packages/beside_manifests.py": "b90ab84e37e2bd77362e8ac87d7ffa577ee1f266f76b30ebde046aa3b1f6df5d",
    "forge/packages/check_output.py": "803ef8fc80bbfdb652cabd4062e37acd2c1a0731437d7aac2ef6603a83986282",
    "forge/packages/command_lines.py": "b0a10a9e6bacb0ec070c95b709b454f9f1c3e0bec802b7bf61d5b05e3d9c6d2d",
    "forge/packages/install_lists.py": "0e7080377a330a2af5aaafb3b376668d90112fcab1bf679768103a156769d55d",
    "forge/packages/installed_copies.py": "64a4f29f92cd90e7b35be3de33c05b38754ccc3f5d4af39b7354ff2d76a7b13c",
    "forge/packages/known_npm_packages.py": "b07d94ba69c026865b01023b5b0d0acb1cba21b82ad705d4711e65a398e1cc4b",
    "forge/packages/known_npm_scopes.py": "a33e00acf3ed3d5036bfcca2314e36a5fd2ca1026229ba5f9cbab186f79fed7d",
    "forge/packages/known_python_packages.py": "18814f08a68ae3a832193a37d25ea3c95af49380cbaf0a4e1e3f34ff5dca92b7",
    "forge/packages/locked_demands.py": "f68c90ef686c4a0ec9f83f3add5b34e7fdf06752c8b4c46e0bc3ab983eebd0fe",
    "forge/packages/locked_requests.py": "2984c5e1b78f3aa136d1472354f5d4fcb748d8d228fa99eaf911223061dfa794",
    "forge/packages/manager_commands.py": "97c483934b53bc4116b70379cd4894392a4bb30ee2ae18205b4ca2107ce12a0b",
    "forge/packages/named_files.py": "7eae52707003c2d13630d948585da3025950f56bf2a6e54931e38092b37f76fa",
    "forge/packages/named_registries.py": "9d19fd7c873d774641feb46b966d8da4353c2f9ce5ebc2b0695c4f81106cd880",
    "forge/packages/npm_manifests.py": "cec00bcb08b6dfdc94f8641c328f9ff7075c265324a0699d28e985ff5b0c09a5",
    "forge/packages/one_file.py": "0e451ec360ee41e2ad688d19570e607e84c65465f9de4ac60f35ddb6277a6361",
    "forge/packages/one_project.py": "938624ad8c39c395b7aa8b9c8e9af130c8a4905b36c4d1efbbe45620d451d598",
    "forge/packages/own_names.py": "317d2ebac0af744e98bfadc014bb110b0eb1734b4259826de606c09f3c965ded",
    "forge/packages/package_changes.py": "ea3a9ded3a752d7d1270b7c6ea5bef311934d39c2d1c478f083f1f646e6aaf0f",
    "forge/packages/package_commands.py": "49196ceeb6bf7ddbdf3dcb7832a886035f5ab1c71c1688938984d0d2e5b1f903",
    "forge/packages/package_facts.py": "2526428a1a42e2fb0d83097ad5a5282eb85833776411dd44b7bebdc10d552bb3",
    "forge/packages/package_files.py": "a7665af6087d27ee0fca120f6b4092beed07a90fb2cbad9cfa0ad08bf935d9a0",
    "forge/packages/package_flaws.py": "2d0e1f0869dd04232af55dc5907954524c2b32486d0278900b29c5ac4cc376dc",
    "forge/packages/package_licences.py": "670263a623c0e9ac19e2a7f0759ee36172b0518795793fe07bf9c8cd668ca9f5",
    "forge/packages/package_locks.py": "6f91ea7a8aa7e4de55604a30bbe7de402d8bee30f68e13ee311e8fbfd6842952",
    "forge/packages/package_names.py": "ebe7d065882a4c71db8976f0f6e3191db234cb8647a827a8ff0e87fe52e97ed3",
    "forge/packages/package_neighbours.py": "ef3e7c3a820afdd961499e04a9d3b57460298928862c17c5708280f13d1f4666",
    "forge/packages/package_projects.py": "a09cb55e3d6ce4b02792675f2289d02ccff13b12e31d6573299b124f16acbfdc",
    "forge/packages/package_reports.py": "fc03635e58d11a77cfb995cbb5ead029731756b3f922257c019a609878d2dd76",
    "forge/packages/package_rows.py": "f3eb366e47623177c879d87db92cc85a07b94dab3b96779b95377d3736f9ac59",
    "forge/packages/package_settings.py": "97e80ac11a3eb0798f8f4f9a5b6e374d8d71adb1573cccf553b276ba76a33a4f",
    "forge/packages/package_sources.py": "8d812d9647315a4c55e6be7f68a5951aa54fa49edf0f4e64ab57c58a385d5b60",
    "forge/packages/package_suppliers.py": "43b2f9edfedf9d8865c5c1753f609f6a6da037c5c00c935f5560645c95d868ec",
    "forge/packages/package_upkeep.py": "ca7086f69b301a01eb2cbf4bb0fda60add76c701c4727d79054ccd74581c40c3",
    "forge/packages/package_uses.py": "e034f633c58cff2630a4957ceeca3a01bd5d6efb2711b209616a2d3b9d114307",
    "forge/packages/package_verdicts.py": "3ac8235ac44a1dac46f4e204bbea26a7be980124cc745151b4553c441152577d",
    "forge/packages/package_yaml.py": "e4b2ada17a3cc725ae8a6a61806a44d1c932fceeb7792d3d77cc954764d26399",
    "forge/packages/packages_cli.py": "dd9a91d056f82cb067295c927928be11b16029686af9a96d7637a47e8c1f0b86",
    "forge/packages/passed_values.py": "e69d69730c95ee934e75d5a4122b62e296086cd1de571394dd308e13d56bac5d",
    "forge/packages/python_manifests.py": "769d75292183bb3bd9b82b09f3d014d1e53ba351660ab4ac7868e5a8a93829c4",
    "forge/packages/registry_client.py": "ff4633588deeb29e188d5780a97b39c002466dabdcded3c9ed63790817b2a5bf",
    "forge/packages/settings_places.py": "7006e450603fe6361d88e226a26710e6965d0d0a4d26ec0f21841840faab54e4",
    "forge/packages/setup_scripts.py": "f202b3a33dfd2631312e91632742539d7a0cc1b94f0174c995247ddadd13930f",
    "forge/packages/step_checks.py": "f592d0731ec35fb62e3993baed79ff474ea0df19bf3cf70ee45626c591b02ea8",
    "forge/packages/supported_runtimes.py": "896cb1a9ff41cecb04fdac34cadc52fb225d04019aa1a3beffb1868a2e242eef",
    "forge/packages/upgrade_steps.py": "08ac288ee6aae9fd5cdd3c34005d5f64d8258c1b4f600205b988d3aea8f4505e",
    "forge/packages/version_ranges.py": "8da79aa4e0edb5a972994f6fbf2541f1050b2212247d0184b1fa4399dceb5bee",
    "forge/packages/versions_to_take.py": "efaf02352b7083a313745958349a777abcdf88649947b11abffbf23ffb5cfb88",
    "forge/packages/waiting_times.py": "6dba334f3ea376d982b61e5397877d3609f7ce86f0e223b298aea6b67c817b73",
    "forge/packages/workspace_folders.py": "d586225f29dc5b67fc874a984dfef20798fbc0360dab41e330eefc9e83c3adf0",
    "forge/parallel/__init__.py": "fb1289521df159cc91653e693fa082eb5ff40a04c9674e8876a27b94827614f2",
    "forge/parallel/parallel.py": "6f413621c82b7e086e15651506df5d8e5368919d4a39bc9f8471462b9dc5e885",
    "forge/parallel/parallel_build.py": "325dcc7e42d0421d7dd7cd349152fb79c6aa14ee5ce973e4ece2f80bd0c635c3",
    "forge/parallel/parallel_checks.py": "09a46306975c32442eca681fef246ffbc5aca1364f53552136e4e94040e7a45e",
    "forge/parallel/parallel_choice.py": "17f9ed7c6d0a1a258ade0eab86040c07daa1d64078225936dd03b7108aa64754",
    "forge/parallel/parallel_claims.py": "c5d94cb89d4a71bb0118bf1348689546f9c2423edcf93de7f312f42fcedeb18f",
    "forge/parallel/parallel_cleanup.py": "c5cda31c1a5cbda2fe52c0a23a9a749eaec12edcc47b832e3c6d4a40858543d6",
    "forge/parallel/parallel_cli.py": "79c8cad2c6ecd40e2172612af58025c53464f6e7cdba05faa81520799480477e",
    "forge/parallel/parallel_collisions.py": "d87697aadb456109c77c6a871e6498ab56600ac1b2018b5be176d5069afc3221",
    "forge/parallel/parallel_cost.py": "c788293a6ddd7522e0a4ad71ff2478b44d392960ecadcdcdcabf7724d4346988",
    "forge/parallel/parallel_hosts.py": "271e46b3509f24eb1d937c2860ba54059974d9b0806f5299ca98bfd8e4f64db6",
    "forge/parallel/parallel_ignored.py": "81ecc3809734e248ccb5b55f2e7b5c9901747a513f97adc3ea643bdc04666d42",
    "forge/parallel/parallel_ledger.py": "4d59b913ed6ee90746b2622ccd390c3f8913fae8566c31c88e179ab7061646af",
    "forge/parallel/parallel_marker.py": "a88cdaa71df8c63e73e7693378607c0b9460d8a13e3477fc8068bcb035a7c976",
    "forge/parallel/parallel_merge.py": "4003b490ce26ba2b1a51e86b73588b3c5139404c43b31eacf9cd236721249334",
    "forge/parallel/parallel_packet.py": "fd8f6d7eeca6cb3d23c7d34ecf636f47448511df129de2498e0b6e1886b8291a",
    "forge/parallel/parallel_processes.py": "484f1720dd272605eef0194dd5d2c54a3554067566bd730e50654415662d3503",
    "forge/parallel/parallel_rehearse.py": "b1ce335a287089453eb32cd4fbe5ae43096052e6f83682c79ffb1a4b1d9e3bdf",
    "forge/parallel/parallel_run.py": "9b79e47f8cde30981f515bbf2b13c6a389639ee8aefaf4febf61f74fac0a9ac6",
    "forge/parallel/parallel_scope.py": "468ea8799848ca8efcc55552e0372cd5b2fc383be6ab160e62da03cc764b42f4",
    "forge/parallel/parallel_view.py": "7e5ce210de1b3eb0c687ba88909d4c885b33dc2c5d5867ddb15a1980f71b3c5e",
    "forge/parallel/parallel_worker.py": "40c57f7ff4fa0e659d1c7c14c8f617e3abd4c25d7622b3330f7144d0ecd76522",
    "forge/parallel/parallel_worktree.py": "54698d0c12c1cdde513ef0713dcf94fa7cbc1cd9b48e4ef02c5dde706c60482e",
    "forge/plan/__init__.py": "27c8d74841a6cbe1c63e163b6d73a38ceb8e1bc197f1083f5590486dfd1f2ae1",
    "forge/plan/admission.py": "c8137b7532c42046db40f48fa050fd15c7e6aa4e79d362378c6b2eb670bfd642",
    "forge/plan/artifacts.py": "a9d72c4138ec9e639dd02542320725d72e7d0c897db054c71b85f4f7eaaebf0c",
    "forge/plan/context.py": "16cee0bd0876efb9608f179818cf52843a4f3216377144979a4551feb71955a3",
    "forge/plan/context_links.py": "19996146ec2f351c59882d3d0c31c8473f62d83bd5a610a333719d06ec9a7319",
    "forge/plan/decisions.py": "df3fd12d828f775ed036903606e99d9cb86498b3a240abca2791574c31118be2",
    "forge/plan/declared_packages.py": "2644a9cd4a9695f024ef7b5de7b799b67f754c2dd171a47157debf54035221bb",
    "forge/plan/evaluations.py": "60b1a1d6ae194bbea8a094f62e0392eb520ad63148e50b99321df28c791def98",
    "forge/plan/evidence.py": "e3563527178898ad550d982a6a4b4a3394814f390d3187c44433fa8400f86e12",
    "forge/plan/example_rounds.py": "e952c5542e5ab5d7e9d578732798a41f9c264f055e7b1c8a787300e408ba50c2",
    "forge/plan/flights.py": "43a053a71f35998246f60bd519754d874f738a19e881cd4701be842792d8a24c",
    "forge/plan/gates.py": "6e57cde147a297fd4e9f6a27453466206143797cc00f3d06759302055f780a68",
    "forge/plan/ownership.py": "53dc0c44a89bac7d5ac17671ad4e53ba46e90bf6056d5ecfe94a0219fcacafef",
    "forge/plan/plan_cli.py": "aaa04b466a84afde2b91e8c405f511b3d005de903e186bc3a099bdb81b9faefe",
    "forge/plan/plan_setup.py": "22488b3b4174f550570a408ed2d52e57373e3c9f752742a2d5ce2cdbbf0e8b41",
    "forge/plan/planning_contract.py": "7a7ef4785df466f7a431de33c9fbd0b60ba3c23ed31e9c8261667860c0aca837",
    "forge/plan/planning_tools.py": "80d5aebb8b840c5b179596941c3f739bffd6cf14402216843ab493dfb43c8de3",
    "forge/plan/prompt_texts.py": "6ea1af0e1af8e576eaf57927cc29ee0de1e3c7f6d94b620a46504870104ce0fe",
    "forge/plan/prompts.py": "131a5ec5bb6bd9b3c67f67a608561988491d838938c6f67ad92c88b87f134efe",
    "forge/plan/scoring.py": "f8a76043ff25ef60a1c69d72cfc853201b2af3d502e321d0cbf1a086469e495b",
    "forge/plan/sections.py": "a2508954b9b8d1a71c5b979dffde33dacb486980ec42fe5c8733a6c35cd9f00c",
    "forge/plan/traceability.py": "363ccdabb9acfb0a1fadb33cc82b7725b229191219e8d4e6b55564f9b11648b4",
    "forge/plan/validation.py": "61e6b894bb57e5c4be35e46472da9f9b4cdbedaf78681b9bdf98051f086fc570",
    "forge/plan/workflow_brief.py": "7b6f9aadc923ddcfdcddec8dacf920fee7a578c22134d06b38f46ad5b32f99ef",
    "forge/plan/workflow_cli.py": "bd8d4153212c153d6e67171ee07d7a149eb30e0cc3e2b1c3966da4778f8b5829",
    "forge/project/__init__.py": "3bb69d71df1ae54e853ec26854ac741672d98a419de5568844d41b62afd7e207",
    "forge/project/answer_words.py": "6fae7729890689391f7b71fec5333984cd7f1b0c90dc751002d41790de05c4ab",
    "forge/project/answers.py": "3acccc6c97478c3eb3da8ecec2634f3f33c91aa53871b1e51b2b30c4eafcfcc5",
    "forge/project/architecture.py": "5bccd70233bbca1de76b37e445d55bfdd89b36a53df8ca909407083d19a308f1",
    "forge/project/brief.py": "f10f123d1525a007cfac64ddb5407cd46dd1d8a73f81a42b21fbbe82841fb099",
    "forge/project/decision_policy.py": "1936191d5218d346dde32b22db292258e4ad0836e76ccbf8712713ded8e5847c",
    "forge/project/features.py": "c1931e3ca3914df2029985024717dd9f682094a87bf67e53c569ce04d2ab375e",
    "forge/project/handover.py": "d3ae686c1c35b6f5ab700f5d3d54f814840289aafc8437aed433e6fbb2b40e24",
    "forge/project/help_project.py": "d9784c9de5fdc13f64fd231618297c7e1e72913125d38f4e1012e576da6f1498",
    "forge/project/journeys.py": "374b2264aadbf02afaf4b892a3d5114e9625c202443cd5b64a8c466045df23bb",
    "forge/project/ledger.py": "919477bc06dc6bd44dea592e59d77bf72e87c45cd5a1208ef4d69ba4e54ace76",
    "forge/project/ledger_steps.py": "b8daf8c1d3ce1b64725e1248ec2ea1e8421dded832e74e7e7c63790f6f95768d",
    "forge/project/ledger_text.py": "47baa297b85daabde1b9187b8d609c920952a5edd22f656260d3a706444a39f7",
    "forge/project/lesson_commands.py": "d010ccf4c93508c82e946d8b9309d4693f84038e42e9f53df4bbd46ae8ebc5ad",
    "forge/project/lessons.py": "650584a55437b25d58593a872552aff0c17fead9657e15f7fc8a530261665772",
    "forge/project/project_cli.py": "aeb99d9daf9de8f0aa74469bcc764369857ec50420e25ab90845dcbb02ad5db8",
    "forge/project/project_reverify.py": "110b428c684bcef369e15ac345c60c26136eebd67c906e695c9ba06f751be106",
    "forge/project/project_setup.py": "f2c60e0cf9b40de408827a9a2c27a17a3d2919e81fe09a6f5b944f39289c9fdc",
    "forge/project/projects.py": "649a005eb0e2dac8dcbb97b71e37324e93afdf49837a5e977f01e8a59d9e8041",
    "forge/project/question_commands.py": "2216b38d1fe46ef6320045dbf5a19896c050e09ea146e8c58da89fe2df135e7a",
    "forge/project/questions.py": "d58ed5b47772afdfad1af059cb63587ec794d580832a39482298ab97cda83eb1",
    "forge/project/rule_gate.py": "2327df91ad143f947517db6149b4776f0fcf948479795419ef5d784967ea8fa3",
    "forge/project/rule_globs.py": "64cf3b34b73fba3d4ec44ecd5a8efa5471f11ee12eb2663c2260b5a71e4204c2",
    "forge/project/rule_header.py": "60105f331e9cc63ab3b037cf50274129477dd3ed7cdada66736b61250aaf4e9a",
    "forge/project/rule_limits.py": "692c2eaef4683b6203b13107992be3e166a9f852a640e0aa40db4e9335e3e85e",
    "forge/project/rule_matching.py": "7c1e317e32fbe9da42e5f5f8c04d5f5dd9b5593605ec7ba22055b55b5f35a9c6",
    "forge/project/rule_scope.py": "bd9e93469db923f837b095366300b52866d800655ea3fa25274fb11f15e663ce",
    "forge/project/rule_sources.py": "b258015a3c7976d636ac7efdbdc315e460c7e09b0a8003f793efe1a63ad9090a",
    "forge/project/rule_verdicts.py": "36f1a9fe7fd5fb212a0f9318b1f0955050ce8234398f48b4a33a394e03e3eddf",
    "forge/project/rules.py": "c9eab84202faaaeac12bb557055dfce4bfb97771126bd5ba8f05040204bd425f",
    "forge/project/unit_evidence.py": "cb0f5d91c46b0977e081117c5db1b09a5709b99ce3cc87b7910ee7258be06d12",
    "forge/pull_requests/__init__.py": "93f34d3f79c014e980d23276c3ad2ac94108b7e3acacaecf46da3ab3a9a6c649",
    "forge/pull_requests/merge_case.py": "346d5d2b3374da880f317491f85cf1f13fa638528f6bc042696e21f5a63b882e",
    "forge/pull_requests/merge_leads.py": "35c24775d8677ea13789882fe73a7e4a70f08c558a2f9d8fdd204902eca64967",
    "forge/pull_requests/merge_loss.py": "b59d954192ea96ad94dae05a0fda07ae8d5d3dca51163c3d1e1def2e51ab079c",
    "forge/pull_requests/merge_trial.py": "a1818b416b30e10de3747d85e31e6e79c1a445467f1c5d3497906867f980607d",
    "forge/pull_requests/pr_conflicts.py": "edf0bcf498f87b408ce495d13a14ba2aebc98793d4c61f31593c6b709fd76c35",
    "forge/pull_requests/pr_ready.py": "6c514149f09c739b853b7131bf0250d57b197fe07d5386708e54334b1e26a5d4",
    "forge/pull_requests/pr_split.py": "3810c1fad4a50045b27916b84940b92a4f4e1046cbfded928234e69b424116fc",
    "forge/pull_requests/pull_requests.py": "959a54196b03c7ff4a1fe65861cb0d4fbfdd9a585f2b992a35053a6b33162c01",
    "forge/pull_requests/pull_requests_cli.py": "df98408685c5cccbf90815c96c6f2982f95ce8d782d6179d6e6493799946ebff",
    "forge/pull_requests/rehearsal.py": "a8d0d2a6062c15f47df40db3b8166498113721e6b97bfe645ca8075aaf4352ef",
    "forge/review/__init__.py": "b425294a15d7fef0fc525b8c1cecd3de659feb3d4410037886d810ffd90a45cd",
    "forge/review/doc_check.py": "8e917a901e5dead70dade25b9900e819a876ee310fdfc3fa3c20dc0a97a12e4a",
    "forge/review/exhibits.py": "bf4968651860cce7603d8780fbf7fc3112bbaafa83f04e649436efe21eafcf34",
    "forge/review/prevention.py": "39d418c726076b3bd214006b1a7d4d4e37a4f2af0fab8cad2b21b86889a737da",
    "forge/review/provider_antigravity.py": "5da278d70399ee4c77a9d7d778ecca34cae4ecc99cdea43c87d0dd17eaad7d8f",
    "forge/review/provider_http.py": "a07f23d2191b74e3a5e17d40a9c3a456d96bf4d7d4db9b48eae811c959ec75ee",
    "forge/review/provider_ollama.py": "0dbc335b6198297fa3c933a660002fa4a16d8850d2073243ebb3219f89301980",
    "forge/review/provider_output.py": "21cc386b59139f0ce20283988cf9a57d52bc427c10e7608e16adcc972b385672",
    "forge/review/provider_preflight.py": "11ceb98c28ef3215753505b0a13cfa012c9d0e0a86abb1c5b26db9b59ce6c665",
    "forge/review/providers.py": "9ee3866d3f74e50b250e4f2ce597cf59bb2b1e919be5f153bbe29335559c1678",
    "forge/review/reading_order.py": "fa566908baf54d04229d4b5a9ec6fc5d85bc1149e70b886132aa6096defcd7be",
    "forge/review/review_cli.py": "65c1dfa9c62f5a510eab4de74a9efd92feb235dd5c14572872665f7d425c2805",
    "forge/review/review_diff.py": "d49ec7f45950a560c0b05d68484109fba871cb0f614be61ad9ee2417c44bb61b",
    "forge/review/review_findings.py": "ad3afca4067bef5be708e0b698a55f6be92a614a64bfff7797550cdf1ab72881",
    "forge/review/review_map.py": "e3bc14204f2142e8d67f19bb3870883c03f22c5c6ecfeb1a9c7da2e7a849b4dc",
    "forge/review/review_packet.py": "b384348112d5b13a922be5c70cef33a5f05fefd5de1afbfe8785fc7b20cd568e",
    "forge/review/routing.py": "7f23de5d341cb9562642ddb8d4a7477072645799bf579f777ef4b01daf877931",
    "forge/search/__init__.py": "d3c4f03c751bbc368027ae49df7d902a2bd1fab86e566ef84c8e79dd688ba519",
    "forge/search/agent_ready.py": "782c403f51195c3836ceef575ffc489ad923323624779066dc10fd2644219cbd",
    "forge/search/ceilings.py": "bbc8f476d27c48de7f3dc76ae502760cbd486aacba960b6994cdc8fe55d95b5a",
    "forge/search/code_search.py": "d8d01665142b14ba8522b46b4d6f7a86b9e681347eaeff5333ef58afe4bcadd5",
    "forge/search/imports.py": "280f10c8d5571faaeae7f1b6421b011c1f0a710e12cfeaae11139b817298601a",
    "forge/search/issue_titles.py": "f47b4a8b298307a436c6d8b51248e62b9d618dc978bcf0bfae0266bcd0806061",
    "forge/search/obstacles.py": "01d5c648cf46aebf227201c079e94878cf32eb77118d3d7fceac22e5e4b583eb",
    "forge/search/own_code.py": "cbb5eb93ab9fa13026870ba253449ef0f0c23982dffa529cfd07ff216b5afee8",
    "forge/search/packages.py": "a1ad3430c4fc874793817410e97c6a217f64c4214ab93895e8d986c17e658c4b",
    "forge/search/past_changes.py": "14e8f48023c6534ddedc0e24d13c07903138be58b8fabaa7c3f93f41b7141fa9",
    "forge/search/purpose.py": "374b12afba8713c5655d3ce12e1fb44dbe1e03ad054f6dd4345937f91108351b",
    "forge/search/replay.py": "817cd756d0c8716f499d5eea8ec70c0b1bb654d64a5125d3a7f7c944c4a9efb3",
    "forge/search/request_words.py": "7742b3035d631f4da4604e176c5e1b9eabc24299fc17b49a91c157c27854ff1b",
    "forge/search/search_cli.py": "a592dce3374b97195bad2786ec0b5b356d9593d6368ff9df66206dff6fa5a5ab",
    "forge/search/split_plan.py": "7feded4fc68df736d7731f3ada273e12ce2203ab33224659ea4aa9411414f4a9",
    "forge/search/test_finder.py": "db0976d62f09f7292206fe3581c0bdf4260bfcc5e437ed9b63d3a7a8726725e0",
    "forge/search/where.py": "f8c165d8ad4115a4f65fc109cd62d2e77252899eeae2077684bdf71ac437d3e5",
    "forge/security/__init__.py": "46f0e5770df9fccae1354273271b28b6a40b4b840a56ace7f6e5f75ab967e940",
    "forge/security/addresses.py": "2ac9c3220638456dcc09bb39574c4cb9ab10627cfc7c473dce291cfa259b64b0",
    "forge/security/caller_checks.py": "6e66bd3b60b669467091f97747363642a17237e54e604cf471be04a4268a40f5",
    "forge/security/constants.py": "9c617503dbede5985f6a01d8e29e4364734be284ae16b89dbf9a1d0e788ccf63",
    "forge/security/go_names.py": "05c3afe6eb4e55930592a2a6ec3ca83ace4cd35c072fb821717c5fbba190a507",
    "forge/security/go_routes.py": "4c9d0c37b60957885007d7baa2ecc2b85870587116c43c095dbe437b19c69dde",
    "forge/security/held_members.py": "06b7d80f1844d227207a2de7b471a6d61e56fa1d1e567b335f7ba77d1b3ae74f",
    "forge/security/meanings.py": "5fcd1a405d1237956fd90aed865390bb0e23883167d058b979b8888ae0794c05",
    "forge/security/module_files.py": "b5f91600a6d73189924adfd8e76b6231dbb113118c0f6fcac56496cf1c21c285",
    "forge/security/project_code.py": "0ac6cbb28cec0094cc4c44060df765a39bb7dd4aa7d0b45b442558ca0df88ada",
    "forge/security/python_requests.py": "7b5fa803e43f0a3e32a452b9a1b57d4e498a11b99546b97bb941f3f5b1886af5",
    "forge/security/python_routes.py": "adda8bc596e3aeb481b1cadd38d897ee6a629fd412a533f1e579d3ceca448053",
    "forge/security/python_strangers.py": "fdb72873c4f52f907641c1ab4d432c575c2f7611765c1421bb558ef2abac37d0",
    "forge/security/python_syntax.py": "f5ab7da4921f070a54515c2e061d0f7c7042d11e8e344707d3ed614514c6ab07",
    "forge/security/python_views.py": "53d792ff60b5ecb960625b4d338d7f4b2ddb76a530964da95184725fbc0699d3",
    "forge/security/route_files.py": "d75916efaf1b9aabdcb6920f3a5efa98de13b14209cd2339c52186e9e9e301e4",
    "forge/security/running_names.py": "0adc3d79e3cdb4e0a60653ecc02a9ca515e259cdef8da82870605d00dc68462c",
    "forge/security/rust_paths.py": "675e466f529dae04319d8495eaa8915b5b635eca0848c139357d61a9296cb7bb",
    "forge/security/rust_routes.py": "d9e5587c75857b8a21d4aaebc15aadd54da5b0cc4e2f94a7e0c9a04ad125f85b",
    "forge/security/scanned_code.py": "96cc9381dc8340f38f2a45a45b6ef048ef030be53ab2442e6cd418422e64c47c",
    "forge/security/script_names.py": "812fe4907034574edf8638929a3f0e73cf8264d1e36f6435176935bc74dfad3e",
    "forge/security/script_requests.py": "a3795f732b32ea3f24f4ca80d12a570397c4d71b5d48091fce41c9ee2b405f54",
    "forge/security/script_routes.py": "5fcbc980feeaf3dba8c8596fffe4c5406937fa6328b821cdc124f76cd0219804",
    "forge/security/script_strangers.py": "c9a31794b1b0e8a2dc171c88b133f75a8071d6e807c5c60d930fbb66b1bcdf00",
    "forge/security/script_syntax.py": "b81c3fbab8d09d2aa9549abea70df04b1cba9e2cd0bd7266ae9b9ae11f66dfcd",
    "forge/security/security_cli.py": "56103703d71453def79d44ba4bbcc8fd7130a69d3072e7c5a3401f274d427fc2",
    "forge/security/security_data.py": "69209319843dc5f459667d4db2bb81d31d5ed8b039e26580bda34ff9823a5f3b",
    "forge/security/security_doors.py": "41fad2ee517e8f353e0c84bb104c7be2eef303c3d30691051450fa57e41a6f5b",
    "forge/security/security_scan.py": "0be7c7f7ffef8418ee59d87e2f6fae1f461be4fcf698ffdfc2a20708e62bd9db",
    "forge/security/security_sheet.py": "01f73ac6b6b9d7788d56277dda0c8da77fd564b7e9119179d099073f8e0971ed",
    "forge/security/shared_checks.py": "82473d12a45794f22530c9d3fca9560ba9151b5f71da4b2277bdabc5e3911734",
    "forge/security/unread_calls.py": "86930b13aa1b1d0fe863fa3f3519c5b01b9478aaf6661a680dd8220f4b8fa9fd",
    "forge/security/unread_routes.py": "3283858eab849ab1b5f7099ca84c459ba225e31432240acbafeb72d8909efa49",
    "forge/stable_update/__init__.py": "d5653e1f10d102baf2fe62e636d87b8547c4af98f11598af591e06561c6b6b9b",
    "forge/stable_update/claude_updater.py": "0cce34934a6fce3b71ee0ac40ce714a3ec19904349437f58ec15f65d22beca3d",
    "forge/stable_update/codex_updater.py": "5487c19b728c0869b0436d67717f6f9868e73daf5451a4e0279107e67cb221b0",
    "forge/stable_update/common.py": "aee63980271c77d442eb324ed5b115ba5f114f76c22e5c286c130261019d18b9",
    "forge/stable_update/update.py": "e7aeaaae74dd65badc13811cbbb99987251dd0b0d75b836553a6ce82d0d3d11f",
    "forge/team/__init__.py": "f94399e1006e6dca681d10b8df111266ca57575db76aeba36aa729c1359574a8",
    "forge/team/command_guard.py": "aaf80f4ddce753df024aad0de2522c17c575258c1254c9dcab9813fba3a5794e",
    "forge/team/group_evidence.py": "231114051e611ee27542ffacecaeeeeaa68d1c3811dbafb0b43579bc1c70be27",
    "forge/team/section_groups.py": "afb0f689f43d0fe7322f716b10de0ca305fc5a7ed871b2f2f45226148534d819",
    "forge/team/team.py": "9a7aabe6c8943c83fd73aa7b95a15e2c5dd94adf8a50750c4af7c80aa62f6cf1",
    "forge/team/team_cli.py": "e2ed3bc334a8ce0b228cc0ede23c3b8ab49bea8d3db0019656941885bf590dd8",
    "forge/team/team_commands.py": "7bf4237eed14b7b031ae90a78415e1d2cf4b1bfd3d043a0278f9a34539a0e138",
    "forge/team/team_config.py": "caa8716753ad64cca292ef2673568313b8052bf7a93f97798ac8a9644e0cc7af",
    "forge/team/team_dependencies.py": "045cde1acd9ac406826f7d081990a0561c4e4f1ac960d3b5b7e89a857412cf45",
    "forge/team/team_git.py": "077316614c712936778568955529fb954d9d593f1b2a0209cd3e804fe1bf333d",
    "forge/team/team_inbox.py": "b61c237f417009215715f98d309bde79810d83463f1579e8d4b26c2f2eca2d7b",
    "forge/team/team_plans.py": "2540d1d084b171c4d1fec7def0de15c3b4e42cdd0a9b3b6204ba3cc91ca75092",
    "forge/team/team_state.py": "cc44d9ed9d0327f23e827320b0208728cc7d87334e8fc6feef0ea86a360864b5",
    "forge/team/team_workflow.py": "14cd0d6ceafb847fc2e30832692a88424097df987e2e945a2f6908cf254640e3",
    "forge/testing/__init__.py": "2d1a488ee3e5250d03f8a23e2228ee4deaa3d313061b00264cad98f57b789874",
    "forge/testing/changed_sources.py": "ef373b3d5f86c527b80428327755bd1e3dd124322573fdc4e57ad5ddea3f4bdd",
    "forge/testing/code_marks.py": "8d119f05c15cc5c1ec312268f04e868c23714b65ae658b61c821388a6958a4a9",
    "forge/testing/line_mutants.py": "acdb72363c646e71a5b249d7772bdf710bbb7ee7ab1c5f10f19c2aefd77eb7cb",
    "forge/testing/linked_packages.py": "b6119530312208f26fff792f66dcce9bd5aad62be89067d57fa791cc187328f6",
    "forge/testing/mutants.py": "e76a8a69d008ba3c2e40d3549543f0fe80e992d51c56ae452d07dee7871ebe85",
    "forge/testing/mutation.py": "0f3bc7fa2455060dec466757573c3982277703d05648d6d091bee75d0d329317",
    "forge/testing/mutation_builtin.py": "243cbc42df9fc69d3291bb1bb9834672f7039e693dc0ac6dcb8b6b81bf6ebc24",
    "forge/testing/mutation_gaps.py": "7d79c255801906ae7561d0fb5e1c2a8bf58f30ea424209081232492308c64150",
    "forge/testing/mutation_gate.py": "b9fe8b11a917c2b4ac5dbd4faef6d86285efb667a594d0d48befa68496cd0ffe",
    "forge/testing/mutation_plan.py": "89af565c7ed8e4d8583a7d6beabf0ea979237f0e70b44465ae7aedd30afe8cfa",
    "forge/testing/mutation_reports.py": "99da31f59fc682db7befe2f524835eb330a371eb00eb9719b9a14a8caba6d85b",
    "forge/testing/mutation_score.py": "85f324d722bb95af5dc5e5fcc6c102cc46c17d0586d513902db405d8483bb2e8",
    "forge/testing/mutation_stryker.py": "6d1037d05f7b78b4602e7e8b2aaaf188f40f014c484961091b52d9514fe680dc",
    "forge/testing/mutation_workspace.py": "c7f1f42406287619b79437873053abe54327e25894beb9e816e0e84f82d22557",
    "forge/testing/project_copy.py": "51944ad04b6fb290aead4c4f991d6077a930ab158ee9adcfb3d5f84b63531a36",
    "forge/testing/proof_inputs.py": "ebbf7badaef0cd81bf7b99a3558585047fb7f906e4f2c0e70106de5f1c389ffa",
    "forge/testing/properties.py": "68eccbece1969899cdbaf28bddf60d4a97d3adda1912cade36edb58cd9190312",
    "forge/testing/python_in_copy.py": "caeb60bdf8abf1c47e41d90448af6c621d39564607809396728d02ebaa1aa00a",
    "forge/testing/risky_mutants.py": "697597fb9bacc495aa61fcc8b8902bac2f1ce5cea09b68ead2b81fe0712eb2ab",
    "forge/testing/sealed.py": "e89fed64098aac5a3da81f2a1d932f059af0a84cbc2dab0e3047997d577b2634",
    "forge/testing/testing_cli.py": "540ed5ad3e6bffe6728324b48c0b277088ec298a80922ae93b0b9ab87b6d6f3a",
    "forge/testing/wrong_versions.py": "859ae61625ab94c10b10c62a79d3d4a3542a0de31fe9919c7fe4efeec18a52b6",
    "forge/undo/__init__.py": "fe6ef0900ae8b8caa428de906ae850b0f64d3d11eb415fa9401914cdaf20deb6",
    "forge/undo/lost_files.py": "bea9bf412232266bb06947fe8eaf9548f258ccfc21351426ecb2dd0712c51583",
    "forge/undo/undo.py": "ccf837664fb77f42919b2a8b5c0668fda85158fdb58749508a5434529d3916e3",
    "forge/undo/undo_cli.py": "df69944cfbe633237f13bf18af67bd809197acf3c1932b6dfcf989b4e3d15c64",
    "forge/undo/undo_hooks.py": "b20e1533fc470d8855bc18b47fb09666fdbbf4cbffece5e4c618a1579f2c4d68",
    "forge/undo/undo_marks.py": "9d421418fa5a2930ce848606f65aeee3bf3f01d1a0e49316cd4625d61b5bc632",
    "forge/undo/undo_pick.py": "f6849bd4a11c041a937aee3606ff2f2bef061de2a01de2b5eca47bff0e840fd1",
    "forge/undo/undo_plan.py": "20fb9d4ecadac0a162721f885e9b717e96713a5b216507a9010e94f88f4161dd",
    "forge/undo/undo_restore.py": "98dd0a05dcc8d68ff8985a0c3331bee5166c6308b73bae002e3a732c1eb1b51e",
    "forge/undo/undo_save.py": "3a1a64c11de4de75b78099d8bd7fddbe33840c8c443ef2017bc8b9fc44716eef",
    "forge/undo/undo_scan.py": "8e7bdc924707fc0e6c669f8e486ece6d12e3e95f07a5203392e790df39c574c9",
    "forge/undo/undo_store.py": "c1acecdb67e06c7be9f38021a1c58eaf4f2bfd0479f3117cfc664c438cf7a7fd"
}
# END RUNTIME MANIFEST

_runtime = None


def selects_handoff(raw_args: list[str]) -> bool:
    """Whether argparse would run implement-evidence-handoff: top-level options take no values."""
    for index, arg in enumerate(raw_args):
        if arg == "--":
            return raw_args[index + 1:index + 2] == ["implement-evidence-handoff"]
        if not arg.startswith("-"):
            return arg == "implement-evidence-handoff"
    return False


def exact_handoff_cli_shape(raw_args: list[str]) -> bool:
    if len(raw_args) != 5 or raw_args[0] != "implement-evidence-handoff":
        return False
    pairs: dict[str, str] = {}
    for offset in (1, 3):
        option = raw_args[offset]
        value = raw_args[offset + 1]
        if option not in {"--implementation-root", "--section"} or option in pairs or not value:
            return False
        pairs[option] = value
    return set(pairs) == {"--implementation-root", "--section"} and pairs["--section"] in {"S26", "S28"}



def load_runtime():
    global _runtime
    if _runtime is None:
        package = bootstrap(RUNTIME_MANIFEST, Path(__file__).absolute(), __name__ + "_runtime")
        package.exact_handoff_cli_shape = exact_handoff_cli_shape
        package.selects_handoff = selects_handoff
        _runtime = package
    return _runtime


GUARD_INPUT_LIMIT = 32 * 1024 * 1024  # The guard reads at most this much of an event.


# Hooks besides the guard that answer without the other commands' parsers.
LIGHT_HOOKS = ("permission", "brief", "brief-reset", "undo", "undo-command", "check-start", "check")


def light_run(raw_args: list[str]) -> bool:
    return raw_args[:2] == ["hooks", "run"] and len(raw_args) > 2 and raw_args[2] in LIGHT_HOOKS


def guard_unavailable(deadline: float = 20.0) -> int:
    """The guard's answer while the runtime fails its integrity check: a deny for every PreToolUse call, so a
    changed install never lets calls through unchecked, and nothing for other events. It logs nothing. A host may leave
    its input open, and lets a call through when a hook takes too long, so what came within `deadline` seconds counts."""
    import threading

    # Past Python's own buffer, as `hook_calls.read_event` reads: Python ends with an error while a thread waits in that.
    raw, stream = bytearray(), getattr(sys.stdin.buffer, "raw", sys.stdin.buffer)

    def read() -> None:
        while len(raw) <= GUARD_INPUT_LIMIT and (part := stream.read(65536)):
            raw.extend(part)

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    reader.join(deadline)
    try:
        event = json.loads(bytes(raw))
    except ValueError:  # Unreadable input is denied, as the guard denies it.
        event = None
    fields = event if isinstance(event, dict) else {}
    name, tool = fields.get("hook_event_name"), fields.get("tool_name")
    if isinstance(name, str) and name != "PreToolUse":
        return 0
    reason = (f"nicodeen guardrails denied this {tool if isinstance(tool, str) else 'tool'} call:\n- guard-error: "
              "the guard could not load, because nicodeen's runtime files fail their integrity check. To allow: the "
              "user reinstalls nicodeen, or in a nicodeen checkout runs python3 tools/update_runtime_manifest.py.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    return 0


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    handoff = selects_handoff(raw_args)
    if handoff and not exact_handoff_cli_shape(raw_args):
        return 2
    try:
        package = load_runtime()
    except ImportError as exc:
        if handoff:
            payload = {
                "schema": "zagrosi-privileged-evidence-handoff-error-v1",
                "purpose": "zagrosi_privileged_evidence_handoff_error",
                "section": raw_args[raw_args.index("--section") + 1],
                "status": "failed", "closed_error_code": "HANDOFF_AUTHORITY_INVALID",
            }
            code = 5
        elif raw_args[:3] == ["hooks", "run", "guard"]:
            return guard_unavailable()
        elif light_run(raw_args):  # No answer: hosts report exit 1 and go on.
            print(f"nicodeen {raw_args[2]} hook: nicodeen's runtime files fail their integrity check ({exc}); "
                  "reinstall nicodeen, or in a nicodeen checkout run python3 tools/update_runtime_manifest.py.",
                  file=sys.stderr)
            return 1
        else:
            payload = {"success": False, "error_code": "implement-source-drift",
                       "message": "nicodeen runtime sources failed integrity verification. Restore the complete plugin bundle."}
            code = 1
        print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
        return code
    if raw_args[:3] == ["hooks", "run", "guard"]:  # Hosts run it before each matched tool call; keep it light.
        return importlib.import_module(package.MODULE_NAMES["forge/hooks/hook_run.py"]).run_guard(raw_args[3:])
    if light_run(raw_args):  # Hosts run these on every matched call or prompt too.
        return importlib.import_module(package.MODULE_NAMES["forge/hooks/hook_run.py"]).run_light(raw_args[2:])
    cli = importlib.import_module(package.MODULE_NAMES["forge/cli.py"])
    return cli.main(raw_args)


# What a hook's launcher does when the hook crashes, for the Python that takes over: read the event, say why, and exit 2
# from the guard, which blocks the call.
RELAY = ("import os,runpy,sys;sys.argv=sys.argv[1:];sys.excepthook=lambda kind,error,trace:(print('nicodeen',sys.argv[3],"
         "'hook failed:',kind.__name__+':',error,file=sys.stderr,flush=True),sys.stdin and sys.stdin.buffer.read(),"
         "os._exit(1+(sys.argv[3]=='guard')));runpy.run_path(sys.argv[0],run_name='__main__')")


def newer_python() -> str | None:
    """The newest Python from 3.11 on. Programs started from macOS's Dock see a short PATH, so installers' folders count too."""
    places = [place for place in os.environ.get("PATH", "").split(os.pathsep) if os.path.isabs(place)]
    places += ["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin")]
    found = (shutil.which(f"python3.{minor}", path=os.pathsep.join(places)) for minor in range(20, 10, -1))
    return next(filter(None, found), None)


def leave_old_python(raw_args: list[str]) -> int | None:
    """Go on in a newer Python when this one is too old, as macOS's own python3 is, or say what to install."""
    if sys.version_info >= (3, 11):
        return None
    script, hook = os.path.abspath(__file__), raw_args[:2] == ["hooks", "run"]
    if os.name != "nt" and (python := newer_python()):
        os.execv(python, [python, *(["-I", "-c", RELAY] if hook else []), script, *raw_args])
    message = (f"nicodeen needs Python 3.11 or newer, and {sys.executable or 'this one'} is {sys.version.split()[0]}. "
               + ("Run it with `py -3`, or install a newer one from python.org." if os.name == "nt" else
                  "Install a newer one, such as with `brew install python` or `uv python install`, then try again."))
    if hook:  # The launcher prints it, and the guard blocks.
        raise RuntimeError(message)
    print(json.dumps({"success": False, "error_code": "python-too-old", "message": message}))
    return 1


class HostStop(BaseException):
    """SIGTERM from the host or SIGHUP from a closing terminal; unlike SystemExit, in-process gates cannot record it as a result."""


def run_program() -> int:
    """Run main() as a program, unwinding on SIGTERM and SIGHUP so execute() stops its own child group and no copy stays behind."""
    stops = [signal.SIGTERM]
    if hasattr(signal, "SIGHUP") and signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:  # Windows has none, and nohup ignores it.
        stops.append(signal.SIGHUP)

    def stop(signum: int, _frame: object) -> None:
        for number in stops:  # A closing terminal says it more than once, which must not cut the clearing up short.
            signal.signal(number, signal.SIG_IGN)
        raise HostStop(128 + signum)

    if (code := leave_old_python(sys.argv[1:])) is not None:
        return code
    if os.name == "nt" and "PYTHONIOENCODING" not in os.environ:
        for stream in filter(None, (sys.stdout, sys.stderr)):  # Agents read a pipe as UTF-8. Windows gives it the region's code page.
            if not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors=stream.errors)
    for number in stops:
        signal.signal(number, stop)
    try:
        return main()
    except HostStop as stopped:
        return stopped.args[0]
    except KeyboardInterrupt:
        if sys.argv[1:3] == ["hooks", "run"]:  # Its launcher tells the host, and the guard blocks.
            raise
        print("Stopped.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(run_program())
