"""Offline LIB-05 example. Run from a reviewed Crust checkout."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from compiler import interp, ir
from compiler.codegen_py import generate_python
from compiler.version import __version__, compiler_sha256

MAX = (1 << 64) - 1
LABEL = ("name", "symbol", "uri")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def fields(record, keys):
    require(type(record) is dict and set(record) == set(keys), "unexpected fields")
    require(all(type(record[k]) is str for k in keys), "expected strings")
    return tuple(record[k] for k in keys)


def units(call, row):
    amount = row["supply"]
    places = row.get("decimals", 0)
    for n in (amount, places):
        require(type(n) is int and 0 <= n <= MAX, "expected u64")
    kind = call("scale_kind", "decimals" in row, places)
    if kind == "unknown":
        return None
    if kind == "whole":
        return str(amount)
    digits = []
    for _ in range(places):
        digits.append(str(call("last_digit", amount)))
        amount = call("drop_place", amount)
    return str(amount) + "." + "".join(reversed(digits))


def catalog(call, rows):
    result = {}
    for row in rows:
        mint, *label = fields(row["token"], ("mint", *LABEL))
        require(mint and not any(call("same_mint", mint, key) for key in result),
                "empty or repeated mint")
        status = "unavailable"
        if "launch" in row:
            status = call("launch_label", *label, *fields(row["launch"], LABEL))
        stage = "unavailable"
        if "model" in row:
            model = row["model"]
            require(type(model) is dict and set(model) == {"complete", "migrated"}
                    and all(type(v) is bool for v in model.values()), "expected flags")
            stage = call("model_stage", model["complete"], model["migrated"])
        result[mint] = dict(mint=mint, symbol=label[1], launch=status,
                            stage=stage, units=units(call, row))
    return result


def check(call, trap, rows):
    observed = catalog(call, rows)
    require(list(observed.values()) == [row["expected"] for row in rows],
            "display fixture mismatch")
    # Independent oracle: insert the point directly into the base-ten string.
    checks = 0
    for amount in (0, 1, 10, 105, 2**53 + 1, MAX):
        for places in range(256):
            digits = str(amount).zfill(places + 1)
            expected = (digits[:-places] + "." + digits[-places:]) if places else digits
            actual = units(call, dict(supply=amount, decimals=places))
            require(actual == expected, (amount, places, actual, expected))
            checks += 1

    first = rows[0]
    for key in LABEL:
        changed = dict(first, launch={**first["launch"], key: "changed"})
        require(catalog(call, [changed])[first["token"]["mint"]]["launch"] == "different",
                "ignored launch " + key)
    invalid = [
        ([dict(first, model={"complete": False, "migrated": True})],
         trap, "migration before completion"),
        ([dict(first, model={"complete": 1, "migrated": True})], ValueError, "expected flags"),
        ([first, first], ValueError, "empty or repeated mint"),
        ([dict(first, token={**first["token"], "mint": ""})], ValueError, "empty or repeated mint"),
        ([dict(first, decimals=256)], trap, "outside u8"),
        ([dict(first, decimals=None)], ValueError, "expected u64"),
        ([dict(first, decimals=False)], ValueError, "expected u64"),
        ([dict(first, supply=MAX + 1)], ValueError, "expected u64"),
        ([dict(first, supply=-1)], ValueError, "expected u64"),
        ([dict(first, launch={"symbol": "INK"})], ValueError, "unexpected fields"),
    ]
    for bad, error, message in invalid:
        try:
            catalog(call, bad)
        except error as exc:
            require(str(exc) == message, str(exc))
        else:
            raise ValueError("accepted invalid fixture: " + message)
    return dict(display=observed, scale_checks=checks, label_mutations=len(LABEL),
                rejected=len(invalid))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def replay():
    source = (HERE / "metadata.crust").read_bytes()
    fixtures = (HERE / "fixtures.json").read_bytes()
    rows = json.loads(fixtures)
    module = interp.load_module(source.decode("utf-8"))
    typed = ir.dumps(ir.lower_module(module, {}))
    generated = generate_python(module, {})
    # Only the compiler output for the adjacent reviewed function module runs.
    ns = {"__name__": "lib05", "__builtins__": {
        "__build_class__": __build_class__, "Exception": Exception}}
    exec(compile(generated, "<lib05>", "exec"), ns)
    reference = check(lambda fn, *args: interp.call(module, fn, *args), interp.CrustTrap, rows)
    compiled = check(lambda fn, *args: ns[fn](*args), ns["CrustTrap"], rows)
    require(reference == compiled, "backend mismatch")
    return {
        "schema": "lib05/1", "crust": __version__,
        "sha256": {"compiler": compiler_sha256(), "metadata.crust": digest(source),
                   "fixtures.json": digest(fixtures), "replay.py": digest(Path(__file__).read_bytes()),
                   "ir": digest(typed.encode()), "python": digest(generated.encode())},
        "passed": ["interpreter", "generated Python"], "per_backend": reference,
        "not_run": ["wire codecs", "program execution", "network"],
    }


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
