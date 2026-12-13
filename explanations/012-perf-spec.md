# 012 — Validate service specifications

## Reproduction

Linux 7.0.0-48-generic x86-64, Intel Core i7-10750H, CPython 3.14.4.
Measured the changes below on parent `4364d44`.
Find the resulting revision with `git log -1 --diff-filter=A -- explanations/012-perf-spec.md`.

- `minikube_py/controlplane/spec.py` at blob `4e818d4856162d46d5df35e62a4844fc93adc7c4`
- `test_spec.py` at blob `781e2656c79decd0c0bb5f0c06dd01865f42d7c8`

`python3 -m unittest -v test_spec test_scheduler` passed four tests including seven malformed inputs. The demo matched the validated fixture. Validation averaged 4.04 µs.

Each iteration checks an already parsed demo dictionary, including its
three command arguments. Work scales with the length of the path, arguments
and keys. The fixed field set and cached regular expressions cost little
additional space for this fixture. There is no disk I/O or network wait.
JSON decoding, execution and persistence are excluded.

[Step-by-step explanation](012-explain-spec.md)


### Reproduce the measurement

Run the following in the repository root. The setup runs before each batch.
Discard one warm-up batch, then time nine batches of 10,000 operations.
The command prints seconds. The recorded samples below use rounded ns.

```sh
python3 -m timeit -v -r 10 -n 10000 -s 'from test_spec import DEMO,validate' 'validate(DEMO)'
```

Batch times in ns were 39773845, 39699842, 39654175, 41269484, 43006062, 41476040, 40243981, 39426044, 39209310.

- Mean = 363,758,783 / 90,000 = **4,041.76 ns/op**.
- Idealized local target = fastest batch / 10,000 = **3,920.93 ns/op**.
  Gap = 120.83 ns/op or 3.08%.
- Practical target = third fastest batch / 10,000 = **3,965.42 ns/op**.
  Gap = 76.35 ns/op or 1.93%.

The ideal scenario sustains the best observed batch without scheduling or
frequency variation. This is an empirical estimate for this code path.
A hardware minimum cannot be inferred from Python bytecode. Three batches
met the practical target. Each gap is mean minus target, divided by the
target for the percentage. Independent longer runs may differ.

### Source and CPython instructions

Read down in bytecode offset order. Each numbered source line precedes its instructions.
These are baseline `dis.get_instructions` results with resolved arguments. Inline caches,
object addresses and exception ranges are omitted. Use `python3 -m dis FILE` for the full listing.

### `minikube_py/controlplane/spec.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import re
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(re)  8 STORE_NAME(re)
  4   def validate(spec):
      10 LOAD_CONST(validate)  12 MAKE_FUNCTION  14 STORE_NAME(validate)  16 LOAD_CONST(None)
      18 RETURN_VALUE
