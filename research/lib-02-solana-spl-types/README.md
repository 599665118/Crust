# LIB-02: Solana core and SPL types library

Pure local, offline serializers for documented public Solana/SPL data
representations. No transaction builder, signing, broadcasting, network,
funds, or production changes. All fixtures are synthetic.

## Contents
- `solana_spl_types.py` — original stdlib-only Python: base58 pubkey
  (32 bytes), lamports↔SOL exact decimal strings, SPL token amount
  format/parse by decimals, strict u64 little-endian, `COption<Pubkey>`,
  SPL Mint (82 bytes) and SPL Token Account (165 bytes) pack/unpack.
- `test_solana_spl_types.py` — 8 unit tests incl. negative controls
  (invalid base58, wrong lengths, overflow, bad COption tag, excess
  decimal places). A 7-byte u64 field fails; it is never padded.
- `../../stdlib/solana_types.crust` — native Crust unit/length helpers
  mirroring `stdlib/amounts.crust` style (not compiler-run in this PR).

## Layouts (offsets)
Mint (82): mint_authority COption 0..36, supply u64 LE 36..44,
decimals u8 44, is_initialized u8 45, freeze_authority COption 46..82.
Token Account (165): mint 0..32, owner 32..64, amount u64 LE 64..72,
delegate COption 72..108, state u8 108, is_native COption<u64> 109..121,
delegated_amount u64 LE 121..129, close_authority COption 129..165.
COption tag is u32 LE: 0=None, 1=Some; other tags are rejected.

## Official source references (accessed 2026-12-28)
- Solana documentation, lamports/SOL and accounts:
  https://solana.com/docs/core/accounts (1 SOL = 1,000,000,000 lamports;
  account address is a 32-byte value displayed base58).
- Solana Program Library, SPL Token program documentation:
  https://spl.solana.com/token (Mint / Token Account state).
- SPL Token source, `token/program/src/state.rs` (Mint LEN 82,
  Account LEN 165), solana-program-library repository:
  https://github.com/solana-labs/solana-program-library
  Provenance: layouts are public documented facts; all code here is
  original, no third-party code copied. Crust licence: Apache 2.0.

## Reproduce
```
cd research/lib-02-solana-spl-types
python3 -m unittest -v test_solana_spl_types.py
```
Exact result: `Ran 8 tests ... OK`. Example: raw amount 258 packs to
little-endian hex `0201000000000000`; zero pubkey base58 is
`11111111111111111111111111111111`; 1,500,000,000 lamports = `1.5` SOL.
See `receipt.json` for SHA-256 of each delivered file.

## Scope and limitations
Classic SPL Token layouts only; Token-2022 extensions are out of scope
(their base 82/165-byte prefixes match, extension data is not parsed).
Decimals accepted 0..18 for display helpers. This is educational local
serialization, not a deployed-code or on-chain correctness guarantee.

AI-assisted (Muse), disclosed; independently verified locally.
Signed-off-by: franklin52448-max <franklin52448@gmail.com>
