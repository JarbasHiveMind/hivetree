# Configuration
<!-- agent-hint
covers: credentials, container variables, server.json, client permissions, echo agent
source: .env.example, docker-compose.yml, entrypoint.sh, mock_agent.py, probes/tree_probe.py
generated: no
verify: python3 docs/check_examples.py
see: run-the-mesh.md, probes.md
-->

This page lists what you can set in the mesh and what the start script writes on each node.

## Credentials

Compose reads the access keys and passwords from `.env`. Copy it from `.env.example`.

| Client | Node that accepts it | Variables |
| --- | --- | --- |
| `r1` | `m0` | `R1_UP_KEY`, `R1_UP_PWD` |
| `r2` | `m0` | `R2_UP_KEY`, `R2_UP_PWD` |
| `m0dir` | `m0` | `M0DIR_KEY`, `M0DIR_PWD` |
| `sat-1a` | `r1` | `SAT1A_KEY`, `SAT1A_PWD` |
| `sat-1b` | `r1` | `SAT1B_KEY`, `SAT1B_PWD` |
| `sat-2a` | `r2` | `SAT2A_KEY`, `SAT2A_PWD` |
| `sat-2b` | `r2` | `SAT2B_KEY`, `SAT2B_PWD` |

The relays `r1` and `r2` use their pair to connect to `m0`.
`probes/tree_probe.py` holds its own copy of the leaf and `m0dir` values and does not read `.env`.
When you change a value in `.env`, change it in the script also.
No probe uses `sat-1b` or `m0dir`.

## Container variables

`docker-compose.yml` sets these variables, and `entrypoint.sh` reads them.

| Variable | Default | Effect |
| --- | --- | --- |
| `NODE_ROLE` | `root` | `root` starts the echo agent. `relay` adds the upstream connection |
| `UPSTREAM_HOST` | none | Host of the server above a relay |
| `UPSTREAM_KEY` | none | Access key of the relay on that server |
| `UPSTREAM_PWD` | none | Password of the relay on that server |
| `CLIENTS` | empty | Clients to add, as `name:access_key:password`, with a space between clients |

## Server file

At each container start, the start script writes `~/.config/hivemind-core/server.json`. A relay gets this file:

```json
{
  "agent_protocol": {
    "module": "hivemind-ovos-agent-plugin",
    "hivemind-ovos-agent-plugin": {"host": "127.0.0.1", "port": 8181}
  },
  "network_protocol": {
    "module": "hivemind-websocket-plugin",
    "hivemind-websocket-plugin": {"host": "0.0.0.0", "port": 5678, "ssl": false}
  },
  "upstream": {
    "enabled": true,
    "host": "${UPSTREAM_HOST}",
    "port": 5678,
    "key": "${UPSTREAM_KEY}",
    "password": "${UPSTREAM_PWD}",
    "ssl": false,
    "self_signed": true
  }
}
```

The shell replaces each `${...}` with the value of the variable.
The root gets the same file without the `upstream` block.
hivemind-core supplies the defaults for the other keys.

## Client permissions

The start script adds each client with `hivemind-core add-client --allow-weak-password`.
Then it runs `hivemind-core allow-msg` for each of these types:

```text
bus broadcast propagate escalate intercom query cascade rendezvous ping
recognizer_loop:utterance speak
hivetree.propagate.probe hivetree.intercom.probe
```

hivemind-core denies by default. It compares `allowed_types` with the type of a bus message, such as `speak`.
It does not use this list for the type of a routing frame.
The `can_escalate` permission controls `ESCALATE` and `QUERY`. The `can_propagate` permission controls `PROPAGATE` and `CASCADE`.
Both permissions are on for a client that `add-client` creates.

## Echo agent

`mock_agent.py` runs on `m0` and listens for `recognizer_loop:utterance` on the bus of that node.
For the first utterance of a message, it sends these bus messages:

1. `ovos.utterance.speak` with the text `echo <utterance>`.
2. `speak` with the same text and the language `en-US`.
3. `ovos.utterance.handled`.

Each answer keeps the context of the request.

A `QUERY` with an utterance can get this answer, because the agent plugin finds the `speak` by its `query_id`.
A relay has no agent, so it sends a `QUERY` that its own bus does not answer up to `m0`.

A client gets no answer for an utterance that it sends in a `BUS` message.
The answer keeps the client as its source, so the agent plugin does not send it to a client.
A `BUS` message from a client of a relay also stays on the bus of that relay.

---
[← Probes](probes.md) · [Home](index.md)
