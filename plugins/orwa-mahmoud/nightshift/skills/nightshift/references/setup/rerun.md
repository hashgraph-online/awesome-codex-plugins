# Setup on a site that already exists

What the defaults screen also offers when the rules file or the punch list is already there.

**Profiles.** A profile is an entry of the profiles catalog. Every line is optional: a line it
leaves out stays as the project has it. Choosing one for the project or a plan is Customize's,
not this screen's.

**Template evolution — offer, never impose.** On a re-run with the file already present, compare
the shipped template's top-level keys and its nested `toolDeny` keys to the owner's file (read the
JSON in the skill; do not ask the owner to install `jq` or Python). List each missing key with its default on the defaults screen —
"this version added `request_user_input`; add it?" — and never
touch a value the owner already has. A missing native question key is a configuration error, not
permission to invent a fallback.

The contract is the owner's own text: never offer to replace or restore it.
