# Agent notes for hivetree

A test mesh of three hivemind-core nodes in Docker Compose, with a probe script for multi-hop routing.
The repository is not a Python package and publishes nothing.

## Map

| Path | Content |
| --- | --- |
| `docker-compose.yml` | The nodes `m0`, `r1` and `r2`, their ports and their client lists |
| `Dockerfile` | The node image and the packages that it installs |
| `entrypoint.sh` | Writes `server.json`, starts the bus, adds the clients, starts hivemind-core |
| `mock_agent.py` | The echo agent of the root |
| `probes/tree_probe.py` | The four probes, run on the Docker host |
| `.env.example` | Public test credentials |
| `docs/` | The pages, with `check_examples.py` |
| `.github/workflows/build.yml` | The only workflow |

## Test

The repository has no test suite and no lint step.
The workflow `.github/workflows/build.yml` runs on each pull request and each push to `dev`.
It builds the image and imports the installed packages in it:

```bash
docker build -t hivetree-node:ci .
docker run --rm --entrypoint python hivetree-node:ci -c \
  "import py_compile, sys; py_compile.compile('/app/mock_agent.py', doraise=True); import hivemind_core, hivemind_websocket_protocol, hivemind_ovos_agent_plugin, ovos_messagebus, ovos_bus_client; print(sys.version)"
```

The probes are not part of the workflow. Run them against a running mesh, as the README shows.

Check the pages against the code:

```bash
python3 docs/check_examples.py
```

## Rules

- The `m0dir` and leaf credentials are in `.env.example` and in `CRED` of the probe script.
  Change both together. `docs/check_examples.py` compares them.
- `mock_agent.py` connects to a bus when Python imports it, so the workflow compiles it and does not import it.
- `.gitignore` excludes `.env` and `wheels/`.
