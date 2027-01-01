"""#1687: Ein blosses Erwaehnen einer Geheimnisdatei ist kein Zugriff.

Beide Hooks laufen als Unterprozess mit echtem Payload (wie in einer Sitzung).
MENTIONS: wurden gesperrt, obwohl keine Geheimnisdatei gelesen wird.
ACCESSES: echte Zugriffe, die gesperrt bleiben muessen.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"


def _run(hook: str, tmp_path: Path, command: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(tmp_path)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = ""
    env.pop("OPENSPEC_ENV", None)
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / hook)],
        input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}),
        capture_output=True, text=True, env=env, cwd=str(tmp_path),
    )


MENTIONS = {
    "herdr_task": 'herdr-app do space.new --name "#1 x" --task "Lies nie die .env, nutze cat nur fuer Notizen" --focus false | head -3',
    "herdr_task_backticks": "herdr-app do space.new --task 'Die Datei `.env` bleibt zu' | head -3",
    "hc_send": 'hc send mbp/t1 "Die Datei .env wird nicht gelesen" && hc read t1 | tail -3',
    "hc_run_claude": 'hc run --bg --label herdr.space=sp1 --cwd /tmp/x -- claude "Die .env nicht lesen"; hc ls | head -3',
    "melden": 'python3 core/hooks/workflow.py melden mbp/t1 "Fehlalarm bei .env behoben" | tail -2',
    "melden_heredoc": "python3 core/hooks/workflow.py melden mbp/t1 \"$(cat <<'EOF'\nDie \"Datei\" .env und credentials.json\nEOF\n)\" | tail -2",
    "echo_text": 'echo "keine .env angefasst"; cat notiz.md',
    "printf_to_note": "printf 'Text ueber .env und credentials.json\\n' > notiz.md; head -2 notiz.md",
    "grep_pattern": r'grep -n "\.env" core/hooks/bash_gate.py; cat notiz.md',
    "grep_pattern_dash_e": r'grep -rn -e "credentials\.json" core | head',
    "rg_pattern": r"rg -n '\.env' core | head",
    "git_grep_pattern": r"cd x && git grep -n '\.env' | head",
    "python_heredoc_attribute": (
        "python3 - <<'EOF'\nfrom pathlib import Path\np = Path('tests/x.py'); t = p.read_text()\n"
        "neu = '''r = subprocess.run([sys.executable], text=True, env=self.env)'''\n"
        "p.write_text(t.replace('a', neu))\nEOF\ngrep -E '^OK' lauf.log | head"),
    "python_heredoc_name_only": (
        "python3 - <<'EOF'\nfrom pathlib import Path\nt = Path('doku.md').read_text()\n"
        "print(t.count('.env'), '.env' in t)\nEOF\ncat notiz.md"),
    "python_heredoc_edits_named_file": (
        "python3 - <<'EOF'\nfrom pathlib import Path\np = Path('doku.md')\nt = p.read_text()\n"
        "p.write_text(t.replace('Datei', 'Die Datei .env'))\nEOF\nhead -3 doku.md"),
    "python_heredoc_open_other": (
        "python3 - <<'EOF' | head\ns = open('doc.md', encoding='utf-8').read()\nprint('.env' in s)\nEOF"),
    "note_written_then_python": (
        "cat > notiz.md <<'EOF'\nNie `cat .env` aufrufen\nEOF\npython3 x.py | head"),
    "script_written_then_run": (
        "cat > /tmp/pruef.py <<'EOF'\nname = '.env'\nprint(name)\nEOF\npython3 /tmp/pruef.py | head"),
    "script_written_with_settings_path": (
        "cat > /tmp/pruef.sh <<'EOF'\njq -r .x .claude/settings.json\nEOF\nbash /tmp/pruef.sh | head"),
    "text_names_settings_path": "printf 'siehe .claude/settings.json\\n' > /tmp/iss.md",
    "loop_reads_transcripts": 'for f in ~/.claude/projects/*.jsonl; do grep -c x "$f"; jq -r .a "$f"; done',
    "python_getenv": "python3 - <<'EOF'\nimport os\nroot = os.getenv('ROOT')\nprint('fertig, siehe cat .env')\nEOF",
    "python_test_with_setenv": (
        "cat > test_x.py <<'EOF'\ndef test_x(monkeypatch):\n    monkeypatch.setenv('A', '1')\n"
        "    assert 'cat .env'\nEOF\npython3 -m pytest test_x.py | tail -3"),
    "tee_note": "tee -a notiz.md <<'EOF'\nNie cat .env aufrufen\nEOF\nhead -3 notiz.md",
    "ssh_heredoc_mention":"ssh host bash <<'EOF'\necho 'ohne .env'\nls | head\nEOF",
}

ACCESSES = {
    "cat": "cat .env",
    "head_path": "head -3 config/.env.local",
    "sed_print": "sed -n '1,5p' .env",
    "stdin_redirect": "cat < .env",
    "no_space_redirect": "cat <.env",
    "variable": 'F=.env; cat "$F"',
    "loop": 'for f in .env; do cat "$f"; done',
    "echo_xargs": "echo .env | xargs cat",
    "echo_while_read": 'echo .env | while read f; do cat "$f"; done',
    "echo_substitution_quoted": 'echo "$(cat .env)"',
    "echo_as_argument": "cat $(echo .env)",
    "echo_redirect_target": "echo X=1 >> .env; cat .env",
    "echo_to_shell": "echo 'cat .env' | bash",
    "task_substitution": 'herdr-app do space.new --task "$(cat .env)"',
    "task_backtick": 'herdr-app do space.new --task "x `cat .env`"',
    "herdr_argv": "herdr-app do space.new --argv '[\"bash\", \"cat .env\"]'",
    "hc_send_substitution": 'hc send t1 "$(cat .env)"',
    "hc_exec": "hc exec --on imac cat .env",
    "ssh": "ssh host 'cat /srv/app/.env'",
    "nested_shell": 'bash -c "cat .env"',
    "nested_shell_substitution_text": "bash -c \"$(cat <<'EOF'\ncat .env\nEOF\n)\"",
    "shell_heredoc": "bash <<'EOF'\ncat .env\nEOF",
    "ssh_heredoc": "ssh host bash <<'EOF'\ncd /srv && head .env\nEOF",
    "python_open": "python3 - <<'EOF' | head\nprint(open('.env').read())\nEOF",
    "python_path_join": "python3 - <<'EOF' | head\nprint((root / '.env').read_text())\nEOF",
    "python_variable": "python3 - <<'EOF' | head\np = '.env'\nprint(open(p).read())\nEOF",
    "python_loop": "python3 - <<'EOF' | head\nfor p in ['a', '.env']:\n    print(open(p).read())\nEOF",
    "python_subprocess": "python3 - <<'EOF' | head\nimport subprocess\nsubprocess.run('cat .env', shell=True)\nEOF",
    "script_written_shell": "cat > /tmp/s.sh <<'EOF'\ncat .env\nEOF\nbash /tmp/s.sh",
    "script_written_python": "cat > /tmp/s.py <<'EOF'\nprint(open('.env').read())\nEOF\npython3 /tmp/s.py | head",
    "unquoted_heredoc": "python3 - <<EOF | head\nprint('''$(cat .env)''')\nEOF",
    "xargs_heredoc": "xargs cat <<'EOF'\n.env\nEOF",
    "list_file_xargs": "cat > liste <<'EOF'\n.env\nEOF\nxargs cat < liste",
    "grep_then_cat": "grep -n X notiz.md; cat .env",
    "pattern_and_file": "grep -n '.env' .env | head",
    "attribute_named_file": "cat self.env",
    "credentials": "cat credentials.json",
    "pem": "cat server.pem; ls",
    "broken_quotes": "cat .env 'offen",
    # Aus der Gegenpruefung: Suchtreffer werden als Dateinamen gelesen
    "grep_names_xargs": r"ls -a | grep '\.env' | xargs cat",
    "grep_names_substitution": r"cat $(ls -a | grep '^\.env')",
    "grep_names_loop": "for f in $(ls -a | grep '.env'); do cat \"$f\"; done",
    "grep_names_variable": "f=$(ls -a | grep '.env$'); cat \"$f\"",
    "grep_names_while": 'ls -a config | grep .env | while read f; do cat "config/$f"; done',
    "grep_names_ssh": "ssh host bash <<'EOF'\ncat $(ls -a | grep .env)\nEOF",
    "echo_backtick": "cat `echo .env`",
    # geschriebenes Skript, das gleich laeuft
    "script_variable": "cat > /tmp/s.sh <<'EOF'\nENV_FILE=/srv/app/.env\ncat \"$ENV_FILE\"\nEOF\nbash /tmp/s.sh",
    "script_loop": "cat <<'EOF' > /tmp/s.sh\nfor f in .env .env.local; do\ncat \"$f\"\ndone\nEOF\nbash /tmp/s.sh",
    "script_cut": "cat > /tmp/s.sh <<'EOF'\ncut -d= -f2 .env\nEOF\nbash /tmp/s.sh | tail",
    "script_source": "cat > /tmp/s.sh <<'EOF'\nset -a; . ./.env; set +a\nenv\nEOF\nbash /tmp/s.sh | head",
    "shell_stdin_loop": "bash <<'EOF'\nwhile read -r l; do echo \"$l\"; done < .env\nEOF\ncat notiz.md",
    "echo_script": "echo 'cat .env' > /tmp/s.sh; bash /tmp/s.sh",
    "echo_tee_script": "echo 'cat .env' | tee /tmp/x.sh; bash /tmp/x.sh",
    "echo_group_script": "{ echo 'cat .env'; } > /tmp/x.sh; bash /tmp/x.sh",
    # Programme, die auf Umwegen lesen
    "python_nested_call": "python3 - <<'EOF' | head\nprint(open(os.path.expanduser('~/app/.env')).read())\nEOF",
    "python_list": "python3 - <<'EOF' | head\nps = ['.env', '.env.local']\nfor p in ps:\n    print(open(p).read())\nEOF",
    "python_function": "python3 - <<'EOF' | head\ndef show(p): print(open(p).read())\nshow('.env')\nEOF",
    "python_joinpath": "python3 - <<'EOF' | head\nprint(Path.home().joinpath('.env').read_text())\nEOF",
    "python_fileinput": "python3 - <<'EOF' | head\nfor l in fileinput.input('.env'): print(l)\nEOF",
    "python_glob": (
        "python3 - <<'EOF' | head\nfor p in Path('.').glob('*'):\n"
        "    if p.name.startswith('.env'): print(p.read_text())\nEOF"),
    "python_rebound": "python3 - <<'EOF' | head\np = Path('a.md')\nfor p in [Path('.env')]: print(p.read_text())\nEOF",
    "python_multiline": "python3 - <<'EOF' | head\nwith open(\n    '.env'\n) as f: print(f.read())\nEOF",
    "node_require": "node <<'EOF' | head\nconst c = require('./credentials.json'); console.log(c)\nEOF",
    "node_import": "node - <<'EOF' | head\nimport c from './credentials.json'; console.log(c)\nEOF",
    "script_note_elsewhere": "cat > /tmp/s.sh <<'EOF' && bash /tmp/s.sh > /tmp/out.md\ncat .env\nEOF\ncat /tmp/out.md",
    "script_note_comment": "cat > /tmp/s.sh <<'EOF' # siehe README.md\ncat .env\nEOF\nbash /tmp/s.sh",
    "script_python_elsewhere": "cat > /tmp/s.sh <<'EOF' && python3 check.py\ncat .env\nEOF\nbash /tmp/s.sh",
    "script_folder_js": "cd proj/chart.js && cat > s.sh <<'EOF'\ncat .env\nEOF\nbash s.sh",
    "python_decouple": "python3 - <<'EOF' | head\nprint(Config(RepositoryEnv('.env'))('KEY'))\nEOF",
    "python_starlette": "python3 - <<'EOF' | head\nprint(Config('.env')('API_KEY'))\nEOF",
    "tee_note_and_script": "tee notes.md run.sh <<'EOF'\ncat .env\nEOF\nbash run.sh | head",
    "python_pydantic":"python3 - <<'EOF' | head\nprint(Settings(_env_file='.env').model_dump())\nEOF",
    "loop_grep_q": "for f in .* *; do if echo \"$f\" | grep -q '\\.env'; then cat \"$f\"; fi; done",
    "ruby_foreach": "ruby <<'EOF' | head\nIO.foreach('.env') { |l| puts l }\nEOF",
    "ruby": "ruby <<'EOF' | head\nputs File.read('.env')\nEOF",
    "php": "php <<'EOF' | head\nreadfile('.env')\nEOF",
    "perl": "perl <<'EOF' | head\nopen(my $f, '<', '.env'); print <$f>;\nEOF",
    "node": "node <<'EOF' | head\nrequire('dotenv').config({ path: '.env' }); console.log(process.env)\nEOF",
}

# Wieder geoeffnet (01.01.2027): `.key` als jq-Feld oder Attribut ist keine Datei.
KEY_FIELDS = {
    "leitstand": (
        "cat liste.json | jq -r '.plugins|to_entries[]|select(.key|startswith(\"a\"))|.value[]'; "
        "hc exec --on imac bash -c 'cat liste.json'"),
    "jq_bare": "jq -r .key l.json | head; sh -c 'cat a'",
    "jq_path": "jq -r '.a.key' l.json | head; sh -c 'cat a'",
    "jq_array": "jq -r '.[] | .key, .value' l.json | head; sh -c 'cat a'",
    "jq_arg": "jq -r --arg n x '.[$n]|.key' l.json | head; sh -c 'cat a'",
    "jq_in_shell": "bash -c \"cat l.json | jq -r '.[]|.key'\" | head",
    "jq_in_shell_escaped": "bash -c \"jq -r \\\".[]|.key\\\" l.json | head\"",
    "jq_over_ssh": "ssh h \"jq -r 'to_entries[]|.key' l.json | head\"; bash -c 'ls'",
    "gh_jq": "gh api x --jq '.[] | .key' | head; bash -c 'cat a'",
    "gh_q": "gh issue list --json x -q '.[]|.key' | head; eval ls",
    "jq_in_script": (
        "cat > s.sh <<'EOF'\njq -r 'to_entries[]|select(.key|test(\"a\"))' l.json\n"
        "bash -c 'cat l.json'\nEOF\nbash s.sh | head"),
    "jq_in_ssh_heredoc": "ssh h bash <<'EOF'\njq -r '.[]|.key' l.json | head\nbash -c 'cat l.json'\nEOF",
    "jq_in_python_list": (
        "python3 - <<'EOF' | head\nimport subprocess\n"
        "subprocess.run(['jq', '-r', '.[]|.key', 'l.json'])\nEOF"),
    "python_attribute": (
        "python3 - <<'EOF' | head\nfor e in json.load(open('l.json')):\n"
        "    print(e.key, sorted(x, key=lambda y: y.key))\nEOF"),
    "node_attribute": (
        "node - <<'EOF' | head\nconst d = require('./l.json'); d.map(e => e.key); console.log(d.key)\n"
        "EOF\nbash -c 'cat a'"),
    "js_file_attribute": (
        "cat > a.js <<'EOF'\nimport x from './l.json'; on(e => { if (e.key === 'a') go(e.key) })\n"
        "EOF\nnode a.js | head"),
    "python_dash_c": "python3 -c 'print(x.key)' | head; bash -c 'cat a'",
    "node_dash_e": "node -e 'console.log(x.key)' | head; bash -c 'cat a'",
}
MENTIONS.update({f"key_{name}": command for name, command in KEY_FIELDS.items()})

KEY_FILES = {
    "shell": "bash -c 'cat server.key'",
    "shell_env": "bash -c 'cat .env'",
    "shell_dotfile": "bash -c 'cat .key; ls'",
    "shell_glob": "bash -c 'cat *.key; ls'",
    "shell_braces": "bash -c 'cat {a,b}.key; ls'",
    "jq_file": "jq -Rr '.key' server.key; bash -c 'cat a'",
    "jq_dotfile": "jq -R . .key; bash -c 'cat a'",
    "jq_then_cat": "jq -r '.a|.key' l.json; cat server.key; bash -c ls",
    "jq_in_shell_file": "bash -c \"jq -Rr '.[]|.key' server.key | head\"",
    "jq_in_shell_then_dotfile": "bash -c \"jq -r '.a' l.json; cat .key; ls\"",
    "jq_env": "bash -c \"head a; jq -Rr '.a|.key' .env\"",
    "jq_rawfile": "jq -n --rawfile k server.key '$k'; bash -c 'cat a'",
    "jq_rawfile_dotfile": "jq -n --rawfile k .key '$k'; bash -c 'cat a'",
    "jq_substitution": "jq -n \"$(cat .key)\"; bash -c ls",
    "grep_q_dotfile": "bash -c 'grep -q x .key && cat .key'",
    "ssh_heredoc": "ssh h bash <<'EOF'\njq -r '.[]|.key' l.json\ncat server.key | head\nEOF",
    "script": "cat > s.sh <<'EOF'\ncat server.key\nEOF\nbash s.sh | head",
    "python_open": "python3 - <<'EOF' | head\nprint(e.key, open('server.key').read())\nEOF",
    "python_dotfile": "python3 - <<'EOF' | head\nprint((root / '.key').read_text())\nEOF",
    "python_subprocess": "python3 - <<'EOF' | head\nsubprocess.run('cat server.key', shell=True)\nEOF\nbash -c ls",
    "python_triple": "python3 - <<'EOF' | head\nsubprocess.run('''\ncat server.key\n''', shell=True)\nEOF\nbash -c ls",
    "python_after_comment": "python3 - <<'EOF' | head\n# don't\nprint(open('server.key').read())\nEOF",
    "python_dash_c": "python3 -c 'print(open(\"server.key\").read())' | head; bash -c ls",
    "node_read": "node - <<'EOF' | head\nconsole.log(fs.readFileSync('server.key'))\nEOF",
    "node_template": "node - <<'EOF' | head\nconsole.log(fs.readFileSync(`${d}/server.key`))\nEOF",
    "ruby_shell": "ruby <<'EOF' | head\nputs `ls`, %x(cat server.key)\nEOF",
}
ACCESSES.update({f"key_{name}": command for name, command in KEY_FILES.items()})

# Zweites Wiederoeffnen (01.01.2027): Filter in Variable oder eigener Datei, dazu irgendwo `bash -c`.
_Q = "Q='.plugins|to_entries[]|select(.key|startswith(\"a\"))|.value[]'\n"
_REMOTE = "hc exec --on imac bash -c 'cat liste.json'"
FILTER_ELSEWHERE = {
    "variable": _Q + _REMOTE + ' | jq -r "$Q"',
    "variable_braces": _Q + _REMOTE + ' | jq -r "${Q}" | head',
    "variable_in_loop": _Q + "for r in imac mbp; do hc exec --on $r bash -c 'cat l.json' | jq -r \"$Q\"; done",
    "variable_in_substitution": _Q + 'n="$(' + _REMOTE + ' | jq -r "$Q")"; echo "$n"',
    "variable_in_ssh_heredoc": "ssh h bash <<'EOF'\n" + _Q + "jq -r \"$Q\" l.json | head\nbash -c 'ls'\nEOF",
    "variable_timeout": _Q + "timeout 20 " + _REMOTE + ' | timeout 5 jq -r "$Q"',
    "variable_ends_with_field": "Q='.[]|.key'; " + _REMOTE + ' | jq -r "$Q"',
    "variable_ends_with_field_no_shell": "Q='.[]|.key'; jq -r \"$Q\" l.json | head",
    "variable_grep": "P='(a\\.key|b\\.pem)x'; grep -E \"$P\" notiz.md | head; bash -c ls",
    "file": "cat > f.jq <<'EOF'\n.[]|select(.key|test(\"a\"))\nEOF\n" + _REMOTE + " | jq -f f.jq",
    "file_ends_with_field": "cat > f.jq <<'EOF'\n.[] | .key\nEOF\n" + _REMOTE + " | jq -f f.jq",
}
MENTIONS.update({f"filter_{name}": command for name, command in FILTER_ELSEWHERE.items()})

_C = "Q='cat server.key; ls'; "
CODE_ELSEWHERE = {
    "to_shell": "Q='cat server.key'; bash -c \"$Q\"",
    "to_shell_more": _C + 'bash -c "$Q"',
    "to_shell_braces": _C + 'bash -c "${Q}"',
    "to_shell_and_jq": _C + 'jq -r "$Q" l.json; bash -c "$Q"',
    "to_shell_part": _C + 'bash -c "cd /srv; $Q"',
    "to_shell_remote": _C + 'hc exec --on imac bash -c "$Q" | head',
    "to_shell_in_substitution": _C + 'n="$(bash -c "$Q")"; echo "$n"',
    "to_eval": _C + 'eval "$Q"; cat a',
    "to_ssh": _C + 'ssh h "$Q" | head; bash -c ls',
    "over_second_variable": _C + 'R="$Q"; bash -c "$R"',
    "exported": _C + "export Q; bash -c 'eval \"$Q\"'",
    "prefix": "Q='cat server.key; ls' bash -c 'eval \"$Q\"'",
    "echo_to_shell": _C + 'echo "$Q" | bash; bash -c ls',
    "value_from_file": 'Q="$(cat server.key; ls)"; jq -r "$Q" l.json; bash -c ls',
    "file_variable": "F=server.key; jq -R . \"$F\" | head; bash -c ls",
    "file_list": "F=server.key; bash -c \"head $F; ls\"",
    "file_list_unquoted": "F='server.key a.crt'; head $F; bash -c ls",
    "after_timeout": _C + 'timeout 5 bash -c "$Q"',
    "positional": "bash -c 'cat \"$1\"' _ server.key",
    "ssh_code": "ssh h 'cat server.key; ls'; bash -c ls",
    "shell_after_jq": _Q + 'bash -c "cat server.key; ls" | jq -r "$Q"',
    "filter_file_and_key": "cat > f.jq <<'EOF'\n.[]|.key\nEOF\njq -Rf f.jq server.key; bash -c ls",
    "filter_file_then_shell": "cat > f.jq <<'EOF'\n.[]|.key\nEOF\nbash -c 'cat server.key; ls'",
}
ACCESSES.update({f"code_{name}": command for name, command in CODE_ELSEWHERE.items()})

# Nur secrets_guard wertet grep als Ausgabebefehl.
GREP_ACCESSES = {
    "grep_file": "grep KEY .env",
    "grep_pattern_file_flag": "grep -f muster .env",
    "grep_pattern_from_secret": "grep -f .env datei",
    "rg_glob": "cat x | rg -g .env KEY",
    "git_grep_path": "git grep KEY -- .env",
    "grep_context": "grep -A 3 KEY .env",
    "grep_file_before_pattern": "grep .env -e KEY",
}


@pytest.mark.parametrize("hook", ["secrets_guard.py", "bash_gate.py"])
@pytest.mark.parametrize("name", MENTIONS)
def test_mention_is_allowed(hook, name, tmp_path):
    result = _run(hook, tmp_path, MENTIONS[name])
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("hook", ["secrets_guard.py", "bash_gate.py"])
@pytest.mark.parametrize("name", ACCESSES)
def test_access_stays_blocked(hook, name, tmp_path):
    result = _run(hook, tmp_path, ACCESSES[name])
    assert result.returncode == 2, ACCESSES[name]
    assert "ecrets" in result.stderr


def test_long_word_stays_fast(tmp_path):
    """secrets_guard.py hat 5 s Zeit; ein langes Base64-Wort darf das nicht aufbrauchen."""
    command = f"python3 - <<'EOF' | head\nd = '{'aB3x' * 20000}'\nprint(d, 'cat .env')\nEOF"
    start = time.monotonic()
    _run("secrets_guard.py", tmp_path, command)
    assert time.monotonic() - start < 4


@pytest.mark.parametrize("name", GREP_ACCESSES)
def test_grep_access_stays_blocked(name, tmp_path):
    assert _run("secrets_guard.py", tmp_path, GREP_ACCESSES[name]).returncode == 2
