# Display a fictional token catalog offline (LIB-05)

Two tokens use the symbol INK. The first has 105 whole units. The second
has the same raw supply, but its precision is missing. Keying by symbol
would lose a record. Defaulting missing precision to zero would invent a
display amount. See [the four inputs and expected views](fixtures.json).

## Replay

Use Python 3.10+ and a reviewed checkout, from the repository root.
The runner uses the standard library and the in-tree compiler only.
It executes the Python generated from the adjacent Crust module.

```sh
d=examples/lib05-metadata
out=$(mktemp)
python3 -I -B "$d/replay.py" > "$out" && cmp "$d/receipt.json" "$out"
```

The [receipt](receipt.json) was made with Python 3.12.16 and Crust 0.1.0
on base `2c8065607438c564f9cbee0da62d4b56a1306f02`. It binds the inputs,
runner, compiler sources, typed IR and generated Python by SHA-256.
A compiler change can change the receipt even when displays agree.
The hashes describe this local run. They do not attest to remote sources.

## Reading the example

Each row is a projection in one fictional namespace. The caller pairs
the launch label with the token. The fixture's `expected` object is
used only for comparison. This shape is deliberately different from an
instruction, account layout or SDK payload.

| Input | Interpretation and boundary |
| --- | --- |
| `token` | Nonempty unique mint label plus name, symbol and URI strings. Mint labels stand in for addresses. No address validation or URI fetching. |
| `supply`, optional `decimals` | Unsigned 64-bit base units. A present scale is a u8. Crust drops one digit at a time so the host can render a fixed-point string without floats. Omission in this projection gives JSON null. The actual Mint field is mandatory. Explicit null is invalid input. |
| Optional `launch` | Compare name, symbol and URI exactly. Missing yields `unavailable`. A difference is observable and does not say which source is correct. Shared fields do not imply a shared storage format. |
| Optional `model` | Two synthetic PUMP-02 flags. Completion alone gives `complete`. Migration requires completion. This annotation is separate from both label agreement and token precision. |

[metadata.crust](metadata.crust) provides the typed predicates, classifications
and decimal operations. [replay.py](replay.py) handles JSON, checks the
host types and assembles the strings. The runner checks the interpreter
and generated Python separately against hand-written expectations. For
each backend it also compares six raw amounts at every u8 precision with
an independent decimal-point insertion oracle (1,536 comparisons), changes
each launch field separately, and requires ten specific refusals, including
a duplicate mint and migration before completion. A failed check stops
the run before it prints a receipt. The backends share a compiler frontend.

## Sources and rights

- [SPL TokenMetadata 1.0.1](https://docs.rs/spl-token-metadata-interface/1.0.1/spl_token_metadata_interface/state/struct.TokenMetadata.html)
  ([Apache-2.0](https://docs.rs/crate/spl-token-metadata-interface/1.0.1/source/Cargo.toml)):
  mint, name, symbol and URI only. Update authority and additional metadata are omitted.
- [SPL Mint 2.0.0](https://docs.rs/spl-token-interface/2.0.0/spl_token_interface/state/struct.Mint.html)
  ([Apache-2.0](https://docs.rs/crate/spl-token-interface/2.0.0/source/Cargo.toml)):
  supply and decimals only. Scaled UI extensions and interest are outside this example.
- [Pump program documentation](https://github.com/pump-fun/pump-public-docs/blob/e244b35ba70864c029411e81ed1bbd4dee4d2926/docs/PUMP_PROGRAM_README.md),
  instruction `create`, display fields only. This uses the documentation pin
  recorded in both Crust studies below. No redistribution license assumed.
  The label comparison is an original exercise, with no claim of IDL conformance.
- [#648 / PR #681](https://github.com/Solizardking/Crust/pull/681)
  (`4fea9e1edacb1ae98bb2b275ddf7877e35d9765c`) covers synthetic quote
  rounding. Its reserve ratios and fees supply no token decimals here.
  [#649 / PR #695](https://github.com/Solizardking/Crust/pull/695)
  (`8a1003feadfc50073034363c22b17a259b1753dd`) supplies the distinction
  between complete and migrated in its fictional bookkeeping model.
  This example neither imports those PRs nor repeats their accounting.

All examples, fixtures and checks here are original, AI-assisted and
covered by the repository's Apache-2.0 example terms. External sources
are references only. No third-party code or datasets are bundled.
No live data, signing, deployment, transactions, wire decoding, trading
or program execution. This is a local display check, not a protocol proof.
