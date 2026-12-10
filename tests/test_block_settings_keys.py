"""A block's own settings reject unknown keys (H3 of review #1): a typo such
as `source_hahs` used to drop the setting silently (here: download
verification)."""
import pytest

from appsvc_blocks.fetch import fetch_source
from appsvc_blocks.user_ssh import user_and_ssh
from appsvc_blocks.venv import python_venv
from appsvc_lib.core import block_settings
from appsvc_lib.plan import Plan
from appsvc_lib.web import web_plan

from test_build import PLAIN, _build

SVC = {"source": "https://x.example/a.tar.gz", "source_hash": "sha256=" + "0" * 64, "tar": {},
       "executable": False}


def _fetch(svc):
    return lambda: fetch_source(Plan(), ["appsvc", "i"], {"type": "t", "install_dir": "/opt/i",
                                                          "user": {"name": "root"}, "svc": svc})


@pytest.mark.parametrize("run, where, bad", [
    (_fetch(dict(SVC, source_hahs="sha256=0")), "instance i: svc", "source_hahs"),
    (_fetch(dict(SVC, tar={"unpak": "x"})), "instance i: svc.tar", "unpak"),
    (_fetch(dict(SVC, move={"src": "/opt/i/a", "dest": "/opt/i/b"})), "instance i: svc.move", "dest"),
    (lambda: python_venv(Plan(), ["appsvc", "i"], {"venv": {"manag": True}}), "instance i: venv", "manag"),
    (lambda: web_plan({"nginx": {"vhost": {}}}, "i", {"nginx"}), "instance i: nginx", "vhost"),
    (lambda: web_plan({"php_fpm": {"pool": {}}}, "i", {"php_fpm"}), "instance i: php_fpm", "pool"),
    (lambda: user_and_ssh(Plan(), ["appsvc", "i"], {"user": {"name": "app", "manage": True},
                                                    "ssh": {"key": {}}}), "instance i: ssh", "key"),
    (lambda: user_and_ssh(Plan(), ["appsvc", "i"], {"user": {"name": "app", "manage": True},
                                                    "ssh": {"known_hosts": {"host": []}}}),
     "instance i: ssh.known_hosts", "host"),
])
def test_unknown_block_keys_fail_naming_the_block(run, where, bad):
    with pytest.raises(ValueError, match=r"^{}: unknown key\(s\) {} - allowed: ".format(where, bad)):
        run()


def test_the_review_example_fails_the_whole_render():
    with pytest.raises(ValueError, match="svc: unknown key.s. source_hahs"):
        _build({"instances": {"x": dict(PLAIN, install_dir="/opt/x", svc={
            "source": "https://x.example/tool", "source_hahs": "sha256=" + "0" * 64})}})


def test_block_settings_shapes():
    assert block_settings(None, "w", ("a",)) == {}
    assert block_settings({"a": 1}, "w", ("a",)) == {"a": 1}
    with pytest.raises(ValueError, match="^w: must be a mapping, got 'x'"):
        block_settings("x", "w", ("a",))
