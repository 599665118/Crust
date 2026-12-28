"""Ordinary fixed-array function-module conformance; no network or deployment."""
from pathlib import Path
import unittest
from compiler import interp
from compiler.codegen_py import generate_python
from compiler.parser import parse_source
from compiler.typecheck import check_module
from compiler.ir import lower_module
from compiler.errors import CompileError

SOURCE = Path(__file__).with_name('inert_record.crust').read_text()

class Arrays(unittest.TestCase):
    def test_ordinary(self):
        m = interp.load_module(SOURCE)
        env = {}
        exec(generate_python(m, {}), env)
        for i in range(256):
            record = (i, 2, 3)
            for fn, args, expect in [('label',(i,2,3),record),('field',(record,0),i),('first',(i,2,3),i),('identical',(record,record),True)]:
                self.assertEqual(interp.call(m, fn, *args), expect)
                self.assertEqual(env[fn](*args), expect)

    def test_typed_ir(self):
        m = parse_source(SOURCE)
        ir = lower_module(m, check_module(m))
        self.assertEqual(ir['functions'][0]['returns'], '[u8;3]')
        self.assertEqual(ir['functions'][0]['body']['tail']['kind'], 'byte_array')
        self.assertEqual(ir['functions'][1]['body']['tail']['kind'], 'byte_index')

    def test_annotation_and_length(self):
        m = interp.load_module('fn f() -> [u8;2] { let a: [u8;2] = [1, 2]; a }')
        self.assertEqual(interp.call(m, 'f'), (1,2))
        with self.assertRaises(CompileError):
            interp.load_module('fn f() -> [u8;2] { [1] }')

if __name__ == '__main__':
    unittest.main()
