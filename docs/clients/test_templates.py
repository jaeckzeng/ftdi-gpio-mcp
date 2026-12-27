"""Exercise the same installer used by the portable ZIP."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib

script = Path(__file__).with_name("install.py")
with TemporaryDirectory() as folder:
    home = Path(folder)
    def run(client, project, *extra, fail=False):
        env = dict(os.environ, HOME=folder, USERPROFILE=folder)
        result = subprocess.run([sys.executable, str(script), "--client", client,
            "--project", str(project), *extra], env=env, capture_output=True)
        assert (result.returncode != 0) == fail, result.stderr

    for client in ["cursor","codex"]:
        target = home / (client + " sample")
        target.mkdir()
        run(client,target,"--dry-run")
        assert not list(target.iterdir())
        run(client,target)
        base = target/("."+client)
        assert list(target.iterdir()) == [base]
        assert (base/"skills/ftdi-gpio/SKILL.md").is_file()
        assert (base/"GPIO.md").is_file()
        file = base/("config.toml" if client=="codex" else "mcp.json")
        old = file.read_bytes()
        assert b"http://127.0.0.1:8765/mcp" in old
        if client=="codex":
            assert ".codex/skills/" in tomllib.loads(old.decode())["developer_instructions"]
        (base/"GPIO.md").write_text("custom")
        run(client,target)
        run(client,target,"--host","192.168.2.3",fail=True)
        assert file.read_bytes()==old and (base/"GPIO.md").read_text()=="custom"
        if client=="codex":
            file.write_text('developer_instructions="keep"\n[mcp_servers.other]\nurl="http://localhost:2222"')
        else:
            file.write_text('{"mcpServers":{"other":{"url":"http://localhost:2222"}}}')
        run(client,target,"--host","192.168.2.3","--port","8800")
        content=file.read_text()
        assert "FTDI_MCP_TOKEN" in content and "http://192.168.2.3:8800/mcp" in content
        if client=="codex":
            assert tomllib.loads(content)["developer_instructions"]=="keep"
            servers=tomllib.loads(content)["mcp_servers"]
        else:
            servers=json.loads(content)["mcpServers"]
        assert set(servers)=={"other","ftdi_gpio"}
    assert len(list((home/".ftdi-gpio-mcp/backups").iterdir()))==2
print("Client templates PASS")
