"""Install project templates without replacing existing entries. Python 3.11+."""
import argparse
import ipaddress
import json
from pathlib import Path
import tempfile
import tomllib

BASE = Path(__file__).resolve().parent


def install(root, client, host, port, token, dry_run):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Select an existing project directory")
    addr = ipaddress.IPv4Address(host)
    if addr.is_unspecified or addr.is_multicast or not 1 <= port <= 65535:
        raise ValueError("Use a concrete IPv4 address and port 1..65535")
    profile = "lan" if token or not addr.is_loopback else "local"
    url = f"http://{addr}:{port}/mcp"
    plan = []
    def destination(rel):
        path = root / rel
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Unsafe destination: {path}")
        return path


    def add(rel, data, merge=False):
        path = destination(rel)
        if path.exists() and not merge:
            print("Keep existing:", path)
            return
        if path.exists() and path.read_bytes() == data:
            return
        plan.append((path, data))

    def template(folder, ext):
        prefix = "config" if folder == "codex" else "mcp"
        suffix = ".lan" if profile == "lan" else ""
        data = (BASE / folder / f"{prefix}{suffix}.{ext}").read_text("utf-8")
        origin = "127.0.0.1" if profile == "local" else "192.168.1.100"
        return data.replace(f"http://{origin}:8765/mcp", url)

    if client == "codex":
        rel = ".codex/config.toml"
        path = destination(rel)
        old = path.read_bytes() if path.is_file() else b""
        cfg = tomllib.loads(old.decode("utf-8-sig"))
        snippet = template("codex", "toml")
        current = cfg.get("mcp_servers", {}).get("ftdi_gpio")
        guidance, server = snippet.split("\n\n", 1)
        data = old.decode("utf-8-sig")
        if current is None:
            data = data + ("\n\n" if data else "") + server
        elif current != tomllib.loads(server)["mcp_servers"]["ftdi_gpio"]:
            raise ValueError("Existing ftdi_gpio differs in " + rel + ". Merge it manually.")
        if "developer_instructions" not in cfg:
            data = guidance + "\n\n" + data
        elif ".codex/skills/ftdi-gpio/SKILL.md" not in str(cfg["developer_instructions"]):
            print("Keep existing developer_instructions. Add this reference manually:", guidance)
        tomllib.loads(data)
        if data != old.decode("utf-8-sig"):
            add(rel, data.encode(), True)
    if client == "cursor":
        rel = ".cursor/mcp.json"
        path = destination(rel)
        cfg = json.loads(path.read_text("utf-8-sig")) if path.is_file() else {}
        servers = cfg.setdefault("mcpServers", {})
        entry = json.loads(template("cursor", "json"))["mcpServers"]["ftdi_gpio"]
        if "ftdi_gpio" not in servers:
            servers["ftdi_gpio"] = entry
            add(rel, (json.dumps(cfg, indent=2, ensure_ascii=False) + "\n").encode(), True)
        elif servers["ftdi_gpio"] != entry:
            raise ValueError("Existing ftdi_gpio differs in " + rel + ". Merge it manually.")
    files = ["skills/ftdi-gpio/SKILL.md","GPIO.md"]
    if client == "cursor":
        files.append("rules/ftdi-gpio.mdc")
    for name in files:
        add(f".{client}/{name}", (BASE/client/name).read_bytes())
    for path, data in plan:
        print("Merge:" if path.exists() else "Create:", path)
        if dry_run:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            folder = Path.home() / ".ftdi-gpio-mcp" / "backups"
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=folder, prefix=path.name+"-", delete=False) as f:
                f.write(path.read_bytes())
                print("Local backup:", f.name)
        tmp = path.with_name(path.name + ".ftdi.tmp")
        with tmp.open("xb") as f:
            f.write(data)
        tmp.replace(path)
    print("Dry run" if dry_run else "Done", url, profile)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--client", choices=["codex","cursor"], required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--token", action="store_true", help="Require FTDI_MCP_TOKEN even on localhost")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        install(args.project,args.client,args.host,args.port,args.token,args.dry_run)
    except (ValueError, OSError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
