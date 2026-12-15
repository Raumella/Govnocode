# Govnocode 💩

[Документация на русском](README.ru.md)

**Because programming wasn't painful enough.**

Govnocode is an esoteric, statically typed programming language with intentionally hostile punctuation-only syntax and predictable semantics. Your suffering is deterministic.

## Quick start

Requires Python 3.10+; no third-party dependencies.

```sh
python3 govno.py examples/hello.govno
python3 govno.py examples/factorial.govno
python3 govno.py --check examples/fizzbuzz.govno
python3 -m unittest discover -s tests -v
```

Optional installation: `pipx install .` or `pip install .` in a virtual environment. Then run `govno examples/hello.govno`.

## Hello World

```text
%#% _ ><>< "Hello World";;;
>>> (_);;;
```

## Factorial

```text
#%# _____ (#%# _) [[{{
    ??> (_ @<=@ 1) [[{{
        <!!< 1;;;
    }}]]
    <!!< _ @*@ _____(_ @-@ 1);;;
}}]]
>>> (_____(5));;;
```

Output: `120`. The interpreter does not hate mathematics. Only you.

## Syntax cheat sheet

| Syntax | Meaning |
|---|---|
| `#%#`, `%#%`, `%%%` | integer, string, boolean |
| `!?`, `?!` | true, false |
| `_`, `__`, `___`, … | identifiers |
| `><><` | assignment |
| `;;;` | statement terminator |
| `[[{{` / `}}]]` | block delimiters |
| `??>` / `<??` | if / else |
| `~?~` | while |
| `<!!<` | return |
| `>>>` / `<<<(type)` | print / input |
| `@+@`, `@-@`, `@*@`, `@/@`, `@%@` | arithmetic |
| `@<@`, `@<=@`, `@>@`, `@>=@` | ordering |
| `?!?!`, `!?!?` | equality / inequality |
| `@&@`, `@\|@`, `!!` | and / or / not |
| `//` | optional line comment |
| `#%#[]`, `[1, 2]`, `_[0]` | array type, literal, indexing |

See [language specification](SPEC.md) and [examples](examples/).

## Status: 0.1.0

Lexer, parser, static type checker and AST interpreter. Functions, recursion, conditionals, loops, mutable arrays, input/output and explicit casts are implemented. Structures, modules, native compilation and editor integration are future work.

Pull requests are welcome. Readability improvements to the implementation are encouraged; readability improvements to the language are suspicious.
