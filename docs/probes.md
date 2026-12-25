# Probes
<!-- agent-hint
covers: what each probe sends and proves, the relay loss check, the pinned keys
source: probes/tree_probe.py, docker-compose.yml, .env.example
generated: no
verify: python3 docs/check_examples.py
see: run-the-mesh.md, configuration.md
-->

This page tells you what each probe of `probes/tree_probe.py` sends and what its result proves.

## Run one probe

Install the client library as the [README](../README.md#run-the-probes) shows. Then give the name of one probe:

```bash
export XDG_CONFIG_HOME="$PWD/client-config"
.venv/bin/python -u probes/tree_probe.py intercom
```

With no name, or with `all`, the script runs the four probes in the order of the table.

| Probe | Clients | What it sends | Line on success |
| --- | --- | --- | --- |
| `escalate` | `sat-1a` | An utterance in an `ESCALATE` | `VERDICT escalate: SENT` |
| `propagate` | `sat-1a`, `sat-2b` | A bus message in a `PROPAGATE` | `VERDICT propagate: PASS` |
| `intercom` | `sat-1a`, `sat-2a`, `sat-2b` | An encrypted, signed bus message for `sat-2b` | `VERDICT intercom: PASS` |
| `query` | `sat-1a`, `sat-2b` | A forged `QUERY` answer that names `sat-1a` | `VERDICT query-forgery: SAFE` |

## Read the result

Each probe prints a `VERDICT` line between the client logs.
The script gives no failure exit status for a bad verdict, so read the lines.
`ERROR` in the line means that an exception stopped the probe, and the text after it gives the cause.

The script waits up to 25 seconds for each client to connect.

## escalate

`sat-1a` sends the utterance `tree escalate one` to `r1` in an `ESCALATE`. `r1` sends the frame up to `m0`.
`ESCALATE` goes one way, so no answer returns to the client.
The frame names no site, so no node gives the utterance to its agent.

The probe prints `SENT` after it sends the frame. It does not check the delivery. Read the log of the root:

```bash
docker compose logs m0 | grep "Received escalate message"
```

## propagate

`sat-1a` sends the bus message `hivetree.propagate.probe` in a `PROPAGATE`.
The frame goes through `r1`, `m0` and `r2` to `sat-2b`.

The probe prints `PASS` when `sat-2b` receives any `PROPAGATE` or `BUS` frame in 5 seconds, else `FAIL`.
It does not compare the frame with the one that it sent.
The `sat-2b received:` line lists the type of each inner frame. The probe frame has the type `BUS`.

## intercom

`sat-1a` encrypts the bus message `hivetree.intercom.probe` to the public key of `sat-2b` and signs it.
The client library puts this `INTERCOM` in a `PROPAGATE`, so that it crosses the mesh.

The script gives `sat-2b` the public key of `sat-1a` as a trusted key, because the client checks the signature.

| Line | Meaning |
| --- | --- |
| `PASS` | `sat-2b` put the message on its bus, and `sat-2a` did not |
| `LEAK` | `sat-2a` put the message on its bus |
| `INFO` | `sat-2b` did not get the message |

## query

`sat-2b` sends a `QUERY` answer for a request that does not exist. The answer names `sat-1a`, a client of `r1`.
`r2` drops it, because it saw no request with that `query_id`. Find the drop in the log:

```bash
docker compose logs r2 | grep "dropping unbacked"
```

The probe prints `SAFE` when `sat-1a` does not hear the forged text, and `VULNERABLE` when `sat-1a` hears the forged text.
The probe sends no real `QUERY`, so it does not check the route of a true answer.

## Relay loss

This check stops `r1` and shows whether a client of `r2` still gets answers.
No probe can do it, because each probe starts `sat-1a`, a client of `r1`
([issue 6](https://github.com/JarbasHiveMind/hivetree/issues/6)).
Use the `ping` command of `hivemind-bus-client`.

If you ran `intercom` or `all`, [reset the mesh](run-the-mesh.md#reset-and-remove) first and wait for the ready signs.
Install the client library and set `XDG_CONFIG_HOME` as the [README](../README.md#run-the-probes) shows. Then run:

```bash
set -a; . ./.env; set +a
docker stop hivetree-r1
.venv/bin/hivemind-client --app hivetree-check ping --host 127.0.0.1 --port 6702 \
  --key "$SAT2A_KEY" --password "$SAT2A_PWD"
```

The command takes the credential of `sat-2a`, a client of `r2`, from `.env`.
The command collects answers for 5 seconds. It prints `== Hive Map ==` when an answer arrives.
It prints `[No responses received within the timeout window]` when none arrives.

## One client identity for each access key

A node pins the first Noise key that it sees for each access key.
The probes and the `ping` command use different identities for the same access key.
The node refuses the second one with `client Noise static key contradicts the pinned key`.
[Reset the mesh](run-the-mesh.md#reset-and-remove) before you change from one to the other.

You can run the probes again with no reset.
Before each run the script deletes the identity file and the RSA key of each client that it uses.
It keeps the Noise key, so the node accepts the client.

---
[← Run the mesh](run-the-mesh.md) · [Home](index.md) · [Next →](configuration.md)
