# hivetree
<!-- agent-hint
covers: what the test mesh is, how to start it and how to run its probes
source: docker-compose.yml, Dockerfile, entrypoint.sh, probes/tree_probe.py, .env.example
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

hivetree is a test mesh of three [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) nodes in Docker Compose: one root and two relays.
A probe script connects clients to the nodes and sends messages across the mesh.
Use it to test the routing between nodes, which one server cannot show.

The repository is not a Python package. You clone it and run it.

## Requirements

- Git
- Docker with Compose
- [uv](https://docs.astral.sh/uv/), for the probe script

## Run the mesh

```bash
git clone https://github.com/JarbasHiveMind/hivetree
cd hivetree
cp .env.example .env
docker compose --env-file .env build
docker compose --env-file .env up -d
docker compose logs -f r1 r2
```

The mesh is ready when `r1` and `r2` each log `protocol v3 Noise session established`.
Press Ctrl+C to leave the log.

The root `m0` listens on host port 6700. The relays `r1` and `r2` listen on host ports 6701 and 6702.
The credentials in `.env.example` are public test values. Use them only for this mesh.

## Run the probes

Run these commands in the `hivetree` directory:

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow hivemind-bus-client
export XDG_CONFIG_HOME="$PWD/client-config"
.venv/bin/python -u probes/tree_probe.py all
```

`--prerelease=allow` is necessary, because the probe script calls a method that the newest stable `hivemind-bus-client` does not have.
`XDG_CONFIG_HOME` keeps the client identities in `client-config`, away from your own files.

The script prints these lines between the client logs when each probe succeeds:

```text
VERDICT escalate: SENT - one-way push to root; delivery confirmed in m0 handle_escalate_message log (r1 -> m0)
VERDICT propagate: PASS - propagate fanned across subtrees to sat-2b
VERDICT intercom: PASS - delivered to sat-2b only
VERDICT query-forgery: SAFE - forged answer not delivered
```

The `escalate` line does not prove delivery: the probe does not read the log of `m0`.
[Probes](docs/probes.md) tells you what each line proves.

## Stop the mesh

```bash
docker compose down -v
```

## Documentation

| Page | What you get there |
| --- | --- |
| [Run the mesh](docs/run-the-mesh.md) | The three nodes, the ready signs, the logs, the package versions and the reset |
| [Probes](docs/probes.md) | What each probe sends, what it proves, and the relay loss check |
| [Configuration](docs/configuration.md) | The credentials, the container variables, the server file and the echo agent |
| [Testing Mesh](https://jarbashivemind.github.io/HiveMind-community-docs/developers/testing-mesh/) | The HiveMind community docs page for this mesh |

## License

Apache 2.0. See [LICENSE](LICENSE).
