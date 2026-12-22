#!/usr/bin/env python3
"""Automated tests for bounty-stack (stdlib only, no network).

Builds a small fake skills library in a temp dir and exercises the real CLI
against it via subprocess. Run:  python3 tests/test_bounty_stack.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "bounty_stack.py"
if not TOOL.exists():
    TOOL = Path(__file__).resolve().parent.parent.parent / "tools" / "bounty_stack.py"


def write_skill(root: Path, rel: str, name: str, desc: str = "") -> None:
    d = root / rel
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc or name}\n---\n\n# {name}\n",
        encoding="utf-8")


def write_playbook(root: Path, rel: str, name: str, desc: str = "") -> None:
    d = root / rel
    d.mkdir(parents=True, exist_ok=True)
    (d / "PLAYBOOK.md").write_text(
        f"---\nname: {name}\ndescription: {desc or name}\n---\n\n# {name}\n",
        encoding="utf-8")


def make_fake_lib(root: Path) -> Path:
    lib = root / "skills"
    write_skill(lib, "pack-a/hunt-idor", "hunt-idor", "IDOR hunting")
    write_skill(lib, "pack-b/hunt-idor", "hunt-idor", "IDOR hunting (other pack)")
    write_skill(lib, "bug-bounty", "bug-bounty", "master workflow")
    write_skill(lib, "scope-analysis", "scope-analysis", "scope table")
    write_skill(lib, "report-writing", "report-writing", "impact-first report")
    write_skill(lib, "hunt-ssrf", "hunt-ssrf", "SSRF hunting")
    write_skill(lib, "hunt-graphql", "hunt-graphql", "GraphQL hunting")
    write_playbook(lib, "pack-a/hunt-xss-pb", "hunt-xss", "XSS playbook")
    return lib


class BountyStackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.lib = make_fake_lib(self.root)
        # Isolate the registry cache per test run.
        self.env = dict(os.environ)
        self.env["HOME"] = str(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args, env_extra=None):
        env = dict(self.env)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(TOOL), *args],
            capture_output=True, text=True, env=env, timeout=60)

    def test_version(self):
        r = self.cli("--version")
        self.assertEqual(r.returncode, 0)
        self.assertIn("bounty-stack", r.stdout)

    def test_doctor_fake_lib(self):
        r = self.cli("doctor", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("7 skills, 1 playbooks", r.stdout)
        self.assertIn("duplicate names: 1", r.stdout)  # hunt-idor x2
        self.assertIn(f"library: {self.lib}", r.stdout)
        self.assertIn("template refs missing:", r.stdout)

    def test_doctor_empty_lib(self):
        # The friend's scenario: tool installed, library empty -> all 125 missing.
        empty = self.root / "empty-skills"
        empty.mkdir()
        r = self.cli("doctor", "--skills-dir", str(empty))
        self.assertEqual(r.returncode, 0)
        self.assertIn("0 skills, 0 playbooks", r.stdout)
        self.assertIn("template refs missing: 223", r.stdout)

    def test_plan_all_types_render(self):
        for t in ("web", "api", "web3", "llm", "mobile", "cloud"):
            r = self.cli("plan", "--type", t, "--target", "acme.com",
                         "--skills-dir", str(self.lib))
            self.assertEqual(r.returncode, 0, f"plan {t} failed: {r.stderr}")
            self.assertIn("Bounty stack", r.stdout)
            self.assertIn("## Coverage", r.stdout)  # fake lib is incomplete

    def test_plan_aliases(self):
        for alias in ("sdk", "mcp", "ai", "contract", "smart-contract"):
            r = self.cli("plan", "--type", alias, "--target", "acme.com",
                         "--skills-dir", str(self.lib))
            self.assertEqual(r.returncode, 0, f"alias {alias} failed")

    def test_plan_json_coverage(self):
        r = self.cli("plan", "--type", "web", "--target", "acme.com",
                     "--json", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertEqual(d["type"], "web")
        cov = d["coverage"]
        self.assertEqual(cov["total"], 82)  # web slots
        self.assertGreater(cov["resolved"], 0)
        self.assertLess(cov["resolved"], cov["total"])
        self.assertNotIn("web:hunt-idor", cov["missing"])  # hunt-idor IS installed

    def test_plan_signals(self):
        # graphql maps to hunt-graphql: in the fake lib, but NOT a web
        # template slot, so it is appended with a "signal:" annotation.
        # idor/ssrf are already web template slots, so they are not re-added.
        r = self.cli("plan", "--type", "web", "--target", "acme.com",
                     "--signals", "graphql,bogus-signal",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("signal: graphql", r.stdout)
        self.assertIn("(unknown signal: bogus-signal)", r.stdout)

    def test_plan_signal_not_installed_note(self):
        # jwt maps to hunt-jwt-crypto, which the fake lib lacks.
        r = self.cli("plan", "--type", "web", "--target", "acme.com",
                     "--signals", "jwt", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("hunt-jwt-crypto not installed", r.stdout)

    def test_search(self):
        r = self.cli("search", "idor", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("hunt-idor", r.stdout)
        r = self.cli("search", "zzz-no-such-skill", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)
        self.assertIn("no match", r.stdout)

    def test_playbook_and_qualified_name(self):
        r = self.cli("playbook", "hunt-idor", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("hunt-idor", r.stdout)
        # pack:name pins the pack-b copy.
        r = self.cli("playbook", "pack-b:hunt-idor", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("pack-b", r.stdout)
        r = self.cli("playbook", "no-such-skill", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)
        self.assertIn("not found", r.stdout)

    def test_init_creates_engagement(self):
        out = self.root / "eng"
        r = self.cli("init", "acme", "--type", "web", "--target", "acme.com",
                     "--dir", str(out), "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertTrue((out / "STACK.md").exists())
        self.assertTrue((out / "scope.md").exists())
        self.assertTrue((out / "notes.md").exists())
        for sub in ("findings", "evidence", "notes", "pocs", "reports"):
            self.assertTrue((out / sub).is_dir())
        # Re-running init must not wipe existing scope.md / findings README.
        (out / "scope.md").write_text("MY SCOPE", encoding="utf-8")
        r = self.cli("init", "acme", "--type", "web", "--target", "acme.com",
                     "--dir", str(out), "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertEqual((out / "scope.md").read_text(encoding="utf-8"), "MY SCOPE")

    def test_cache_invalidates_when_library_changes(self):
        r1 = self.cli("search", "hunt-sqli", "--skills-dir", str(self.lib))
        self.assertEqual(r1.returncode, 1)  # not in the fake lib yet
        write_skill(self.lib, "hunt-sqli", "hunt-sqli", "SQLi hunting")
        r2 = self.cli("search", "hunt-sqli", "--skills-dir", str(self.lib))
        self.assertEqual(r2.returncode, 0)
        self.assertIn("hunt-sqli", r2.stdout)

    def test_skills_dir_env_var(self):
        r = self.cli("doctor", env_extra={"BOUNTY_STACK_SKILLS_DIR": str(self.lib)})
        self.assertEqual(r.returncode, 0)
        self.assertIn("7 skills, 1 playbooks", r.stdout)

    def test_skills_dir_before_subcommand(self):
        r = self.cli("--skills-dir", str(self.lib), "doctor")
        self.assertEqual(r.returncode, 0)
        self.assertIn("7 skills, 1 playbooks", r.stdout)

    def test_doctor_json(self):
        r = self.cli("doctor", "--json", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertEqual(d["skills"], 7)
        self.assertEqual(d["playbooks"], 1)
        self.assertIn("hunt-idor", d["duplicates"])
        self.assertFalse(d["duplicates"]["hunt-idor"]["identical_content"])
        self.assertIn("picked", d["duplicates"]["hunt-idor"])
        copies = d["duplicates"]["hunt-idor"]["copies"]
        self.assertTrue(all(isinstance(c, dict) and "desc" in c for c in copies))
        missing = d["template_refs_missing"]
        self.assertTrue(0 < len(missing) < 223)
        self.assertNotIn("web:bug-bounty", missing)  # installed in fake lib
        self.assertIn("web:jsmax", missing)  # not installed in fake lib

    def test_doctor_differing_shows_desc(self):
        r = self.cli("doctor", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("IDOR hunting (other pack)", r.stdout)

    def test_plan_json_has_version(self):
        r = self.cli("plan", "--type", "web", "--target", "acme.com",
                     "--json", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        import importlib.util
        spec = importlib.util.spec_from_file_location("bs", str(TOOL))
        bs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bs)
        self.assertIn("version", d)
        self.assertEqual(d["version"], bs.VERSION)

    def test_usage_known_skill(self):
        r = self.cli("usage", "hunt-idor", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("web: 3. Hunt", r.stdout)
        self.assertIn("installed:", r.stdout)

    def test_usage_unknown_skill(self):
        r = self.cli("usage", "no-such-skill", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)
        self.assertIn("no match", r.stdout)

    def test_usage_json(self):
        r = self.cli("usage", "hunt-idor", "--json", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertTrue(d["installed"])
        self.assertIn("web: 3. Hunt", d["referenced_by"])

    def test_doctor_marks_used_copy(self):
        r = self.cli("doctor", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("(used)", r.stdout)

    def test_plan_footer_has_version(self):
        r = self.cli("plan", "--type", "web", "--target", "acme.com",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("Generated by bounty-stack", r.stdout)

    def test_prune_dry_run_lists_identical_dirs(self):
        # pack-a and pack-b hunt-idor differ, so they are NOT prunable.
        # Add a truly identical pair: same SKILL.md, same dir contents.
        write_skill(self.lib, "pack-c/same-skill", "same-skill", "same")
        write_skill(self.lib, "pack-d/same-skill", "same-skill", "same")
        r = self.cli("prune", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("prunable identical duplicates: 1", r.stdout)
        self.assertIn("Dry run only", r.stdout)
        # Dry run must not delete anything.
        self.assertTrue((self.lib / "pack-c/same-skill/SKILL.md").exists())
        self.assertTrue((self.lib / "pack-d/same-skill/SKILL.md").exists())

    def test_prune_json(self):
        write_skill(self.lib, "pack-c/same-skill", "same-skill", "same")
        write_skill(self.lib, "pack-d/same-skill", "same-skill", "same")
        r = self.cli("prune", "--json", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertEqual(len(d["candidates"]), 1)
        self.assertFalse(d["confirm"])

    def test_prune_json_confirm_actually_removes(self):
        # Regression: --json used to return before the deletion step, so
        # prune --json --confirm silently removed nothing.
        write_skill(self.lib, "pack-c/same-skill", "same-skill", "same")
        write_skill(self.lib, "pack-d/same-skill", "same-skill", "same")
        r = self.cli("prune", "--json", "--confirm",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertTrue(d["confirm"])
        self.assertEqual(d["removed"], 1)
        remaining = [p for p in self.lib.rglob("SKILL.md")
                     if "same-skill" in str(p)]
        self.assertEqual(len(remaining), 1)

    def test_prune_confirm_removes_one_copy(self):
        write_skill(self.lib, "pack-c/same-skill", "same-skill", "same")
        write_skill(self.lib, "pack-d/same-skill", "same-skill", "same")
        r = self.cli("prune", "--confirm", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("Removed 1 duplicate dirs.", r.stdout)
        remaining = [p for p in self.lib.rglob("SKILL.md")
                     if "same-skill" in str(p)]
        self.assertEqual(len(remaining), 1)

    def test_prune_skips_differing_dirs(self):
        # Same SKILL.md content, but one dir has an extra file.
        write_skill(self.lib, "pack-c/same-skill", "same-skill", "same")
        write_skill(self.lib, "pack-d/same-skill", "same-skill", "same")
        (self.lib / "pack-d/same-skill/extra.txt").write_text("x", encoding="utf-8")
        r = self.cli("prune", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("prunable identical duplicates: 0", r.stdout)
        self.assertIn("skipped", r.stdout)

    def test_prune_subset_opt_in(self):
        # Kept copy (shorter path) is a superset: same SKILL.md plus a
        # LICENSE. Default prune skips it; --subset prunes the subset copy.
        write_skill(self.lib, "pack-c/same-skill", "same-skill", "same")
        (self.lib / "pack-c/same-skill/LICENSE").write_text(
            "Apache-2.0", encoding="utf-8")
        write_skill(self.lib, "pack-longer/same-skill", "same-skill", "same")
        r = self.cli("prune", "--skills-dir", str(self.lib))
        self.assertIn("prunable identical duplicates: 0", r.stdout)
        r = self.cli("prune", "--subset", "--confirm",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("Removed 1 duplicate dirs.", r.stdout)
        self.assertTrue((self.lib / "pack-c/same-skill/LICENSE").exists())
        self.assertFalse((self.lib / "pack-longer/same-skill").exists())

    def test_doctor_identical_duplicates(self):
        # Two copies with byte-identical content are flagged identical.
        write_skill(self.lib, "pack-c/same-skill", "same-skill", "same")
        write_skill(self.lib, "pack-d/same-skill", "same-skill", "same")
        r = self.cli("doctor", "--json", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertTrue(d["duplicates"]["same-skill"]["identical_content"])
        self.assertEqual(d["duplicates"]["same-skill"]["differs_in"], [])

    def test_doctor_differs_in_lists_files(self):
        # hunt-idor exists in pack-a and pack-b with different content.
        r = self.cli("doctor", "--json", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertFalse(d["duplicates"]["hunt-idor"]["identical_content"])
        self.assertIn("SKILL.md", d["duplicates"]["hunt-idor"]["differs_in"])

    def test_bundle_builds_from_fake_lib(self):
        out = self.root / "bundle"
        r = self.cli("bundle", "--dir", str(out), "--skills-dir", str(self.lib))
        # Fake lib installs 7 of the 89 template names, so it reports missed.
        self.assertEqual(r.returncode, 1)
        self.assertIn("copied: 7 skills, missed: 164", r.stdout)
        # bug-bounty lives at the lib root; hunt-idor resolves to pack-a.
        self.assertTrue((out / "pack-a/hunt-idor/SKILL.md").exists())
        self.assertTrue((out / "bug-bounty/SKILL.md").exists())

    def test_bundle_refuses_existing_without_force(self):
        out = self.root / "bundle2"
        r = self.cli("bundle", "--dir", str(out), "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)
        r = self.cli("bundle", "--dir", str(out), "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)
        self.assertIn("already exists", r.stdout)
        r = self.cli("bundle", "--dir", str(out), "--force",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)  # still misses 82, but rebuilds
        self.assertIn("copied: 7 skills", r.stdout)

    def test_bundle_tarball(self):
        out = self.root / "bundle3"
        r = self.cli("bundle", "--dir", str(out), "--tarball",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)  # misses 82, but tarball is made
        tarball = self.root / "bounty-stack-library.tar.gz"
        self.assertTrue(tarball.exists())
        self.assertGreater(tarball.stat().st_size, 0)

    def test_search_type_and_pack_filters(self):
        r = self.cli("search", "hunt", "--type", "playbook",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("hunt-xss", r.stdout)
        self.assertNotIn("hunt-idor", r.stdout)
        r = self.cli("search", "hunt", "--pack", "pack-b",
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("pack-b", r.stdout)
        self.assertNotIn("pack-a", r.stdout)

    def test_refresh_uses_meta_file(self):
        out = self.root / "eng2"
        r = self.cli("init", "acme", "--type", "web", "--target", "acme.com",
                     "--dir", str(out), "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertTrue((out / ".bounty-stack.json").exists())
        # Corrupt STACK.md, then refresh without --type (reads the meta file).
        (out / "STACK.md").write_text("STALE", encoding="utf-8")
        r = self.cli("refresh", "--dir", str(out), "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertIn("refreshed:", r.stdout)
        self.assertNotEqual((out / "STACK.md").read_text(encoding="utf-8"), "STALE")

    def test_refresh_explicit_type(self):
        out = self.root / "eng3"
        out.mkdir()
        r = self.cli("refresh", "--dir", str(out), "--type", "api",
                     "--target", "acme.com", "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 0)
        self.assertTrue((out / "STACK.md").exists())
        self.assertTrue((out / ".bounty-stack.json").exists())

    def test_refresh_missing_dir(self):
        r = self.cli("refresh", "--dir", str(self.root / "no-such-dir"),
                     "--skills-dir", str(self.lib))
        self.assertEqual(r.returncode, 1)
        self.assertIn("not found", r.stdout)


class VersionConsistencyTest(unittest.TestCase):
    """SKILL.md and README.md versions must match the code VERSION."""

    def test_skill_md_version_matches_code(self):
        import re
        skill_md = (HERE.parent / "SKILL.md").read_text(encoding="utf-8")
        m = re.search(r"^version:\s*(\S+)\s*$", skill_md, re.M)
        self.assertIsNotNone(m, "SKILL.md has no version: line")
        import importlib.util
        spec = importlib.util.spec_from_file_location("bs", str(TOOL))
        bs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bs)
        self.assertEqual(m.group(1), bs.VERSION,
                         "SKILL.md version != code VERSION")

    def test_readme_version_matches_code(self):
        import re
        readme = (HERE.parent / "README.md").read_text(encoding="utf-8")
        m = re.search(r"^Version:\s*\*\*(\S+)\*\*\s*$", readme, re.M)
        self.assertIsNotNone(m, "README.md has no Version: line")
        import importlib.util
        spec = importlib.util.spec_from_file_location("bs", str(TOOL))
        bs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bs)
        self.assertEqual(m.group(1), bs.VERSION,
                         "README.md version != code VERSION")


class TemplateConsistencyTest(unittest.TestCase):
    """Internal consistency of TYPES / SIGNALS — no library needed."""

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "bs", str(TOOL))
        self.bs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.bs)

    def test_every_type_has_phases_and_slots(self):
        self.assertTrue(self.bs.TYPES)
        for t, spec_ in self.bs.TYPES.items():
            self.assertTrue(spec_["phases"], f"{t} has no phases")
            self.assertTrue(spec_["label"], f"{t} has no label")
            for title, slots in spec_["phases"]:
                self.assertTrue(title, f"{t} has an untitled phase")
                self.assertTrue(slots, f"{t}/{title} has no slots")
                for name, why in slots:
                    self.assertTrue(isinstance(name, str) and name,
                                    f"{t}/{title} has an empty skill name")
                    self.assertTrue(isinstance(why, str) and why,
                                    f"{t}/{title}/{name} has no reason")

    def test_no_duplicate_slot_in_one_phase(self):
        for t, spec_ in self.bs.TYPES.items():
            for title, slots in spec_["phases"]:
                names = [n for n, _ in slots]
                self.assertEqual(len(names), len(set(names)),
                                 f"{t}/{title} repeats a skill: {names}")

    def test_aliases_point_to_real_types(self):
        for alias, target in self.bs.TYPE_ALIASES.items():
            self.assertIn(target, self.bs.TYPES,
                          f"alias {alias} -> unknown type {target}")
            self.assertNotIn(alias, self.bs.TYPES,
                             f"alias {alias} shadows a real type")

    def test_signals_map_to_nonempty_names(self):
        self.assertTrue(self.bs.SIGNALS)
        for sig, target in self.bs.SIGNALS.items():
            self.assertTrue(isinstance(sig, str) and sig)
            self.assertTrue(isinstance(target, str) and target,
                            f"signal {sig} has no target")

    def test_every_type_has_validate_gates(self):
        # bb-triage-gate, bb-duplicate-check and fp-check must appear in
        # every target type's plan, no exceptions (perfection pass 2026-12-23:
        # fp-check was missing from api/mobile/llm/cloud).
        gates = {"bb-triage-gate", "bb-duplicate-check", "fp-check"}
        for t, spec_ in self.bs.TYPES.items():
            names = {n for _, slots in spec_["phases"] for n, _ in slots}
            self.assertTrue(gates <= names,
                            f"{t} missing validate gates: {gates - names}")

    def test_agentic_pack_skills_are_wired(self):
        # Every skill in the bug-bounty-agentic pack (the 47 technique
        # skills added 2026-12-23 plus the older core) must be reachable
        # via a template slot or a signal, never orphaned.
        pack = HERE.parent / "library" / "bug-bounty-agentic"
        if not pack.is_dir():
            self.skipTest("no library/bug-bounty-agentic in this checkout")
        templ = {n for spec_ in self.bs.TYPES.values()
                 for _, slots in spec_["phases"] for n, _ in slots}
        wired = templ | set(self.bs.SIGNALS.values())
        orphans = sorted(d.name for d in pack.iterdir()
                         if d.is_dir() and d.name not in wired)
        self.assertEqual(orphans, [], f"unwired agentic skills: {orphans}")

    def test_signal_targets_resolve_in_library(self):
        # Every signal target must exist in the shipped library, so a
        # plan --signals never renders "(skill missing)" for a mapped signal.
        lib = HERE.parent / "library"
        if not lib.is_dir():
            self.skipTest("no library/ in this checkout")
        names = {p.parent.name for p in lib.rglob("SKILL.md")}
        missing = sorted({t for t in self.bs.SIGNALS.values()
                          if t not in names})
        self.assertEqual(missing, [], f"signal targets missing: {missing}")

    def test_signal_targets_are_valid_skill_names(self):
        # Signal targets are appended to the Hunt phase as extras (they are
        # NOT required to be template slots — that is the point of --signals).
        # They must at least be well-formed skill names, so a typo is caught.
        import re
        for sig, target in self.bs.SIGNALS.items():
            self.assertRegex(target, r"^[a-z0-9][a-z0-9-]*$",
                             f"signal {sig} maps to malformed name {target!r}")


class BundleTest(unittest.TestCase):
    """The shipped core library bundle must resolve every template ref."""

    def test_bundle_resolves_all_refs(self):
        bundle = HERE.parent / "library"
        if not bundle.is_dir():
            self.skipTest("no library/ bundle in this checkout")
        env = dict(os.environ)
        env["HOME"] = tempfile.mkdtemp()
        r = subprocess.run(
            [sys.executable, str(TOOL), "doctor",
             "--skills-dir", str(bundle)],
            capture_output=True, text=True, env=env, timeout=120)
        self.assertEqual(r.returncode, 0)
        self.assertIn("template refs missing: 0", r.stdout)
        self.assertIn("1300 skills", r.stdout)


class RealLibraryHealthTest(unittest.TestCase):
    """The real local library (when present and complete) must be healthy.

    Skips on machines without the full library — this is an environment
    health check, not tool logic. It closes the 'tests only use a fake
    library' gap for the machine that actually runs the hunts.
    """

    def test_real_library_resolves_all_refs(self):
        lib = Path.home() / ".hermes" / "skills"
        if not lib.is_dir():
            self.skipTest("no real library at ~/.hermes/skills")
        env = dict(os.environ)
        env["HOME"] = str(Path.home())
        r = subprocess.run(
            [sys.executable, str(TOOL), "doctor", "--json"],
            capture_output=True, text=True, env=env, timeout=180)
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertEqual(d["template_refs_missing"], [],
                         "real library has missing template refs")


if __name__ == "__main__":
    unittest.main(verbosity=2)
