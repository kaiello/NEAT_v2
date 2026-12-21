# Acceptance and evidence log

Use [the local commands](../README.md#local-quickstart) with newly generated
synthetic data. Pin software and input identities, record the exact command,
test revision, counts and limitations. Keep raw receipts outside Git.

| Requirements | Runnable gate after implementation | Pass condition |
| --- | --- | --- |
| R01–R03 | `python -B -m neat.demo smoke` | Native and scanned page supports, table, image and figure types, zero-based and physical pages, printed labels and continuations match source truth. |
| R04 | `python -B -m unittest discover -s tests -v` | Identical retry, failed input, competing publication, stale generation, rollback and current grants behave correctly. |
| R05–R06 | `python -B -m neat.demo smoke` | Verify pull angle, toe temper and B23(J), each B16 variant, family ambiguity, graph-off, no match and unsupported figure interpretation. |
| R07–R08 | `python -B -m unittest discover -s tests -v` | Missing or spoofed identity, wrong scope or edition, stale links and revocation withhold evidence. Authorized full and partial responses match the pinned original. Unauthorized direct and range calls return no PDF bytes. |
| R09 | Local builds and handler invocation | Check dependency boundaries, templates, handler entry points, configuration and size limits. Record the commands actually used below. |
| R10 | Review Git history and the [operator checklist](aws-console-checklist.md) | Only allow-listed synthetic source and documentation go to a private origin. Cloud work remains on hold. |
| R11 | Enable NEAT_GRAPH_TEST=1 with the host suite | Real constraints, repeat projection and typed paths, stale ticket and wrong grant denial. |
| R12 | Enable NEAT_RANK_TEST=1 and run the synthetic routing tests | Compare lexical and E5. Separate validated live routing from mock or disabled outcomes. Never credit a fallback as model success. |

## Evidence log

The initial docs checkpoint defines planned gates. No implementation tests
or AWS acceptance are claimed at this checkpoint. Append observed local
measurements with the implementation revision. Record any CI status
separately. An independent corpus trial remains required.
