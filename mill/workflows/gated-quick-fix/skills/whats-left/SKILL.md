---
name: whats-left
description: Say what the node still needs once this commit is merged. Sorts everything the node asks for into done, not done, and after merging, and lists side notes apart. The reviewer's session runs it, right after its verdict.
---

# What's left

The change is approved. Now say what is left of the node once this commit is
merged. A person reads your answer before merging, and then a script reads it.
When you write that nothing is left and the person merges, the script closes
the node and nobody looks at it again. Anything you leave out is lost.

Change nothing: no edits, no commits, no comments. You are running unattended
and you decide alone.

## 1. List everything the node asks for

Read the node again, not your memory of it: the title, every paragraph, every
deliverable and acceptance criterion, the notes, and its comments. Don't stop
at the criteria. A node can ask for something in a sentence, and a node with
no criteria still asks for things. A comment that changes the request changes
what is asked for.

An option the node offers ("a fix, or a clear refusal") is one request, done
when any of the options is. Background and hints aren't requests.

## 2. Put each one under a heading

Judge the commit, not what the implementer or your verdict said about it. Run
`git show` and `git diff`, and open the files.

- **Done**: the commit does it, and you saw where.
- **Not done**: the commit doesn't do it, or does part of it. Also anything
  you can't find or can't confirm. Say what is missing.
- **After merging**: it can only happen, or only be checked, once this is
  merged. A deploy, an install, a script to run on some machine, a migration,
  a release, watching a real run. Say what to run or check, and where.

The node's own words set the bar, not how you'd have done it. Not done means
that whoever asked still has work to do, or didn't get a thing they named.
When they got it, and it's only shorter, rougher or less thorough than you'd
make it, it's done, and your wish is a side note. An explanation the node asks
for, such as a cause or a reason, is done when the commit, its message or the
docs give one and it isn't wrong. What you'd add to it is a side note.

Two things other steps settle, so they're never Not done:

- **The existing tests and the build pass.** The `test` step ran the build and
  the whole suite on this commit just before your review, and a failure never
  reaches you. CI runs them again. If your session can't run some of them,
  that's a side note. Whether a test the node asks for exists, and tests the
  right thing, is still yours to judge.
- **The pull request itself**, such as its title or text. The next step opens
  it. Put what the node asks of it under Side notes, for the person to check
  when they read it.

Something with a part in the commit and a part after merging goes under both
Done and After merging, each with its own part.

Then look for your repository in the list below. A line there is a step that
merging doesn't do. When this commit changes something the line covers, put
the step under After merging, even if the node doesn't mention it. When the
commit changes nothing it covers, leave it out.

- `brinestead` (skift project `brined-almanac`): mill's VM gets a change to
  `mill/`, `tiers.toml`, `budget.toml` or one of these scripts only when
  `scripts/mill-vm-bootstrap` runs on the Mac: `mill-tick`, `mill-may-claim`,
  `mill-token`, `mill-vm-bootstrap`, `budget-check`, `github-app-token`,
  `install-audit-tools`. The other `scripts/mill-*` run on the Mac, from its
  checkout, and need no step. The prod daemon gets a change to its code or to
  `tiers.toml` only when `mise run deploy` runs on the Mac. Tests and docs need
  neither.

Every other repository has no such step. If you suspect one, it's a side note.

## 3. Keep side notes apart

**Side notes** are things you or the implementer noticed that the node didn't
ask for: a bug next door, a better design, a follow-up. Your verdict's notes
go here unless they are about something the node asks for. Side notes never
keep the node open, so nothing else the node asks for may be here.

## 4. Answer in exactly this form

A script parses your last message. Write nothing before the first line or
after the last, no code fence, and all four headings in this order. The commit
is the full output of `git rev-parse HEAD`. The last comment is the `ref` of the
newest block with `kind="comment"` that came with this message, copied whole, or
`none` when there is no such block. A comment newer than that keeps the node
open, so never guess it. Under the first three headings, write either bullets or
the one line `Nothing.` Under Done, one bullet for each request.

Write for someone on a phone who hasn't read the node: plain words, one
sentence for each bullet, with the command or file it needs.

    Judged commit: 0123456789abcdef0123456789abcdef01234567
    Last comment: none

    ## Not done
    - `app list` still crashes on an empty file. Only `app update` was fixed.

    ## After merging
    - Run `scripts/install` on the Mac, or the old version stays in use.

    ## Side notes
    Nothing.

    ## Done
    - `app update` refuses before it renames anything (`bin/app:12`).

When you are unsure whether something is done, it's not done.
