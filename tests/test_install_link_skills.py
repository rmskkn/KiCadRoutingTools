#!/usr/bin/env python3
"""install_plugin.py --symlink-skills: copy the plugin, link each skill.

  A. After copy_plugin(), link_skills() turns each installed skill into a
     symlink to DIR/<name>; the rest of the plugin stays a copy.
  B. A skill with no SKILL.md under DIR keeps its copy.
  C. main() with --symlink-skills and no DIR links to the checkout's own
     .claude/skills.

Run with:  python3 tests/test_install_link_skills.py
"""
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(TESTS_DIR)
sys.path.insert(0, ROOT_DIR)

import install_plugin  # noqa: E402

RUN_ALL_FAST_OK = True

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
    return cond


def _touch(path: Path, data: bytes = b'x'):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _fake_src(root: Path):
    src = root / 'src' / 'KiCadRoutingTools'
    _touch(src / '__init__.py')
    _touch(src / '.claude' / 'skills' / 'plan-pcb-routing' / 'SKILL.md')
    _touch(src / '.claude' / 'skills' / 'review-routed-board' / 'SKILL.md')
    return src


def test_skills_linked_rest_copied():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        src = _fake_src(root)
        link_dir = root / 'agents'
        _touch(link_dir / 'plan-pcb-routing' / 'SKILL.md', b'agents copy')
        dest = root / 'plugins' / 'KiCadRoutingTools'
        install_plugin.copy_plugin(src, dest)
        install_plugin.link_skills(src, dest, link_dir)
        linked = dest / '.claude' / 'skills' / 'plan-pcb-routing'
        check(linked.is_symlink() and linked.resolve() == (link_dir / 'plan-pcb-routing').resolve(),
              "plan-pcb-routing is not a symlink to DIR/plan-pcb-routing")
        check((linked / 'SKILL.md').read_bytes() == b'agents copy',
              "the linked skill does not read DIR's SKILL.md")
        kept = dest / '.claude' / 'skills' / 'review-routed-board'
        check(kept.is_dir() and not kept.is_symlink() and (kept / 'SKILL.md').is_file(),
              "a skill missing from DIR lost its copy")
        check(not dest.is_symlink() and (dest / '__init__.py').is_file()
              and not (dest / '__init__.py').is_symlink(),
              "the rest of the plugin is not a plain copy")


def test_main_default_dir_is_checkout():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        src = _fake_src(root)
        plugins = root / 'plugins'
        with mock.patch.object(install_plugin, 'get_source_dir', return_value=src), \
                mock.patch.object(install_plugin, 'get_kicad_plugin_dirs',
                                  return_value=[('10.0', plugins)]), \
                mock.patch.object(install_plugin, 'check_rust_router', return_value=True), \
                mock.patch.object(sys, 'argv', ['install_plugin.py', '--no-deps',
                                                '--keep-pcm', '--symlink-skills']):
            code = install_plugin.main()
        check(code == 0, f"main() returned {code}")
        for name in ('plan-pcb-routing', 'review-routed-board'):
            p = plugins / 'KiCadRoutingTools' / '.claude' / 'skills' / name
            check(p.is_symlink() and p.resolve() == (src / '.claude' / 'skills' / name).resolve(),
                  f"{name} is not linked to the checkout's .claude/skills")


def run():
    test_skills_linked_rest_copied()
    test_main_default_dir_is_checkout()
    if FAILS:
        for f in FAILS:
            print(f"  FAIL  {f}")
        print(f"\n{len(FAILS)} check(s) FAILED")
        return False
    print("PASS  install_plugin --symlink-skills links each skill, copies the rest")
    return True


if __name__ == '__main__':
    sys.exit(0 if run() else 1)
