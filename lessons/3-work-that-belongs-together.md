# Level 3: Work that belongs together

"Readers can renew a book from the list" looked like one evening of work. Then Nadia started. It needs a Renew button, a rule for how far the due date moves, and a message telling the reader the new date. And the message cannot be written until the rule is decided, because the head teacher has not yet said whether a renewal adds one week or two.

So she has one issue that is really three, and one of the three is stuck waiting on a person. Written as a single issue, all of that lives in her head. GitHub gives her two ways to put it on the page instead.

## Parents, children and waiting

When one piece of work is made of several, keep the big one as a **parent** and give it **sub-issues**. Open the parent and use **Create sub-issue** under its description, or add an issue you already have. Each child is a normal issue with its own title, owner and "Done when", and the parent shows a small progress bar as the children close. Anyone can now see that renewal is two-thirds done, and which third is left.

When one issue cannot move until another is finished, say so. In the issue's sidebar, **Relationships** lets you mark it as **blocked by** the other issue. The waiting issue then shows that it is blocked, in lists and on boards, and the issue it waits on shows that something depends on it. This is the most useful line on a board, because it turns "why is nobody working on this?" into "it waits on the due-date rule, ask the head teacher."

For looser links, mention the other issue by its number, like `#12`, in a comment. GitHub draws the connection both ways, and readers can follow the thread without you explaining it twice.

## Try it now

Pick an issue in your copy that is really more than one task and give it at least one sub-issue. Then find two issues where one has to wait for the other, and mark the first as blocked by the second. Inventing a small example is fine: the moves are what you are practising.

The coach ticks two moves: an issue with at least one sub-issue, and an issue marked as blocked by another.

## Compare

Open your parent issue and read only its progress bar and the list of children. Could a newcomer tell what is done, what is left and what is stuck? If the stuck part needs a sentence to explain, write that sentence on the blocked issue, so the explanation sits where people will look for it.

## Going further

GitHub's pages on [sub-issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues), [issue dependencies](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-dependencies) and [linked references](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/autolinked-references-and-urls) show every place these links appear, and the limits on how deep a family of issues can go.

## Level 3 on one card

> **Too big for one issue?** A parent with sub-issues.
> **Waiting on something?** Mark it blocked by the issue it waits on.
> **Loosely related?** Mention `#number` in a comment.
