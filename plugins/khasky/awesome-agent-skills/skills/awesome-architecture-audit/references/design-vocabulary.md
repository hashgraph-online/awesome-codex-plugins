# Design vocabulary

The shared words for talking about a module's *shape*. One vocabulary, so an architecture audit, a cleanup report and a review of the same code mean the same thing by the same word. Distilled from John Ousterhout's _A Philosophy of Software Design_ (deep modules) and Michael Feathers' _Working Effectively with Legacy Code_ (seams).

Use these terms exactly. Do not substitute "component", "service", "unit" for module; "API" or "signature" for interface; "boundary" for seam — boundary is already taken by bounded contexts and the collision costs a paragraph of clarification every time.

| Term | Meaning |
|---|---|
| Module | Anything with an interface and an implementation. Deliberately scale-agnostic: a function, a class, a package, a tier-spanning slice. |
| Interface | Everything a caller must know to use the module correctly — the type signature, but also invariants, ordering constraints, error modes, required configuration, performance characteristics. Wider than the signature. |
| Implementation | What is inside the module. Distinct from adapter: a module can be a small adapter with a large implementation (a Postgres repository) or a large adapter with a small one (an in-memory fake). |
| Depth | Leverage at the interface: how much behaviour a caller or a test can exercise per unit of interface it has to learn. Deep = a lot of behaviour behind a small interface. Shallow = an interface nearly as complex as the implementation. |
| Seam | A place where behaviour can be changed without editing in that place — the *location* where a module's interface lives. Where to put it is a separate decision from what goes behind it. |
| Adapter | A concrete thing satisfying an interface at a seam. Names a role (which slot it fills), not a substance (what is inside it). |
| Leverage | What callers get from depth: more capability per unit of interface learned. One implementation paying back across N call sites and M tests. |
| Locality | What maintainers get from depth: change, bugs, knowledge and verification concentrate in one place instead of spreading across callers. Fix once, fixed everywhere. |

## The tests that use these words

- The deletion test. Imagine deleting the module. If complexity vanishes, it was a pass-through. If the complexity reappears across N callers, it was earning its keep. "Concentrates" is the signal to keep or to merge into; "scatters" is the signal to delete.
- The interface is the test surface. Callers and tests cross the same seam. Wanting to test *past* the interface means the module is the wrong shape, not that the test needs an escape hatch.
- One adapter means a hypothetical seam; two means a real one. Do not introduce a port until something actually varies across it — production and test count as two, speculation does not.
- Depth is a property of the interface, not the implementation. A deep module may be composed internally of small swappable parts; they are simply not part of its interface. Internal seams (private, used by its own tests) are legitimate and stay unexposed.
- The interface is what outside code uses, not what is exported. Count a module's shown functions by the references to them from code outside it, through any wrappers, its own tests excluded. An exported function nobody outside calls is not interface; a member reached through a getter is. Visibility keywords decide nothing here.
- A shallow candidate, by count. A package, or a module with submodules, is a candidate when it shows more than seven working functions, shows at least as many as it hides, and at least one list a caller has to learn runs past seven: the things it shows, or the functions of one of those things. Working functions leave out pure forwarders and trait or interface implementations; a free function counts as a function of the type whose data it uses. A caller learns an interface one list at a time, so several small types with a few functions each pass where one wide type does not. The count makes a candidate at Medium confidence; the deletion test confirms it.

## Dependency categories

When judging whether a cluster *can* be deepened, classify what it depends on — the category decides how the deepened module is tested across its seam:

| Category | Example | Consequence |
|---|---|---|
| In-process | Pure computation, in-memory state | Always deepenable; merge and test through the new interface, no adapter needed |
| Local-substitutable | A database with a local stand-in, an in-memory filesystem | Deepenable where the stand-in exists; the seam stays internal |
| Remote but owned | Your own service across a network | Define a port at the seam: in-memory adapter in tests, transport adapter in production |
| True external | A third-party payment or messaging provider | Injected port, mock adapter in tests; never reach the real one from a test |

When the deepened module lands, replace the tests, do not layer them: old unit tests on the shallow parts become waste once tests exist at the new interface. Assert observable outcomes through the interface so the tests survive internal refactors.

## Structural findings, defined by use

Three shapes judged by which code uses which, never by where the files sit. Each test is precise because a loose one lets a relocation pass for a fix.

- Module cycle. Sibling modules that use each other in a circle, where a module uses a sibling when code written in it names an item defined in the sibling. Take the edges from symbol references, not from import lines alone: a re-export or a relay module carries the edge through, and a wildcard import hides it. Code built only for tests draws no edge; code compiled into the shipped build draws one, whatever its folder is called. A module and its own children make no cycle, and neither do packages the build tool already orders.
- Tangle. Things (types, functions, constants) that know each other in a circle, wherever they are written. It is a finding when its members live in more than one module, or when there are more than seven of them even inside one, since a circle cannot be learned one member at a time. A tangle survives every relocation of its members.
- Field leak. Code outside a type working on one of its fields. It applies to a type that guards its state: it keeps at least one field to itself and has methods of its own that work on its fields. Data-only types (DTOs, payloads, records) guard nothing and are out of scope. An outsider leaks a field when it writes it, mutably borrows it, indexes it or calls a method on it, directly or through a getter or setter, which is the same leak one hop away. Reading a value is not a leak: the reader depends on what the value is, not on how the type keeps it. Neither is calling the type's own method that passes the call on to the field. The insiders are the type's own methods, wherever their blocks are written; a free function in the type's file is still an outsider.

Each finding carries the evidence that makes its fix concrete. For a circle: every tie with the items that cross it and their count, fewest first, because the tie with the fewest items is the cheapest to cut. For a leak: the field, each outside module that works on it with its number of places, and which other fields of the type are known outside and which are kept.

## Fixes that only move a finding

A structural finding is fixed when the same test, rerun on the changed code, no longer finds it. Each move below changes the layout and leaves the finding standing, so none of them is a fix:

- Cycle or tangle: moving an implementation block to another file, lifting a member into the parent module, re-exporting a symbol through a third module, routing the use through a relay module. The modules line up on paper; the things are still in a circle.
- Field leak: adding getters and setters, making the field public instead, an accessor returning the fields as a tuple, moving the outside functions into the type's file as free functions re-exported to their old callers.
- Shallow module: turning methods into free functions that take the type, moving implementation blocks elsewhere, splitting into private submodules, wrapping internals in private forwarders that hide nothing.

What fixes them starts from the question the finding raises, not from the layout. For a circle: which module belongs at which layer? Then move the code to where it is used (the cheapest tie often names one item with one user), untie the members by letting a third party, usually the parent, call both, or merge them into one module when they are one concept. For leaks and shallow modules: why do these fields or functions exist, and what are the patterns of use? Then move the work behind a narrow interface (operations, not access), and fix every leak of one type together, since a leak fixed alone tends to come back as a getter. Show the before and the proposed after as a diagram.

## Design it twice

Before committing to one interface for a non-trivial module, sketch two or three *radically different* ones — minimal entry points, maximal flexibility, optimized for the most common caller, ports-and-adapters — and compare them on depth, locality and where the seam falls. Then pick one or hybridize, with a stated reason. The first shape that comes to mind is rarely the best one, and the comparison is cheap while it is still a sketch.

## Rejected framings

- Depth as a ratio of implementation lines to interface lines — rewards padding the implementation. Depth here is leverage, not line count.
- "Interface" as the language keyword or a class's public methods — too narrow; the interface includes every fact a caller must know.
- "Boundary" as a synonym for seam — overloaded with bounded contexts. Say seam, or say interface.
