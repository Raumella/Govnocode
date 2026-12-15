import unittest
from pathlib import Path
from govno import compile_source, Machine, Fault

ROOT=Path(__file__).resolve().parents[1]

def run(src, inputs=()):
    out=[]; it=iter(inputs)
    Machine(compile_source(src),stdin=lambda:next(it),stdout=out.append).run()
    return out

class TestGovnocode(unittest.TestCase):
    def test_examples(self):
        for name,expected in [('hello',['Hello World']),('factorial',['120']),('loop',list(map(str,range(10)))),('arrays',['99','[99, 20, 30]'])]:
            with self.subTest(name=name): self.assertEqual(run((ROOT/'examples'/f'{name}.govno').read_text()),expected)
    def test_fizzbuzz(self):
        out=run((ROOT/'examples/fizzbuzz.govno').read_text()); self.assertEqual(len(out),100); self.assertEqual(out[:15],['1','2','Fizz','4','Buzz','Fizz','7','8','Fizz','Buzz','11','Fizz','13','14','FizzBuzz'])
    def test_static_type(self):
        with self.assertRaises(Fault): compile_source('#%# _ ><>< "bad";;;')
    def test_dead_branch_checked(self):
        with self.assertRaises(Fault): compile_source('??> (?!) [[{{ #%# _ ><>< "bad";;; }}]]')
    def test_mixed_ops(self):
        with self.assertRaises(Fault): compile_source('>>> 1 @+@ 2 @*@ 3;;;')
        self.assertEqual(run('>>> 1 @+@ (2 @*@ 3);;;'),['7'])
    def test_negative_index(self):
        with self.assertRaises(Fault): run('#%#[] _ ><>< [1];;; >>> _[@-@1];;;')
    def test_input_cast(self): self.assertEqual(run('#%# _ ><>< <<<(#%#);;; >>> %#%(_);;;', ['42']),['42'])
    def test_no_return(self):
        with self.assertRaises(Fault): compile_source('#%# _ () [[{{ >>> 1;;; }}]]')
    def test_division(self): self.assertEqual(run('>>> (@-@7) @/@ 3;;; >>> (@-@7) @%@ 3;;;'),['-2','-1'])
    def test_short_circuit(self): self.assertEqual(run('>>> ?! @&@ ((1 @/@ 0) ?!?! 0);;;'),['?!'])
    def test_empty_array(self): self.assertEqual(run('#%#[] _ ><>< [];;; >>> _;;;'),['[]'])
    def test_comments(self): self.assertEqual(run('// hello\n>>> "//";;;'),['//'])
    def test_scope(self):
        with self.assertRaises(Fault): compile_source('??> (!?) [[{{ #%# _ ><>< 1;;; }}]] >>> _;;;')
    def test_unknown_symbol(self):
        with self.assertRaises(Fault): compile_source('print 1;;;')

if __name__=='__main__': unittest.main()
