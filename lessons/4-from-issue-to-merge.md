# Level 4: From issue to merge

Nadia starts the Renew button on a Tuesday evening. On Wednesday her friend Joel, who helps with the app, messages her: "Is anyone on the renew thing? I was going to start it tonight." She was. He nearly lost an evening, and she nearly lost a friend's goodwill, over something a page could have said for both of them.

The fix is to make work visible from its first hour, and to let the issue, the branch and the pull request point at each other so nobody has to ask.

## The path, start to finish

Begin from the issue. In its sidebar, **Development** has a **Create a branch** link. A branch made there is tied to the issue from birth, and anyone who opens the issue sees that work has started and where it lives.

Make your first small commit and push it, then open the pull request straight away as a **draft**: on the pull request page, the green button has a small arrow beside it, and one of its choices is **Create draft pull request**. A draft says "I am on this, it is not finished, do not review it yet." Joel would have seen it on Tuesday night. On a board with the usual workflows, the issue moves to In progress by itself.

Write the description while the work is fresh: what the change does, how you checked it, and what is still open. Add a line that says `Closes #12`, with the issue's number, and GitHub will close that issue for you when the pull request merges. When the checks pass and the description is complete, press **Ready for review**. That one click is the signal that the work is finished and waits for eyes.

Merging is the last choice, and it matters more than it looks. **Create a merge commit** keeps every commit you made, in order, with the name of whoever wrote it, and that is what fills the contributors graph and lets anyone retrace how the change was built. Squashing folds them into one commit. Keep squash for the rare pull request whose commits are truly noise. After the merge, press **Delete branch**: the work lives on in main, and a list of old branches only hides the live ones.

## Try it now

Take one of your issues from issue to merge. Create its branch from the issue, commit something small (a new page, a line in the README), open the pull request as a draft, write its description with `Closes #` and the issue number, mark it ready, merge it with a merge commit, and delete the branch.

The coach ticks four moves on a merged pull request: it was opened as a draft and then marked ready for review, it closes an issue, it was merged with a merge commit, and its branch was deleted.

## Compare

Open the issue your pull request closed and read its timeline from top to bottom. It should tell the whole story without you: opened, branch created, pull request linked, merged, closed. If someone joined your project tomorrow, that page would teach them how work moves here.

## Going further

Each step has its own page in GitHub's documentation: [creating a branch for an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-a-branch-for-an-issue), [draft pull requests](https://docs.github.com/en/pull-requests/reference/pull-requests#draft-pull-requests), [linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue), [marking it ready for review](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/changing-the-stage-of-a-pull-request), and [the three ways to merge](https://docs.github.com/en/pull-requests/reference/pull-request-merges), with what each one keeps.

## Level 4 on one card

> **Branch** from the issue. **Draft** at the first push.
> **Describe:** what it does, how you checked it, what is open, `Closes #N`.
> **Ready** when done. **Merge commit**, then delete the branch.
