"""pandit-project-intern: helps turn SETI research findings into Pandit Project changes.

The intern never changes Pandit by itself. It keeps a to-do list of findings
and the concrete changes worked out from them, says what is ready to do next
(in dependency order), and, once Tyler has saved a record in Pandit, puts
its new ID into the SETI master with him. Finished tasks leave the list.

Modules:
    todo    the to-do list (one CSV, gitignored) and its rules
    intake  reading SETI research-notes reports into review tasks
    master  writing a new Pandit ID into the SETI master, one shown change at a time
    cli     the command line (python -m intern ...)
"""
