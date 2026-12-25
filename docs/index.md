# hivetree documentation
<!-- agent-hint
covers: the reading order of the hivetree docs
source: docker-compose.yml, entrypoint.sh, probes/tree_probe.py
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

Three hivemind-core nodes in Docker show you how a message crosses a HiveMind mesh.

```mermaid
graph TD
    m0["m0: root and echo agent, port 6700"]
    r1["r1: relay, port 6701"] --> m0
    r2["r2: relay, port 6702"] --> m0
    s1a(["sat-1a"]) -.-> r1
    s1b(["sat-1b"]) -.-> r1
    s2a(["sat-2a"]) -.-> r2
    s2b(["sat-2b"]) -.-> r2
```

An arrow points from a node or a client to its server.
The leaf clients `sat-1a` to `sat-2b` are credentials on the relays, not containers.

To start the mesh and to run all probes, follow the [README](../README.md#run-the-mesh).

| Page | What you get there |
| --- | --- |
| [Run the mesh](run-the-mesh.md) | The three nodes, the ready signs, the logs, the package versions and the reset |
| [Probes](probes.md) | What each probe sends, what it proves, and the relay loss check |
| [Configuration](configuration.md) | The credentials, the container variables, the server file and the echo agent |
