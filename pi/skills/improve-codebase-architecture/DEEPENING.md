# Deepening

Vocabulary and dependency rules for deepening shallow modules into deep ones.

## Glossary

Use these terms consistently instead of "component," "service," "API," or "boundary":

- **Module**: anything with an interface and an implementation (function, class, package, or tier-spanning slice).
- **Interface**: everything a caller must know to use the module correctly — signature, invariants, ordering constraints, error modes, configuration, and performance characteristics.
- **Implementation**: the body of code inside a module.
- **Depth**: leverage at the interface — how much behavior a caller or test exercises per unit of interface they have to learn.
- **Seam**: the location where a module's interface lives and behavior can be altered without editing in that place.
- **Adapter**: a concrete thing sitting at a seam that satisfies an interface.
- **Leverage**: capability callers get per unit of interface learned.
- **Locality**: change, bugs, knowledge, and verification concentrating in one place rather than spreading across callers.

## Dependency categories

Classify a candidate's dependencies to decide how the deepened module is tested across its seam:

1. **In-process** (pure logic, in-memory state, no I/O): always deepenable — merge the modules and test through the new interface directly with no adapter.
2. **Local-substitutable** (local stand-ins like PGLite or in-memory FS): deepenable when the stand-in exists; test with the stand-in. Keep the seam internal with no port at the external interface.
3. **Remote but owned** (your own services across a network): define a **port** at the seam; inject an HTTP/gRPC/queue adapter in production and an in-memory adapter in tests.
4. **True external** (third-party services you do not control): inject the external dependency as a port and supply a mock adapter in tests.

## Seam discipline

- **One adapter is a hypothetical seam; two adapters is a real one.** Introduce a port only when at least two adapters are justified (typically production and test).
- **Internal seams stay internal.** Keep seams used only by a module's own implementation private rather than exposing them through the external interface.

## Testing strategy: replace, don't layer

- Delete old unit tests on shallow modules once tests at the deepened module's interface exist.
- The **interface is the test surface**: assert observable outcomes through the interface so tests survive internal refactors.