```

#### `validate`

```text
  4   def validate(spec):
      0 RESUME(0)
  5   if not isinstance(spec, dict):
      2 LOAD_GLOBAL(isinstance + NULL)  12 LOAD_FAST_BORROW(spec)  14 LOAD_GLOBAL(dict)
      24 CALL(2)  32 TO_BOOL  40 POP_JUMP_IF_TRUE(to 68)  44 NOT_TAKEN
  6   raise ValueError("expected a JSON object")
      46 LOAD_GLOBAL(ValueError + NULL)  56 LOAD_CONST('expected a JSON object')
      58 CALL(1)  66 RAISE_VARARGS(1)
  7   fields = {"name", "command", "version", "readiness", "replicas", "cpu_pct", "mem_mb"}
      68 BUILD_SET(0)  70 LOAD_CONST(frozenset({'mem_mb', 'version', 'name', 'command', 'readiness', 'replicas', 'cpu_pct'}))
      72 SET_UPDATE(1)  74 STORE_FAST(fields)
  8   if fields != spec.keys():
      76 LOAD_FAST_BORROW_LOAD_FAST_BORROW(fields, spec)  78 LOAD_ATTR(keys + NULL|self)
      98 CALL(0)  106 COMPARE_OP(bool(!=))  110 POP_JUMP_IF_FALSE(to 184)  114 NOT_TAKEN
  9   raise ValueError(f"missing or unknown fields: {fields ^ spec.keys()}")
      116 LOAD_GLOBAL(ValueError + NULL)  126 LOAD_CONST('missing or unknown fields: ')
      128 LOAD_FAST_BORROW_LOAD_FAST_BORROW(fields, spec)  130 LOAD_ATTR(keys + NULL|self)
      150 CALL(0)  158 BINARY_OP(^)  170 FORMAT_SIMPLE  172 BUILD_STRING(2)  174 CALL(1)
      182 RAISE_VARARGS(1)
 10   for key in ("name", "version"):
      184 LOAD_CONST(('name', 'version'))  186 GET_ITER
 10   for key in ("name", "version"):
      188 FOR_ITER(to 376)  192 STORE_FAST(key)
 11   if not isinstance(spec[key], str) or not re.fullmatch(r"[\w.-]{1,64}", spec[key], re.ASCII):
      194 LOAD_GLOBAL(isinstance + NULL)  204 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, key)
      206 BINARY_OP([])  218 LOAD_GLOBAL(str)  228 CALL(2)  236 TO_BOOL  244 POP_JUMP_IF_FALSE(to 354)
      248 NOT_TAKEN  250 LOAD_GLOBAL(re)  260 LOAD_ATTR(fullmatch)  280 PUSH_NULL  282 LOAD_CONST('[\\w.-]{1,64}')
      284 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, key)  286 BINARY_OP([])  298 LOAD_GLOBAL(re)
      308 LOAD_ATTR(ASCII)  328 CALL(3)  336 TO_BOOL  344 POP_JUMP_IF_FALSE(to 354)
      348 NOT_TAKEN  350 JUMP_BACKWARD(to 188)
 12   raise ValueError(key)
      354 LOAD_GLOBAL(ValueError + NULL)  364 LOAD_FAST_BORROW(key)  366 CALL(1)  374 RAISE_VARARGS(1)
 10   for key in ("name", "version"):
      376 END_FOR  378 POP_ITER
 13   args = spec["command"]
      380 LOAD_FAST_BORROW(spec)  382 LOAD_CONST('command')  384 BINARY_OP([])  396 STORE_FAST(args)
 14   if not isinstance(args, list) or not args:
      398 LOAD_GLOBAL(isinstance + NULL)  408 LOAD_FAST_BORROW(args)  410 LOAD_GLOBAL(list)
      420 CALL(2)  428 TO_BOOL  436 POP_JUMP_IF_FALSE(to 458)  440 NOT_TAKEN  442 LOAD_FAST_BORROW(args)
      444 TO_BOOL  452 POP_JUMP_IF_TRUE(to 480)  456 NOT_TAKEN
 15   raise ValueError("command must be a nonempty argument list")
      458 LOAD_GLOBAL(ValueError + NULL)  468 LOAD_CONST('command must be a nonempty argument list')
      470 CALL(1)  478 RAISE_VARARGS(1)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      480 LOAD_GLOBAL(all)  490 COPY(1)  492 LOAD_COMMON_CONSTANT(<built-in function all>)
      494 IS_OP(is)  496 POP_JUMP_IF_FALSE(to 556)  500 NOT_TAKEN  502 POP_TOP  504 LOAD_CONST(<genexpr>)
      506 MAKE_FUNCTION  508 LOAD_FAST_BORROW(args)  510 GET_ITER  512 CALL(0)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      520 FOR_ITER(to 548)  524 TO_BOOL  532 POP_JUMP_IF_FALSE(to 542)  536 NOT_TAKEN
      538 JUMP_BACKWARD(to 520)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      542 POP_ITER  544 LOAD_CONST(False)  546 JUMP_FORWARD(to 582)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      548 END_FOR  550 POP_ITER  552 LOAD_CONST(True)  554 JUMP_FORWARD(to 582)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      556 PUSH_NULL  558 LOAD_CONST(<genexpr>)  560 MAKE_FUNCTION  562 LOAD_FAST_BORROW(args)
      564 GET_ITER  566 CALL(0)  574 CALL(1)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      582 TO_BOOL  590 POP_JUMP_IF_FALSE(to 626)  594 NOT_TAKEN  596 LOAD_FAST_BORROW(args)
      598 LOAD_SMALL_INT(0)  600 BINARY_OP([])  612 TO_BOOL  620 POP_JUMP_IF_TRUE(to 648)
      624 NOT_TAKEN
 17   raise ValueError("invalid command argument")
      626 LOAD_GLOBAL(ValueError + NULL)  636 LOAD_CONST('invalid command argument')
      638 CALL(1)  646 RAISE_VARARGS(1)
 18   path = spec["readiness"]
      648 LOAD_FAST_BORROW(spec)  650 LOAD_CONST('readiness')  652 BINARY_OP([])  664 STORE_FAST(path)
 19   if not isinstance(path, str) or not re.fullmatch(r"/[!-~]*", path):
      666 LOAD_GLOBAL(isinstance + NULL)  676 LOAD_FAST_BORROW(path)  678 LOAD_GLOBAL(str)
      688 CALL(2)  696 TO_BOOL  704 POP_JUMP_IF_FALSE(to 768)  708 NOT_TAKEN  710 LOAD_GLOBAL(re)
      720 LOAD_ATTR(fullmatch)  740 PUSH_NULL  742 LOAD_CONST('/[!-~]*')  744 LOAD_FAST_BORROW(path)
      746 CALL(2)  754 TO_BOOL  762 POP_JUMP_IF_TRUE(to 790)  766 NOT_TAKEN
 20   raise ValueError("invalid probe path")
      768 LOAD_GLOBAL(ValueError + NULL)  778 LOAD_CONST('invalid probe path')  780 CALL(1)
      788 RAISE_VARARGS(1)
 21   for key, low, high in (("replicas", 0, 1000), ("cpu_pct", 1, 100), ("mem_mb", 1, 65536)):
      790 LOAD_CONST((('replicas', 0, 1000), ('cpu_pct', 1, 100), ('mem_mb', 1, 65536)))
      792 GET_ITER
 21   for key, low, high in (("replicas", 0, 1000), ("cpu_pct", 1, 100), ("mem_mb", 1, 65536)):
      794 FOR_ITER(to 944)  798 UNPACK_SEQUENCE(3)  802 STORE_FAST_STORE_FAST(key, low)
      804 STORE_FAST(high)
 22   if type(spec[key]) is not int or not low <= spec[key] <= high:
      806 LOAD_GLOBAL(type + NULL)  816 LOAD_FAST_BORROW_LOAD_FAST_BORROW(spec, key)
      818 BINARY_OP([])  830 CALL(1)  838 LOAD_GLOBAL(int)  848 IS_OP(is not)  850 POP_JUMP_IF_TRUE(to 906)
      854 NOT_TAKEN  856 LOAD_FAST_BORROW_LOAD_FAST_BORROW(low, spec)  858 LOAD_FAST_BORROW(key)
      860 BINARY_OP([])  872 SWAP(2)  874 COPY(2)  876 COMPARE_OP(bool(<=))  880 POP_JUMP_IF_FALSE(to 904)
      884 NOT_TAKEN  886 LOAD_FAST_BORROW(high)  888 COMPARE_OP(bool(<=))  892 POP_JUMP_IF_FALSE(to 902)
      896 NOT_TAKEN  898 JUMP_BACKWARD(to 794)
 22   if type(spec[key]) is not int or not low <= spec[key] <= high:
      902 JUMP_FORWARD(to 906)
 22   if type(spec[key]) is not int or not low <= spec[key] <= high:
      904 POP_TOP
 23   raise ValueError(f"{key} must be an integer from {low} to {high}")
      906 LOAD_GLOBAL(ValueError + NULL)  916 LOAD_FAST_BORROW(key)  918 FORMAT_SIMPLE
      920 LOAD_CONST(' must be an integer from ')  922 LOAD_FAST_BORROW(low)  924 FORMAT_SIMPLE
      926 LOAD_CONST(' to ')  928 LOAD_FAST_BORROW(high)  930 FORMAT_SIMPLE  932 BUILD_STRING(5)
      934 CALL(1)  942 RAISE_VARARGS(1)
 21   for key, low, high in (("replicas", 0, 1000), ("cpu_pct", 1, 100), ("mem_mb", 1, 65536)):
      944 END_FOR  946 POP_ITER
 24   return spec
      948 LOAD_FAST_BORROW(spec)  950 RETURN_VALUE
