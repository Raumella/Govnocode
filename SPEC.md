# Govnocode 0.1 language specification

## Lexical rules

Source is UTF-8. Tokens are read left-to-right using longest match. Whitespace separates tokens and is otherwise ignored. `//` comments run to the end of the line, except inside strings. Identifiers consist of one or more underscores. The number of underscores is significant. Decimal integer literals are unsigned; `@-@` in prefix position is negation. Strings use JSON-style double-quoted literals. Boolean literals are `!?` (true) and `?!` (false).

## Statements and expressions

```ebnf
program   = { function | statement } ;
function  = type, name, "(", [ parameter, { ",", parameter } ], ")", block ;
parameter = type, name ;
type      = ( "#%#" | "%#%" | "%%%" ), { "[", "]" } ;
block     = "[[{{", { statement }, "}}]]" ;
statement = type, name, "><><", expr, ";;;"
          | name, { "[", expr, "]" }, "><><", expr, ";;;"
          | "??>", "(", expr, ")", block, [ "<??", block ]
          | "~?~", "(", expr, ")", block
          | ">>>", expr, ";;;"
          | "<!!<", expr, ";;;" ;
expr      = atom, { binary_operator, atom } ;
```

An atom is a literal, identifier, function call, array literal, parenthesized expression, explicit scalar conversion, typed input, or prefix operation. Index suffixes can follow atoms. At any one expression nesting level only one distinct binary operator is permitted; repetitions associate left-to-right. Mixed operators require parentheses. Prefix operators bind to their operand atom.

## Types and scope

- Types are integers (arbitrary precision subject to host limits), strings, booleans, and fixed-length mutable homogeneous arrays, including nested arrays. Arrays have zero-based indexing. Negative and out-of-bounds indices are runtime errors.
- There are no implicit conversions. The entire AST, including unreachable branches, is type-checked before execution. Empty array literals require a contextual array type.
- Declarations require an initializer. Variables cannot change their declared type. Blocks have lexical scope; assignments search enclosing blocks. Redeclaration in the same scope fails, shadowing in a nested scope is allowed.
- Function names have a separate namespace. Functions are declared at top level; forward calls and recursion are allowed. Parameters and return values are statically typed. Functions cannot access top-level variables directly. Every function must have a return on all syntactically recognized paths (loops are not assumed to return).
- Scalars are passed by value; arrays are shared by reference on assignment and function calls. Array equality compares contents.

## Operations

Arithmetic and order comparisons require integers. Addition also accepts two strings and concatenates them. Integer division truncates toward zero; remainder is a - (a / b) * b. Division by zero fails. Equality and inequality require matching types. Boolean conjunction and disjunction short-circuit. Prefix `!!` negates a boolean; prefix `@-@` negates an integer.

Explicit scalar conversions use `#%#(expr)`, `%#%(expr)`, `%%%(expr)`. Integer conversion accepts decimal strings and booleans. String conversion formats integers and boolean tokens. Boolean conversion accepts integers (zero false, nonzero true), booleans and exact strings `!?`/`?!`. Invalid conversions fail. Typed input `<<<(#%#)` reads a line and converts it using the same rules. `>>> expr;;;` prints a value followed by a newline. Boolean output uses the literal tokens, and arrays print bracketed comma-separated values.

## Execution

Statements run in source order. Functions are registered before top-level execution. Conditions must be boolean. While loops test before each iteration, and each iteration receives a new block scope. Source code is not rewritten or passed to Python eval/exec. The reference interpreter uses Python's host recursion and memory limits. Diagnostics use Latin-inspired messages and line/column information for language errors.
