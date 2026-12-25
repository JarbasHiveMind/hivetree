# Run the mesh
<!-- agent-hint
covers: the three nodes, start, ready signs, logs, package versions, another build, reset
source: docker-compose.yml, Dockerfile, entrypoint.sh
generated: no
verify: python3 docs/check_examples.py
see: probes.md, configuration.md
-->

This page tells you what runs in each container and how to start, inspect and reset the mesh.

## Start

Run these commands in the `hivetree` directory:

```bash
cp .env.example .env
docker compose --env-file .env build
docker compose --env-file .env up -d
```

## Nodes

| Service | Container | Role | Host port | Upstream | Clients it accepts |
| --- | --- | --- | --- | --- | --- |
| `m0` | `hivetree-m0` | `root` | 6700 | none | `r1`, `r2`, `m0dir` |
| `r1` | `hivetree-r1` | `relay` | 6701 | `m0` | `sat-1a`, `sat-1b` |
| `r2` | `hivetree-r2` | `relay` | 6702 | `m0` | `sat-2a`, `sat-2b` |

Each node listens on port 5678 in its container. Compose publishes that port on the host port of the table.
The three containers share the bridge network `hivetree` and use the image `hivetree-node`.

Each container runs these processes:

- An [OVOS message bus](https://openvoiceos.github.io/beta-technical-manual/bus-service/) on `127.0.0.1:8181`.
- hivemind-core, which listens on `0.0.0.0:5678`.
- On `m0` only, the [echo agent](configuration.md#echo-agent).

A relay has no agent on its message bus.

## Ready signs

```bash
docker compose logs r1 r2
```

A relay logs `Upstream master: m0:5678` when it starts the connection to the root.
It logs `protocol v3 Noise session established` when the encrypted session is open.
Wait for the second line on both relays.

## Logs

`docker compose logs <service>` shows the start script and hivemind-core.
The message bus and the echo agent write to files in the container:

```bash
docker compose exec m0 cat /var/log/messagebus.log
docker compose exec m0 cat /var/log/mock_agent.log
```

## Package versions

The image build installs these packages with `--prerelease=allow`:

| Package |
| --- |
| `hivemind-core` |
| `hivemind-websocket-protocol` |
| `hivemind-ovos-agent-plugin` |
| `ovos-messagebus` |
| `ovos-utils` |
| `ovos-bus-client` |

The `Dockerfile` pins no package version. Docker caches the install step, so a later build keeps the same packages.
To get the newest packages, build without the cache:

```bash
docker compose --env-file .env build --no-cache
```

## Test another build

The `Dockerfile` can install your own wheels over the published packages. The two lines for this are comments.

1. Put the wheel in a `wheels/` directory next to the `Dockerfile`. Git ignores that directory.
2. Remove the comment mark from the `COPY wheels/` line.
3. Remove the comment mark from the `RUN uv pip install` line that follows it.
4. Build the image and start the mesh again.

A wheel in `wheels/` has no effect while the two lines stay comments.

## Reset and remove

The services declare no volume. `docker compose down` removes the containers with their client databases and server keys.

```bash
docker compose down -v
rm -r client-config
docker compose --env-file .env up -d
```

`client-config` is the identity directory of the [README](../README.md#run-the-probes).
A client keeps the key of each server that it saw, so delete the directory with the old servers.

To remove the mesh and its image:

```bash
docker compose down -v
docker image rm hivetree-node
```

---
[Home](index.md) · [Next →](probes.md)
