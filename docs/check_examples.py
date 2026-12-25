#!/usr/bin/env python3
"""Compare the tables and blocks of the pages with the files that they mirror."""
import ast
import json
import re
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
failures = []


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def compare(what, documented, code):
    print(f"compared {what}")
    if documented != code:
        failures.append(f"{what}\n  docs: {documented}\n  code: {code}")


def rows(page, heading):
    """Cells of the first table below ``heading``, backticks removed."""
    section = read(page).split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    table = re.search(r"(^\|.*\n)+", section, re.M).group(0).splitlines()[2:]
    return [[c.strip().replace("`", "") for c in line.strip("|").split("|")] for line in table]


def block(page, heading, lang):
    section = read(page).split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    return re.search(rf"^```{lang}\n(.*?)^```", section, re.M | re.S).group(1)


compose = read("docker-compose.yml")
entrypoint = read("entrypoint.sh")
dockerfile = read("Dockerfile")
env = dict(re.findall(r"^(\w+)=(.*)$", read(".env.example"), re.M))

# nodes
services = {}
for name, body in re.findall(r"^  (\w+):\n((?:    .*\n|\n)+)",
                             compose.split("\nservices:\n")[1].split("\nnetworks:\n")[0] + "\n", re.M):
    clients = re.search(r'CLIENTS: "(.*)"', body).group(1)
    upstream = re.search(r"UPSTREAM_HOST: (\w+)", body)
    services[name] = {
        "container": re.search(r"container_name: (\S+)", body).group(1),
        "role": re.search(r"NODE_ROLE: (\w+)", body).group(1),
        "port": re.search(r'ports: \["(\d+):5678"\]', body).group(1),
        "upstream": upstream.group(1) if upstream else "none",
        "clients": re.findall(r"(?:^| )([\w-]+):\$\{(\w+)\}:\$\{(\w+)\}", clients),
    }
compare("node table",
        rows("docs/run-the-mesh.md", "Nodes"),
        [[s, v["container"], v["role"], v["port"], v["upstream"], ", ".join(c[0] for c in v["clients"])]
         for s, v in services.items()])
ports = {s: v["port"] for s, v in services.items()}
compare("host ports in the README",
        f"The root `m0` listens on host port {ports['m0']}. The relays `r1` and `r2` listen on "
        f"host ports {ports['r1']} and {ports['r2']}." in read("README.md"), True)
compare("host ports in the diagram",
        dict(re.findall(r'(\w+)\["\1:[^"]*port (\d+)"\]', read("docs/index.md"))), ports)

# credentials
compare("credential table",
        rows("docs/configuration.md", "Credentials"),
        [[name, service, f"{key}, {pwd}"]
         for service, v in services.items() for name, key, pwd in v["clients"]])

probe = ast.parse(read("probes/tree_probe.py"))
assigned = {t.id: n.value for n in probe.body if isinstance(n, ast.Assign)
            for t in n.targets if isinstance(t, ast.Name)}
cred = ast.literal_eval(assigned["CRED"])
env_of = {name: (env[key], env[pwd]) for v in services.values() for name, key, pwd in v["clients"]}
compare("probe credentials against .env.example",
        {name: (key, pwd) for name, (key, pwd, _) in cred.items()},
        {name: env_of[name] for name in cred})
ping = block("docs/probes.md", "Relay loss", "bash")
compare("ping variables against .env.example",
        sorted(set(re.findall(r"\$(\w+)", ping)) - set(env)), [])
compare("ping port is the port of r2", re.search(r"--port (\d+)", ping).group(1), ports["r2"])

# probes
tests = [k.value for k in assigned["TESTS"].keys]
table = rows("docs/probes.md", "Run one probe")
compare("probe names", [r[0] for r in table], tests)


def constants(node):
    if isinstance(node, ast.IfExp):
        return constants(node.body) + constants(node.orelse)
    return [node.value]


def clients_of(test):
    func = next(n for n in probe.body if isinstance(n, ast.FunctionDef)
                and n.name == assigned["TESTS"].values[tests.index(test)].id)
    return sorted(c.args[0].value for c in ast.walk(func)
                  if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "mk")


compare("clients of each probe", [sorted(r[1].split(", ")) for r in table],
        [clients_of(t) for t in tests])

verdicts = []
for node in ast.walk(probe):
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "print" and node.args \
            and isinstance(node.args[0], ast.Constant) and str(node.args[0].value).startswith("VERDICT"):
        verdicts += [" ".join(p) for p in product(*[constants(a) for a in node.args])]
quoted = [r[3] for r in table] + block("README.md", "Run the probes", "text").splitlines()
compare("verdict lines that the script can print",
        [q for q in quoted if not any(v.startswith(q) for v in verdicts)], [])

# package list
install = re.search(r"uv pip install --system --prerelease=allow \\\n(.*?)\n# COPY", dockerfile, re.S)
compare("package table",
        [r[0] for r in rows("docs/run-the-mesh.md", "Package versions")],
        install.group(1).replace("\\", "").split())

# container variables
used = sorted(set(re.findall(r"\$\{?(NODE_ROLE|UPSTREAM_\w+|CLIENTS)\b", entrypoint)))
variables = rows("docs/configuration.md", "Container variables")
compare("container variables", sorted(r[0] for r in variables), used)
compare("default role", variables[0][1], re.search(r'ROLE="\$\{NODE_ROLE:-(\w+)\}"', entrypoint).group(1))

# server.json of a relay
shared = re.search(r"agent_and_net='(.*?)'\n", entrypoint, re.S).group(1)
relay = re.search(r'cat > "\$CFG/server.json" <<EOF\n(.*?)\nEOF', entrypoint, re.S).group(1)
compare("server.json",
        json.loads(block("docs/configuration.md", "Server file", "json")),
        json.loads(relay.replace("$agent_and_net", shared)))

# allowed types
granted = re.search(r"for t in (.*?); do", entrypoint, re.S).group(1).replace("\\", "").split()
compare("allowed types",
        block("docs/configuration.md", "Client permissions", "text").split(), granted)

# echo agent
agent = read("mock_agent.py")
compare("echo agent topics",
        re.findall(r"^\d\. `([\w.]+)`", read("docs/configuration.md").split("\n## Echo agent\n")[1], re.M),
        re.findall(r'm\.forward\("([\w.]+)"', agent))

for failure in failures:
    print(f"DIFF {failure}")
print(f"differences: {len(failures)}")
sys.exit(1 if failures else 0)