```

#### `validate.<locals>.<genexpr>`

```text
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      0 RETURN_GENERATOR  2 POP_TOP  4 RESUME(0)  6 LOAD_FAST(.0)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      8 FOR_ITER(to 80)  12 STORE_FAST(arg)  14 LOAD_GLOBAL(isinstance + NULL)  24 LOAD_FAST_BORROW(arg)
      26 LOAD_GLOBAL(str)  36 CALL(2)  44 COPY(1)  46 TO_BOOL  54 POP_JUMP_IF_FALSE(to 70)
      58 NOT_TAKEN  60 POP_TOP  62 LOAD_CONST('\x00')  64 LOAD_FAST_BORROW(arg)  66 CONTAINS_OP(not in)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      70 YIELD_VALUE(0)  72 RESUME(5)  74 POP_TOP  76 JUMP_BACKWARD(to 8)
 16   if not all(isinstance(arg, str) and "\0" not in arg for arg in args) or not args[0]:
      80 END_FOR  82 POP_ITER  84 LOAD_CONST(None)  86 RETURN_VALUE
  -   (compiler-generated)
      88 CALL_INTRINSIC_1(INTRINSIC_STOPITERATION_ERROR)  90 RERAISE(1)
```

### `test_spec.py`

#### `<module>`

```text
  -   (compiler-generated)
      0 RESUME(0)
  1   import unittest
      2 LOAD_SMALL_INT(0)  4 LOAD_CONST(None)  6 IMPORT_NAME(unittest)  8 STORE_NAME(unittest)
  3   from minikube_py.controlplane.spec import validate
      10 LOAD_SMALL_INT(0)  12 LOAD_CONST(('validate',))  14 IMPORT_NAME(minikube_py.controlplane.spec)
      16 IMPORT_FROM(validate)  18 STORE_NAME(validate)  20 POP_TOP
  5   DEMO = dict(name="demo", version="v1", replicas=3, cpu_pct=25, mem_mb=64,
      22 LOAD_NAME(dict)  24 PUSH_NULL  26 LOAD_CONST('demo')  28 LOAD_CONST('v1')  30 LOAD_SMALL_INT(3)
      32 LOAD_SMALL_INT(25)  34 LOAD_SMALL_INT(64)
  6   command=["python3", "-m", "minikube_py.demo_svc.worker"], readiness="/")
      36 BUILD_LIST(0)  38 LOAD_CONST(('python3', '-m', 'minikube_py.demo_svc.worker'))
      40 LIST_EXTEND(1)  42 LOAD_CONST('/')
  5   DEMO = dict(name="demo", version="v1", replicas=3, cpu_pct=25, mem_mb=64,
      44 LOAD_CONST(('name', 'version', 'replicas', 'cpu_pct', 'mem_mb', 'command', 'readiness'))
      46 CALL_KW(7)  54 STORE_NAME(DEMO)
  9   class SpecTest(unittest.TestCase):
      56 LOAD_BUILD_CLASS  58 PUSH_NULL  60 LOAD_CONST(SpecTest)  62 MAKE_FUNCTION  64 LOAD_CONST('SpecTest')
      66 LOAD_NAME(unittest)  68 LOAD_ATTR(TestCase)  88 CALL(3)  96 STORE_NAME(SpecTest)
      98 LOAD_CONST(None)  100 RETURN_VALUE
```

#### `SpecTest`

```text
  -   (compiler-generated)
      0 MAKE_CELL(__classdict__)
  9   class SpecTest(unittest.TestCase):
      2 RESUME(0)  4 LOAD_NAME(__name__)  6 STORE_NAME(__module__)  8 LOAD_CONST('SpecTest')
      10 STORE_NAME(__qualname__)  12 LOAD_SMALL_INT(9)  14 STORE_NAME(__firstlineno__)
      16 LOAD_LOCALS  18 STORE_DEREF(__classdict__)
 10   def test_scale_to_zero(self):
      20 LOAD_CONST(test_scale_to_zero)  22 MAKE_FUNCTION  24 STORE_NAME(test_scale_to_zero)
 13   def test_rejected_fields(self):
      26 LOAD_CONST(test_rejected_fields)  28 MAKE_FUNCTION  30 STORE_NAME(test_rejected_fields)
      32 LOAD_CONST(())  34 STORE_NAME(__static_attributes__)  36 LOAD_FAST_BORROW(__classdict__)
      38 STORE_NAME(__classdictcell__)  40 LOAD_CONST(None)  42 RETURN_VALUE
```

#### `SpecTest.test_scale_to_zero`

```text
 10   def test_scale_to_zero(self):
      0 RESUME(0)
 11   self.assertEqual(validate(dict(DEMO, replicas=0))["replicas"], 0)
      2 LOAD_FAST_BORROW(self)  4 LOAD_ATTR(assertEqual + NULL|self)  24 LOAD_GLOBAL(validate + NULL)
      34 LOAD_GLOBAL(dict + NULL)  44 LOAD_GLOBAL(DEMO)  54 LOAD_SMALL_INT(0)  56 LOAD_CONST(('replicas',))
      58 CALL_KW(2)  66 CALL(1)  74 LOAD_CONST('replicas')  76 BINARY_OP([])  88 LOAD_SMALL_INT(0)
      90 CALL(2)  98 POP_TOP  100 LOAD_CONST(None)  102 RETURN_VALUE
```

#### `SpecTest.test_rejected_fields`

```text
 13   def test_rejected_fields(self):
      0 RESUME(0)
 14   for key, value in [("replicas", True), ("cpu_pct", -1), ("mem_mb", 0),
      2 LOAD_CONST(('replicas', True))  4 LOAD_CONST(('cpu_pct', -1))  6 LOAD_CONST(('mem_mb', 0))
 15   ("command", "ls"), ("command", ["bad\0arg"]),
      8 LOAD_CONST(('command', 'ls'))  10 LOAD_CONST('command')  12 LOAD_CONST('bad\x00arg')
      14 BUILD_LIST(1)  16 BUILD_TUPLE(2)
 16   ("readiness", "/\r\n"), ("typo", 1)]:
      18 LOAD_CONST(('readiness', '/\r\n'))  20 LOAD_CONST(('typo', 1))
 14   for key, value in [("replicas", True), ("cpu_pct", -1), ("mem_mb", 0),
      22 BUILD_TUPLE(7)  24 GET_ITER
 14   for key, value in [("replicas", True), ("cpu_pct", -1), ("mem_mb", 0),
      26 FOR_ITER(to 226)  30 UNPACK_SEQUENCE(2)  34 STORE_FAST_STORE_FAST(key, value)
 17   with self.subTest(key=key), self.assertRaises(ValueError):
      36 LOAD_FAST_BORROW(self)  38 LOAD_ATTR(subTest + NULL|self)  58 LOAD_FAST_BORROW(key)
      60 LOAD_CONST(('key',))  62 CALL_KW(1)  70 COPY(1)  72 LOAD_SPECIAL(__exit__)
      74 SWAP(2)  76 SWAP(3)  78 LOAD_SPECIAL(__enter__)  80 CALL(0)  88 POP_TOP  90 LOAD_FAST_BORROW(self)
      92 LOAD_ATTR(assertRaises + NULL|self)  112 LOAD_GLOBAL(ValueError)  122 CALL(1)
      130 COPY(1)  132 LOAD_SPECIAL(__exit__)  134 SWAP(2)  136 SWAP(3)  138 LOAD_SPECIAL(__enter__)
      140 CALL(0)  148 POP_TOP
 18   validate({**DEMO, key: value})
      150 LOAD_GLOBAL(validate + NULL)  160 BUILD_MAP(0)  162 LOAD_GLOBAL(DEMO)  172 DICT_UPDATE(1)
      174 LOAD_FAST_BORROW_LOAD_FAST_BORROW(key, value)  176 BUILD_MAP(1)  178 DICT_UPDATE(1)
      180 CALL(1)  188 POP_TOP
 17   with self.subTest(key=key), self.assertRaises(ValueError):
      190 LOAD_CONST(None)  192 LOAD_CONST(None)  194 LOAD_CONST(None)  196 CALL(3)
      204 POP_TOP
 17   with self.subTest(key=key), self.assertRaises(ValueError):
      206 LOAD_CONST(None)  208 LOAD_CONST(None)  210 LOAD_CONST(None)  212 CALL(3)
      220 POP_TOP  222 JUMP_BACKWARD(to 26)
 14   for key, value in [("replicas", True), ("cpu_pct", -1), ("mem_mb", 0),
      226 END_FOR  228 POP_ITER  230 LOAD_CONST(None)  232 RETURN_VALUE
 17   with self.subTest(key=key), self.assertRaises(ValueError):
      234 PUSH_EXC_INFO  236 WITH_EXCEPT_START  238 TO_BOOL  246 POP_JUMP_IF_TRUE(to 254)
      250 NOT_TAKEN  252 RERAISE(2)
 17   with self.subTest(key=key), self.assertRaises(ValueError):
      254 POP_TOP  256 POP_EXCEPT  258 POP_TOP  260 POP_TOP  262 POP_TOP  264 JUMP_BACKWARD_NO_INTERRUPT(to 206)
  -   (compiler-generated)
      266 COPY(3)  268 POP_EXCEPT  270 RERAISE(1)
 17   with self.subTest(key=key), self.assertRaises(ValueError):
      272 PUSH_EXC_INFO  274 WITH_EXCEPT_START  276 TO_BOOL  284 POP_JUMP_IF_TRUE(to 292)
      288 NOT_TAKEN  290 RERAISE(2)
 17   with self.subTest(key=key), self.assertRaises(ValueError):
      292 POP_TOP  294 POP_EXCEPT  296 POP_TOP  298 POP_TOP  300 POP_TOP  302 JUMP_BACKWARD(to 26)
  -   (compiler-generated)
      306 COPY(3)  308 POP_EXCEPT  310 RERAISE(1)
```
