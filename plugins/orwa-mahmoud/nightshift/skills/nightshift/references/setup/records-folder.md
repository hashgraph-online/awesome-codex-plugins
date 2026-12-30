# A project's storage location

The storage location is the folder a project keeps its records in; call it that to the person.
`ns records-folder` prints the one in use and what chose it: the person's own project list, else the
project's link (`.nightshift-link`), else nothing, which is `.nightshift/` in the project. When the list
and the link name different folders it prints both; tell the person which one is in use.

A folder is named from the project's folder: a name alone is a folder in it, and a path such as
`../records/shop` or a whole path is one outside it. Outside every repository the records stay on this
computer; inside the project's repository, or in one of their own, a team can share them.

## A new project

When the person names a folder before anything is set up, pass it to the scaffold, and never make
`.nightshift/` first:

`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" scaffold --records-folder "<folder>"`

Then go on with Setup: every command and `ns path <key>` answer for that folder, and a folder inside the
repository is kept out of Git as the usual one is.

## A project that has records

A different folder named on the defaults screen, or in a request later, moves the records there. Run the
preview, read it to the person, and apply it on their yes; naming the folder on the screen of a project
Setup has just scaffolded is that yes. Apply it before the other answers, which go into the folder `ns bind`
prints from then on. A `.nightshift/` line an earlier Setup wrote to the project's `.gitignore` gets the new
folder's name, or goes when the folder is outside the repository.

- `ns records-folder move "<folder>"` takes the whole folder along, with its plans, shifts, archive and
  worktrees, and nothing stays behind. `--apply` does it.
- `ns records-folder fresh "<folder>"` begins again with no records. The folder used until now stays as it
  is. `--apply` does it.
- `ns records-folder use "<folder>"` takes a folder into use that holds this project's records already, such
  as the one a fresh start left. It acts at once.

Each is refused while a shift, an agent or a watchman of the project works, and changes nothing then. Never
move, rename or copy the folder by hand. When a move was cut short, or stopped at something it names, the same
command finishes it.

## For everyone who clones the project

The choice is private to this computer. With `--share-link` on `move`, `fresh` or `use`, the link holds a
relative path for the owner to commit, and each clone finds the folder with nothing to set up. Offer it when
the team shares its records, or keeps them in a repository beside this one. The owner commits; Setup never
does.

## When a command says the folder cannot be used

Nothing is guessed, and no second folder is made. Say what the command said, then:

- **The folder is not there.** In a fresh clone the project's link may lead to a folder this computer does not
  have yet: say where it leads, and ask whether the person will put the records there, by cloning their
  repository for example, or wants that folder set up. On that yes, run Setup's scaffold with
  `--records-folder "<that folder>"`. In a project whose records were in use, ask what happened to the folder
  first: a disk that is not connected, or a folder somebody moved, needs `use` or nothing at all.
- **The records are still at the place before.** A move was cut short: run the same move again.
- **The link waits for the person.** It came through Git and leads outside the project. Show the person where
  it leads, and run `ns records-folder accept` only on their yes.
- **The link names no such folder.** `ns records-folder use "<folder>"` names the right one.

## Another workspace's records

A folder opened as a task root can use the workspace of another folder instead of records of its own. When
the person names such a workspace, show both absolute paths and ask for confirmation. On yes, run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" link-workspace --host-root "$TASK_ROOT" --workspace "$PROPOSED_WORKSPACE"`.
The link is local to this computer and the records stay in that workspace; never copy them.
